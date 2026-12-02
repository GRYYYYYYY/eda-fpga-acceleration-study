# Phase 6 • In-process physical-edit-aware voltage-limit verification

Decision **B**. Native via provenance works on a restricted physical transaction class. A residual-checked dense CPU solver beat output-sensitive screening on the same supported edits. Tool-generated repair and load movement required full reconstruction. [Decision](PHASE6_FINAL_DECISION.md)

| Read for | Report |
|---|---|
| Observer lifetime, callback boundaries, stable ownership | [In-process architecture](INPROCESS_EDIT_ARCHITECTURE.md) |
| Edit classes and native reconstruction | [Physical-to-electrical stamps](PHYSICAL_TO_ELECTRICAL_STAMP.md) |
| Signed low-rank changes, factor updates and PCG | [Multi-edit numerical methods](MULTI_EDIT_MATRIX_UPDATES.md) |
| Query predicate, candidate pruning and actual publication | [Output-sensitive verification](OUTPUT_SENSITIVE_VERIFICATION.md) |
| M-matrix certificate, exact dyadic residuals and FP32 controls | [Numerical certification](NUMERICAL_CERTIFICATION.md) |
| Frozen workloads, actual OpenROAD repair/placement and routing | [Physical ECO workloads](REAL_ECO_WORKLOADS.md) |
| Startup, committed queries, rollback, reuse and break-even | [Amortization](AMORTIZATION_ANALYSIS.md) |
| Whole-transaction and kernel comparisons | [CPU and GPU comparison](CPU_GPU_COMPARISON.md) |
| Hardware investment | [FPGA reassessment](FPGA_REASSESSMENT.md) |
| SPEED access and other competing methods | [Related work](RELATED_WORK_AUDIT.md) |

## Recheck the published evidence

Run from the study repository root with Python 3.10, NumPy 1.26.4 and SciPy 1.13.1. The bundles contain the clean native snapshots, solver capture and published ID arrays. Array members are content-addressed by SHA-256 and shared between generations. Compressed JSON streams preserve full edit lists and raw per-transaction timers. Multiple replays produce separate traces. The pilot traces predate the optimized publication and lite fallback.

```sh
export PYTHONPATH=/tmp/phase5-py/pkg OPENBLAS_NUM_THREADS=1
export P6_RUN=/tmp/phase6-recheck
python3 phase6/src/restore.py "$P6_RUN"
python3 phase6/src/verify.py
python3 phase6/src/summarize.py
python3 phase6/src/topology_audit.py
python3 phase6/src/eco_audit.py
```

## Rebuild and replay

The pinned native source and existing clean CMake build are required for re-linking, including compile_commands.json, intermediate archives and the original OpenROAD link command. The site file permits configuration of OR_SRC and OR_BIN. The script uses the recorded build-cpu-20260909 directory under OR_SRC. Verify the input hashes from that source root. The build writes to a separate target. The Python APIs, native observation points and prebuilt ABI correspond to OpenROAD 0b54bb3203e0895f87940ff982358a6e4d406e28.

```sh
export P6_RUN=/tmp/phase6-replay P6_BUILD=/tmp/phase6-openroad
export P6_PY=/tmp/phase5-py/pkg OPENBLAS_NUM_THREADS=1
bash phase6/src/prepare.sh
for d in gcd aes; do
    bash phase6/src/run.sh oracle "$d"
    bash phase6/src/run.sh native "$d" 1
    bash phase6/src/run.sh live "$d"
    bash phase6/src/run.sh strict "$d"
done
bash phase6/src/run.sh tie gcd exact
for d in repair generate gcd aes; do bash phase6/src/generated.sh "$d"; done
for d in gcd aes; do P6_TOOL_LIVE=1 bash phase6/src/generated.sh "$d"; done
P6_CONNECT=1 bash phase6/src/generated.sh aes
P6_CONNECT=1 P6_TOOL_LIVE=1 bash phase6/src/generated.sh aes
bash phase6/src/routing.sh
bash phase6/src/topology.sh
```

CHOLMOD comparisons use SuiteSparse 5.10.1 and a host compiler with OpenMP. On the study host the Ubuntu Jammy packages were unpacked into a temporary prefix. Use the same package set or point P6_SUITE at an equivalent prefix.

```sh
export P6_SUITE=/tmp/p6-suite
mkdir -p "$P6_SUITE"
(cd "$P6_SUITE" && apt-get download libsuitesparse-dev libcholmod3 libcamd2 libccolamd2 libmetis5 libblas3 liblapack3 libamd2 libcolamd2 libgfortran5)
for pkg in "$P6_SUITE"/*.deb; do dpkg-deb -x "$pkg" "$P6_SUITE"; done
bash phase6/src/solver.sh
bash phase6/src/final-lanes.sh
bash phase6/src/paired.sh
bash phase6/src/checked-runs.sh
bash phase6/src/checked-paired.sh
bash phase6/src/query-control.sh
bash phase6/src/cold.sh
bash phase6/src/payback.sh
PYTHONPATH="$P6_PY" python3 phase6/src/controls.py
PYTHONPATH="$P6_PY" python3 phase6/src/precision.py
PYTHONPATH="$P6_PY" python3 phase6/src/journal.py
PYTHONPATH="$P6_PY" python3 phase6/src/verify.py
PYTHONPATH="$P6_PY" python3 phase6/src/summarize.py
PYTHONPATH="$P6_PY" python3 phase6/src/topology_audit.py
PYTHONPATH="$P6_PY" python3 phase6/src/eco_audit.py
```

The timing scripts pin disjoint worker lanes to CPU IDs on the recorded 128-logical-CPU host. Adjust affinity for another machine and identify the change when comparing timings. For IBM controls, set P6_IBM to the phase5 ibmpg2.py output directory containing pg2.npz and pg2.npy. protocol/ibm.sha256 identifies the two original IBM files and derived arrays. The separate stock oracle enables native debug exports and reads them outside the timed path. The initial capture and the private bridge allow normal application transactions to stay in the OpenROAD address space.

The same-checkout restored-data audit also verifies the supplementary different-master, disconnected and reconnected native states. The numerical kernel tables and publication comparisons can be examined independently of the rebuilt native application. SHA256SUMS covers the included measurements, raw trace archives, controls and source artifacts.

Run `(cd phase6 && sha256sum -c SHA256SUMS)` to check artifact integrity before regenerating derived tables. The ordered-ID audit covers 159 comparison replays and 12,902 query publications, including repeated runs. The independent primary workload contains 248 distinct generation/threshold queries across two designs.
