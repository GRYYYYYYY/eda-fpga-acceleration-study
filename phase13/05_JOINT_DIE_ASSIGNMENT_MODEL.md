# Die assignment with partial physical information

A vertex initially represents all atoms in one baseline native CLB or a single pad. A directed hyperedge joins a driver group to its sink groups. Choose one of two layers per vertex while balancing the initial number of CLBs and pads separately. After fixing these atom layers, the native packer may regroup atoms, perform its legal FLE permutation and route the new local PB. Placement chooses XY; a placed candidate then has specific RR node and switch alternatives. A complete witness is a compatible collection of local mappings and routed net trees respecting distinct-net capacity.

For a partition z, count one remote obligation for net n if any sink lies outside its driver's layer. For each CLB group count these remote driver nets. The search first minimizes total excess above six per CLB, then the total number of cut hyperedges. Six is the number of exposed owners on the frozen N10. Fractured LUTs can export two signals, and local forwarding can change the effective binding. Excess is a soft cost with no hard-pruning authority. The early objective uses original BLIF producer/consumer identities among native groups. Dangling buffer aliases eliminated by packing can leave some reference endpoints absent. Exact placed screens use the actual physical nets. The hash assignment still constrains every retained group atom; we independently checked every placed atom's layer. [Assignment source](solvers/assign.py) · [Placement and contract audit](source/tables.py)

| Available information | Permitted inference |
|---|---|
| BLIF and local architecture | Estimate hyperedge cut and source pressure. Exact track identity is unknown. |
| Atom-layer contracts and growing PB | Derive guaranteed disjoint-layer obligations and qualify the existing native permutation. |
| Packed membership and actual XY | Enumerate endpoint domains and necessary entry/cut capacity. |
| Native RR trees and final PB | Check actual binding, switch identity, branch reuse, capacity and QoR. |

A placed separator cannot exclude a die assignment globally unless its hypotheses survive every allowed placement. No hard rejection based on unplaced geometry was used.
