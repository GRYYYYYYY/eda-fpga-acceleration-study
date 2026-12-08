# Phase 11 · Programmable interconnect realizability

Sparse direct cross-die access can make a legal cluster unrealizable on an independently specified VTR fractured-LUT fabric. On seven benchmark circuits, 30 scalar-passing cluster-seed instances have checked sparse refutations and paired full-access physical witnesses. A remote-capable sink or an experimental inter-layer switch-box turn rescues every observed direct-only negative. The single-lane K4 control shows where the scalar test was sufficient on the measured cases. [Final decision and answers to the twelve research questions](decisions/PHASE11_FINAL_DECISION.md)

| Question | Evidence |
|---|---|
| Did the reference result reproduce? | [Original family, including ALU4 and the 77-repair native run](00_PHASE10_REPRODUCTION.md) |
| What changed in the fabric? | [Selection](01_SECOND_FABRIC_SELECTION.md) · [Native semantics](02_LOCAL_FABRIC_SEMANTICS.md) · [Graph export](03_LOCAL_FABRIC_GRAPH.md) |
| What does a decision mean? | [Formal problem](04_GENERALIZED_REALIZABILITY_MODEL.md) · [Oracle](05_SECOND_FABRIC_ORACLE.md) · [Independent validation](06_INDEPENDENT_CERTIFICATE_VALIDATION.md) |
| Where does the effect occur? | [Paired interventions](07_SECOND_FABRIC_CAUSAL_RESULTS.md) · [Workloads and holdouts](08_GENERALIZATION.md) · [Per-cluster results](results/clusters.csv) |
| Can compilation use it? | [Filter and repair](09_FAST_FILTER_AND_LOCAL_REPAIR.md) · [Native routes](10_NATIVE_VPR_INTEGRATION.md) · [208 flow outcomes](results/flows.csv) |
| What generalizes? | [Registered logic and hard-block boundary](11_PRIMITIVE_GENERALIZATION.md) · [Equal-count ownership](12_VERTICAL_PIN_ARCHITECTURE_DSE.md) · [Prior work](13_RELATED_WORK_AND_NOVELTY.md) |
| What can be published? | [Contribution](decisions/RESEARCH_CONTRIBUTION.md) · [Paper readiness](decisions/PAPER_READINESS_ASSESSMENT.md) · [Next experiments](decisions/NEXT_EXPERIMENTS.md) |

## Reproduce from a clean clone

Use the locked VTR release directory containing bin/vpr and source/. The original build recipe records the compiler, CMake flags, dependency archives and ELF digest. Python 3.10.12, the pinned python-sat wheel, a C++17 compiler and drat-trim are used for the full replay. Set VTR_RELEASE to the absolute path of that release. Install python-sat in your experiment environment and put the locked drat-trim executable on PATH or set DRAT_TRIM to its absolute path. The replay verifies the VPR executable and pinned source digests. [Native build](../vtr/BUILD_RECORD.md) · [Tool versions and dependency hashes](source/toolchain.json)

~~~sh
git clone --single-branch -b research/phase11-generalized-interconnect-realizability https://github.com/GRYYYYYYY/eda-fpga-acceleration-study.git
cd eda-fpga-acceleration-study
python3 -m pip install python-sat==1.9.dev26
(cd phase11 && sha256sum -c experiments/release-inputs.sha256)
python3 -B phase11/source/clean_replay.py "$VTR_RELEASE" /tmp/phase11-reproduction
~~~

Use a fresh output directory. The driver copies experiments to scratch, reruns Phase 10 native controls, rebuilds both PB/RR graphs, repeats all 22 native combinational baseline runs, compares packed netlists, placements, routes and post-route netlists, recomputes sparse decisions and regenerates per-net physical trees on ten graph configurations. It verifies incoming physical IPIN bindings on all 4,496 positive local records, recounts saturated communication patterns, and replays independent witnesses and refutations, representative complete native flows and registered controls. It also rebuilds the apex4 repair witnesses directly from a new native pack and joins the resulting physical pins. Timings may vary. The only normalized field in the full RR export comparison is VPR's absolute architecture path embedded in the root tool comment. The receipt captures fresh raw graph hashes. Runs that were unsuccessful in the original experiment remain visible. [Replay driver](source/clean_replay.py) · [Experiment protocol](experiments/protocol.md) · [Supplementary protocol](experiments/extension.md)

## Inspect one physical decision

From the repository root, reconstruct graph caches from the archived native exports. P11_CACHE is optional and points outside the tracked tree. The graph builders recreate tracked manifests deterministically.

~~~sh
export P11_CACHE=/tmp/phase11-rr-cache
python3 -B phase11/source/rr.py frac direct sparse sink spread profile
python3 -B phase11/source/switchbox.py
python3 -B phase11/oracle/realize.py --fabric frac --circuit ten --seed 1 --cluster y0 --arm sparse --out /tmp/ten-sparse.json
python3 -B phase11/oracle/realize.py --fabric frac --circuit ten --seed 1 --cluster y0 --arm sb --out /tmp/ten-switchbox.json
~~~

For a fresh case, pass --case-dir and --blif with a qualified fabric. The case directory supplies circuit.net.gz, circuit.place.gz, circuit.route.gz and circuit.net.post_routing.gz, with “circuit” replaced by the actual circuit argument. The original netlist must match the architecture and BLIF IDs. Physical alternatives require the corresponding RR cache. A timed-out search, an unsupported primitive model and malformed input have separate status values. The solver qualifies the two local templates under test. General incompatible PB structures, arbitrary multi-cluster contention and broad sequential/hard-block repacking are outside its certified domain. [Public solver](oracle/realize.py) · [Example source proof](proofs/ten-sparse.json) · [Example physical witness](proofs/ten-switchbox.json)

## Evidence layout

The architectures directory contains frozen XML, graph manifests, guarded PB exports and the explicit switch-box edge delta. Original full RR files and native PB echoes are compressed under the two base-export runs. The results directory contains all checked local solutions, net trees, native receipts with argument lists, raw native products, including failed runs, and separate timing tables. The qualification directory preserves earlier unresolved attempts. The proofs directory includes readable example witnesses, machine-replayable certificates and representative solver encodings. All historical Phase 9 and 10 evidence remains at its starting revision. [Architecture inputs](architectures) · [Native archive](results/native) · [Qualification history](results/qualification) · [Proofs](proofs) · [Input and implementation digests](experiments/release-inputs.sha256)

The clean-clone receipt for research snapshot 7dac211 records 107 comparisons, including byte-identical native pack/place/route products and regenerated RR trees. The subsequent input-boundary and communication-pattern checks are in the same replay entry point. [Clean-clone transcript](results/clean-clone/replay.log) · [Machine-readable receipt](results/clean-clone/receipt.json)
