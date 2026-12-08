# Why apex4 and misex3 failed

All sixteen original sparse policy–design–seed placements reproduced a routing failure. All sixteen routed on the full direct RR graph with the identical packed netlist and coordinates. VPR reported a source-to-sink connection with no possible path. The sparse logs include the native overuse reports and subsequent statistics errors on incomplete routes. Packing and placement had already completed. Timing and post-route synchronization could not yield final implementation metrics on these runs. [Native failure and control logs](results/native) · [Per-cluster classification and witnesses](certificates)

| Design / seed | Stock stranded / proven impossible CLBs | Permutation | Bounded | Hybrid | First reported hybrid failing net |
|---|---:|---:|---:|---:|---|
| apex4 / 1 | 75 / 7 | 13 / 6 | 13 / 6 | 14 / 0 | [78] |
| apex4 / 7 | 77 / 5 | 14 / 5 | 14 / 5 | 12 / 0 | [37] |
| misex3 / 1 | 64 / 5 | 5 / 3 | 5 / 3 | 5 / 0 | [265] |
| misex3 / 7 | 68 / 3 | 4 / 3 | 4 / 3 | 2 / 0 | n_n766 |

For each stranded cluster, the qualified full-feedback N10 solver considered guarded computation, fractured pairing and legal forwarding. The independent checker replayed either the witness or the site-partition refutation. On every hybrid placement all clusters admitted legal sparse local mappings. Serializing these witnesses and rerunning stock routing at the original XY and die gave **4/4 complete sparse routes**. This intervention also held cluster membership, channel width, RR topology and external signal identity fixed. The unmodified stock, permutation and bounded packings each had at least one independently refuted cluster on each seed. [Replay implementation](source/diagnose.py) · [Exact refutation and witness method](../phase11/oracle/partition.py)

A single original stranded function per hybrid failure reproduces the binding mechanism with native sparse/full controls. For the other twelve failures we also reduced one proven cluster until dropping any remaining atom yielded a verified sparse local witness under the reduced fixture's boundary conditions. These 10–13 atom cores each packed and placed, each routed with full access, and each failed sparse routing. The reduction externalizes boundary inputs and preserves each retained output obligation. It establishes deletion minimality under that convention. [Core BLIFs and contracts](fixtures) · [Core certificates and deletion witnesses](certificates) · [Reduction code](source/extended.py)

The local witness intervention resolves the end-to-end failure on all four hybrid placements. A negotiated congestion timeout is unnecessary to explain any of them. A local refutation on the other twelve prevents sparse realization at those fixed memberships. It does not classify every possible failure on other placements of the whole circuit.

All **33** stranded hybrid CLBs required forwarding in the qualified local model. As a separate check, we enumerated every subset assigned to hidden sites while forbidding remote producers there, and computed minimum slot occupancy on both sides with legal shared-input pairs. There were zero feasible no-relay partitions in every case. Every positive witness actually enabled a wire-mode LUT. This explains why relocating existing FLEs alone left failures even though legal local realizations existed. [Independent no-relay counts](results/no-relay.json) · [Enumeration](solvers/relay_audit.py)
