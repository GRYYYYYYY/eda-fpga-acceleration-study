# Phase 8 · Generalized PDN construction

**Decision B. Retain the shared-incidence implementation as an OpenROAD CPU optimization.** Packed incidence reduced construction time on three SRAM floorplans and two independently sourced routed shuttle wrappers. The complete-command advantage over an equally optimized stateless join was small on the SRAM grids, and direct queries finished sooner on the shuttles. The evidence supports an upstream engineering candidate. A standalone algorithm paper and an FPGA implementation need a stronger case. [Final decision](decisions/PHASE8_FINAL_DECISION.md) · [CPU results](06_CPU_PERFORMANCE_RESULTS.md)

The branch starts at `df1ac322fe65aafa67b3e6acf4a01c83285c99b5`. The native tool is OpenROAD `0b54bb3203e0895f87940ff982358a6e4d406e28`. Only private translation units and static archives are rebuilt. The original OpenROAD executable remains the electrical oracle. [Tool and host fingerprints](source_analysis/environment.json)

| Investigation | Evidence |
|---|---|
| Phase 7 replay and selection | [Reproduction](00_PHASE7_REPRODUCTION.md) · [Corpus](01_BENCHMARK_CORPUS.md) |
| Native pipeline and alternatives | [Dataflow](02_PIPELINE_AND_DATAFLOW.md) · [Representations](03_INCIDENCE_ALGORITHM_COMPARISON.md) · [Invariants](04_ORDERING_AND_MUTATION_INVARIANTS.md) |
| CPU algorithm and measurements | [Optimized algorithm](05_OPTIMIZED_CONSTRUCTION_ALGORITHM.md) · [Performance](06_CPU_PERFORMANCE_RESULTS.md) · [Correctness](07_ELECTRICAL_CORRECTNESS.md) |
| Investment | [Generalization](08_GENERALIZATION_AND_COMPLEXITY.md) · [Prior art](09_RELATED_WORK_AND_NOVELTY.md) · [Hardware](10_FPGA_REASSESSMENT.md) · [Contribution](decisions/RESEARCH_CONTRIBUTION.md) · [Next experiments](decisions/NEXT_EXPERIMENTS.md) |

## Reproduction

Run from the study root on a Linux host with the pinned OpenROAD source and configured stock build, Python 3.10 or newer, GCC with OpenMP, Tcl headers and the Phase 7 site paths or their environment overrides. The private builds reuse the stock compile commands and link archives. Critical dependencies and compiler flags are recorded with binary hashes.

```bash
source profiling/scripts/site.sh
export P8_INPUT=/tmp/p8-input P8_RUN=/tmp/p8-run P8_SHUTTLE=/tmp/p8-shuttle
python3 phase8/benchmarks/verify.py
python3 phase8/source_analysis/build.py /tmp/p8-build --basic
python3 phase8/source_analysis/build.py /tmp/p8-cert
python3 phase8/source_analysis/build.py /tmp/p8-oracle --oracle-only
python3 phase8/source_analysis/build.py /tmp/p8-inclusive --inclusive
python3 phase8/source_analysis/build.py /tmp/p8-stock-inclusive --stock-inclusive
python3 phase8/profiling/restore_replay.py
```

The replay restores original DEF/LEF/Liberty data from the archives, generates or imports each ODB with the stock tool, runs stock and the inclusive private binary, and checks the original electrical hashes. To inspect individual outputs, use `python3 phase8/benchmarks/archive.py restore evidence /tmp/p8-evidence` and repeat with `shuttle` or `timing`. The `spice` group contains the independent resistance-publication series. The materialized files occupy substantially more space than the archived chunks. [Evidence manifest](benchmarks/evidence-manifest.json) · [Shuttle manifest](benchmarks/shuttle-manifest.json) · [Timing manifest](benchmarks/timing-manifest.json) · [Resistance manifest](benchmarks/spice-manifest.json)

For a fresh experimental series, acquire the primary and shuttle inputs, create the ODBs on the stock tool, and use a fresh P8_RUN. The scripts reuse completed trials by key. The original affinity assignments require the CPU IDs recorded in the host inventory. For other hosts, adapt lane assignments and regenerate the full comparison. The analysis scripts use design names and the stable electrical contract.

```bash
python3 phase8/benchmarks/acquire.py
python3 phase8/benchmarks/enablements.py
bash phase8/benchmarks/generate.sh
python3 phase8/benchmarks/shuttle.py
bash phase8/profiling/prepare_oracles.sh
bash phase8/profiling/trials.sh
P8_CERT_SERIES=1 python3 phase8/profiling/trials.py
python3 phase8/profiling/quiet.py
P8_SHUTTLES=1 python3 phase8/profiling/trials.py
P8_SHUTTLES=1 P8_CERT_SERIES=1 python3 phase8/profiling/trials.py
P8_SHUTTLES=1 python3 phase8/profiling/quiet.py
python3 phase8/profiling/lifetime.py
python3 phase8/profiling/summarize.py
python3 phase8/profiling/analysis.py
```

Physical inventories and independent edit creation use stock OpenROAD's Python entry point in [physical.py](benchmarks/physical.py). Run with P8_EDIT set to base, parallel, delete, stray or repair. For shuttles supply P8_NET=vccd1 and P8_ODB pointing to the wrapper ODB. [oracle.py](profiling/oracle.py) runs ordinary and certificate series with the same P8_CERT_SERIES and P8_SHUTTLES switches. P8_LEGACY selects the Phase 7 positive controls. The ordinary primary oracle includes the disconnected macro case. Initial build, generation, missing-resistance and interrupted timing attempts are retained in logs and raw evidence. Two trials were rerun after a Tcl script changed while being read. Only successful, EM-verified transactions enter the performance tables. [Independent equations](profiling/validate_electrical.py) · [Physical reconstruction hashes](results/independent-physical-replay.csv)
