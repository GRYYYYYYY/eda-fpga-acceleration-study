# Evidence-weighted research priorities

Rank denotes priority for research effort. Scores range from 1 (weak case) to 5 (strong case). Each score is followed by confidence H/M/L and its basis. H means direct relevant measurement or explicit close prior art, M indicates a limited workload or partial oracle, and L an extrapolation or unresolved competitor. No weighted total is used. In particular, a large stage time and a low CPU/GPU-gap score can coexist.

|Dimension|1. Incremental DRC markers|2. OpenRCX context/CC deltas|3. Exact timing ECOs|
|---|---|---|---|
|Literature gap|3L AccDRC/Magic cover major pieces, joint edit semantics unverified|3M FPGA FRW and APEC-Route target different outputs, industrial ECO exists|2H IncreGPUSTA already accelerates structural edits|
|Algorithmic novelty|4L conservative component closure plus exact retirements needs proof|3L paired coupling closure and stable identities could contribute|3L tag-correct sparse/dense crossover needs a new policy|
|Hardware suitability|3M sparse queues and local ownership, padding fails|3M tracks stream, segment/CC scatter remains|3L irregular frontiers, narrow levels and tags|
|CPU/GPU gap|2L 0.97 ms exact AES CPU deletion delta, 15 µs proxy, strong AccDRC/GPU prior|2M 74% inclusive coupling-search boundary but pure offload fraction unknown|2M resize already 3.6–14.9 ms, industrial GPUs competitive|
|EDA relevance|5H physical edit verification and marker consistency|5H native RC network feeds timing and SPEF|5H real ECO timing loop|
|System integration|4M KLayout exact oracle and reusable merged geometry; hierarchy updates open|4M OpenDB/RCX relink and native outputs available|3M OpenSTA resize hook exists, full tag state complex|
|Correctness|4M 30 exact local deletions and four shared-master rollback cases|5M three exact normalized SPEFs, ECO topology not validated|4M 35/530 endpoints single scene and 529 per scene in a second two-scene resize; exceptions/topology open|
|Scalability|3M Ibex li1 master deletion changed 51,861 markers, local repair at scale untested|3M six-figure segments tested, pair grouping growth unmeasured|3L BLIF crossover measured on ≤8,475 nodes, industrial scale unknown|
|Experimental feasibility|5H executable geometry and deletion oracle, two HLS kernels available for comparison|4H measured binary, rules, trace and complete CPU ablation|4M two-scene CPU oracle available, matched incremental GPU missing|
|Publication potential|3L exact locality and tail-latency advantage must differ from AccDRC|3L exact fused deltas could distinguish it from characterization and analog estimation|2L differentiated hardware benefit over IncreGPUSTA remains weak|

|Dimension|Localized routing/congestion|ECO placement/legalization|Logic simulation / CEC / SAT|IR/EM and SI screening|
|---|---|---|---|---|
|Literature gap|2H negotiated search and GPU routing established|2H FLEX explicitly partitions legalizer|2H SAT-Accel, GEM, Chorusim and heterogeneous CEC|2M SPEED already targets exact ECO solves|
|Algorithmic novelty|3L conflict-safe dirty resource closure|2L local displacement closure plus timing|2L activity/proof-aware scheduling untested|3L coupled stamp/pair updates and error controls|
|Hardware suitability|3M prior queues stalled on reads|2M row dependencies, 3.8 ms local run|3M bitwise parallel but control and output matter|3L sparse assembly streams, solve/fill scatters|
|CPU/GPU gap|2H previous CPU wins and strong GPU prior|2M strong FLEX/GPU prior, no representative slow case here|2M substantial published GPU/FPGA gains, no new trace|2L AES 2.97 s mixed stage, no solver isolation|
|EDA relevance|5H resource/QoR closure is essential|4H legalization feeds routing|5H proof and simulation determine correctness|5H supply and coupling affect signoff|
|Integration|3M VPR fixtures, dynamic reroute risks QoR|4M native placement checks|3M ABC CEC available, proof integration open|3M PDNSim supply/EM interface exists, SI requires STA/RC linkage|
|Correctness|4M legality and QoR available, outcomes differ by net order|4M check_placement and displacement can be verified|4M CEC checks AIG equivalence, no proof trace or full timing simulation|3M native voltages/currents available, cross-tool SI missing|
|Scalability|3M archived corpus, remote traffic grows|2L local run small, larger ECO availability unknown|3L clma nominal simulation ~1.7 GiB, industry activity unknown|3M AES 103,903 resistors, modified grid distribution unknown|
|Feasibility|4H inputs and code accessible|3M benchmarks mostly simple or prior work|3M ABC runs, CDCL and glitch event instrumentation missing|3M PDNSim executes, signoff SI deck missing|
|Publication potential|2M high duplication risk for search lanes|2H basic pipeline already demonstrated|2L unsolved workload-specific issue unverified|3L need a different component from SPEED with sufficient cost|

## Decisions and falsification conditions

