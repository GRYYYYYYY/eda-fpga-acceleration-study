# Phase 3 evidence and reproduction

The branch is `research/phase3-boundary-certificate`, based on `3c5cc7caf71bf284cfff153fd39100c2d70417d7`. The final choice is **B**. The projected-rule stopping proof succeeds, the CPU investment gate fails on both original held-out designs, and the general Euclidean occupied-seam question remains open. [Research decision](PHASE3_RESEARCH_DECISION.md)

|Question|Report|
|---|---|
|What is a complete marker?|[Boundary certificate formalization](BOUNDARY_CERTIFICATE_FORMALIZATION.md)|
|When can the search stop?|[Stopping condition and proofs](STOPPING_CONDITION_PROOF.md)|
|What invalidates a weaker test?|[Counterexample catalog](COUNTEREXAMPLE_CATALOG.md)|
|What do the implementations count?|[Algorithm implementation](ALGORITHM_IMPLEMENTATION.md)|
|Were real changes and inverse states checked?|[Real design validation](REAL_DESIGN_VALIDATION.md)|
|How fast are comparable CPU methods?|[CPU performance comparison](CPU_PERFORMANCE_COMPARISON.md)|
|What remains for hardware?|[FPGA reassessment](FPGA_REASSESSMENT.md)|
|How close is prior art?|[Related-work final audit](RELATED_WORK_FINAL_AUDIT.md)|

## Verify the published evidence

From the repository root, use Python 3.10 with development headers, g++ supporting C++17 and KLayout's Python module 0.30.5. If the Phase 1 wheel is already unpacked locally, add its absolute directory to PYTHONPATH. A normal Python installation of the same module also works.

```sh
export PYTHONPATH="$PWD/source_analysis/repos/klayout-python"
python3 phase3/src/verify.py --deep
```

The verifier hashes the published files, rebuilds the sweep in a fresh temporary directory, regenerates fixture bytes from both router snapshots, re-minimizes the counterexample, runs the directed and fuzz regressions, and rebuilds the tables from all archived timing trials. The default independently regenerates the complete SPI oracle and cumulative replay. The deep run repeats both original designs and the SPI follow-up and reproduces the exact cross-layer polygons on both original designs. Timings are observations and are never compared byte-for-byte on a second machine. Only semantic evidence and derived tables from the original raw timing logs must match.

## Repeat measurements into new directories

```sh
work=$(mktemp -d)
bash phase3/src/build.sh "$work/build"
export PYTHONPATH="$work/build:$PWD/source_analysis/repos/klayout-python"
export PYTHONHASHSEED=307
python3 phase3/src/truth.py phase3/fixtures/uart.json "$work/uart-truth.gz"
taskset -c 12,13,14 python3 phase3/src/bench.py phase3/fixtures/uart.json "$work/uart-times" 1,7,23,41,89 fixed,closure,boundary,rejoin,full,shards
python3 phase3/src/validate.py phase3/fixtures/uart.json "$work/uart-truth.gz" "$work/uart-live.gz"
python3 phase3/src/component_audit.py phase3/fixtures/uart.json "$work/uart-scopes.gz"
python3 phase3/src/native.py m2 phase3/fixtures/uart.json "$work/uart-native.gz" native delta certified full
python3 phase3/src/coverage.py phase3/fixtures/uart.json "$work/uart-cut.gz"
python3 phase3/src/cut_baseline.py phase3/fixtures/uart.json "$work/uart-cut.gz" "$work/uart-cut-paired.gz"
```

Use an available three-core affinity set for the parallel comparator. Repeat for spi and the separately labelled spi-extra fixture. The tight follow-up uses `tight` in the benchmark arm list. Directory creation and exclusive output modes prevent replacement of prior runs. System tools and Python’s wheel are external dependencies.

The physical input tree includes original synthesis, placement and routing logs, mapped netlists, placement databases, guides, before/after DEF and extracted net-labelled shape tables. Each capture records the ORFS and OpenROAD commits, input RTL, LEF, Liberty and executable hashes. Regenerate the entire physical flow on the study installation with `bash phase3/src/capture.sh "$work/uart-route" uart` (or spi); site variables are inherited from Phase 1. Public RTL and technology files come from ORFS commit 19480a228f583dcb2fc8f4bd6427dbab5253bc70. The archived derived shapes suffice for all primary checks. [Pinned ORFS sources](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/19480a228f583dcb2fc8f4bd6427dbab5253bc70/flow/designs/src) · [Capture and input transformations](src)

Historical AES, Ibex and GCD JSON fixtures are tracked in Phase 2. Restore the whole-die RISC-V input into a new directory with `python3 phase2/src/restore.py --groups holdout02 --into "$work/historical"` and use its `runs/holdout02/input/die.json` for the native or projected history scripts. Phase 2 archives also retain the GCD net-owned M2 short replay inputs in groups rcgeom02 and route-diff01. Raw JSONL and gzip files, including the failed first compilation, empirical mismatches and expensive fallbacks, live under results. The SHA-256 manifest uses paths relative to phase3. [Raw results and derived tables](results) · [SHA-256 manifest](SHA256SUMS)
