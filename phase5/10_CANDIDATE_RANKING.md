# Candidate decisions

Scores run from 1 (weak) to 5 (strong); letters indicate confidence in that judgment. The competition column scores the **evidence for a competitive advantage** over strong CPU/GPU alternatives. High importance can coexist with weak differentiation. There is no sum. Publication scores concern a future contribution under the stated gates.

|Candidate|EDA significance|Measured bottleneck|Algorithm gap|Literature difference|FPGA fit|Competitive advantage|Correctness oracle|Scale|Feasibility|Publication|
|---|---|---|---|---|---|---|---|---|---|---|
|Physical PDN edit to voltage-limit decisions|5H|4H|4M|3L|2H|3M|5H|3M|4H|4M|
|Shared geometry for PDN network construction|4H|4H|3M|2M|3M|2H|5H|3M|5H|3L|
|Electrical evaluation in physical repair|5H|3M|3L|3L|3L|2L|4M|3L|4M|3L|
|Coupled timing-window and waveform screening|5H|2L|3M|2M|3L|2L|2H|2L|2M|3L|
|Routing occupancy, negotiated cost and track conflicts|5H|3M|3L|2H|3L|2M|4M|3M|4M|3L|
|CTS subtree repair / merge evaluation|4H|2M|3L|2M|2M|2L|3M|2L|3M|2L|
|Activity capture and sparse event scheduling|4H|3M|2M|2H|3M|2M|4M|2L|4M|2M|
|CEC scheduling beyond BCP|5H|3M|2M|2H|2L|2M|4M|3M|3M|2M|
|Bulk PDN factorization, multigrid or mixed precision|5H|3H|2H|2H|3M|2H|5H|4M|4H|2M|

### Evidence that would change these judgments

|Candidate and closest comparison|What remains and why it might matter|Falsify or continue|
|---|---|---|
|Rail decisions; Sun et al., incremental grid verification, SPEED, N−2 contingency bounds|Known sparse updates and cached sensitivities already work. A validated native edit can change many voltages while preserving the entire alarm set. GCD/AES power overrides and via deletions establish both global effects and rank-one stamps.|Continue one software experiment. Require active and quiet queries at realistic user limits, independent clean reconstructions, numeric enclosure and a win after all setup/commit costs. Stop if expensive stamp recognition or dense margins dominate.|
|PDN geometry; SwiftSpatial, native R-trees, AccDRC|A true shared shape has electrical meaning at merge. The same geometry is searched in multiple directions. Four native captures show exact flags and design-dependent CPU crossover.|Retain as hardware hypothesis. A one-stage design loses after preparation. Reconsider only if profiling a fused in-process builder demonstrates substantial cross-stage reuse and a full-network correctness oracle.|
|Physical repair; iCTS and differentiable gate sizing/placement|DMP root finding and interpolation appear in a real edit loop. Useful contribution would batch numerically equivalent candidate evaluations without accepting stale downstream costs.|First establish their inclusive fraction and actual distribution of speculative candidates. Stop if most work occurs after serial, committed changes.|
|SI; temporofunctional filtering and GPU pruning|Multicorner coupling and aggressor feedback introduce dependencies beyond interval joins. 1,008 of 1,326 positive endpoint pairs lack two direct scalar trace endpoints here.|Require an independent waveform/noise oracle and signoff windows. Fail on any missed critical victim or if mapping dominates.|
|Routing; GAMER, GTA, InstantGR|Conflict handling and resource cost updates are distinct from former route search. GTA's complete-flow gain is much smaller than its kernel gain.|Require matched downstream QoR and an isolated, material price/repair stage on congested held-out designs. More heap throughput is insufficient.|
|Clock; iCTS and zero-skew merging|Legal buffers, clock latency and cross-corner skew jointly constrain local repair. One 530-sink run shows a substantial CTS stage with distributed leaves.|Find real clock ECOs with expensive, independently verifiable subtree evaluation. Defer while merge evaluation lacks attribution.|
|Simulation/activity; GATSPI, PrEsto, Strober|A sparse waveform stream could retain state near the producer. Our native trace and MockArray timings show large setup, name resolution and power computation.|Advance only if sparse event scheduling dominates pinned long traces against direct SAIF or producer-side instrumentation.|
|Formal; SAT-Accel, HW-BCP and GPU simulation/CEC|Proof management, clause sharing and cross-task scheduling are distinct from BCP. The current sample primarily identifies a known propagation bottleneck.|Require verified proofs/counterexamples and independent workloads with material management costs; reject kernel-only gate or literal rates.|
|Bulk solve; PowerRush, ESPSim, pGRASS and Helix|Static solver scale matters on very large networks. On measured cold AES, factor + backsolve is only about 5% of IR/EM; FP32 also incurs refinement.|A separate transient or many-RHS workload could reverse the stage mix. Require direct GPU/multicore convergence comparisons at the same voltage/current accuracy.|

Previous native DRC marker maintenance, conventional placement legalization and generic timing propagation remain controls. Geometry, extraction, timing and routing remain open under changed problem formulations. [Literature boundaries](02_LITERATURE_REVIEW.md) · [Experimental details](06_ALGORITHMIC_PROTOTYPES.md)
