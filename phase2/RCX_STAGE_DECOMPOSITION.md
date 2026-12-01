# OpenRCX stage isolation

The original 74% interval covers several distinct operations. On AES, instrumented neighbor overlap took 316 ms, diagonal context 660 ms, table probes 115 ms, and guarded database reconciliation 80 ms. These operations have different inputs, state and memory access. Treating their sum as transferable work would omit segment ownership and DB writebacks.

## Measurements

Three separate executables ran the same fixture on CPU 4, with one thread. Run 0 warmed the executable and file caches. The table uses the median of runs 1–3 in each cohort. Timings are milliseconds. Every one of the 36 outputs agreed with its archived native normalized SPEF hash. Whole extraction on plain/probed binaries was 2,855/3,206 ms on AES and 2,589/2,957 ms on Ibex. Probe perturbation therefore matters, particularly for tiny frequent calls. [Raw per-run counts, times and checksums](results/tables01/rc_stages.csv)

|Phase and boundary|GCD|AES|Ibex|Meaning|
|---|---:|---:|---:|---|
|Wire ordering|5.4|395.3|379.9|Coarse clock around OpenDB wire ordering. Separate executable.|
|Neighbor-wire retrieval|3.4|315.8|291.6|Exclusive scope at Track::findOverlap, including overlap-list manipulation.|
|Context construction and evaluation|6.9|659.9|683.3|Exclusive measureDiagOU, including uninstrumented context helpers.|
|Net RC segment generation|2.5|166.5|161.4|Exclusive makeNetRCsegs. Produces native segment/node state.|
|Capacitance table access|1.0|114.9|98.6|Selected over, under, over-under, fringe and distance lookup functions.|
|Resistance|1.5|145.4|122.1|computeResDist scope. DB accumulation is counted separately.|
|Coupling-pair enumeration and scheduling|6.4|638.3|533.6|Track/GridTable::couplingCaps with instrumented child times removed. Includes loop control.|
|Native paired reconciliation|0.6|80.3|65.1|updateCoupCap and makeCcap, including uninstrumented DB work within these calls.|
|Native DB value updates|0.9|102.8|90.6|Selected total-C, resistance and CC increment entry points.|
|Callback residual|4.6|467.8|401.1|Exclusive measureRC after subtracting timed descendants.|
|SPEF assembly/output, plain binary|11.3|757.7|599.2|Separate native write_spef interval. Includes formatting and file I/O.|

The per-function probes use a single thread-local stack and subtract instrumented child intervals from parents. The table identifies **selected** boundaries. For example, an inlined table operation outside those functions remains charged to its caller. Context and resistance also invoke uninstrumented geometry. Order and SPEF were measured in separate cohorts; adding the whole table does not reconstruct a plain-binary profile. The CSV retains inclusive bitmap/track loading and per-site counts, enabling further isolation. [Private relink](src/build_rc.py) · [Counter semantics](src/rc_timer.h)

## System implications

The native path begins at ext.cpp wire ordering and model setup, constructs dbRSeg/dbCapNode in netRC.cpp, then partitions and loads tracks in extFlow.cpp. extCC.cpp searches neighboring tracks and invokes the electrical callback. extmeasure.cpp resolves source and target segments, builds over/under/diagonal contexts, selects resistance/ground/coupling contributions, applies the coupling threshold and updates native database objects. read-only rules and the low-level interpolator are plausible device-resident state. The two endpoint IDs, model index, ordered contributions and threshold decision must survive the return path. Folding small coupling into ground capacitance can change both writable networks. SPEF only appears after OpenDB has committed the network.

A stream interface could emit sorted geometric interaction intervals and both stable endpoint identities, followed by ordered contributions to a host-side reduction. It would have to preserve duplicate contact semantics, native accumulation order or a declared tolerance, and both sides of every deleted/moved coupling. The state required to generate and reconcile such a stream is measured separately below. The legacy bitmap first-word microbenchmark supplies no transaction evidence for this interface. [Incremental results](RCX_INCREMENTAL_EXPERIMENTS.md)
