# Phase 2 evidence and reproduction

Starting commit `dce4d5355e52902bcb24dc6b881c76973d1779ae`, Phase 1 tag `study-2026-12-01`, research branch `research/phase2-deep-validation`. The report selects outcome E. The three strongest observations concern a DRC stopping certificate, remote RC endpoint ownership and scene annotation loss. [Decision](PHASE2_RESEARCH_DECISION.md) · [Cross-direction comparison](CROSS_DIRECTION_COMPARISON.md)

|Question|Evidence|
|---|---|
|What is already known?|[DRC related work and access audit](DRC_RELATED_WORK_DEEP_DIVE.md)|
|Which edits and rules were actually tested?|[Edit and rule semantics](DRC_EDIT_SEMANTICS.md)|
|Did all updated identities match a clean check?|[Exactness and proofs](DRC_EXACTNESS_REPORT.md)|
|Where does a strong CPU baseline win?|[Persistent CPU results](DRC_CPU_INCREMENTAL_RESULTS.md)|
|Is the remaining work transferable?|[FPGA boundary and modeled costs](DRC_FPGA_BOUNDARY.md)|
|What consumes native extraction time?|[RCX stage isolation](RCX_STAGE_DECOMPOSITION.md)|
|How do remote owners change after rerouting?|[Incremental RC oracle and experiments](RCX_INCREMENTAL_EXPERIMENTS.md)|
|Can timing paths survive a structural ECO?|[Two-scene STA](STA_DIFFERENTIATION.md)|

## Verify a fresh checkout

The small fixtures, tool source, derived tables and raw outputs are all on this branch. Raw files are in independent compressed archives under `phase2/evidence`. Their JSONL manifests identify every included member, byte count and SHA-256. Rebuildable compilers, private relink products, and a third-party packaged Magic installation have recorded hashes and acquisition information. They are omitted from the raw archives. No change to the Phase 1 release is needed. Start from the repository root. A full audit needs Python 3.10, KLayout's Python module 0.30.5 and approximately 1.5 GiB of disposable space.

```sh
# On the study host with the Phase 1 KLayout wheel already unpacked
export PYTHONPATH="$PWD/source_analysis/repos/klayout-python"
python3 phase2/src/verify_checkout.py

# On a different host with KLayout 0.30.5 available in the Python environment
# Run the same command without the site-specific PYTHONPATH.
# To keep selected raw runs, choose a destination that does not yet exist.
python3 phase2/src/restore.py --groups shorts01 rcpaired02 sta04 --into /tmp/phase2-selected-evidence
```

The checkout verifier checks all archives and included members, hashes the committed inputs and regenerates the phase tables from restored raw records. It checks the initial extraction against committed normalized Phase 1 hashes and, where present, the original release SPEFs. Source geometry, test-net inputs and release-independent SHA-256 records are under [manifests](results/manifests01/). The high-water RSS and CPU timings are platform observations. They are preserved exactly in the raw files. A repeat execution on another host should reproduce semantics; runtimes depend on the host.

## Run experiments

Use a new output directory for each invocation. All shown native build dependencies are read-only. The host uses OpenROAD `0b54bb3203e0895f87940ff982358a6e4d406e28`, ORFS `19480a228f583dcb2fc8f4bd6427dbab5253bc70`, standalone OpenSTA 3.1.0 `65bd9df5f7`, KLayout 0.30.5, Python 3.10, GCC 11 and Magic 8.3.105. The Xeon Gold 6530 host exposes 128 logical CPUs, a quota of 54 CPUs, and no enumerated U280 or CUDA device. Pinning and thread counts are in the scripts. The private RC build uses the archived release compile commands and object archive, with its original optimization flags. Rules and intermediate outputs never overwrite Phase 1 files.

```sh
source profiling/scripts/site.sh
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python" PYTHONHASHSEED=0
# From committed fixtures; independent runs with distinct, new output paths.
bash phase2/src/run_drc.sh /tmp/p2-drc-control-run
bash phase2/src/run_followup.sh /tmp/p2-drc-tech-run
bash phase2/src/sequences.sh /tmp/p2-cumulative-run
bash phase2/src/certified.sh /tmp/p2-certified-run
bash phase2/src/holdout.sh /tmp/p2-riscv-placement-run
bash phase2/src/boundary.sh /tmp/p2-transport-run
```

For a **native replay from the archived inputs**, restore all raw groups to a new scratch directory, then use that directory's `runs` tree. On a newly cloned branch, a symlink `phase2/runs` to the restored `runs` makes the following site-dependent entry points work. If a checkout already contains raw runs, use those as read-only inputs and pass fresh distinct output paths. The input extraction scripts use the environment paths in Phase 1 site.sh. The public DEF, LEF, liberty and GDS inputs originate in OpenROAD/ORFS and the SkyWater/ASAP7 platform distributions. The Sky130 routed ODBs are site dependencies. Their committed reduced polygon/placement fixtures can be exercised without those ODBs.

```sh
# Native router capture. ITER=0 produced the initial detailed pass.
bash phase2/src/capture.sh /tmp/p2-route-replay
# Private profiling binary and matched native runs.
python3 phase2/src/build_rc.py /tmp/p2-private-rc-build
OR_BIN=/tmp/p2-private-rc-build/openroad bash profiling/scripts/run_native.sh /tmp/p2-native-probes rcx:gcd:bench rcx:aes:bench rcx:ibex:bench
# Twelve physical edits, base net geometry and oracle data from restored groups.
export ROUTE_DIR="$STUDY/phase2/inputs/route03" GEOM_DIR="$STUDY/phase2/runs/rcgeom03"
export NATIVE_DIR="$STUDY/phase2/runs/rceco03" P2_RADII=6000
export LOCAL_DIR=/tmp/p2-local-holdout-replay
python3 phase2/src/rc_local.py "$LOCAL_DIR"
P2_PAIR_REPAIR=1 python3 phase2/src/check_rc.py /tmp/p2-paired-check-replay
python3 phase2/src/rc_transactions.py /tmp/p2-timed-network-replay
P2_TARGET=_361_ P2_EXTRA_QUERY=1 python3 phase2/src/sta.py /tmp/p2-sta-full-replay
P2_TARGET=_361_ P2_EXTRA_QUERY=1 P2_PARTIAL=1 python3 phase2/src/sta.py /tmp/p2-sta-sparse-replay
```

For Magic replay, the Ubuntu Jammy package and libGLU dependency were downloaded and extracted privately with dpkg-deb. The `magic-install01` manifest records both package hashes and the exact acquisition URIs. Put their extracted `usr` trees under `phase2/runs/magic-install01/pkg`, then run [the native comparator](src/magic_replay.py) with a new directory followed by the desired layout JSON files. Normal CPU runs require no Magic installation.

The raw evidence includes unsuccessful attempts. Router snapshots after iterations 1, 2, 4 and 16 were identical. The earliest route selection included geometry-equivalent DEF changes. The first reduced DEF writer duplicated a semicolon on already-unrouted nets. Magic's first driver misused its Tcl clock alias; the second used an excessively large result box. The unplaced RISC-V pilot was rejected, and an STA diagnostic initially used unsupported redirection. The incorrect sparse SPEF timing results and the stale one-sided RC repairs are preserved as measured negative results.
