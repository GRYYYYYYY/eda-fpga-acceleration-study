# End-to-end CPU comparison

The retained-span engine improves p95 on the two technology-rule groups by **1.27×** (FIFO) and **1.16×** (MDIO) against compiled persistent edge recomputation. The selection criterion was 2× on each. Checking only the speedup over a fresh full layout would change the investment decision.

Each entry is p50 / p95 / p99 in **milliseconds** across distinct marker-changing forward commands. Take the median time for each command across orders 1, 7 and 23, then the nearest-rank percentile across commands. The wall clock includes command decoding, geometry conversion, raw retrieval and mutation, local merge, edge discovery, exact qualification, marker updates and commit. Final published arms also pay for validation, before-images, the service lock and fetching an immutable snapshot of the complete marker set. Oracle reconstruction, digest serialization and writing results are outside the timer.

|Native 140 DBU arm|FIFO, 364 active|MDIO, 349 active|
|---|---:|---:|
|Final persistent dependencies, compiled material index|**0.230 / 3.570 / 161.082**|**0.197 / 2.364 / 93.817**|
|Final persistent recomputation, same material index|0.254 / 4.546 / 164.604|0.214 / 2.749 / 90.998|
|Frozen dependency arm, Python raw index|0.306 / 6.169 / 157.822|0.265 / 4.318 / 90.847|
|Frozen recomputation arm, Python raw index|0.329 / 6.882 / 158.041|0.288 / 4.648 / 92.210|
|Historical native fixed-depth, empirical|0.925 / 15.901 / 66.973|0.635 / 8.156 / 30.383|
|Historical native certified closure|2.198 / 28.224 / 66.507|0.940 / 11.888 / 37.549|
|Historical empty-collar certificate with full fallback|55.219 / 163.638 / 275.360|32.297 / 79.335 / 169.646|
|Full native recomputation on persistent raw shapes|53.473 / 53.963 / 54.848|31.118 / 31.425 / 31.600|

The final retained engine's per-order p95 ranges were 3.557–3.591 and 2.311–2.573 ms. The comparator's were 4.133–4.607 and 2.726–2.823 ms. These are repeat-order ranges. The samples include correlated edits on each physical design. No chip-population confidence interval is implied. The published prototypes ran pinned, single-writer, against a compiled C++ baseline on the same core per design. The frozen arms ran concurrently on distinct logical CPUs. Hardware was a Xeon Gold 6530 system with a shared 54-core-equivalent CPU quota. [Host receipt](protocol/host.json) · [Frozen replay](results/verified01.json) · [Final replay](results/final-tech-verified02.json)

|Final technology-rule measure|FIFO retained / recomputed|MDIO retained / recomputed|
|---|---:|---:|
|Cold initialization, median ms|128.4 / 127.4|77.5 / 77.4|
|Maximum process RSS, MiB|110.4 / 110.9|94.0 / 94.1|
|Full fallbacks, distinct active forwards|7 / 7|6 / 6|
|Retained arm quiet-forward p50 / p95 / p99, ms|0.238 / 1.554 / 3.461|0.217 / 1.556 / 3.355|
|Retained arm active inverse p50 / p95 / p99, ms|0.191 / 3.476 / 163.538|0.165 / 2.240 / 93.809|

RSS includes the Python process, native libraries, oracle initialization and allocator high-water marks. Cold time excludes independent oracle validation. Full fallback includes reconstructing the persistent indexes and validating their markers against public native recomputation. At p99, the two persistent engines pay more than the complete native checker on these mixes. A faster selection policy for large batches remains open. No transactions were removed from these tails.

## What accounted for the time

In the final retained engine, FIFO's p95 raw closure, material mutation/rematerialization and edge/commit intervals were 1.095, 1.570 and 0.532 ms. On MDIO they were 0.580, 1.024 and 0.246 ms. A stage percentile is computed separately and these values cannot be summed to reconstruct wall p95. The median non-fallback updated edge counts were roughly 20 and 18 across the active forward rows that report this counter. P95 edge-grid ID reads were 3,361 and 1,571. The p95 reference-count update alone was 1.48 and 0.99 µs. Complete commit includes all index effects and publication.

The training SPI experiment compared edge grid pitches 140, 512 and 2,048 with mutation of either a uniform raw grid or an integer SQLite R-tree. Median retained-engine times over all forward/inverse calls ranged from 187–197 µs with the raw grid and 202–219 µs with the R-tree. The larger measured return came from compiling the touching-box flood for both arms and putting long boxes in a coarser grid. The pitch derives from the median short figure dimension. Generational IDs and direct batch erasure keep adjacency precise. CSR packing is used in the representation experiment. Production adjacency is mutable. Deferred deletion and interval coalescing were not selected since the sparse-rule initial state had only 13 and two positive records, and coalescing partial markers across parents can change native identity. [Training data](results/training01) · [Retrieval implementation](src/ledger.cpp)

Hardware counters for cycles, cache references and cache misses returned EACCES. The early SPI Callgrind run instrumented the same 80 forward edits and their inverses. The retained/recomputed arms executed 212.32/216.17 million data reads and 109.73/111.18 million writes. The simulated 48 KiB L1D had 3.291/3.280 million misses, and the simulated last-level data cache had 0.785/0.789 million misses. Per-transaction instrumentation starts and stops affect cache warmth. These dynamic access counts and cache simulations do not measure physical DRAM bandwidth. [PMU results](results/pmu01.txt) · [Instruction and cache traces](results/cache01)

## Wider rules and different marker contracts

At 1,000 DBU, the final retained / recomputed p95 was **7.518 / 19.680 ms** on FIFO (105 active) and **8.531 / 21.413 ms** on MDIO (100 active). The ratios were 2.62× and 2.51×. The retained arm's p50 / p99 were 1.189 / 15.629 ms and 0.923 / 19.054 ms, respectively. Cold initialization grew to 262.8 / 162.6 ms and maximum RSS to 121.1 / 112.5 MiB for the two designs. FIFO had zero active full fallbacks and MDIO one. Additional native controls at this distance gave FIFO/MDIO full p95 of 359.07/230.25 ms and certified closure p95 of 344.65/222.94 ms. Every stress control matched the clean oracle. The entire stress sample was preserved. [Stress replay](results/final-stress-verified02.json) · [Additional native controls](results/stress-controls-verified01.json)

The Phase 3 projected interval and cut-group algorithms were also run over the same physical operations. Their answers are checked against their respective independent geometric oracles. The projected contract gave FIFO/MDIO p95 of 2.894/1.489 ms for the boundary splice, 1.450/0.976 ms for empirical fixed depth, 1.758/1.193 ms for conservative closure, and 2.894/1.487 ms for full-support recombination. Boolean cut coverage includes the associated via changes and 100 additional cut motions per design. On its 503/463 active edits, the cut-group certificate gave 3.152/2.894 ms and the cached per-group comparator gave 2.486/2.165 ms. These outputs cannot substitute for native shielded partial edge pairs. [Raw comparisons](results/variants01) · [Independent side-contract oracles](results/side-truth01) · [All percentiles and stratification](results/strata03.json)
