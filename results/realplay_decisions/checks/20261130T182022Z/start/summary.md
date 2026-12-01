# Solver check K2: the level-1 start, no bound

Result: {'status': 'solved', 'length': 17, 'first_actions': ['ACTION4'], 'witness': ['ACTION4', 'ACTION4', 'ACTION4', 'ACTION4', 'ACTION5', 'ACTION2', 'ACTION2', 'ACTION2', 'ACTION2', 'ACTION2', 'ACTION2', 'ACTION2', 'ACTION4', 'ACTION4', 'ACTION4', 'ACTION4', 'ACTION4'], 'witness_replays': True}. Bounded solver: {'status': 'solved', 'length': 17, 'first_actions': ['ACTION4']}. Agrees: True.

| depth | nodes | children | merged | dominated | dead | cpu s | wall s | main MB | worker MB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 6 | 2 | 2 | 0 | 0 | 2 | 124.1 | 120.0 |
| 2 | 6 | 12 | 3 | 3 | 0 | 0 | 0 | 124.1 | 120.0 |
| 3 | 18 | 36 | 11 | 7 | 0 | 0 | 1 | 124.1 | 120.0 |
| 4 | 48 | 108 | 41 | 19 | 0 | 0 | 1 | 124.1 | 120.0 |
| 5 | 133 | 288 | 106 | 49 | 0 | 1 | 1 | 124.1 | 120.0 |
| 6 | 334 | 798 | 328 | 136 | 0 | 2 | 3 | 124.1 | 120.0 |
| 7 | 864 | 2004 | 798 | 342 | 0 | 4 | 5 | 124.1 | 120.0 |
| 8 | 2098 | 5184 | 2202 | 884 | 0 | 11 | 13 | 124.1 | 120.0 |
| 9 | 5229 | 12588 | 5217 | 2142 | 0 | 28 | 28 | 124.1 | 120.0 |
| 10 | 12411 | 31374 | 13630 | 5333 | 0 | 103 | 73 | 124.1 | 120.0 |
| 11 | 30202 | 74465 | 31627 | 12636 | 1 | 265 | 166 | 124.1 | 120.0 |
| 12 | 70620 | 181210 | 79873 | 30717 | 2 | 658 | 439 | 124.1 | 120.0 |
| 13 | 168888 | 423716 | 183087 | 71741 | 4 | 1449 | 899 | 124.1 | 120.0 |
| 14 | 390548 | 1013320 | 451334 | 171438 | 8 | 2459 | 1292 | 124.1 | 120.0 |
| 15 | 922137 | 2343233 | 1025064 | 396032 | 55 | 5196 | 2678 | 126.9 | 120.0 |
| 16 | 2114699 | 5532712 | 2483574 | 934439 | 110 | 11821 | 6095 | 126.9 | 120.0 |

Last expansion (to depth 17, children not kept): 2114699 parents, 12688194 transitions, win: True, cpu 15726 s, wall 8324 s.

Estimate to depth 17 from depth 16 (growth over the last three layers [2.3124674340391267, 2.361136147157328, 2.2932590276715934]):

| case | growth | nodes to expand | CPU hours | wall hours | dedup hours | main MB | disk GB |
|---|---:|---:|---:|---:|---:|---:|---:|
| low | 2.293 | 2114699 | 7.5 | 3.8 | 0.0 | 12.0 | 0.3 |
| mid | 2.322 | 2114699 | 7.5 | 3.8 | 0.0 | 12.0 | 0.3 |
| high | 2.361 | 2114699 | 7.5 | 3.8 | 0.0 | 12.0 | 0.3 |
