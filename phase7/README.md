# Phase 7 · EDA research opportunity reassessment

**Advance native-order PDN construction on CPU for one further independent experiment.** The shared incidence implementation reduced four-worker Nangate AES construction from 1.675 to 1.397 s; the clean stock and modified IR/EM command medians were 4.371 and 4.141 s. The tested routing history barrier was negligible. SI retains the most interesting unresolved correctness question, with 14 false negatives from nominal-ramp exclusion on the frozen nonlinear cases. No FPGA implementation was selected. [Final decision](decisions/PHASE7_FINAL_DECISION.md) · [Next experiment](decisions/NEXT_EXPERIMENTS.md)

|Research material|Contents|
|---|---|
|History and competitors|[Consolidation](00_PREVIOUS_RESEARCH_CONSOLIDATION.md), [matrix](01_RELATED_WORK_MATRIX.csv), [literature](02_LITERATURE_REVIEW.md), [novelty](03_NOVELTY_ASSESSMENT.md), [BibTeX](references.bib)|
|Implementation and measurements|[Source investigation](04_SOURCE_CODE_INVESTIGATION.md), [profiles](05_PROFILING_RESULTS.md), [prototypes](06_ALGORITHMIC_PROTOTYPES.md), [FPGA assessment](07_FPGA_ARCHITECTURE_ASSESSMENT.md)|
|Decisions|[Cross-direction comparison](08_CROSS_DIRECTION_COMPARISON.md), [algorithmic opportunity](decisions/TOP_ALGORITHMIC_OPPORTUNITY.md), [FPGA opportunity](decisions/TOP_FPGA_OPPORTUNITY.md), [recommended project](decisions/RECOMMENDED_RESEARCH_PROJECT.md)|

## Reproduce and verify

The branch starts at `e7fb4b6d6b2cd8f0a994433b92971af348606589`. The original inputs, raw stdout, timers, PC samples/maps, allocation counts, integer history states, signed occupancy changes, route guides, SPICE decks, waveforms and native electrical publications are archived by content. [Original input hashes](benchmarks/inputs.tsv) · [Raw path manifest](benchmarks/raw.json) · [Executable versions](benchmarks/executables.sha256)

From the repository root, a standard Python 3 installation can check hashes, all reference comparisons, trial counts, threshold outcomes, QoR and internal report links.

```bash
python3 phase7/benchmarks/verify.py
python3 phase7/benchmarks/archive.py restore /tmp/phase7-restored
```

The second command expands approximately 5 GB. For independent recomputation from restored records, set `P7_RUN=/tmp/phase7-restored`, source `profiling/scripts/site.sh`, and point `OR_SRC` to the pinned OpenROAD tree or construct the input hierarchy from the restored inputs/openroad and inputs/opensta (OpenSTA belongs at src/sta). Install NumPy 1.26 and SciPy 1.13, set single-thread BLAS and run the following in a scratch checkout.

```bash
python3 phase7/profiling/summarize.py
python3 phase7/profiling/supplemental.py
python3 phase7/profiling/diagnostics.py
python3 phase7/profiling/check_analog.py
python3 phase7/benchmarks/analog_replay.py
python3 phase7/fpga/budget.py
```

## Run new native experiments

The private build reuses a completed release build with compile_commands.json, CMake link.txt and native static libraries. The study uses the `build-cpu-20260909` directory at the pinned OpenROAD revision. The build script copies translation units and libraries to scratch and relinks a distinct executable. The following commands assume the site variables point to matching OpenROAD/ORFS, routed ODBs, and VTR with a built VPR. Use a fresh P7_RUN for a new experiment. CPU groups in the study scripts are explicit and should be mapped to available CPUs on another host.

```bash
source profiling/scripts/site.sh
export P7_RUN=/tmp/phase7-new-runs
mkdir -p "$P7_RUN"
python3 phase7/source_analysis/build.py /tmp/p7-build
P7_EXTENDED=1 python3 phase7/source_analysis/build.py /tmp/p7-extended
P7_EXTENDED=1 P7_SCOPES=1 python3 phase7/source_analysis/build.py /tmp/p7-scopes
bash phase7/profiling/experiment.sh
bash phase7/profiling/extended.sh
bash phase7/profiling/paired.sh
bash phase7/profiling/holdout.sh
bash phase7/profiling/extra.sh
bash phase7/profiling/probes.sh
bash phase7/profiling/probe_extra.sh
bash phase7/profiling/scopes.sh
bash phase7/profiling/windows.sh
```

The 85% routing stress repetitions can also run on separate CPU groups using profiling/stress.sh. Completed run markers and locks avoid duplicating finished runs in a shared scratch directory. Primary route capacity reductions were 0 and 50%; 85% was added to exercise negotiation. The dense and ASAP7 experiments followed the initial set-based implementation. Original failing build diagnostics, an interrupted launch recovered by replay, and an IHP STA attempt using incomplete test libraries are retained. The subsequent IHP run supplied the actual ORFS IO/standard libraries and retains its annotation warnings.

For SI, use ngspice 36 with the installed libraries on PATH, or set SPICE to its executable; set P7_PY to the directory containing SciPy/NumPy if using the site's Python package overlay. The scripts accept P7_PDK and P7_INV for the SKY130 primitives and inverter file. The raw decks record the absolute model paths from the measurement host. On another host regenerate decks using the configured model paths. The frozen stimuli are separate from the OpenSTA arrival extraction. External remote manuscript search is optional for reproducing numeric results.

```bash
bash phase7/benchmarks/devices.sh
export SPICE=/tmp/p7-spice/usr/bin/ngspice
export LD_LIBRARY_PATH=/tmp/p7-spice/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}
export PYTHONPATH=${P7_PY:-/tmp/phase5-py/pkg}:${PYTHONPATH:-}
bash phase7/profiling/si.sh
export OPENBLAS_NUM_THREADS=1
python3 phase7/profiling/nonlinear.py
bash phase7/profiling/si_cost.sh
```

The SI oracle reports results for specified subcircuits, loads and stimuli. Published GPU results have different datasets and accuracy contracts. There are no physical GPU or FPGA comparison times in Phase 7.
