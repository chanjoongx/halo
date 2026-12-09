# How training ran on Modal

The released adapter was trained on Hugging Face Jobs: the trainer and the vLLM server as two `h200` jobs in one network group, with the weights pushed over NCCL. Three later runs trained on Modal instead: W1 seed 43, the M rerun and MP. This page says how that route works, what failed on the way, what it cost and how the M rerun compares with the first M run. Every number is in `competition/runs/13b-modal-route/route-numbers.json` (written by `route_numbers.py` beside it from the run log, the trainers' job logs and the committed Modal billing report) or in the file `sources.md` names for it.

## Why two containers

Halo trains in one image and serves rollouts from another: the training image (`public.ecr.aws/whitecircle/halo:hopper-1.3.0`) and the vLLM image (`public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`) carry different PyTorch builds, and the trainer never imports the engine; it pushes weights to the server over NCCL (`halo/weight_sync/`). On a GPU node, Halo's `docker-compose.vllm.yml` runs them as two containers on one host network. On Modal a function runs one image, and a multi-node cluster is one function with one image, so the trainer and the server were two functions, one H200 container each, joined over Modal's private network (i6pn), which is IPv6 only.

Halo's weight sync dials IPv4: the client resolves the server's host with `socket.gethostbyname`, and the rendezvous store binds an IPv4 socket. So each side relays over i6pn the IPv4 port the other dials. The trainer reaches vLLM at `127.0.0.1:8000`, relayed to the server's i6pn port `8001`; the server's vLLM workers reach the trainer's store at `127.0.0.1:51216`, relayed to the trainer's i6pn port `51316`. NCCL then joins over i6pn with `NCCL_SOCKET_FAMILY=AF_INET6` on the i6pn interface. The weight-transfer backend is NCCL as on Hugging Face; only the transport under it differs. Code: `scripts/environments/training/modal_pairs_toolworlds.py`.

Stage 13b later found a way to run both sides in one container: Halo's vLLM image's files copied into the training image, with the server on one H200 and the trainer on the other (`competition/train.sh` in its process mode, launched by `scripts/environments/training/modal_one_node_toolworlds.py`). Its two-step smoke `13b-one-node-openai-20261207T164234Z` passed. The three runs below predate it.

## What failed on the way

| Run | What happened | Fix | Modal cost |
|---|---|---|---|
| `09b-nettest-20261206T115338Z` | A cloud pin for the trainer was refused: "Pinning cloud gcp not supported". Only regions can be pinned, and a region does not fix the provider. | Place pairs by trying routes | $0.00 |
| `09b-nettest-20261206T115340Z`, `09b-nettest-20261206T115924Z` | Server and trainer landed on different provider networks (GCP and Azure in us-east; eu-north and us-central): no i6pn route either way. | | $0.006, $0.416 |
| `09b-nettest-20261206T120319Z` | Rounds of candidates: 3 rounds, 13 placements in 5 regions on 6 networks, no routed pair. Within one provider network (the first two groups of the i6pn address, such as `fdaa:a6a`) containers do route; across networks never. | A pool instead of rounds | $3.004 |
| `09b-smoke-20261206T122032Z` | The libfabric route: NCCL in the images picked the aws-ofi-nccl plugin, whose libfabric `tcp` provider bound the container's `172.20.0.0/16` address, which does not route between containers; `init_weight_transfer_engine` timed out after 120 s. | `NCCL_NET=Socket`, `NCCL_IB_DISABLE=1`, Halo's recipe for containers without a fabric | $2.551 |
| `09b-smoke-20261206T123328Z` | The reused container: Modal ran a new server candidate in the container of a dropped one, whose relay threads still held port `8001` ("address already in use"). Stopped by hand. | `single_use_containers=True` | $1.042 |
| `09b-smoke-20261206T125623Z` | The socket settings: with `NCCL_SOCKET_NTHREADS=4` and `NCCL_NSOCKS_PERTHREAD=4` the push took 20.7 s at step 1 and 141.0 s at step 2. | NCCL's defaults again | $5.338 |
| `09b-w1-s43-20261206T131853Z` | The first W1 seed 43 search ran 532 s through 16 servers and 16 trainers, the cap, without a routed pair, while the M rerun's search ran beside it. | Launched again with a cap of 24 | $3.484 |

## The pool search

A CPU conductor keeps 3 server and 4 trainer candidates alive at once. Each candidate publishes its placement (region and i6pn address) to a Modal Dict; each trainer tries a TCP connect to every listed server; the first pair that routes is kept, and every other candidate is cancelled before it loads a model. Candidates that find no partner network are replaced, up to the cap per kind.

| Run | Search | Candidates started (servers, trainers) | Pair placed in | i6pn network |
|---|---|---|---|---|
| `09b-nettest-20261206T121737Z` (CPU test) | 11 s | 3, 4 | | |
| `09b-smoke-20261206T123545Z` | 206 s | 9, 8 | us-central | `fdaa:a60` |
| `09b-smoke-20261206T125623Z` | 210 s | 10, 12 | us-west | `fdaa:a6a` |
| `09b-w1-s43-20261206T132900Z` | 71 s | 5, 4 | us-west | `fdaa:a6a` |
| `09b-m-r2-20261206T131927Z` | 385 s | 9, 11 | eu-west | `fdaa:a30` |
| `10b-smoke-mp-20261207T014224Z` | 11 s | 3, 4 | us-west | `fdaa:a6a` |
| `10b-mp-20261207T015528Z` | 27 s | 3, 4 | eu-north | `fdaa:a00` |

## Push time by region

The weight push after each step, from each trainer's log (`phase_time/sync_s`), against the first M run on Hugging Face Jobs:

| Run | Where | Steps | Push per step | Step wall, mean of steps 2 to 40 |
|---|---|---|---|---|
| `08-m-20261204T165055Z` | Hugging Face Jobs network group | 40 | 3.4 s (3.2 to 4.4) | 173.8 s |
| `09b-w1-s43-20261206T132900Z` | Modal us-west | 40 | 12.0 s (8.1 to 32.9) | 191.4 s |
| `09b-m-r2-20261206T131927Z` | Modal eu-west | 40 | 53.5 s (49.1 to 68.5) | 226.8 s |
| `10b-mp-20261207T015528Z` | Modal eu-north | 40 | 56.5 s (50.9 to 65.9) | 217.0 s |
| `09b-smoke-20261206T123545Z` | Modal us-central | 2 | 55.5 s, 54.5 s | |

Means and ranges are over steps 2 to 40. The same code pushed in 12.0 s a step on average in one network and in 53.5 to 56.5 s in others: placement, not the code, sets the push time.

## Cost per pair

From Modal's billing report by app and resource (`competition/writeup/modal-billing-20261201-20261207.json`). Modal bills the weight push over i6pn as network egress, so egress is shown apart:

| Pair | H200 | CPU | Memory | Network egress | Total |
|---|---|---|---|---|---|
| W1 seed 43 (`09b-w1-s43-20261206T132900Z`) | $22.864 | $1.316 | $1.759 | $12.233 | $38.172 |
| M rerun (`09b-m-r2-20261206T131927Z`) | $27.881 | $1.605 | $2.146 | $13.309 | $44.941 |
| MP (`10b-mp-20261207T015528Z`) | $25.645 | $1.478 | $1.976 | $13.289 | $42.388 |

Egress is close to a third of each pair's cost, and it did not appear in the plan made from the price list; it was found in the billing report during the runs. A route that keeps both GPUs in one container, like stage 13b's one-node command, pushes over the node and has no egress. These are the export's dollars: Modal's usage page charged less, because the plan includes 1.0 TiB of network egress a month and the export prices every GiB at $0.04 without it, so of the $41.08 of egress the export lists for the month the page charged $0.12 (the Modal row of the writeup's Platforms used section; `platforms-computed.md`).

## The M rerun

The M rerun trained the released recipe again with the same seed on the Modal route. On `heldout` it landed +0.004 [-0.027, +0.036] from the first M run (`competition/runs/09b-analysis/contrasts-heldout.md`), so moving the pair to Modal did not move the result.
