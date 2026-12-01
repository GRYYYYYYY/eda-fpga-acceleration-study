# FPGA acceleration of EDA algorithms • discovery study

**Decision date: 1 December 2026.** The first research priority is exact incremental DRC after geometry edits. The strongest result so far is a CPU result: local repair produced the same spacing markers as a fresh full-layer check on 30 deletions. The first FPGA mappings for fixed-size geometry batches and bitmap scans were both poor system choices. The next investment should test persistent edit streams and shared-cell updates against a strong CPU implementation before developing a larger accelerator.

[Final decision and twelve research answers](decisions/RESEARCH_RECOMMENDATION.md) · [scores, uncertainty and abandonment conditions](decisions/CANDIDATE_RANKING.md) · [specified next experiment](decisions/NEXT_EXPERIMENTS.md)

|Report|Contents|
|---|---|
|[00 • Existing research inventory](existing_work/00_EXISTING_RESEARCH_INVENTORY.md)|Routing/placement audit, 3D projects, CapFill, residual gating and hardware discovery|
|[01 • Literature review](literature/01_LITERATURE_REVIEW.md)|Seven candidate families, competing architectures and transfer studies, foundational work through the search date|
|[02 • Related-work matrix](literature/02_RELATED_WORK_MATRIX.csv)|56 entries, 14 fields, author-reported figures separated from proposed opportunities. [BibTeX](literature/references.bib)|
|[03 • Research gaps](literature/03_RESEARCH_GAP_ANALYSIS.md)|Claim-level novelty classifications and competing explanations|
|[04 • Tool/source analysis](source_analysis/04_OPEN_SOURCE_TOOL_ANALYSIS.md)|Pinned sources, call paths, data structures, timing evidence and integration boundaries|
|[05 • Profiling results](profiling/05_PROFILING_RESULTS.md)|OpenROAD/OpenSTA/OpenRCX, native KLayout, VPR and Berkeley ABC wall times, CPU samples, footprint and correctness|
|[06 • CPU/kernel experiments](software_prototypes/06_CPU_GPU_KERNEL_EXPERIMENTS.md)|Sweep, grid, resident geometry, exact layer repair, incremental graph propagation and complete OpenRCX ablation|
|[07 • FPGA architecture opportunities](fpga_architecture/07_FPGA_ARCHITECTURE_OPPORTUNITIES.md)|Interfaces, resident state, backpressure, memory requirements and evidence against simple offload|
|[08 • FPGA feasibility](experiments/08_FPGA_FEASIBILITY_RESULTS.md)|Two U280-target HLS C/RTL tests, placed logic, router estimates, CPU packing and transaction-cost models|

## Restore the published snapshot

