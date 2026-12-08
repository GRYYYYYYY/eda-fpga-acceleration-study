# Same-proposal-stream comparison

A recorded list of molecule IDs ceases to describe the same experiment once policies diverge. For the paired panel the stock selector stays live. Immediately before a sampled native admission, the single-worker process forks five children. Each child receives the same PB objects, region, atom lookup, local router state and candidate. It runs one policy, flushes its result and exits. The parent proceeds with stock selection. Fork and process startup are excluded from production timings. Complete stock and panel-parent physical output hashes agree on every panel run. [Panel runner](source/panel.py) · [Frozen protocol](experiments/protocol.md)

The panel examined every proposal for C880, cm138a and ten, and every 24th proposal in the five larger workloads. Two seeds gave 2,194 snapshots and 10,970 paired policy transactions. Each comparison checks sequence, cluster, candidate, prior physical placements, layer domain and required remote signals. Each row includes the native stock decision and an independent projection solved by dynamic programming. The projection assigns hidden jobs and forwarded nets, covers each class by compatible singles and pairs, and leaves unrelated native legality checks to VPR. [Paired rows](results/same-stream.csv.gz) · [Independent projection](solvers/partition.cpp)

| Policy | Hard rejections / 2,194 | Stock-admitted candidates subsequently rejected | Committed FLE permutations |
|---|---:|---:|---:|
| Scalar | 0 | 0 | 0 |
| Owner | 18 | 5 | 0 |
| Permutation | 18 | 5 | 239 |
| Bounded | 18 | 5 | 239 |
| Hybrid | 85 | 5 | 239 |

Of the 586 stock-accepted trials, the independent sparse projection accepted 581 and refuted five. Owner and hybrid rejected all five. Sixty-seven extra hybrid cuts on the panel concerned proposals stock itself rejected. Six hybrid trials found relay solutions and deferred materialization. Across the full evolving streams, all 6,992 occurrences of a hard rejection were independently refuted, including repeated candidates and sensitivity runs. The 3,675 distinct reference inputs include both panel queries and hard-rejection cases. These counts describe proposals correlated within designs. End-to-end comparisons in report 06 allow the selector to change its subsequent proposals. [Refutation replay data](proofs/hard-admissions.json.gz) · [Checks](source/streams.py)

No hard rule rejected any of the 665 projection-feasible snapshots. Counting final policy acceptance among stock-legal proposals, scalar accepted five projection-infeasible states out of 586 admissions. Each owner-based policy admitted 581 and refuted the other five. Admission still allows a relay case to defer physical binding. On this machine the independent exact-only projection cost a median 254.8 microseconds over sampled proposals and 17.3 microseconds over stock-admitted proposals. These solver-only timings exclude native placement and routing. The full offline reference spent a median 0.519 seconds per placement constructing, checking and serializing exact local results across the 16 primary pairs. [Projection timing](results/same-stream.csv.gz) · [Offline runs](results/offline)