|Candidate|Best potential contribution and main competition|Main risk and evidence still needed|Continue / abandon test|
|---|---|---|---|
|Exact DRC ECO|Conservatively maintain component and marker identities with bounded fallback. AccDRC, Magic, E2E-Check, OpenDRC, DFMAcc.|Large components, shared masters, host latency and strong incremental CPU. Need measured real ECO sequences, legal rule decks and current FPGA/GPU comparison.|Continue if exactness survives deletes/abutment and sizeable work remains above best CPU latency. Stop the FPGA branch if CPU wins including transfer or prior art already provides equivalent transitions.|
|RCX context + CC assembly|Reuse local intervals and fuse paired-network commit under unchanged rule tables. Compete with native optimized RCX, incremental commercial flows and APEC-Route.|Fused search/callback interval costs 74% on AES and Ibex. Need separable device work, pair invalidation coverage and topology oracle.|Continue if a fused boundary covers ≥30% of two nontrivial extractions and reproduces both neighbors after edits. Retire if traversal marshalling/commit dominates or re-extraction is cheaper.|
|Timing ECO|Choose CPU/sparse/dense execution with exact tag repair by workload. Compete with OpenTimer, IncreGPUSTA and HeteroSTA.|Tags and scene dependencies may dominate, BLIF proxy optimistic. Need matched GPU and realistic constraints.|Continue if an intermediate edit-size band repeatedly improves p95 including synchronization, with exact endpoint/path comparison. Defer if native/GPU covers both regimes or tags break parity.|
|Routing|Incremental conflict/price updates with legality-preserving commit, compared with VPR, InstantGR and local routers.|Cascade of changes elsewhere, quality differs. Need affected nets, reads and matched time/QoR curves.|Continue only on new workload with maintained QoR and material reroute time. Retire plain search-lane replication.|
|Placement|Closure of ECO displacement and incremental timing after a few moves. Compare FLEX, Abacus, DREAMPlace.|Small available legalizer stage, risk of repeating a stage partition. Need large mixed-height update stream and QoR.|Continue if displacement cascades form a measurable critical path in another workflow. Defer static legalizer.|
|Simulation/formal|Event sparsity with exact timing/glitches or proof-stable learned-clause updates. Compare GATSPI, GEM, SAT-Accel and ABC.|clma CEC spends 141/267 ticks in BCP, already directly targeted by prior work. Need traces, proof checks and quiet windows.|Continue only after data show high actionable stall cost under representative workloads. Defer ordinary bitwise evaluation and BCP.|
|Power/SI/other|Incremental matrix stamping or timing-window-qualified coupling update. Compare SPEED, GPU multigrid and native PDNSim.|No isolated factorization/assembly or aggressor-window profile. CTS, litho and lifetime EM have less local evidence.|Continue if changes leave reusable factors and a meaningful exact stage, or SI pairs can be validated; defer until a trusted oracle and trace exist.|

For crosstalk alone, clock-tree synthesis and lithographic pattern matching, the grouped IR scores should **not** be interpreted as measured support. Their novelty and accelerator value remain INCONCLUSIVE. The first three priorities reflect availability of an executable falsification test, not confidence that an FPGA will win. [Literature classifications](../literature/03_RESEARCH_GAP_ANALYSIS.md) · [baseline measurements](../profiling/05_PROFILING_RESULTS.md)

## Lower-evidence specializations

These scores distinguish the secondary hypotheses from the measured static IR/EM-current workload. Symbols and confidence use the same scale as above.

|Dimension|Crosstalk screening|Clock-tree update|Lithographic pattern verification|EM lifetime / aging|
|---|---|---|---|---|
|Literature gap|2M geometry and timing windows established|2M skew/delay tree synthesis established|2M DFMAcc and fuzzy/predictive matching exist|2L coupled-field and surrogate methods already exist|
|Algorithmic novelty|3L conservative joint RC/window pruning|2L update-only timing/skew repair|2L exact verifier behind a learned screen|2L uncertainty-directed exact recomputation|
|Hardware suitability|3L interval joins if windows resident|2L iterative placement/load dependencies|4M reconfigurable matching demonstrated|2L thermal/time integration and irregular grids|
|CPU/GPU gap|1L no measured window workload|1L no clock ECO timing|2L existing device pattern matching, no matched local test|1L no lifetime run|
|EDA relevance|5H coupled timing/noise margins|5H clock skew and insertion delay|4H pattern detection supports manufacturability|5H reliability constraints matter|
|Integration|2L must link two analyzers|3M VPR/STA timing available, physical clock repair untested|2L no matching pattern library/deck|2L PDNSim current alone lacks thermal/aging history|
|Correctness|2L missing waveform reference|3L can verify skew, no CTS golden here|2L exact/fuzzy or classifier targets differ|1L process reliability parameters missing|
|Scalability|2L aggressor window growth unmeasured|2L high fanout plus physical repair|3L partitioning exists, edit costs unknown|2L time steps and geometry interactions unmeasured|
|Feasibility|2L acquire SI trace and coupled solver|2L acquire clocks and legal ECOs|2L need licensed or open patterns with exact labels|1L insufficient validation data|
|Publication potential|2L only if zero-miss pruning cuts exact calls|2L only if end-to-end skew repair improves|2L high overlap with DFMAcc|1L no defensible hardware hypothesis yet|

For SI, continue after measuring exact waveform evaluations eliminated with zero critical misses; stop if temporal filtering is already cheap. For CTS, continue only after matching insertion delay, skew, routing legality and time with a strong CPU baseline on real ECOs. For pattern verification, obtain DFMAcc rule/update details and a checkable pattern library first; cease if only partition and hash functions differ. For EM lifetime, acquire an independent calibrated reference and a measured dominant stage before hardware work. A static branch-current distribution alone cannot establish a lifetime result.
