# CPU references, alternatives and end-to-end checks

No compatible GPU was enumerated. GPU comparisons in the literature retain their authors' benchmark scope. The executed alternatives use a pinned Xeon worker or four physical cores, OpenMP and GCC -O3 -march=native. [Software source](source/) · [complete run records](../experiments/results/) · [machine-readable timings](../profiling/summary02/)

## Spatial pair generation

The reference returns a sorted set of stable rectangle-ID pairs on the same layer, different nets, at squared Euclidean separation ≤ gap². It intentionally differs from merged-polygon DRC, which does not have this net filter. Brute force, an x-sorted sweep and a uniform grid must give byte-identical arrays. Grid buckets contain upper-halo-expanded boxes. Only the tile containing the maximum of the two lower coordinates owns a pair, including long boxes. Index construction and sorting/output counts are charged. The harness exercised seven inputs at one/four threads. It enabled quadratic brute force on GCD and the sparse/dense synthetic controls, and checked all other outputs against the sweep. Files contain the canonical result, digest, wall time and RSS.

|AES, 130,366 rectangles|Index ms|Query ms [range]|Total ms [range]|Visits|Peak RSS KiB|
|---|---:|---:|---:|---:|---:|
|Sweep 1T|20.13|463.31 [449.46,463.89]|530.73 [516.47,532.17]|46,214,369|10980|
|Sweep 4T|20.47|174.85 [173.83,179.10]|244.63 [243.89,249.96]|46,214,369|13628|
|Grid 1T|63.20|30.14 [30.12,30.21]|138.77 [138.62,139.10]|1,800,977|18880|
|Grid 4T|63.56|11.40 [11.37,11.74]|122.16 [122.10,123.07]|1,800,977|20744|

All four emitted 175,081 hits from 176,521 Euclidean evaluations. The grid stored 352,095 references, peak occupancy 37. Four workers yield 2.64× search speedup (66% parallel efficiency) and only 1.14× total speedup (28% efficiency) over the same grid on one core. Serial construction and parsing dominate. An infinitely fast device query with all other four-thread costs fixed could improve the measured transaction by at most 1.103×. A single shared grid size, eight times the gap, makes skew visible. With 8,192 boxes the sparse and dense fixtures caused 1,301 and 1,143,001 visits, 80 and 71,822 exact evaluations, 69 and 62,993 hits. Dense peak bucket occupancy was 265. Regular and long-wire skew cases are included in the [full comparison](../profiling/summary02/spatial.csv). A dynamic R-tree is a future strong CPU comparator for distribution shifts.

## Persistent geometry and graph updates

The CPU grid update prototype stores bin membership and an ordered result set. It removes pairs incident on old geometry, changes the rectangles, and enumerates candidates around new geometry. After every timed update it independently rebuilds and compares the complete set. Replays deterministically edit original routed boxes, so timings include locality and density from real placements but edited coordinates come from a generator. On AES a persistent index cost about 470–472 ms to initialize. Batches of 1, 32 and 512 edits took medians 0.0151, 0.439 and 5.109 ms. Ibex medians were 0.0100, 0.405 and 5.264 ms. On GCD 512 edits cost 3.68 ms against 3.83 ms for that implementation's full rebuild. The optimized AES cold grid above takes only 122 ms. The much slower tree/set rebuild inside the checker is a correctness oracle and a poor competitive baseline. An FPGA would face a **15 µs CPU transaction** on small AES edits. [Repetitions, output additions and retirements](../profiling/summary02/updates.csv)

The BLIF graph experiment separates latches, constructs a topological DAG and compares dense full recomputation with a level-ordered dirty heap. Delay increments and decrements recompute the max across *all* fanins, propagating only when output changes. Every node value is verified after each batch. Diffeq had 1,934 nodes/5,254 arcs, alu4 1,536/5,400 and clma 8,475/30,378. One clma edit visited median 4 nodes, 7.82 µs versus 5.71 ms for dense Python. For 847 edits, 4,922 visited nodes yielded 8.18 ms local versus 5.74 ms dense. alu4 showed a similar crossover. The language, scalar integer arc model, deterministic seed and lack of constraints limit the timing claim to work distribution and switching. The native OpenSTA resize/fresh-process test provides a separate limited timing oracle. [Cone distributions](../profiling/summary02/cones.csv) · [native endpoint comparison](../profiling/raw_results/sta-oracle01/)

## OpenRCX controlled experiment

Source-level tracing sampled every 32nd first-word query on a separate run. Each record contains a 64-bit word and offset in two 64-bit trace fields. A serial bit loop and a bit-mask/count-leading-zeros implementation were checked on all 1,674 GCD, 121,345 AES and 132,462 Ibex samples. AES median kernel time fell from 2782.1 [2738.4,2850.6] to 258.2 [246.7,258.9] µs on one worker. Four-worker optimized time was 64.0 [62.2,65.2] µs. Repeated in-memory queries exclude reading trace files or building extraction geometry. [Word replay data](../profiling/summary02/words.csv)

For a complete-system comparison we recompiled only a private copy of gs.cpp and relinked a separate OpenROAD. Both arms run the same binary, with tracing disabled. The fast arm uses the transition inside the first word if available and executes the existing continuation otherwise. Control/fast order was balanced in two blocks. Each arm's first run is warm-up. Normalized SPEF agrees byte-for-byte with the original OpenROAD for every arm and input. A regression on another rule file or context remains possible.

|Design|Native-control extract ms [range]|CPU shortcut extract ms [range]|Process medians, s|Process ratio|
|---|---:|---:|---:|---:|
|GCD|44.94 [44.70,45.17]|45.19 [44.62,45.42]|0.37 / 0.38|0.97×|
|AES|2526.47 [2520.68,2544.62]|2479.71 [2474.35,2483.78]|3.48 / 3.42|1.018×|
|Ibex|2358.84 [2344.00,2385.42]|2305.69 [2289.78,2306.39]|3.25 / 3.20|1.016×|

Each process used one pinned CPU. All stages from tool startup to SPEF are included in process ratios. File-system caches were warm. The modest full-flow change and excellent optimized CPU query rate are direct evidence against a standalone device row scan. The candidate still worth measuring would fuse multiple context operations and avoid reconstructing unaffected network records. [Private relink](../profiling/scripts/relink_probe.py) · [paired results](../profiling/summary02/bitpatch.csv) · [output hashes](../profiling/raw_results/rc-replay01/)

The KLayout deletion oracle found 3–20 marker changes across six individual deletions and recovered original output on rollback. This supplies a target for an exact incremental polygon algorithm. The fast rectangle-delta code has only been validated against *its own rectangle contract*. No CPU or GPU timing for a complete incremental merged-polygon checker is claimed. [Full geometry edit oracle](../profiling/raw_results/edit01/)
