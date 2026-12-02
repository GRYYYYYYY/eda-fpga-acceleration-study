# Cross-direction decision

**PDN incidence reuse has the strongest complete-system evidence. SI has the strongest unresolved algorithmic question. No candidate qualifies for FPGA implementation.** Scores are ordinal. Each cell gives a score from 1 (weak) to 5 (strong) followed by confidence H/M/L. For competition, a high score means a credible advantage over the strongest published or measured alternative. No total is computed.

|Criterion|PDN construction|Routing resource processing|Crosstalk / SI|
|---|---|---|---|
|EDA significance|4H|5H|5H|
|Measured bottleneck at the relevant boundary|4H|1H for history, 3M for price reads|3M for prescribed waveforms, 1L for full signoff|
|Unresolved algorithmic problem|3M|2M|5M|
|Literature differentiation|3M|2M|3L|
|Exactness or independent oracle|5H for native serialized outputs|5H for tested route/state contract|4H for prescribed circuit/stimulus, 2L for full signoff|
|Scalability evidence|3M|3M|2M|
|Competition with optimized CPU/GPU|3M CPU, 2L GPU|1H for tested barrier|2L|
|FPGA structural suitability|3L|1H for standalone history|2L|
|Experimental feasibility with public inputs|5H|4H|3M|
|Standalone publication case today|2M|1H|2M|

|Direction|Best-defined question and closest competitor|Benchmark, oracle and uncertainty|Disposition|
|---|---|---|---|
|PDN|Can each physical incidence be generated once, retired safely and reused to emit native resistance chains? Closest EDA formulation is Qi et al.'s layout conversion. Native optimized CPU is the strongest directly comparable implementation. SwiftSpatial, PETSc COO and modern route-to-RC extractors challenge broad originality claims.|Native GCD, AES and Ibex on three technologies, controlled edits, pin/via cases, disconnected macro. Compared G, J, named nodes, V, EM and error markers. Absolute command savings are small on large Sky layouts. Generality to macro-heavy irregular meshes and other extractors is unresolved.|Pursue one independently held-out validation of network construction on CPU.|
|Routing|Can exact costs be read or maintained more cheaply where the router consumes them? InstantGR/FastGR already co-schedule state and search; GTA targets track geometry.|Two OpenROAD netlists, three capacity settings, full guide and segment equality, signed event traces and sampled cost reads. VPR supplies separate FPGA-target routing checks. Scarce history work and strong GPU competitors undermine a separate engine. Full stress detailed-route QoR remains unknown.|Stop history acceleration. Retain trace infrastructure for an independently demonstrated resource-consumer bottleneck.|
|SI|Can an inexpensive bound on receiver noise or delay survive nonlinear aligned aggressors and still reject substantial work? Chen et al., Gross et al., XT-PRAGGMA and GraphCAD are close competitors with different accuracy contracts.|Two real routed SPEFs, STA arrivals, 224 linear scenarios and a 112-case nonlinear oracle on one technology. Real-driver substitution and bounded stimulus coverage constrain inference to signoff. There is no certified nonlinear screen yet.|Retain as an algorithmic question. Defer investment in a screening accelerator or production timing integration.|

## Other EDA opportunities

|Area|Evidence used here|Decision|
|---|---|---|
|CTS|Earlier iCTS and OpenROAD construction analyses include placement dependence and skew/load tradeoffs. No new large merge bottleneck was measured.|Retain as a separate optimization domain.|
|Physical repair / placement evaluation|Phase 6 connected-buffer insertions change electrical topology. Candidate scheduling, placement legality and timing evaluation still require independent end-to-end profiles.|Retain the fixtures; defer a new accelerator.|
|Power estimation|Power calculation consumes 1.37 s in one AES analysis and remains after geometry improvement. Cross-net activity and timing propagation differ from geometry.|Retain as a future standalone CPU profiling question.|
|Sparse PDN solution|Native build and power dominate some cold transactions. Factor reuse and residual-checked CHOLMOD remain strong for edits.|Keep correctness baselines. Stop the prior output-sensitive voltage-index project.|
|Logic simulation / formal|ABC and event simulation measurements from Phase 1/5 include memory footprint, event control and proof interfaces. This phase supplies no fresh full-verification workload showing independent batch work.|Defer.|
|Lithography / pattern matching|Dense image stencils and hierarchical pattern search have different geometry and accuracy contracts. No new optical/process-model or labeled mask oracle was tested.|Defer.|
|Detailed routing geometry|GCD detailed-route checks verify guide usability; GTA already addresses conflicts during track assignment. A legal guide and an actual DRC-clean detailed route are separate outcomes.|Retain as a comparator, without reopening incremental DRC.|

[Consolidation](00_PREVIOUS_RESEARCH_CONSOLIDATION.md) · [Numerical and QoR evidence](05_PROFILING_RESULTS.md) · [Novelty](03_NOVELTY_ASSESSMENT.md)
