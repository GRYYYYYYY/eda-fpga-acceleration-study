# Phase 12 · Online packing and cross-die resource feasibility

The native packing experiment recovered six complete routes in 16 fixed-die circuit/seed comparisons. Whole-FLE permutation achieved the same seven completions as the exact-fallback policy. On an independently constructed two-source problem, legal local bindings competed for a single downstream RR track. Moving one producer to an alternative physical output enabled a complete route. The constructed conflict has a checked capacity proof. A partial-feedback N8 fixture reproduced the local limitation and showed how a remote IPIN invalidates a direct-only cut.

| Question | Where to inspect the result |
|---|---|
| What reproduced from previous phases? | [Historical reproduction](00_PHASE11_REPRODUCTION.md) |
| When can VPR act? | [Native Packer](01_NATIVE_PACKER_LIFECYCLE.md) · [Layer obligations](02_CROSS_DIE_OBLIGATION_DISCOVERY.md) · [Transaction boundary](03_ONLINE_INTEGRATION_POINTS.md) |
| Which algorithm mattered? | [Algorithm](04_ONLINE_PACKING_ALGORITHM.md) · [Paired proposals](05_PROPOSAL_STREAM_PROTOCOL.md) · [Performance](06_ONLINE_PACKER_RESULTS.md) |
| Which global resource can be proven deficient? | [RR model](07_GLOBAL_RESOURCE_MODEL.md) · [Necessary conditions](08_GLOBAL_FEASIBILITY_FILTERS.md) · [Joint repair](09_MULTI_CLUSTER_REPAIR.md) |
| Which compiles and architectures benefited? | [Full flows](10_NATIVE_FULL_FLOW_RESULTS.md) · [Third fabric](11_THIRD_FABRIC_GENERALIZATION.md) · [Other primitives](12_HARD_BLOCK_GENERALIZATION.md) · [Technology costs](13_TECHNOLOGY_CALIBRATED_ARCHITECTURE_COST.md) |
| What is the defensible claim? | [Prior work](14_RELATED_WORK_AND_NOVELTY.md) · [Decisions and all fifteen answers](decisions/PHASE12_FINAL_DECISION.md) · [Paper readiness](decisions/PAPER_READINESS_ASSESSMENT.md) |

### Reproduction

Start with a clean clone of this branch. Provide the Phase 9 native build tree containing src/ and build/, Python 3.10, python-sat 1.9.dev26 and the release compiler/link dependencies. The build script verifies the original VPR ELF, compiles one replacement translation unit with the original CMake flags and relinks against the original release libraries. The published unified diff and the include files in online_packer/ are sufficient to inspect the change. Historical release verification also uses the pinned DRAT checker and source archive. [Build record](../vtr/BUILD_RECORD.md) · [Toolchain and host](source/environment.json) · [Patch](source/native.patch)

~~~bash
python3 -B phase12/source/clean_replay.py /path/to/native-build-tree /tmp/phase12-fresh-evidence
~~~

Use a new output directory. Replay produces new VPR binaries, proposal streams, physical outputs and independent decisions under generated/ in the external output directory and retains the replay logs. Timings are measurements and are allowed to vary. The comparison matches circuit and architecture hashes, exit stages, physical outputs, paired proposals and independent certificates. Historical reproductions have separate fresh receipts under results/reproduction, results/phase9 and results/phase10-native. The Phase 11 replay itself runs at its original commit because its historical integrity check is rooted at Phase 10.

The primary raw results are under results/flows. Each receipt supplies argv, input and binary hashes, seed, exit status, runtime and memory. Compressed native PB, placement, route and post-routing PB files accompany it as available. The panel stores all intermediate physical site bindings. The staged driver saves accepted and discarded allocation attempts. Earlier qualification runs, negative controls and failed native exports are retained. [Machine-readable native table](results/native.csv) · [Proposal table](results/same-stream.csv.gz) · [Proofs](proofs)

The preserved source, architecture, benchmark and protocol hashes can be checked from the repository root with the following command. Complete local publication and a separate quiet binary are timed in the performance report.

~~~bash
sha256sum -c phase12/experiments/inputs.sha256
~~~

A second clean-clone pass collected the additional native VPR files, including packing pin utilization, pre-pack timing, native stdout and echo files. The index maps original filenames to gzip-compressed objects by uncompressed SHA-256. It covers 355 executions and 1,512 file references. The replay also matched 1,099 packed-netlist, placement, route and post-route files. [Auxiliary file index](results/native-auxiliary/index.json) · [Capture and validation](source/native_outputs.py)

The release replay from a clean clone at ffd1b7c rebuilt both instrumented and quiet binaries, matched all 348 ordinary run receipts and checked seven additional N8 executions. It matched 1,243 physical-output or atom-catalog hashes and all 10,970 paired decisions. The endpoint rows are canonically ordered and passed a two-hash-seed check. The release receipt records the commands and the audited source commit. [Clean-clone receipt](logs/release-clean-clone/receipt.json) · [Replay log](logs/release-clean-clone/console.log)
