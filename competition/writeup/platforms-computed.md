# Platform numbers computed from committed files

Written by `make_figures.py platforms`. HF Jobs: the run log's end records (`running_seconds`, `cost_usd` as `hf_jobs_toolworlds record` wrote them). Modal: `modal-billing-20261201-20261207.json`, the hourly billing export of workspace `chanjoongx-halo` from 2026-12-01 to hour 2026-12-07T12:00:00 UTC.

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
| H200 | 96.18 |
| Network Egress | 40.95 |
| H100 | 38.63 |
| CPU | 10.91 |
| Memory | 9.16 |
| L4 | 0.77 |
| total | 196.61 |

## Modal, billed by app

| App | Dollars |
|---|---|
| `toolworlds-pair-m-r2` | 44.94 |
| `toolworlds-pair-mp` | 42.39 |
| `toolworlds-pair-w1-s43` | 41.66 |
| `toolworlds` | 36.68 |
| `toolworlds-pair-smoke` | 13.77 |
| `toolworlds-tau2` | 8.63 |
| `toolworlds-pair-nettest` | 3.43 |
| `toolworlds-pair-smoke-mp` | 3.30 |
| `toolworlds-whitecircle` | 0.85 |
| `toolworlds-demo` | 0.82 |
| `toolworlds-hub` | 0.11 |
| `toolworlds-vllm-parity` | 0.01 |
| `toolworlds-pair-placements` | 0.01 |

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
