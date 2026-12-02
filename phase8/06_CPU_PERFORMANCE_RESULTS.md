# CPU performance on five connected macro layouts

**Four-worker construction improved on every layout. Complete IR/EM performance depended on the layout.** Packed survivor rows with the monotone checks cut median inclusive construction time by roughly one third to two fifths against stock. The matched complete-command advantage over rebuilt joins was much smaller. Both routed shuttle wrappers favored the optimized direct query in the quiet complete-command comparison.

## Complete command

Each cell is the median number of seconds from design load through closed EM output across 20 four-worker transactions. Each ratio is a median of paired ratios within rounds. Process start/exit is recorded separately. The stock pin/source checks, load calculation, sparse system, solve, report and electrical output contract are identical.

| Design | Stock | Direct + checks | Rebuilt join + checks | Packed + checks | Phase 7 dense + checks | Stock / packed | Rebuilt / packed |
|---|---|---|---|---|---|---|---|
| Ariane133 | 0.5789 | 0.5273 | 0.5202 | 0.5085 | 0.5181 | 1.140× | 1.015× |
| NVDLA | 1.4608 | 1.3210 | 1.3147 | 1.2816 | 1.2973 | 1.134× | 1.017× |
| MemPool | 2.9069 | 2.6255 | 2.5998 | 2.5507 | 2.5735 | 1.133× | 1.021× |
| TT02 | 0.4827 | 0.4726 | 0.5012 | 0.4884 | 0.4834 | 0.995× | 1.009× |
| TT03 | 0.4806 | 0.4677 | 0.4727 | 0.4743 | 0.4771 | 1.014× | 0.998× |

For the three SRAM meshes, packed rows beat the rebuilt join in 16, 19 and 17 of 20 paired rounds, respectively. TT02 and TT03 have approximately 0.35 s of design/library/instance setup and relatively small networks. On TT02 the median stock/packed paired ratio was below one. On TT03 the direct method had the lower median despite a construction advantage for packed rows. These are cold reconstructions in fresh processes with a warm file cache. They do not establish performance on a persistent already-loaded command. [Quiet measurements, p95, minima, maxima, MAD and process RSS](results/quiet-summary.csv) · [Paired comparisons and sign intervals](results/matched-quiet.csv)

## Inclusive construction

Four-worker median seconds. The construction timer wraps temporary-state creation **and destruction**. A separate fresh process calls the same non-floorplanning connectivity/construction path entered by native analysis. It verifies the final geometric node count and native connectivity on every run. Earlier native inner timers in the full-command trace stop before temporary incidence destruction; they are preserved as stage data. All complete-command clocks include destruction.

| Representation | Ariane133 | NVDLA | MemPool | TT02 | TT03 |
|---|---|---|---|---|---|
| stock | 0.1816 | 0.4387 | 0.8029 | 0.0499 | 0.0479 |
| direct | 0.1317 | 0.3124 | 0.5547 | 0.0397 | 0.0373 |
| stateless | 0.1247 | 0.2973 | 0.5278 | 0.0367 | 0.0351 |
| shared | 0.1670 | 0.4184 | 0.7553 | 0.0468 | 0.0446 |
| flatline | 0.1210 | 0.2828 | 0.5131 | 0.0364 | 0.0343 |
| csr | 0.1152 | 0.2801 | 0.4844 | 0.0345 | 0.0332 |
| projected | 0.1171 | 0.2758 | 0.4853 | 0.0341 | 0.0330 |
| adaptive | 0.1201 | 0.2755 | 0.4970 | 0.0342 | 0.0330 |
| direct-cert | 0.1313 | 0.3064 | 0.5503 | 0.0386 | 0.0370 |
| stateless-cert | 0.1307 | 0.2881 | 0.5200 | 0.0360 | 0.0347 |
| flatline-cert | 0.1197 | 0.2813 | 0.4996 | 0.0356 | 0.0338 |
| csr-cert | 0.1143 | 0.2710 | 0.4801 | 0.0335 | 0.0322 |
| projected-cert | 0.1158 | 0.2646 | 0.4795 | 0.0345 | 0.0369 |

## Workers and allocation

Packed rows with the two checks, seconds per inclusive construction. The last three columns count instrumented libc allocation requests inside construction under a separate allocator replay, including temporary destruction. The full table includes all thirteen representations, all five worker settings, min/max/MAD/SD, paired stock ratios, check-process CPU utilization/RSS and requested bytes. Requested bytes accumulate allocation traffic; they are different from live memory. [Inclusive results](results/inclusive-construction.csv)

