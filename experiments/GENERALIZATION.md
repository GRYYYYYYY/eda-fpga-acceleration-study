# Development, transfer and measurement protocol

Version 1, 2026-12-08. The EGRESS pilot uses the frozen identities and hashes in [input lock](input_lock.json). Its outcome is a count of exposed constraints per packed design. Repeated observations of the same CLB under different seeds or a different architecture mask are paired observations. The 66 unordered synthetic states have no frequency interpretation for applications. The pilot is too small to estimate an architecture speedup.

| Population | Use | Control or restriction |
|---|---|---|
| Development circuits | C880 and alu4 mapped BLIFs; before Tier 3 add distinct DSP- and RAM-heavy applications in a newly signed protocol | Never count LUT-size versions of one design as independent designs |
| Development architecture | Released two-layer Koios limited-OPIN model; postprocess two equal-count abstract masks | Both masks see each identical demand vector. The counterfactual mask has no routed timing measurement |
| Circuit holdout | apex4 and misex3 at LUT6; independent Koios softmax workload if the pinned front end can produce a legal netlist | Freeze front-end command before opening outcomes. Record any black-box and mapping failures |
| Architecture holdout | Stratix IV switch-box crossing architecture; prospective three-layer heterogeneous logic/memory stack with rotated access masks | Switch-box detours can invalidate source-egress necessity. Match circuit primitive compatibility. A generated stack must pass directed reachability and delay provenance checks |
| Topology holdout | Two adjacent SLRs in a row and four in a lateral grid require explicit lateral boundary resource models | Separate calibrated package path from VPR layer index; vertical offset wraparound needs explicit inspection for 3+ layers |
| Joint transfer | Unseen application and architecture in combination | Report attrition including unmappable application/architecture combinations. Separately retain circuit-only and architecture-only transfer |
| Physical validation | True stack with process, floorplan, via pitch, signal loading, drivers, heat path and uncertainty; heterogeneous chiplets with protocol bridges | Generic VTR delays support architectural sensitivity. Physical area, power, temperature, or yield require independent parameters |

## Measurement contract for the next full-CAD trial

| Quantity | Definition and recording boundary |
|---|---|
| Packing, placement, routing | Per-stage native checks, zero error exit and presence of the stage artifact. For failure record stage, last completed check, overuse and timeout separately. Count failed designs in the population |
| CPD | Post-route timing analysis in ns with the same SDC, clock model, delay calculator and timing corners. Mark unconstrained timing or absent paths explicitly |
| Wirelength | VPR routed wirelength in track-grid units. Report inter-die edge uses and unique resources separately; conversion to physical length needs segment and stack geometry |
| Vertical demand and utilization | Count unique driven nets with remote sinks, grouped output demand and distinct crossing RR resources by direction, location and net. Divide node occupancy by physical resource capacity only for resources with a validated denominator; a large number of incident edges can implement one shared mux |
| Congestion | Per iteration overused nodes and summed positive occupancy excess, plus final routing status; distinguish a failed heuristic run from a certificate |
| Heterogeneity | Occupied and available compatible LUT/FF/DSP/BRAM sites per layer, occupancy of fractured modes, maximum normalized deficit; count unused sites as well as illegally demanded sites |
| Cost | Routed area model and external mux/control assumptions, power model/version and activity when available. Missing physical quantities remain null with reason |
| Runtime and memory | Wall time from process start to validated output, plus per-stage times and peak RSS. Fixed hardware, threads, affinity and cache convention. Record flow preprocessing separately and include it for lifecycle comparisons |

A full comparison pairs circuit, netlist hash, grid, channel width, delay tables, seed, threading, timeout and build. Fix the grid after baseline-only qualification and before candidate observations. For Tier 3 preregister at least three seeds, multiple independent designs per resource mix and repeated identical baseline runs. Estimate within-seed runtime variation separately from across-seed QoR dispersion. Use the larger of measurement resolution and replicated paired noise as a minimum distinguishable difference for each metric. Record a practical margin in its native units before inspecting candidate effects. Use medians within design, report all design-level deltas, failure counts, and uncertainty intervals resampling designs before seeds; small sample sizes warrant descriptive conclusions.

Apply legality and functional throughput as hard gates. Compare vectors of CPD, wirelength, congestion, capacity, area, energy, memory and compile time; report the nondominated alternatives and all material regressions. Tradeoffs require explicit research judgment and independent reproduction before promotion. An infeasible design stays in the denominator even if the tool omits timing. A different asymmetric architecture cannot inherit a measured noise floor or a physical delay calibration without testing it.

## Harness generalization

Freeze algorithm, evaluator, model identifier, task budget and retrieval corpus for each Loop B study. Blind the comparison to candidate labels. For example, divide tasks by technology and evidence type: develop on die partitioning and OPIN access and reserve clock-region, NoC protocol and thermal-calibration cases; reserve references and adjudication labels separately. Have a reviewer annotate duplicates, true positive early rejections, missed failures, citation support and decision correctness before scoring; a failed experiment can be a correct research decision. Report both false positives and false negatives. Pair baseline and evolved harness on each task order and seed, measure elapsed time, EDA CPU-hours, model calls and metered tokens, and repeat on unseen tasks with components ablated individually. Missing token pricing or log data remains unknown. This dossier contains no controlled claim of improved agent performance.

Sources include [VTR 9](https://doi.org/10.1145/3734798), [VTR release data](https://github.com/verilog-to-routing/vtr-verilog-to-routing/tree/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow), [RRSI](https://arxiv.org/abs/2609.24972) and [Meta-RTL](https://arxiv.org/abs/2611.25891).
