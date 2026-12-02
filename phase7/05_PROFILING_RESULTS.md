# Measured costs and their limits

**Native network construction is a material cold PDN cost.** The complete command benefits less because it also computes loads, assembles and solves the electrical equations and writes EM results. For routing, even a deliberately congested design spends very little time at the history-update barrier. For SI, a public transient experiment can measure the cost of a specified waveform decision. It cannot rank the stages of a commercial full-chip signoff engine.

## PDN

Four-worker medians below use five runs per representation in the same extended executable. Times are milliseconds. Construct is nested within the IR/EM command. The last columns come from a separate eight-pair counterbalanced run of the unmodified stock executable versus dense incidence plus the guarded line specialization, without PSM timer/stat logging. Both write the complete EM report.

|Design|Native construct|Shared construct|Native command|Shared command|Stock / shared production command, s|Median paired ratio|Pairs faster|
|---|---:|---:|---:|---:|---|---:|---:|
|Nangate GCD|27.63|23.06|80.52|76.36|0.0816 / 0.0752|1.081×|6/8|
|Nangate AES|1,675.01|1,397.03|4,309.70|4,031.54|4.3709 / 4.1412|1.066×|8/8|
|SKY130HS AES|506.08|438.66|2,485.62|2,411.44|2.5137 / 2.4339|1.032×|8/8|
|SKY130HS Ibex|588.93|512.12|4,459.22|4,400.48|4.4858 / 4.4084|1.019×|8/8|

The production **process** medians, including design/library load and exit, were 0.40/0.40, 4.925/4.695, 4.195/4.115 and 6.20/6.11 s respectively. Process wall time has 10 ms resolution. A post-development ASAP7 AES holdout has just 2,222 merged shapes and 601,342 pre-merge hits. One-worker stock versus shared medians over three runs were 2.244/2.137 s in construction and 4.724/4.561 s in the command. At four workers these were 2.424/2.326 and 4.901/4.803 s. Fewer workers won on this different shape distribution. [All trials and extents](results/medians.csv) · [Production pairs](results/paired.csv) · [ASAP7 trials](results/holdout.csv)

One stock Nangate AES command spent 383 ms generating shapes, 13 ms making cut nodes, 150 ms cleaning overlaps, 192 ms building node-to-shape counts, 376 ms performing merges, 120 ms connecting nodes, and 116 ms in the second connection cleanup. Of 1.68 s in Construct, 699 ms was inside mergeNodes, including sharedness, merging and removal. Outside Construct, open checks took 140 ms, G/J 305 ms, power calculation 1.37 s and EM solution 144 ms. Generation from SWire and terminal extraction, terminal-tree build, sorting, source lookup and each cleanup pass are individually retained in the timer table. The separate small PDNGen GCD case took 2.49 ms for configuration, 3.07 ms for pdngen and 1.74 ms to publish DEF in trial one. Faster electrical construction does not speed the generator. [Inclusive timers](results/stage-timers.csv) · [Per-transaction data](results/transactions.csv)

Nangate AES published 89,355 shapes, 101,614 layer nodes and 161,961 connections. The initial node dump includes terminal and pre-cleanup nodes and has 282,567 rows. There were 287,781 incidences and 102,113 retired memberships. The glibc interposer counted 18.93M allocation requests / 1.519 GB requested inside the stock analysis and 15.91M / 1.272 GB in the four-worker variant. Cumulative requested bytes include reallocations. They are distinct from RSS, live storage and DRAM traffic. Of 1,076 sampled stock leaf PCs, 192 resolved to libc, 64 to sparse assembly, 27 to removeNodes and 26 to generateCurrentMap. These are mixed allocation, spatial lookup, sorting, pointer traversal and numerical costs. A single R-tree lookup does not account for the command. [Allocations](results/allocations.csv) · [Sampling harness](profiling/probes.sh)

## Routing

|Design / capacity reduction|History calls|Resource visits / active transitions|Global overflow|Interpretation|
|---|---:|---:|---:|---|
|GCD 0% and 50%|0|0 / 0|0 on both|No negotiation-history work to offload. Both GCD guide sets also completed detailed routing in the tested flow.|
|AES 0%|0|0 / 0|0|18,440 nets can be routed without entering this history loop.|
|AES 50%|1|64,236 / 1|0|A nearly empty active set still costs a scan to discover.|
|GCD 85%|30|57,829 / 6,743|13|5,006 vias, wirelength 14,956 µm, worst setup slack 9.29 ns.|
|AES 85%|30|2,482,618 / 690,586|76,041|242,937 vias, wirelength 938,524 µm, worst setup slack 3.93 ns.|

