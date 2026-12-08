# Online Packer throughput and outcomes

On the primary fixed-die matrix, permutation raised complete routes from 1 to 7 in 16 circuit/seed runs. Bounded reassignment and exact fallback also completed 7. They changed some actual admissions, but added no complete route over permutation. All 16 packed in every arm. Ownership-based rejection split the single-tile ten control into two CLBs that could not both be placed.

| Native policy | Placed | Routed | Median pack s (IQR) | Median paired pack ratio | Median complete process s (IQR) | Median paired process ratio |
|---|---:|---:|---:|---:|---:|---:|
| Stock | 16 | 1 | 0.165 (0.573) | 1.00 | 3.680 (1.544) | 1.00 |
| Trace only | 16 | 1 | 0.465 (0.638) | 2.36 | 4.205 (1.604) | 1.08 |
| Scalar | 16 | 1 | 0.465 (0.615) | 2.41 | 4.110 (1.828) | 1.09 |
| Owner | 14 | 1 | 0.480 (0.597) | 2.41 | 4.078 (1.751) | 1.09 |
| Owner + permutation | 14 | 7 | 0.505 (0.898) | 3.00 | 1.213 (4.652) | 0.68 |
| Bounded | 14 | 7 | 0.505 (0.918) | 2.91 | 1.210 (4.591) | 0.66 |
| Hybrid | 14 | 7 | 0.465 (1.590) | 7.20 | 1.155 (4.693) | 0.66 |

IQR is the inclusive interquartile range across 16 correlated workload/seed runs. A paired ratio is computed within each pair, then summarized. One stock pack time rounded to zero in VPR's two-decimal log, leaving 15 defined pack ratios. Process times include errors and early placement exits. The sole common successful stock/hybrid pair, cm138a seed 7, took 1.58 times stock wall time. The 0.66 cohort ratio includes avoiding repeated unsuccessful routing, as well as the earlier ten failures. Concurrent single-worker jobs used the same host and compiler. Incidental host load affects short timings. Median RSS was 81,688 KiB for stock and 82,462 KiB for hybrid. [Paired statistics](results/paired-performance.csv) · [Per-run measurements](results/native.csv)

Hybrid saw 32,919 CLB trials, accepted 8,076 and rejected 24,843 counting native legality failures. It committed 1,286 whole-FLE permutations and one bounded reassignment, with 1,493 moved atom assignments summed across transactions. Its reported exact statuses include 1,728 UNSAT, 106 SAT and five node-limit TIMEOUT results. There were 105 relay deferrals. No SAT library calls are made in the online DFS. Across this matrix, search took 16.16 s, shadow placement and validation 1.82 s, obligation preparation 0.224 s and shadow commit 0.020 s. These nested timers are diagnostic. They do not sum to complete pack time. Native route/commit/rollback counters inside the original transaction and shadow rebuild counters have distinct scopes. The stock binary incurs none of the tracing, graph-hash qualification or instrumentation overhead.

The candidate stream includes seeds, retries and failed attempts. Repaired cluster-ID counts can include subsequently destroyed clusters. Each raw final PB supplies definitive atom, mode, local selector and pin occupancy. Fault injection deliberately rolled back a successful repair. All incumbent physical output hashes matched stock. [Trial statistics](results/trials.json) · [Individual proposals and native files](results/flows)

A separate, sequential publication pass reran all 16 stock/hybrid pairs and checked the resulting physical hashes. Median elapsed time through the final receipt was 3.786 s for stock and 1.351 s for hybrid. After VPR exited, reading, hashing and compressing the native artifacts took medians of 0.092 s and 0.096 s respectively. This local publication interval excludes external Git transfer. [End-to-end times](results/published-times.json)

Across the 16 fixed sparse runs, stock produced eight distinct memberships and eight distinct physical site mappings. Hybrid produced 12 memberships, 15 site mappings and 15 output bindings. There were 15 distinct placed sink-layer profiles for stock and 14 for hybrid, which had two placement failures. Profiles canonicalize the actual atom sets, native sites, pin bindings and sink layers independently of cluster numbering. [Mapping identities](results/mapping-identities.json)

A separate release build also removed candidate TSV output and the atom catalog while retaining architecture qualification, native validation and rollback checks. In 48 serial runs on one fixed CPU, all physical outputs matched the corresponding primary runs. Stock, permutation and hybrid median pack times were 0.165, 0.450 and 0.445 seconds. Median process times were 3.656, 1.112 and 1.105 seconds including failures. Serialization alone does not explain the pack overhead. [Quiet-build results](results/quiet-times.json) · [Rebuild driver](source/quiet.py)
