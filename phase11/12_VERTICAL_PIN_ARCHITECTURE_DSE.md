# Equal-count programmable vertical output connections

This experiment follows the validated second-fabric transfer. K6/N10 supplies ten wide first-lane exits and ten fracture second-lane exits. With a budget of twelve accessible CLB OPINs per tile, compare concentrating both lanes on six owners against exposing every first lane and two second lanes. A supplementary workload-trained variant concentrates twelve lanes on the six owners most used in development data. Its selected owners are 0, 1, 6, 7, 8 and 9. Training excludes the fixture and held-out circuits. [Training inventory](architectures/profile-training.json) · [Preregistered distributed mask](experiments/protocol.md)

| K6/N10 policy | Concentrated | Trained concentration | Distributed |
|---|---:|---:|---:|
| Accessible CLB OPINs per tile | 12 | 12 | 12 |
| CLB crossing switch edges, 200 tiles | 48,000 | 48,000 | 48,000 |
| All RR edges | 486,234 | 486,234 | 486,234 |
| Original compatible cluster bindings / 698 | 260 | 321 | 447 |
| Feasible after full local repair / 698 | 665 | 665 | 696 |
| Fixed-placement stock complete / 16 | 1 | 2 | 6 |
| Fixed-placement hybrid complete / 16 | 7 | 7 | 15 |

The distributed layout gains 31 feasible cluster-seed instances, including 29 on ordinary benchmarks. It has two checked failures on C6288 seed 7. One exceeds scalar capacity. In the other, six functions require all six wide modes they occupy, leaving four FLEs for eight narrow functions. Seven narrow outputs must cross. Four first lanes plus at most two accessible second lanes on the remaining sites give at most six such exits. The frozen primary mixed-mask SAT search timed out once. This row remains in the table under its original status. A supplementary certificate and independent enumeration of 256 possible relay subsets close it. [Frozen and supplementary statuses](results/clusters.csv) · [Certificate replay](results/residual.json.gz)

The primary three policies have the same nodes, physical pin count, device capacity, planar connectivity, switch ID and count, and 240 CLB crossing edges per site. They change destination mux fanin and source ownership. The comparison therefore applies to equal programmable edge count. Layout, mux sizing, wiring and silicon area have no calibrated estimate. The ancillary K4 contiguous and alternating two-pin policies differ in generated edge count (20,800 versus 20,000 CLB edges) and do not support an equal-switch-cost DSE claim. The remote-IPIN and switch-box controls intentionally add resources and are excluded from this budget comparison. [Independent switch counts and mux fanin distributions](logs/independent-audit.log)

Fresh stock pack/place/route with free placement completes 2/16 concentrated runs and 6/16 distributed runs. Wall-time medians including failures are 3.65 s [2.96, 5.70] and 3.29 s [0.66, 5.97]. For fixed benchmark-only placements with hybrid repair, completion changes from 7/14 to 13/14. The switch-count comparison supports a cohort-specific realizability benefit. A general physical area or timing optimum requires more than these two layers, one budget and one multi-lane topology. [Fresh full-flow results](results/free-compile.json) · [Fixed-placement PPA and vertical usage](results/flows.csv)