The most congested AES run exposes the largest measured history barrier. The one-worker median across three runs was **52.29 ms of 257.46 s** in the instrumented native router, about 0.020%. Packed single-worker history took 60.89 ms and packed four-worker history 88.46 ms. Even an ideal history engine saves at most about one part in 4,900 in this configuration. The leaf sampler attributed 43,419 of 64,609 route samples to two maze hot paths, 6,599 to H/V usage-plus-reduction reads and 3,022 to cost calculation. This identifies a different cost in reading resource state at search time. Existing route-search work and immediate-read ordering constrain its offload potential. [Timed runs](results/medians.csv) · [QoR and memory](results/transactions.csv)

The diagnostic GCD 85% trace recorded 59,830 signed updates, 1,355 multi-net edges and 3,657 upward capacity crossings. AES 50% recorded 755,711 updates on 52,518 edges, 30,013 shared by multiple nets, with nine upward crossings. Consecutive observed usage for each edge agreed in both traces. Summing across a route without observing intermediate reads would erase actual crossings. Trace volume was 1.68 and 21.16 MB respectively. Capture runs are excluded from performance comparisons. VPR separately routed alu4 and diffeq at channel widths 70 and 200 with a fixed seed; each routed legally, with distinct wirelength and critical path for each width. [Signed occupancy measurements](results/occupancy.csv) · [VPR reproduction](profiling/extra.sh)

## SI

|Real SPEF / subcircuit service|SPEF nets / nodes / positive coupling pairs|Linear ngspice validation harness, 1 / 4 workers|Linear CPU direct / cached, 1 worker|Linear CPU direct / cached, 4 workers|
|---|---|---|---|---|
|SKY130HD GCD|288 / 1,478 / 1,326|4.17 / 1.20 s|174 / 98 ms|96 / 73 ms|
|IHP I2C|945 / 4,987 / 2,903|3.18 / 0.99 s|183 / 131 ms|131 / 118 ms|

Each service selects eight frozen victims and returns 112 scalar noise/delay values. Standalone CPU timings include parsing the entire SPEF, constructing clusters, eigensystem setup, process-pool creation where applicable and writing the result file. Results are five-run medians. The validation harness also launches a fresh ngspice, emits a deck, reads sampled output, computes both CPU variants and compares them. Its wall time cannot establish speedup over an optimized analog solver service. Per-case setup, direct, cached, deck, simulator, result-read and cache-byte fields are preserved. The nonlinear SKY130 oracle uses the actual compact devices with substituted inverter drivers. [CPU harness](profiling/linear_cost.py) · [Analog decisions](results/si-decisions.csv)

Independent OpenSTA runs timed SPEF load and the first report_checks at 18.6/15.2 ms (GCD) and 61.9/44.5 ms (I2C). GCD mapped 19 of 23 selected signed victim/aggressor pairs to finite output-pin intervals, eight overlapping. I2C mapped 14 of 19, twelve overlapping. Pin directions, ports, hierarchy and missing timing annotations can leave a pair unresolved. The I2C stock test files produce annotation and black-box warnings even after loading the platform IO library. The interval experiment does not infer a waveform or exclude unknown pairs. [Pair-level intervals in ns](results/arrival-pairs.csv)

## Measurement scope

Primary flows used independent process launches, fixed design input and pinned CPU groups on a shared host. One/four-worker runs vary the application setting as well as the prototype's read-only query worker count. Production pairs alternate order on the same CPU group. Diagnosis uses separate stock/relinked runs and a per-stage PC sampler; allocator interception perturbs runtime. Time output includes user/system time, utilization, RSS KiB, filesystem block counts and voluntary/involuntary context switches. Disk block counts are not memory bandwidth. The container exposed neither a usable perf executable/counter path nor GPU sampling. Cache miss rate, DRAM bandwidth and exact barrier stall cycles remain unmeasured. No throughput or hardware conclusion depends on assigning these totals to cache misses. [Environment](logs/environment.txt) · [Protocol](benchmarks/protocol.md)

An additional private diagnostic build counted allocations in native timer scopes and generator entry points. Counts are inclusive of child scopes. On AES the dense version requested 528.1 MB in Construct, 178.9 MB in merging, and 11.5 MB connecting nodes. Building G/J requested 30.4 MB in 30 allocations. The GCD PDNGen database writer requested 5.54 MB. Consult the per-invocation table for both representations, including overlapping scopes and repeated pass labels. [Scoped allocations](results/scope-allocations.csv)
