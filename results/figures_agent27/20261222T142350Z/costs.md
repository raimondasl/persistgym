# Cost of the model calls

All model calls up to and including the ledger row of 2026-11-13T05:21:59+00:00 cost an estimated $1,111.69: 521,713 calls in 124 runs, pilots and replaced runs included.

The amounts are the `cost_usd_billed_est` column of `results/costs.csv`: the tokens each provider reported, times its dated list prices. Cached input and cache writes are counted at their own prices, and a call served on the half-price tier at half price. They are estimates. The providers' invoices were not used. Each ledger row is one run. Amounts are rounded to the cent, so a column of rounded parts can differ from its total by a cent or two.

## By model

| Model | Runs | Model calls | Billed estimate (USD) |
|---|---:|---:|---:|
| GPT-6.1 Sol | 19 | 5,763 | 16.60 |
| GPT-6 Luna | 23 | 224,150 | 75.38 |
| Gemini 3.8 Flash | 26 | 4,711 | 528.44 |
| Claude Haiku 5.5 | 49 | 283,047 | 364.72 |
| Claude Sonnet 5.5 | 7 | 4,042 | 126.54 |
| Total | 124 | 521,713 | 1,111.69 |

## By approval group

Each group is one spending approval, recorded in `results/decisions.md` before its runs. The model and group orders are those of the first run.

| Group | What it paid for | Runs | Model calls | Billed estimate (USD) |
|---|---|---:|---:|---:|
| `1-pilots` | The first pilots, replay probes and validity runs | 33 | 14,863 | 38.71 |
| `2-arc-seed1` | ARC-AGI-3: Standard and Provider Adapter | 9 | 2,175 | 290.22 |
| `3-arc` | ARC-AGI-3: Summary + notes and Summary only | 12 | 2,371 | 217.74 |
| `3-persistgym` | Probe on GPT-6 Luna: main runs, controls and repeats | 14 | 215,215 | 73.75 |
| `4-haiku` | Probe on Claude Haiku 5.5: the replication (amendment R8) | 19 | 137,051 | 129.69 |
| `5-haiku-notes` | Claude Haiku 5.5, Window + notes (R9) | 1 | 38,857 | 70.96 |
| `6-haiku-provenance` | Claude Haiku 5.5, two variants of the notes instruction (R10) | 5 | 39,219 | 88.75 |
| `7-haiku-control` | Claude Haiku 5.5, a later Window + notes control (R11) | 1 | 9,440 | 17.14 |
| `8-r12` | Notes instructions on two models, and a block window (R12) | 30 | 62,522 | 184.73 |
| Total |  | 124 | 521,713 | 1,111.69 |

## By approval group and model

| Group | Model | Runs | Model calls | Billed estimate (USD) |
|---|---|---:|---:|---:|
| `1-pilots` | GPT-6.1 Sol | 19 | 5,763 | 16.60 |
| `1-pilots` | GPT-6 Luna | 9 | 8,935 | 1.63 |
| `1-pilots` | Gemini 3.8 Flash | 5 | 165 | 20.48 |
| `2-arc-seed1` | Gemini 3.8 Flash | 9 | 2,175 | 290.22 |
| `3-arc` | Gemini 3.8 Flash | 12 | 2,371 | 217.74 |
| `3-persistgym` | GPT-6 Luna | 14 | 215,215 | 73.75 |
| `4-haiku` | Claude Haiku 5.5 | 19 | 137,051 | 129.69 |
| `5-haiku-notes` | Claude Haiku 5.5 | 1 | 38,857 | 70.96 |
| `6-haiku-provenance` | Claude Haiku 5.5 | 5 | 39,219 | 88.75 |
| `7-haiku-control` | Claude Haiku 5.5 | 1 | 9,440 | 17.14 |
| `8-r12` | Claude Haiku 5.5 | 23 | 58,480 | 58.18 |
| `8-r12` | Claude Sonnet 5.5 | 7 | 4,042 | 126.54 |
| Total |  | 124 | 521,713 | 1,111.69 |
