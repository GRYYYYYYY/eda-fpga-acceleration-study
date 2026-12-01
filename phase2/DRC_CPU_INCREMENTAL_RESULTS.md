# Persistent CPU transactions

The ordinary Sky130 rules and the 0.5 µm stress rule lead to different decisions. On the larger AES window the stress-inclusive flat checker had 1,893 baseline markers and 118.50 ms p95. The technology subset began clean. It generated violations after edits, and its flat p95 was 39.52 ms on the cumulative workload. Accelerator selection based on the stress workload alone would substantially overstate the normal work per transaction.

## Matched cumulative updates

Times below are wall milliseconds from entry with logical edits through queryable marker commit and return of both delta sets. Figures pool three order seeds with forward and rollback epochs. They include repeated observations of the same logical edits. Percentiles use nearest ranks. Archived rows also contain distributions for active and quiet epochs. [Latency, cold start and RSS](results/tables01/drc_latency.csv) · [Output-active strata](results/tables01/drc_activity.csv)

|Design and workload|CPU strategy|Epochs|p50|p95|p99|
|---|---|---:|---:|---:|---:|
|AES 36 µm|Full merge and check|312|32.30|39.52|41.19|
||Fixed-depth component delta|312|5.98|24.82|27.25|
||Three persistent rule workers|312|5.93|25.46|30.73|
||Certified closure or full replacement|312|9.28|40.84|46.56|
|Ibex 36 µm|Full merge and check|312|21.43|25.62|27.38|
||Fixed-depth component delta|312|2.65|16.07|20.83|
||Three persistent rule workers|312|2.88|14.12|23.24|
||Certified closure or full replacement|312|5.08|23.58|28.26|

The workers hold separate stores for width, spacing, and cut rules, receive the same logical transaction and return deltas to a parent commit barrier. This comparator pays real IPC and synchronization costs. A separate shared-process variant distributes local work over up to four threads. The latter has Python scheduling and native geometry overhead. All comparisons use the same marker contract. Flat checking rebuilds from resident raw figures. The independently timed oracle is excluded from transactions. Cold initialization of the certified engines took 63.31 ms on AES and 48.31 ms on Ibex. Process high-water RSS reached 78,368 and 76,340 KiB; this includes the interpreter and oracle. Summed worker high-water memory can double-count shared pages.

**Index choice and tiling.** AES with the stress rule and ordinary rules had 3,878 polygons. Its R-tree hybrid took 57.57/111.73 ms p50/p95 against 62.45/115.77 ms for the grid hybrid. Forced local checking took 64.03/167.02 ms, and global merge plus whole-polygon tiled evaluation on four threads took 548.65/597.70 ms. Overlapping work sets and repeated geometry preparation can dominate tiling. This tiled implementation is a semantic control, not an estimate for a highly optimized native tile engine. Median closure was 13 raw figures on AES. The grid hybrid touched a median 20 output tiles in the stress run. Tech-only certified repair expanded to median scopes of 132 and 60 merged polygons on AES and Ibex. The counters distinguish raw-index mutation, closure discovery, geometry, retirement and commit. [Engine](src/engine.py) · [Integer R-tree and spatial hash](src/index.py)

**Held-out scale.** The ASAP7 RISC-V die contains 83,613 M1 figures in real placed cells. Across three edits and inverses, the certified arm fell back four times and its maximum latency reached 1,855 ms. Full recomputation reached 1,234 ms. Fixed-depth delta matched every marker and reached 36.77 ms. Six epochs justify reporting the observed maximum; they do not estimate a population p99. The smaller held-out window had 20 marker-active epochs out of 26, and certified fallback on 20 epochs. A local certificate that avoids following long unchanged material is the most consequential open software question.

**Native editor comparison.** On the same flattened material and the width/spacing subset, Magic's edit-through-error-list p50/p95 was 36.83/39.35 ms for AES and 31.64/36.23 ms for Ibex. Fresh Magic recheck plus error listing yielded 73.82/84.80 and 66.04/78.13 ms. Results include native result collection but exclude external conversion of input deltas into flat paint commands. The control uses Magic's error paint and distance rules. Its raw ratios cannot be used as a head-to-head comparison of KLayout partial-edge identity maintenance. An earlier run swept an oversized query box; the retained corrected run bounds it to enclose all edited material. [Magic native timings and coverage](results/tables01/magic.csv)

**Captured signal shorts.** On M2, 188 nets changed geometry between two native router passes. From 3,149 initial rectangles, the workload produced 426 forward/rollback transactions per arm, including single nets, eight-net batches and the full repair. In 182 epochs the exact markers changed. A mutable shape grid gave 0.488/2.325 ms p50/p95 overall and 0.669/3.730 ms on marker-active epochs. Full clean recomputation took 205.87/211.90 ms overall. Rechecking whole incident nets with a grid took 0.523/3.280 ms; using an R-tree on changed shapes took 0.658/3.147 ms. This difference among persistent methods is a more relevant comparison than the large gap to full recomputation. The native repair retired six positive-area short polygons. Ten of twelve native M2 short boxes involving two named nets overlapped the same owners' oracle polygons. The extractor excludes special-net material, and the native checker can report several boxes for one connected intersection. [Rows and activity](results/supplement01/shorts.csv) · [Native-box correspondence](results/supplement01/router_marker_scope.csv)

The initial state, fraction of quiet edits, full commit boundary, and rule contract all change the interpretation of latency. The Phase 1 deletion-only local number remains a historical measurement of a smaller operation.
