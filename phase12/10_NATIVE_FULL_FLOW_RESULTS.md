# Complete native compilation

Seven benchmark designs and one saturated control were evaluated at seeds 1 and 7. Timing, width 100, XML, RR input, die restrictions, toolchain and single-worker settings were paired within each comparison. The historical placements supplied a prior partition. They were free to move in XY except for the fixed-tile controls. The held-out Phase 12 circuits were apex4 and misex3. Their Phase 11 history was already known.

| Sparse direct | Stock successful seeds | Online permutation / bounded / hybrid successful seeds |
|---|---|---|
| C880 | none | 1, 7 |
| C1355 | none | 1, 7 |
| C6288 | none | 1 |
| cm138a | 7 | 1, 7 |
| alu4 | none | none |
| apex4, misex3 (holdout) | none | none |
| ten (single tile) | none | none, both failed placement after a legal split |

Six of the 16 pairs gained a complete route and none lost one. The two holdout circuits contributed zero successes under any sparse online policy. Full direct routed 16/16. The free-XY stock switch-box flow aborted during placement in all 16 runs. Reusing the identical full-direct stock packing and placement on the switch-box graph routed 16/16. The latter result is route-only evidence for alternative paths. Its raw placement failure logs remain available. [All native receipts](results/flows) · [Alternative-path reloads](results/alternative)

The staged online + global screen and the staged repair each routed 7/16 natural workload/seed runs, including two prior placement failures. On the adversarial pair the global cut stopped both negative seeds before routing. In the one-edge positive control the unchanged bindings failed at both seeds, while allocated and repaired bindings routed both. The offline exact-only reference on the Phase 12 stock placements routed seven and independently rejected nine. It has full placement information and can materialize relays. [Staged outcomes](results/staged) · [Offline exact witnesses and certificates](results/offline)

C880 seed 1's online hybrid route had 4.095 ns CPD, wirelength 1,178 and 27 crossing traversals. C6288 seed 1 had 10.689 ns, 4,776 and 23. All 90 checked successful N10 flow records agreed on final source and input pins, including duplicated physical implementations across arms. There were 53 distinct graph/packing/placement/route/post-route tuples. The native table reports absolute wall and stage times, memory, cluster and LUT occupancy, selected local arcs, router iterations, rerouted-net events, utilization and conditional routed PPA. Native VPR reports timing analysis and pin synchronization with different granularity. Artifact compression is outside the timed VPR process. [Per-run results](results/native.csv) · [Physical validation](results/route-verification.json)
