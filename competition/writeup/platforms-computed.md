# Platform numbers computed from committed files

Written by `make_figures.py platforms`. HF Jobs: the run log's end records (`running_seconds`, `cost_usd` as `hf_jobs_toolworlds record` wrote them). Modal: `modal-billing-20261201-20261208.json` and `modal-billing-20261208-20261209.json`, the hourly billing exports of workspace `chanjoongx-halo` from 2026-12-01 to hour 2026-12-08T18:00:00 UTC, the last hour posted when they were read (the later export's row where both hold one).

## Hugging Face Jobs

| Flavor | Jobs with an end record | Hours running | Dollars |
|---|---|---|---|
| `cpu-basic` | 4 | 0.01 | 0.00 |
| `cpu-upgrade` | 3 | 0.15 | 0.00 |
| `h200` | 23 | 28.36 | 141.81 |

Total with an end record: $141.81 over 30 jobs. Jobs launched with no end record: 4.

## Modal, billed by resource

| Resource | Dollars |
|---|---|
| H200 | 127.22 |
| Network Egress | 41.07 |
| H100 | 40.72 |
| CPU | 16.16 |
| Memory | 13.87 |
| B200 | 5.19 |
| L4 | 0.90 |
| total | 245.12 |

## Modal GPU hours at list price

Billed dollars of each GPU type over its list price per GPU second (https://modal.com/pricing, read 2026-12-08), times 3600: an estimate, since the export holds no GPU seconds.

| GPU | Dollars | List price per GPU hour | GPU hours |
|---|---|---|---|
| H200 | 127.22 | 4.9896 | 25.50 |
| H100 | 40.72 | 4.2912 | 9.49 |
| B200 | 5.19 | 7.4916 | 0.69 |
| L4 | 0.90 | 0.7416 | 1.22 |

## Modal, billed by app

| App | Dollars |
|---|---|
| `toolworlds-pair-m-r2` | 44.94 |
| `toolworlds` | 44.05 |
| `toolworlds-pair-mp` | 42.39 |
| `toolworlds-pair-w1-s43` | 41.66 |
| `toolworlds-docker-sandbox` | 34.84 |
| `toolworlds-pair-smoke` | 13.77 |
| `toolworlds-tau2` | 9.24 |
| `toolworlds-one-node` | 5.26 |
| `toolworlds-pair-nettest` | 3.43 |
| `toolworlds-pair-smoke-mp` | 3.30 |
| `toolworlds-whitecircle` | 1.02 |
| `toolworlds-demo` | 0.93 |
| `toolworlds-hub` | 0.23 |
| `toolworlds-preflight` | 0.04 |
| `toolworlds-vllm-parity` | 0.01 |
| `toolworlds-pair-placements` | 0.01 |
| `toolworlds-13b-probe` | 0.00 |

## Modal runs billed after 2026-12-08T05:00 UTC

Billed dollars of one app over the named UTC hours of 2026-12-08; GPU hours at the list price above.

| Run | App | Hours (UTC) | Dollars | GPU dollars | GPU hours |
|---|---|---|---|---|---|
| 13e: the full run of competition/train.sh (two H200s) | `toolworlds-docker-sandbox` | 12 to 15 | 24.89 | 22.46 | H200 4.50 |
| 13f: the tau2-bench agent server for the guarded trials (H100) | `toolworlds-tau2` | 16 to 16 | 0.61 | 0.60 | H100 0.14 |
| 13f: White Circle CPU jobs (calibration, guard counts) | `toolworlds-whitecircle` | 16 to 17 | 0.08 | 0.00 | none |
| 14a: the B200 smoke (two B200s) | `toolworlds-docker-sandbox` | 17 to 18 | 5.52 | 5.19 | B200 0.69 |

## Modal training pairs (two H200 containers each)

| Run | Trainer seconds | Server seconds | H200 hours (both) |
|---|---|---|---|
| `09b-smoke-20261206T122032Z` | 505 | 604 | 0.31 |
| `09b-smoke-20261206T123545Z` | 908 | 922 | 0.51 |
| `09b-smoke-20261206T125623Z` | 918 | 927 | 0.51 |
| `09b-w1-s43-20261206T132900Z` | 8110 | 8115 | 4.51 |
| `09b-m-r2-20261206T131927Z` | 9494 | 9514 | 5.28 |
| `10b-smoke-mp-20261207T014224Z` | 792 | 805 | 0.44 |
| `10b-mp-20261207T015528Z` | 9159 | 9176 | 5.09 |
| all | | | 16.65 |

## Modal, the exports read again on 2026-12-09, against the usage page

`modal-billing-20261201-20261208-read-20261209.json` and `modal-billing-20261208-20261209-read-20261209.json`, read 2026-12-09 at 06:06 UTC, to hour 2026-12-09T05:00:00 UTC. Of the 1244 rows of the exports above, 1244 are the same in these, 0 differ and 0 are missing; 79 rows are new, 79 of them after hour 2026-12-08T18:00:00. Modal's usage page, read at 15:16 KST (`modal-usage-page-20261209.md`), lists the same dollars per resource but network egress.

| Resource | Dollars |
|---|---|
| H200 | 127.22 |
| Network Egress | 41.08 |
| H100 | 40.72 |
| CPU | 16.21 |
| Memory | 13.89 |
| B200 | 5.19 |
| L4 | 1.06 |
| total | 245.37 |
| total without network egress | 204.30 |

Network egress in GiB at $0.04 a GiB, the price on the usage page (the export holds dollars only): 1026.93 GiB in all, 2.93 GiB above the 1024 GiB the plan includes each month, $0.12 at that price. The pair apps (`toolworlds-pair-*`): $40.75, 1018.71 GiB.

| App | Object | Dollars | GiB at the page's price |
|---|---|---|---|
| `toolworlds-pair-m-r2` | `ap-alvSOwc343hMcvfTrA48Ut` | 13.31 | 332.71 |
| `toolworlds-pair-mp` | `ap-MdFz2GSUNyikSP1Ku8MO0e` | 13.29 | 332.22 |
| `toolworlds-pair-w1-s43` | `ap-xmh3XhSo8GsKe4ZMeSZcMc` | 12.23 | 305.82 |
| `toolworlds-pair-smoke` | `ap-O8iZAkTbdn0KMZNP4F9mXP` | 0.67 | 16.78 |
| `toolworlds-pair-smoke` | `ap-SdSmVRQc9mwmtX8xrfqlO2` | 0.63 | 15.72 |
| `toolworlds-pair-smoke-mp` | `ap-86hp0bMlpMFegY7sm4Ukjt` | 0.62 | 15.45 |
| 299 others | | 0.33 | 8.22 |
