# spla at two device sizes

Both archived Phase 14 spla reference packs requested 273 CLBs on a two-die device with only 200. Those two failures remain in the original 8/10 held-out denominator. On the common Phase 15 device, every partitioner received 648 CLBs on two dies, the same 12 accessible CLB output lanes, identical local topology and timing, width 100 and the same physical RR edges. Enlarging the grid increases the total device budget relative to Phase 14. The causal policy comparison is within the larger device. [Architecture and RR digest](architectures/large.json) · [Original capacity evidence](../phase14/10_BENCHMARK_GENERALIZATION.md)

| Assignment | Permutation routes | Full forwarding routes | Seed 1 CPD ns / wirelength | Seed 7 CPD ns / wirelength |
|---|---:|---:|---:|---:|
| Free die | 0/2 | 0/2 | — | — |
| Multilevel timing/cut | 0/2 | 2/2 | 6.35544 / 31,984 | 6.30491 / 31,988 |
| External core + capacity adapter | 1/2 | 2/2 | 6.39614 / 31,640 | 6.36371 / 31,525 |
| Owner/cut | 2/2 | 2/2 | 6.28272 / 31,663 | 6.42403 / 32,136 |
| Multilevel timing/cut/owner | 2/2 | 2/2 | 6.32503 / 32,059 | 6.48079 / 31,740 |

Both new reference packings fit. Free-die controls reached placement and failed routing. On the external fixed contracts, full-forwarding VPR wall times were 7.586 s and 7.676 s at seeds 1 and 7. Native peak RSS was 247,392 and 247,688 KiB. The released CSV includes reference packing, partitioning and VPR time, stage completion, post-route validation, vertical transitions and final per-die resource counts. [Native records](results/design-seed.csv) · [Physical receipts](proofs/native.json)

A second RR reader checked the full native export against the sparse graph. All non-edge XML sections were byte-identical, including the 100,592 nodes and their capacities. All 1,538,282 retained directed switch triples matched in order. The differences were exactly 796,032 receiver-side crossing edges and 103,680 edges from hidden CLB outputs. All 648 CLBs had the same twelve accessible lanes. [Independent graph check](proofs/device.py) · [Result](results/rr-validation.json) · [Native unmasked export](architectures/native/base.xml.gz)
