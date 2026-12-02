# Reproduction and evidence storage

The small text reports and logs are directly readable. Large native dumps, repeated simulator products and mapping files are stored losslessly under SHA-256 in [raw_objects](../results/raw_objects). The [manifest](raw_manifest.tsv) maps each original relative path, byte count and digest. `python3 phase5/benchmarks/raw_store.py verify` decompresses and checks every entry. `restore DEST` recreates the paths below DEST. For scripts expecting data alongside code, restore into a **scratch copy** of phase5. Identical files share an object.

**Offline CPU replay** requires g++, OpenMP, Eigen3, Python, NumPy and SciPy. The study used GCC on x86-64, NumPy 1.26.4 and SciPy 1.13.1. On systems with FP64-only long double the extended-precision enclosure rejects the run. Run from the repository root:

```bash
bash phase5/benchmarks/replay.sh /tmp/phase5-independent-replay
```

This reconstructs four native captures, checks full sweeps against original flags, solves the extracted circuits, compares edited voltages/alarms and exercises both hardware-oriented C++ tops. It uses a fresh destination. The native toolchain can be studied independently of HLS.

**Regenerating native data.** Source `profiling/scripts/site.sh`. Set OR_SRC/OR_BIN/ORFS/LAYOUTS/VTR to the pinned source, compiled OpenROAD, flow scripts, routed Sky130HS datasets and VTR snapshot. [Input hashes](inputs.tsv) include the LEF/DEF/liberty/SDC, VCD/SPEF, Sky130 ODBs and formal/routing benchmarks. The original Phase 1 repository documents acquisition of the local routed layouts. Reproduction of electrical and geometry kernels can instead start from the included exports. Use fresh output directories for these commands:

```bash
source profiling/scripts/site.sh
bash phase5/profiling/run.sh /tmp/p5-native
bash profiling/scripts/run_native.sh /tmp/p5-routes grt:gcd:bench grt:gcd:sample route:gcd:bench route:gcd:sample
bash profiling/scripts/abc.sh /tmp/p5-formal
bash profiling/scripts/whole_samples.sh /tmp/p5-graph
python3 phase5/profiling/solve_clock.py /tmp/p5-solve-clock
bash phase5/profiling/simulation.sh /tmp/p5-sim
python3 phase5/prototypes/coupling_trace.py
```

The Icarus recipe uses upstream GCD gate cells and its testbench. For a relocated installation set IV_PREFIX to its usr prefix. The recorded Ubuntu iverilog 11.0-1.1 amd64 package SHA-256 is 56b2b91e23f51c571b8cf43ef2df3a137a1bf4b6bcbff0fa3463b5b89403a852. VCD date headers can vary across simulation runs. LD_PRELOAD a shared build of profiling/alloc.c into a separate native run to collect glibc allocation counts. These counters add overhead.

**Instrumented geometry.** `python3 phase5/source_analysis/build_capture.py /tmp/p5-instrumented` requires the pinned OpenROAD CMake object build (including compile_commands.json and link.txt). In each scratch run directory export P5_INCIDENCE to the desired capture filename. Use the new executable with `-threads 1 -no_init -no_splash -exit`. For Nangate set FAMILY=pdn, DESIGN=aes or gcd, MODE=bench and run profiling/native.tcl. For Sky130 set DESIGN=aes or ibex and use benchmarks/sky.tcl. These paths under phase5 accept the shared site variables. Use prototypes/run_geometry.sh in a scratch checkout with restored captures. The alternate sweep and electrical comparators are exercised by replay.sh.

**Physical edits.** Set DESIGN per run, use the original binary with profiling/override.tcl for a native 1 mW assignment. Use benchmarks/remove_via.tcl independently with SLOT set to 1, 3, 6, 8, 11 and 15. For the in-process edit transactions use profiling/transaction.tcl, three times per design with DUMP=0 and 1. Expected working directory layout is captured in the raw manifest and the small stdout logs. Run prototypes/native_edits.py and profiling/check_transaction.py in a scratch checkout of that layout. The first journal position uses integer floor of count × SLOT / 16. These edits delete actual OpenDB via objects in memory. Original input files stay read-only.

**External electrical oracle.** Download ibmpg2.spice.bz2 and ibmpg2.solution.bz2 from the public IBM benchmark page. Use `python3 phase5/benchmarks/ibmpg2.py DIRECTORY /tmp/pg2.npz`, then `python3 phase5/prototypes/parametric.py /tmp/pg2.npz 1.4 /tmp/pg2-crossings.csv`. SHA-256 values and all 32 independent trial outcomes are in results/ibmpg2.json. The same parametric script accepts the restored Nangate AES directory and limit 0.02. [Published IBM data](https://web.ece.ucsb.edu/~lip/PGBenchmarks/ibmpgbench.html)

**Hardware.** In a scratch checkout, `bash phase5/fpga/run.sh /tmp/p5-hls-build` invokes the installed 2022.2 flow, including both testbenches and XSim. The Tcl files use U280 part mode. The captured reports and full flow logs are checked in. Vendor installation, tool licenses and the U280 part database are required for a new synthesis/co-simulation run.

**Literature.** literature/collect.py retrieves the primary-source list into a local PDF cache and records retrieval metadata. literature/venue_search.py records ranked bibliographic hits and errors. literature/build_matrix.py reproducibly merges reviewed Phase 5 annotations and historical metadata. Publisher availability and search rankings vary.

The archived CPU results preserve development as well as final comparisons. The final single-proposal-per-edge, enclosed Eigen runs are named `enclosed-*.csv`. Earlier `unique-*.csv` used empirical padding and `cpu-*.csv` issued multiple thresholds at the same edge. The repeated-strength comparator explicitly accounts for response caching. Use final runs for the ranking; earlier numbers document how the numerical contract changed acceptance.
