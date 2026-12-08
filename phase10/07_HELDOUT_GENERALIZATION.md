# Generalization on fixed cluster membership and die assignment

The primary cohort has five designs, two fixed seeds and 708 observations. All 708 pass the scalar count and have checked D witnesses. Independent replay establishes 682 sparse witnesses and 26 sparse infeasibility proofs. In 419 cases local reconfiguration repairs an inaccessible original binding. No instance fails the full-access local control. All 26 sparse refutations survive a relaxation granting arbitrary local routing to potential relays, so zero primary failures require an unrelated local-routing obstruction to explain them. The counts describe CLB-seed observations. Seeds can reuse the packed functions while changing sink-layer obligations. [Frozen split](benchmarks/protocol.md) · [All four conditions by instance](results/conditions.csv)

| Design, seed | Scalar passes | Crossing CLBs | Remote nets | A feasible | Intact FLE feasible | C feasible | C proven infeasible | Repaired from A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C880, 1 | 13 | 2 | 4 | 12 | 13 | 13 | 0 | 1 |
| C880, 7 | 13 | 2 | 4 | 12 | 13 | 13 | 0 | 1 |
| alu4, 1 | 104 | 76 | 214 | 54 | 98 | 98 | 6 | 44 |
| alu4, 7 | 104 | 81 | 248 | 44 | 100 | 100 | 4 | 56 |
| C6288, 1 | 43 | 37 | 148 | 17 | 36 | 37 | 6 | 20 |
| C6288, 7 | 43 | 34 | 136 | 15 | 37 | 38 | 5 | 23 |
| apex4, 1 | 91 | 86 | 310 | 14 | 91 | 91 | 0 | 77 |
| apex4, 7 | 91 | 84 | 312 | 16 | 90 | 90 | 1 | 74 |
| misex3, 1 | 103 | 92 | 301 | 29 | 101 | 101 | 2 | 72 |
| misex3, 7 | 103 | 81 | 251 | 50 | 101 | 101 | 2 | 51 |

B under literal singleton-molecule preservation equals C. The stricter intact-FLE column keeps co-resident atoms and mode. Two C6288 intact searches timed out during SAT search. Each original group set fills all ten FLEs with either two LUT5s or one wide-mode LUT. More than six groups need crossing outputs. With those groups and modes fixed there is no vacant relay site. Each has a C witness with different pairing. The retained timeout and the subsequent certificate are separate records. [Intact residual certificates](proofs/intact-residuals.json) · [Case totals and structure counts](results/designs.csv)

**Structure and controls.** The C6288 multiplier packs 541 LUT atoms into 43 CLBs, including 261 six-input LUTs and 138 dual-occupied FLEs. Apex4 has 970 LUT atoms, 406 six-input LUTs and 98 dual-occupied FLEs. Its seed-1 placement is a high-demand negative control with 310 remote nets and zero C failures. Misex3 was held out before local search implementation and evaluated on the frozen split. It has 1,158 LUT atoms, 531 six-input LUTs and 168 dual-occupied FLEs. Four held-out CLB-seed instances supply checked positive causal pairs. Across the cohort, 41 instances fail the Phase 9 grouped projection, 15 of which admit a legal physical witness. On alu4 alone the split is 2 rescued and 10 proven infeasible among its 12 grouped failures.

**Native completion.** Both seeds of the other designs routed in the released flow. C6288 seed 1 retained a complete pack and legal placement but its native router finished with one overused resource. Its endpoint obligations and local C/D proofs use the pack, BLIF and placement. C6288 seed 7 did route and independently supplies five paired proofs. No failed native route was used as an infeasibility certificate. [Original native logs and artifacts](results/native)

**Second configuration.** The released 41×36 sector layout provides a workload-boundary test with the same CLB. Unconstrained placement of C6288 reduced remote demand to 12 and 8 nets for seeds 1 and 7. All 86 C instances became feasible. A controlled transfer retained the original 43-cluster pack and original die assignment per seed, constrained every atom and I/O to its original die, and ran native placement and routing on the sector. Both completed. Rechecking at the new coordinates recovered the same six and five sparse cuts, with full witnesses for all 86. This replicates the local effect across layout configurations at fixed demand. Evidence for a different CLB topology or switch-box crossing fabric remains open. [Transport checks](results/layout-transfer.json) · [Native layer verification](logs/transport.log) · [Sector RR audit](results/rr-C6288-sector_1_1-stock.json)

## Algorithms and counting

| Local method | Primary instances with a witness | Interpretation |
|---|---:|---|
| Original packed binding | 263 | Fixed pins and original internal routes |
| Output-lane permutation | 263 | Swapping lanes within a pair preserves its crossing capability under this mask |
| Whole-FLE permutation | 625 | Retains the chosen internal arcs, including which feedback letters each source must reach |
| Local molecule reassignment | 668 in the recorded run | Bounded no-new-relay SAT search with free atom placement and input choice |
| Pin-aware intact repair | 667 in the recorded run | Try identity and slot permutation, then bounded input and lane reassignment in intact FLEs |
| Exact feasible binding | 682 | Rooted physical witnesses. All other instances have independent cuts |
| Full-access control | 708 | Original native pack supplies each checked witness |

The per-method table records outcome, oracle decision, search time, DP states or SAT decisions, conflicts, and count type. A SAT conflict is the reported backtracking metric. Deterministic methods have no SAT search. Local solve time excludes global routing. Search-time columns for reused witnesses exclude their original native pack time. The full-route integration table gives separate packing/placement checks, route outcome and timing for tested flows. A missing route metric means the method stopped before routing or no native trial was made on that instance. [Algorithm rows](results/algorithms.csv) · [Native method comparison](results/integration.csv)

Counts refer to distinct atom-site/mode mappings M and distinct external-net-to-OPIN bindings Q, each projected separately over possible local routes. Fixed bindings, lane swaps, fixed-route permutations and the small fixtures have exact counts. The larger SAT domains also have a projection enumerator that blocks a whole M or Q after checking its physical witness. The recorded per-projection search budget is 0.10 s with bounded SAT calls. TIMEOUT rows give lower bounds. UNSAT decisions have exactly zero solutions. Complete multiplicities on every large feasible instance were not established. Counting timeouts do not affect the 708 paired decision results. [Projected counts](results/projected-counts.csv) · [Enumerator with optional exhaustive mode](oracle/count.py) · [Exact small-domain counts](results/small-counts.json)

In the recorded 708 local decisions per method, bounded molecule reassignment timed out four times (0.56%). All other methods returned a witness, a restricted failure or a proof on every primary instance. The two intermediate intact-group timeouts discussed above belong to a separate diagnostic. For the four fixed placements in native integration, original sparse pin-locked routing failed on all four. Lane-only repair rejected all four before routing. Whole-FLE permutation, bounded molecule reassignment and fast pin-aware repair each completed one native route. The exact offline adapter completed two and rejected two assignments by certificate. All four full-access pin-locked routes completed. [Local measurement rows](results/algorithms.csv) · [Per-flow route and decision records](results/integration.csv)