| Design | 1 | 2 | 4 | 8 | 16 | Stock allocs | Rebuilt + checks allocs | Packed + checks allocs |
|---|---|---|---|---|---|---|---|---|
| Ariane133 | 0.1109 | 0.1195 | 0.1143 | 0.1288 | 0.1212 | 1,679,888 | 1,057,544 | 1,041,823 |
| NVDLA | 0.2620 | 0.2771 | 0.2710 | 0.2796 | 0.2670 | 3,941,062 | 2,351,930 | 2,322,078 |
| MemPool | 0.4703 | 0.4820 | 0.4801 | 0.4991 | 0.4860 | 6,942,997 | 4,095,576 | 4,062,065 |
| TT02 | 0.0323 | 0.0341 | 0.0335 | 0.0346 | 0.0488 | 504,070 | 318,269 | 311,671 |
| TT03 | 0.0308 | 0.0320 | 0.0322 | 0.0423 | 0.0323 | 490,712 | 309,987 | 303,480 |

The stock-to-packed allocation decrease is substantial. The much smaller difference between the two matched projection modes narrows the attribution to avoided producer passes, retained row storage and the cost of filtering. For MemPool the peak process RSS also includes the whole electrical solver and libraries. Compare private binaries for representation-specific RSS. The private link itself adds resident pages relative to stock. No hardware-counter bandwidth or cache-miss claim follows from allocator traffic. [Full-command RSS, CPU utilization, object counts, allocations and dispersion](results/medians.csv) · [Physical-to-incidence counts](results/geometry.csv)

## Native stage context

Four-worker stock medians in seconds. Clocks overlap hierarchically. The Solve timer includes electrical assembly and numerical analysis. The command also constructs and checks the graph, generates sources, formats reports and writes EM output.

| Design | Create material shapes | Clean nodes | Connect layer nodes | Construct (inner) | Check | Build G/J | Solve |
|---|---|---|---|---|---|---|---|
| Ariane133 | 0.0360 | 0.0529 | 0.0516 | 0.1798 | 0.0256 | 0.0473 | 0.2329 |
| NVDLA | 0.0659 | 0.1375 | 0.1362 | 0.4408 | 0.0608 | 0.1464 | 0.6369 |
| MemPool | 0.1224 | 0.2537 | 0.2636 | 0.8151 | 0.1177 | 0.2318 | 1.2842 |
| TT02 | 0.0115 | 0.0184 | 0.0123 | 0.0508 | 0.0065 | 0.0129 | 0.0518 |
| TT03 | 0.0114 | 0.0174 | 0.0115 | 0.0486 | 0.0058 | 0.0118 | 0.0471 |

Layer decomposition, sorted row membership, cleanup and connection emission have different costs. Full per-stage tables retain repeated native timer names as within-command sums before taking medians. PDNGen is an input-generation cost for the SRAM designs; the two published shuttle meshes require no generation. [Detailed stage times](results/stage-times.csv)

## Protocol and limits

The host was an Intel Xeon Gold 6530 with a 54-CPU cgroup quota. Each design used the same affinity for all methods at a given worker count. The host was shared. Stock and private binaries use the same native toolchain, C++20, optimization level and link dependencies. New producers use OpenMP and explicit worker counts, with field updates published serially. Separate design lanes preserve pairing. Warmup and allocation replays are excluded from medians. The three measured rounds use rotated/reversed order and the quiet run uses twenty balanced cycles. The empirical p95 is the nineteenth ordered observation out of twenty. Per-stage series of three report range and MAD/SD. The sign interval for a quiet paired median uses its sixth and fifteenth ordered observations and assumes independent cycles; shared-host effects can weaken that assumption. A hardware cycles probe returned EACCES. No causal cache or bandwidth attribution was made. [Environment](source_analysis/environment.json) · [Full trials](profiling/trials.py) · [Lifetime replay](profiling/lifetime.py) · [Quiet trials](profiling/quiet.py)

All three performance series preserve the full native electrical oracle through separate stock and private reconstructions. The two failed timing invocations were separately archived and rerun. Fixed input hashes, all timed stdout, CPU/RSS accounting, allocation samples and the EM identity of every complete trial are preserved. Single-pass negative connectivity controls measure their own output contract. [Timing archive](benchmarks/timing-manifest.json) · [Disconnected controls](results/disconnected-controls.csv)
