# Packer results under fixed layer contracts

| Packer | Completed /8 | Median pack s | Median full native s | Published remote outputs using a wire LUT |
|---|---:|---:|---:|---:|
| Upstream stock | 0 | 0.49 | 3.84 | 0 |
| FLE permutation | 3 | 0.97 | 4.73 | 0 |
| Permutation with native forwarding | 8 | 1.79 | 2.74 | 26 |
| Bounded site/forwarding search | 8 | 1.84 | 2.79 | 30 |
| High-budget site search | 8 | 2.05 | 3.02 | 36 |
| Hybrid fallback | 8 | 2.08 | 3.03 | 36 |

The eight pairs are both seeds of C880, C6288, apex4 and misex3. Forwarding raised the paired median packing-time ratio to **1.69×** relative to permutation. It changed the final membership hash on five of eight pairs, and all four apex4/misex3 runs completed. The native end-to-end timings include unsuccessful router attempts. Different termination stages and shared-host contention limit throughput inference. The bounded variant visited 7,707 search nodes; high-budget and hybrid visited 1,129,920 and 1,135,467. All four forwarding policies achieved the same completion count. Five high-budget searches exhausted their budget. Auxiliary search offered no observed completion advantage here. [Timing and search IQRs](results/packing.md) · [Per-proposal counters and native runs](results/native) · [Machine-readable joined metrics](results/trials.json.gz)

An apex4 seed-1 stock parent forked five counterfactual policy evaluations every 23rd proposal. Each saw the same 298 molecule IDs, candidate order, incumbent sites, layer domains and remote obligations. All five accepted 47; each differed from stock on one acceptance. Each recorded 36 permutations and none required an additional explicit site search in this sample. Parent packing and placement hashes equal upstream stock. These snapshots validate fair candidate comparison but provide little discrimination of hard forwarding choices. The complete native runs explored other candidate sequences: permutation evaluated 25,116 proposals with 5,566 accepts, and simple forwarding evaluated 28,429 with 5,942 accepts. These include retries and seeds. [Snapshot receipt](proofs/same-stream.json) · [Individual child decisions](results/native/apex4-1-frac-sparse-online-panel14)

On the simplest forwarding arm, median aggregate time per run inside candidate evaluation was 1.131 s. Preparation used 17.1 ms, filtering 0.297 ms, plan search 0.072 ms, shadow routing 314 ms, shadow commit 2.68 ms and shadow rollback 0.100 ms. Native detailed routing counters summed to a median 381 ms and may overlap shadow time. Peak native RSS had median 83.0 MiB. The native router selects wire mode internally, so its cost is included in detailed routing. The implementation does not isolate cycles attributable only to a wire-mode transition.