The [study-2026-12-01 release](https://github.com/GRYYYYYYY/eda-fpga-acceleration-study/releases/tag/study-2026-12-01) contains the larger raw outputs from both the original experiments and the independent repetition. To validate the published measurements, run the following in a fresh checkout of the release tag. It requires Python 3, GNU tar with xz support, and GitHub CLI access to this repository.

```bash
gh repo clone GRYYYYYYY/eda-fpga-acceleration-study -- --branch study-2026-12-01
cd eda-fpga-acceleration-study
assets=$(mktemp -d)
gh release download study-2026-12-01 --dir "$assets"
(cd "$assets" && sha256sum --check study-results.tar.xz.sha256)
tar -xJf "$assets/study-results.tar.xz"
sha256sum --check --quiet experiments/results/release-2026-12-01.sha256
python3 experiments/scripts/validate.py
python3 experiments/scripts/validate.py experiments/results/replication01
```

The archive restores SPEFs, routed geometry, placement and routing outputs, binary traces, result pairs and placed checkpoints at their original relative paths. The pinned KLayout wheel is included for rerunning geometry experiments. Extract it with `python3 -m zipfile -e source_analysis/repos/klayout-*.whl source_analysis/repos/klayout-python` on the documented Python 3.10 platform. The bundled GCD reference and license come from OpenROAD revision `0b54bb3203e0895f87940ff982358a6e4d406e28`. The locally installed EDA toolchains, upstream source checkouts, build objects and process-memory dumps are outside the published snapshot. Rerunning the complete experiments uses the dependencies in the Reproduce section below.

## Read the measurements

[Process/stage/kernel CSVs](profiling/summary02/) derive from the [native and oracle runs](profiling/raw_results/). [Additional native stage, multicore and edit tables](profiling/supplement01/) include the independent RCX instrumentation and exact-output comparisons. [Software and host-side FPGA experiments](experiments/results/) include raw repetitions, output hashes and negative results. [XSim and synthesis reports](fpga_architecture/synthesis/hls01/) are estimates and cycle-level tests. XRT found zero cards and this environment exposed no CUDA GPU. The Inspire scheduler rejected resource discovery because the session credential had expired. Remote GPU availability is unknown. Actual device transfers, board execution, energy, achieved board clock and hardware speedup are unavailable. Vivado 2022.2 routed both OOC cores but aborted before generating post-route timing summaries. Performance counters for cache and DRAM attribution were unavailable. Scripts, prior failures, and the input files' identities are preserved. [Environment](logs/environment.txt) · [input and executable hashes including the two temperature libraries](logs/input_sha256_v2.tsv)

[Automated evidence checks](experiments/scripts/validate.py) verify the archived SPEF comparisons, geometry digests, exact local repairs, hierarchy rollbacks, timing reports, ABC outputs and both Verilog co-simulations. [Validation log](logs/validation01.log)

The routing-layout export, KLayout polygon oracle, exact rectangle-pair proxy, BLIF scalar DAG and integrated native timer have different input/output contracts. Their speedups may be compared only within matching contracts. The Sky130 hierarchy pilot adds real cell-master polygons and placement transforms to two selected routing planes. It omits full-chip foundry signoff rules and special-net/via streams.

## Reproduce

The original source trees and original layout databases were treated as read-only. This directory is an independent experimental workspace. The paths and executable versions in [site settings](profiling/scripts/site.sh) identify read-only dependencies. On another machine override SHARED, ORFS, OR_SRC, OR_BIN, LAYOUTS and VTR. The archive's compiled OpenROAD objects and compile_commands.json are needed to reproduce the private relinks. KLayout 0.30.5 is provided as the extracted Python 3.10 wheel under source_analysis/repos. The Python import path must select that build. Profilers use Linux x86-64. The scripts assume the listed CPU affinity IDs exist. For a different host record any affinity, architecture, compiler, rule or dependency change.

Run from this directory, giving the driver a **new path** for each repetition. It copies the study source scripts, points at read-only dependencies, stages native runs and software comparisons, then runs HLS csim/csynth/cosim. It does not program a board. The larger hierarchy cases and HLS runs take several minutes. Extra diagnostic relinks and OOC placement can also be replayed separately.

```bash
bash experiments/scripts/reproduce.sh /path/to/new-study-repetition
source profiling/scripts/site.sh
bash profiling/scripts/whole_samples.sh /path/to/new-process-samples
python3 profiling/scripts/multiscene.py /path/to/new-two-scene-results
bash profiling/scripts/parallel_spacing.sh /path/to/new-multicore-geometry-results
bash profiling/scripts/run_rc_stages.sh /path/to/new-private-build /path/to/new-stage-results
RC_DETAIL=1 bash profiling/scripts/run_rc_stages.sh /path/to/new-callback-build /path/to/new-callback-results
python3 profiling/scripts/summarize.py /path/to/new-summary-from-archived-raw
python3 experiments/scripts/validate.py
```

For the OOC experiment, set TOP to word_run or tile_join and run Vivado batch from an empty directory with PHASE=place then PHASE=route, using [split_impl.tcl](experiments/scripts/split_impl.tcl). The route process reads the placed.dcp in that directory. Version, device, clock and I/O delays are fixed in Tcl. Earlier merged-flow and split-flow failures are retained. The experiment uses the 2022.2 Vitis HLS Tcl frontend. The raw HLS testbench and host reference compare every output bit on their declared cases.

The preserved native01 and early layout runs failed before valid measurements. An early STA test lacked LEF or RAM setup and was superseded. summary01 used an ambiguous VPR stage match and is superseded by summary02. hierarchy01/02 used an incorrect KLayout transform overload and are excluded. hierarchy03/04 explicitly verify both orientation and origin before inserting instances. The earlier raw-flat tile comparison uses different merge semantics and does not qualify as an exact speed comparison. The logs and the corrected references identify which runs support each conclusion.

## Independent replay

A fresh-directory run completed the native benchmarks, CPU prototypes, layout/STA oracles, private relink, host packing, HLS synthesis and both XSim runs. All 35 base-plus-cross-run checks passed. In particular, all three native normalized SPEFs and the hierarchy output counts were reproduced. No timing samples were discarded for contention other than the predeclared warm-ups. The small Ibex RC bitmap speedup from the first trial disappeared on replication. The median exact local-deletion time remained below 1 ms on both larger routing planes. Supplemental multicore sweeps, explicit RC stage probes, two-scene STA and OOC physical implementation have separate records. [Replication log and checks](logs/replication01.log) · [independent measurements](experiments/results/replication01/profiling/summary02/)

## Phase 2 on the research branch

The separate incremental-validation study includes independent DRC transaction oracles, native router edits, paired RC network reconciliation and structural two-scene STA. [Phase 2 decision and next experiment](phase2/PHASE2_RESEARCH_DECISION.md) · [Evidence and reproduction](phase2/README.md)

## Phase 3

The boundary-certificate study starts from Phase 2 commit `3c5cc7c`. It includes proofs, reduced counterexamples, two newly routed held-out designs and a paired CPU comparison. [Phase 3 decision and reproducible evidence](phase3/README.md)
