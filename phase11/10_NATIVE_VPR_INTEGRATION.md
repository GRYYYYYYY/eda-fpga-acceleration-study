# Late packing repair and native routing

Integration occurs after VPR pack/place. The driver rewrites physical PB modes, selectors, atom sites, rotations and OPIN bindings in a packed netlist, updates the placement's packed-netlist digest and re-runs stock VPR route and analysis on the same placement. A conserved full-access run supplies the other clusters' terminals. Every successful reload is checked by joining actual RR OPINs and IPINs to the native post-routing PB net assignments. The experiment changes an actual native routing outcome. Trial-by-trial online Packer evaluation and its throughput remain unmeasured. [Serializer](source/serialize.py) · [Native integration and pin joins](source/integration.py)

| Fixed placement and graph, 16 runs each | Completed | Failed route | Proven placement rejection | Deferred |
|---|---:|---:|---:|---:|
| Sparse, unchanged stock packing | 1 | 15 | 0 | 0 |
| Sparse, scalar screening | 1 | 14 | 1 | 0 |
| Sparse, mode/owner screening | 1 | 8 | 7 | 0 |
| Sparse, bounded repair and screening | 7 | 0 | 7 | 2 |
| Sparse, hybrid with exact fallback | 7 | 0 | 9 | 0 |
| Sparse, separate exact-only implementation | 7 | 0 | 9 | 0 |
| Full direct access | 16 | 0 | 0 | 0 |
| Sparse plus remote sinks | 16 | 0 | 0 | 0 |
| Sparse plus switch-box paths | 16 | 0 | 0 | 0 |

A placement is rejected when at least one fixed cluster has a certified obstruction. Bounded-only can defer an uncertain placement. All 16 base pack and placement runs succeeded. Nine sparse placements contain a local obstruction, including both controlled fixture placements. C6288 seed 1 completed after four repairs, with 435 source pins, 1,010 input pins, 11.2359 ns CPD and wirelength 4,911. C880 seed 1 completed after two repairs, with 75 source pins, 267 input pins, 4.03364 ns CPD and wirelength 1,661. Pin disagreement was zero in both runs and across checked successful integration arms. [C6288 receipt](results/flows/C6288-1-sparse-exact.json) · [C880 receipt](results/flows/C880-1-sparse-exact.json)

The 208 flow rows retain CPD, wirelength, peak channel use, vertical crossings, repairs, rejected/deferred candidates, native packing and placement time, search and preparation time, routing wall time and a measured sum of stages. The baseline includes its original full compile and the repair experiment adds an explicit reload. The total is an offline workflow cost. Failed routes and rejected placements have no final PPA. Separate fresh stock pack/place/route runs expose free-placement behavior. Comparing CPD only on successful routes conditions on survival. Timing and congestion measurements describe those routed cases and do not establish a device-wide PPA gain. [Complete fixed-placement table](results/flows.csv) · [Fresh native compiles](results/free-compile.json) · [Raw native runs](results/native)
