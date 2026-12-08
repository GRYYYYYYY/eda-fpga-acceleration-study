# What actually splits or merges

The router routes each clustered net independently from its class SOURCE. Two global trees can select OPINs on different physical FLE pairs even if both nets originally came from one dual FLE. Conversely, two original FLEs can contribute nets whose chosen OPINs share a physical pair. In both cases the route trees continue to deliver the named nets to their logical sink classes. Electrical consistency with the packed driver depends on the local wiring behind each selected OPIN.

| Native fixture | Remote outputs | Original packed O indices | Routed stock O indices | Routed full O indices |
|---|---|---|---|---|
| Two LUTs, all local | none | u0=19, u1=18 | 13, 14 | 12, 14 |
| Two LUTs, one remote | u0 | 19, 18 | 13, 15 | 14, 13 |
| Two LUTs, both remote | u0, u1 | 19, 18 | 3, 13 | 9, 12 |
| Four LUTs, three remote | u0, u1, u2 | 19, 18, 17, 16 | 3, 12, 0, 1 | 3, 11, 0, 8 |
| LUT6 and its FF | y, q | Both in native wide FLE 9 | y=14, q=1 | y=14, q=8 |

Each column of routed results comes from a separate full native execution with placed layer constraints. The sparse tile has asymmetric accessibility across FLEs, and the full control gives every O pin crossing access. The combinational reader checked placement, route-tree terminals, physical PTCs and post-route O indices. The fixed-OPIN SAT test then found a legal alternative packing for each exact set of router choices. The registered test checks the original FF clock, D, Q and initial-state identity as well. [Native runs](results/native) · [Four combinational pairs and alternative witnesses](results/minimal.json.gz) · [Registered pair](results/registered.json.gz)

The zero-demand fixture is sufficient to reproduce the original objection. Both nets start in FLE 9, and stock chooses O[13] and O[14], on FLEs 6 and 7. The post-route packed output references still designate O[19] and O[18]. Native fixup therefore leaves a disagreement in the chosen implementation. A checked alternative realizes the same OPINs. The split itself establishes neither an electrical error in all possible packings nor a crossing-specific mechanism.

The four-output stock fixture at seed 2 supplies a minimal merge. u1 and u3 start in FLEs 9 and 8 respectively. The router chooses O[2] and O[3], the two lanes of physical FLE 1. A second pack realizes those exact pins while preserving all four functions and their sinks. The larger zero-demand C880 seed-1 subset has four CLBs with a merge and three with a split, with overlap. [Minimal merge witness](results/minimal-merge.json.gz) · [Native split/merge scopes](results/reproduction/binding/scopes.csv) · [Per-net reconstruction](results/reproduction/binding/details)
