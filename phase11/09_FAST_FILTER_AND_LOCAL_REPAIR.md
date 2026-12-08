# Cheap necessary conditions and bounded repair

A hard rejection requires a replayable necessary-condition failure on the qualified direct-only graph. A passed filter permits further work. The pipeline checks an existing binding, applies scalar and mode-aware capacity, tries an intact-site permutation, tries bounded compatible molecule placement, then invokes exact fallback. The permutation objective first minimizes moved atoms, then changed output bindings. Fallback constructs a feasible witness and makes no global minimality guarantee. The shared-site and relay restrictions preserve legal reconfiguration options. Physical path and native post-route checks follow local construction. [Policy](oracle/study.py) · [Per-instance measurements](results/methods.csv)

| Method, 698 proposals | False rejects / 665 feasible | Infeasible passed / 33 | Proven or predicted rejections of infeasible | Repairs | Defers | Median decision ms |
|---|---:|---:|---:|---:|---:|---:|
| Scalar | 0 | 32 | 1 | — | 0 | 0.0008 |
| Frozen-group projection | 21 | 0 | 33 | — | 0 | 0.0406 |
| Necessary mode/ownership bound | 0 | 22 | 11 | — | 0 | 0.0397 |
| Intact site permutation | 0 | 0 | 0 | 384 | 54 | 7.15 |
| Time-bounded molecule placement | 0 | 0 | 0 | 384 | 54 | 5.01 |
| Time-bounded local repair with relays | 0 | 0 | 0 | 343 | 100 | 6.35 |
| Exact partition search core | 0 | 0 | 33 | 405 | 0 | 1.67 |
| Hybrid with recorded local verification | 0 | 0 | 33 | 405 | 0 | 18.34 |

Scalar and grouped passing are projections. Counting their false acceptances here means using a pass as the prediction of feasibility. The grouped projection would discard 3.16% of legal candidates. Its negative is excluded from pruning. The owner filter is sound by its optimistic relaxation and catches 11/33. It never prunes on direct source ownership when remote-sink or switch-box paths are enabled. Bounded molecule and local-routing comparisons use 70 ms SAT budgets, with 18 and 100 timeouts, respectively. Solver construction and verification can exceed the SAT budget. Deferred cases remain eligible. The hybrid attempts an additional 120 ms no-relay SAT stage after permutation. [Median and quartiles, search nodes, conflicts and timeouts](results/method-summary.csv)

Of 438 original sparse-binding failures, 405 can be repaired. Permutation repairs 384, or 94.8% of the repairable set. The hybrid escalates 43/698 proposals (6.16%). Of these, 21 receive additional legal witnesses and 22 receive partition refutations. Under complete local verification, exact-only takes 12.95 ms median [11.77, 14.88] and the hybrid takes 18.34 [13.73, 20.04]. Aggregate local time is 16.97 s and 16.43 s respectively. Among 665 feasible proposals the median moved atom count is nine for exact-only and two for the hybrid, with total counts of 4,262 and 1,745. Minimizing movement is a measured benefit. A per-candidate runtime advantage of the hybrid is unestablished. [Paired exact and hybrid costs](results/exact-cost.csv)

RSS is worker high-water memory and includes loaded data. Search nodes count DP states or solver decisions. The backtracking field counts SAT conflicts where supplied. These are method-specific counters. Per-case setup, local witness time, native pack time and native full wall time are separate columns. The native flow includes loading and serializing checked changes. Cluster-local RR replay is an offline audit and incurs additional cost. [Method implementation](source/methods.py) · [Complete compilation timings](results/flows.csv)
