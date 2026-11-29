# G50T causal test: cost and time forecast ($0)

Per action, from this study's ARC path runs (low / central / high over runs):

| Config | Runs | Billed $/action | Seconds/action | Calls/action |
|---|---:|---|---|---:|
| S0 | 5 | 0.119 / 0.195 / 0.228 | 76 / 183 / 202 | 1.03 |
| S1 | 5 | 0.067 / 0.104 / 0.113 | 33 / 90 / 112 | 1.21 |
| S2 | 7 | 0.071 / 0.111 / 0.230 | 53 / 109 / 225 | 1.17 |
| S4 | 4 | 0.055 / 0.089 / 0.100 | 27 / 38 / 59 | 1.17 |

G50T rates per arm (path figures raised by the G50T token arithmetic):

| Arm | Billed $/action (central / high) | List $/action high | Seconds/action central |
|---|---|---:|---:|
| S0 | 0.195 / 0.228 | 0.233 | 183 |
| S1 | 0.158 / 0.175 | 0.255 | 112 |
| S2 | 0.175 / 0.241 | 0.324 | 140 |
| S4 | 0.129 / 0.143 | 0.210 | 49 |
| S0nk | 0.201 / 0.236 | 0.241 | 183 |

Score-level designs (every run uses all the actions that fit, 12-hour clock):

| Design | Runs per arm | Actions | Central billed $ | Stops billed $ | Block (guards + re-run reserve) $ | Central hours in sequence |
|---|---|---:|---:|---:|---:|---:|
| recommended | S0 x3, S1 x3, S4 x1 | 150 | 178 | 204 | 349 | 39 |
| without_control | S0 x3, S1 x3 | 150 | 159 | 183 | 311 | 37 |
| control_x3 | S0 x3, S1 x3, S4 x3 | 150 | 217 | 247 | 425 | 43 |
| with_pinned | S0 x3, S1 x3, S4 x1, S0nk x3 | 150 | 269 | 311 | 480 | 62 |
| level1_budget | S0 x3, S1 x3, S4 x1 | 390 | 370 | 529 | 904 | 77 |

Actions that fit before the clock, central case:

- recommended: S0 150, S1 150, S4 150
- without_control: S0 150, S1 150
- control_x3: S0 150, S1 150, S4 150
- with_pinned: S0 150, S1 150, S4 150, S0nk 150
- level1_budget: S0 235 (clock), S1 386 (clock), S4 390

Pilots (15 actions each, S4, S0, S1): $7.2 central, $8.7 by their stops, guards $13.4 (list).

Decision-level re-query (Batch prices, 8k output tokens per call, every step priced as one 7-frame window):

- sol_one_step_back: the two GPT-6.1 Sol settings' 135 matched steps (all 9 games) x 5 samples, restored arm 174k tokens: $230
- sol_three_steps_back: the two GPT-6.1 Sol settings' 135 matched steps (all 9 games) x 5 samples, restored arm 347k tokens: $595
- openai-gpt-6-1-sol, its own 135 matched steps, three steps back: $595
- openai-gpt-6-astra, its own 212 matched steps, three steps back: $4669
- anthropic-claude-opus-5, its own 57 matched steps, three steps back: $366
- all three, each at its own steps: $5629

Phase 1b: $507.96 spent of $900, headroom $392.04. Gemini runs must finish before 2026-12-31.
