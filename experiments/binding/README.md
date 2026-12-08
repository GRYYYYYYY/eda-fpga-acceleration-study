# Independent endpoint and binding replay

All eight development routes and the C880 repeat passed native and independent endpoint checks. On alu4 the scalar budget missed **7 stock group failures at seed 1 and 5 at seed 7** under each packing target. C880 had **zero** under both seeds and targets. The apparent inability to preserve intact FLE groups occurs even when every output of a source CLB stays on one layer. The data support a stock output-equivalence explanation for those local witnesses. Only the remote-demand projection measures exposure to the limited inter-die mask.

## Primary endpoint

The unit is a distinct FLE-driven net. A mixed net contributes one demand even if several sinks are remote. Each denominator includes qualified CLBs with zero demand. The two misses columns count CLBs passing the 12-pin scalar budget and failing whole-FLE assignment. Spread is a counterfactual on precisely the same packed demand vectors.

| Circuit | Target | Seed | Qualified CLBs | Crossing CLBs | Local only | Mixed | Remote only | Stock misses | Spread misses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C880 | dense | 1 | 13 | 2 | 69 | 1 | 3 | 0 | 0 |
| C880 | dense | 7 | 13 | 2 | 69 | 1 | 3 | 0 | 0 |
| C880 | light | 1 | 13 | 2 | 69 | 1 | 3 | 0 | 0 |
| C880 | light | 7 | 13 | 2 | 69 | 1 | 3 | 0 | 0 |
| alu4 | dense | 1 | 104 | 76 | 308 | 19 | 195 | 7 | 0 |
| alu4 | dense | 7 | 104 | 81 | 274 | 27 | 221 | 5 | 1 |
| alu4 | light | 1 | 104 | 76 | 308 | 19 | 195 | 7 | 0 |
| alu4 | light | 7 | 104 | 81 | 274 | 27 | 221 | 5 | 1 |
| C880 | dense repeat | 1 | 13 | 2 | 69 | 1 | 3 | 0 | 0 |

Every CLB passed the scalar budget. Across the eight scheduled observations this gives 24 stock misses in 468 CLB observations, 322 with crossing demand. The dense and light runs have byte-identical pack, place and route artifacts within each circuit/seed combination. The repeat also reproduced the original raw triplet and independent detailed evidence byte for byte. The positive primary endpoint has one circuit of support.

- In alu4 seed 1, source CLB "'`[1540]` at (4,6,0) had nine single-demand FLEs. Stock has six slots with direct egress. The route put nets `[1540]` and `[6612]` from FLEs 9 and 7 on O[5] and O[4], both in physical pair 2.
- In alu4 seed 7, CLB `[544]` at (4,4,0) had four singles and three doubles, for ten remote-demand nets. Seven occupied crossing groups exceed stock's six positive slots. Three double-demand groups exceed spread's two dual slots. This CLB accounts for the sole spread miss in each seed-7 packing run.

For every case, the corrected CAD audit agrees on each output's owner slot, mode, packed pin, external sink-cluster multiset, endpoint class, internal feedback flag and selected O pin, as well as every CLB demand vector and both mask decisions. The initial CAD exports had ten absent vectors per alu4 run and one feedback flag discrepancy on net "'`[305]` in CLB `[1607]`. Originally seed 7 reported four stock misses and zero spread misses on 94 qualified CLBs. The independent and corrected counts are five and one on 104. The original and corrected comparisons, including omitted cluster names and input digests, remain in the evidence. [Per-case results](evidence/results.json)

## Restricted binding test

For each source CLB, compare each unordered pair of distinct uniquely owned, single-OPIN nets. A **split** puts two outputs from one FLE in different routed O-pin pairs. A **merge** puts outputs from different FLEs in one routed pair. Either contradicts the existence of a permutation of the observed intact FLEs with free lane swaps. A changed O-pin number alone does not identify either event.

Each cell gives **split pairs / merge pairs**. The subsets overlap. In particular, the remote column pools mixed and remote-only outputs and includes pairs spanning those two classes. The all-output column can also contain pairs with one local-only and one remote output.

| Circuit | Target | Seed | All | With remote sinks | Local only | Mixed only | Remote only |
|---|---|---:|---:|---:|---:|---:|---:|
| C880 | dense | 1 | 6 / 12 | 0 / 1 | 5 / 9 | 0 / 0 | 0 / 1 |
| C880 | dense | 7 | 7 / 20 | 0 / 0 | 5 / 17 | 0 / 0 | 0 / 0 |
| C880 | light | 1 | 6 / 12 | 0 / 1 | 5 / 9 | 0 / 0 | 0 / 1 |
| C880 | light | 7 | 7 / 20 | 0 / 0 | 5 / 17 | 0 / 0 | 0 / 0 |
| alu4 | dense | 1 | 26 / 127 | 3 / 44 | 11 / 44 | 1 / 0 | 2 / 43 |
| alu4 | dense | 7 | 24 / 123 | 8 / 47 | 7 / 38 | 1 / 0 | 2 / 42 |
| alu4 | light | 1 | 26 / 127 | 3 / 44 | 11 / 44 | 1 / 0 | 2 / 43 |
| alu4 | light | 7 | 24 / 123 | 8 / 47 | 7 / 38 | 1 / 0 | 2 / 42 |
| C880 | dense repeat | 1 | 6 / 12 | 0 / 1 | 5 / 9 | 0 / 0 | 0 / 1 |

All 73 C880 and 522 alu4 external CLB nets per run had exactly one unambiguous LUT owner and one selected O pin. Zero had multiple or missing OPINs. Every remote-sink branch took its first layer-changing edge directly from the source OPIN. The mixed nets reached both layers using that same OPIN. Zero local-only nets took a layer-changing detour. These observations establish the routes selected by VPR. Whether another legal path could avoid a particular crossing remains open. The scope table includes net counts, CLBs observed, CLBs with at least two eligible outputs, CLBs carrying each kind of witness, affected nets and pair counts. [Scope denominators](evidence/scopes.csv)

### Is the mismatch specific to stacked routing?

The stock architecture declares `instance` equivalence on CLB.O. In VTR v9 this gives the output pins a shared SOURCE and lets each net choose one pin from that group. VPR documents that it does not recompute cluster-internal routing after such a swap. The shared SOURCE permits choices inconsistent with moving one whole prepacked FLE per physical pair. Its semantics apply within one layer as well. [VTR v9 architecture reference](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/doc/src/arch/reference.rst#L867-L879)

As an additional descriptive check, restrict the source CLB to **zero remote demand and zero layer-changing edges anywhere on any of its observed output trees**. C880 seed 1 still has witnesses in 6 of 11 such CLBs (3 split pairs, 6 merge pairs). Seed 7 has 7 of 11 (4, 14). The alu4 results are 16 of 28 (3, 24) and 11 of 23 (1, 18). All four include CLBs with only one output in the denominator. In the preregistered remote subset, C880 seed 7 had four eligible nets in two CLBs and no witness. Only one of these CLBs had two or more eligible nets.

- **Local split.** In C880 dense seed 1, CLB `_423gat_155_` at (3,3,1), the two LUT5 leaves of FLE 9 drive `_423gat_155_` and `_450gat_173_`. Their packed O[19] and O[18] became routed O[7] and O[3], physical pairs 3 and 1. SOURCE RR 2103 fed OPINs 2152 and 2148. The two output pads are at (3,4,1) and (4,3,1).
- **Local merge.** In the same run, CLB `[64]` at (2,3,0), nets `[64]` and `n_n459` came from FLEs 9 and 3, packed O[19] and O[6]. They used O[0] and O[1], physical pair 0. All five routed sink pins are on layer 0. Both local examples come from zero-remote-demand source CLBs.
- **Remote-only merge.** In that run, CLB `[902]` at (3,1,0) mapped `_388gat_133_` and `_420gat_158_` from FLEs 4 and 3 to O[15] and O[14], physical pair 7. The OPIN-to-CHANX edges 847→4531 and 846→4461 reached layer 1. Both nets terminate at (3,0,1), at distinct pad classes 0 and 18.
- **Mixed split.** In alu4 dense seed 1, CLB `[391]` at (7,6,0) mapped `[284]` and `n_n498` from the two LUT5 leaves of FLE 1 to O[10] and O[3], pairs 5 and 1. Both nets reached local sinks and crossed directly to a sink at (4,6,1). Their first crossing edges were 4615→22888 and 4608→38370.

The local examples rule out a necessary source-egress crossing for the split/merge symptom. The two-layer placement and routing context could still influence its frequency. These cases supply no matched one-die rate. Repacking, alternative routes, LUT input permutations, carry, FF constraints and timing feasibility of a jointly realizable cluster remain untested. All measured external drivers were LUTs. A witness rules out the restricted intact-FLE assignment for the chosen pins. No silicon illegality or benefit from changing the packer follows from it. The primary positive merits witness inspection, with independent circuit replication still outstanding for an optimizer decision.

## Replay and route qualification

Run from the Phase 9 root with Python 3 and the completed CAD archive. Write new replay products to a fresh directory.

```sh
python3 -B experiments/binding/replay.py experiments/egress --out /tmp/p9-binding-replay
python3 -B experiments/binding/check_replay.py experiments/egress --out /tmp/p9-binding-replay
```

The replay reads only the named eight cases and the repeat. It resolves XML port references and identifies owners by the actual output net names at primitive leaves. It compares the top CLB's driven pin with that leaf and counts demand from placed top-level sink ports. A second pass reconstructs directed route-tree branches, including trace re-entry after each SINK, and independently classifies the routed sink layers. It checks the source coordinates/class, every external routed net, sink-pin index multiplicity, CLB input equivalence classes and IO subtiles. C880 has 133 external route trees and 330 sink pins per case. alu4 has 536 and 2,397. Each check includes nets driven by IO. The binding test itself uses CLB outputs.

The reader verifies the locked development circuit/architecture IDs, uncompressed artifact hashes, pack→place→route digest chain, native success/placement/routing consistency messages and width. It rejects malformed or partial traces and shared unit-capacity routing resources. Full RR graph adjacency and switch legality rely on the native consistency pass and artifact identity. Failed or incomplete routing suppresses the secondary result while retaining qualified pack/place endpoint counts. No such failures occurred in these nine records. Negative tests truncate route files, break a branch, alter a source and a sink, and exercise failed and incomplete route handling without changing raw inputs.

Internal fanout and external re-entry are recorded separately. C880 had 28 externally driven nets with an internal consumer and 41 internal-only nets. alu4 had 71 and 651, plus seven external nets that re-entered their source cluster through a cluster input. Multiple sinks on a net never increase that net's egress demand.

[Per-case CSV](evidence/cases.csv) and [scope CSV](evidence/scopes.csv) contain the numeric results. The [detailed JSON archives](evidence/details) retain each CLB vector, driver path and mode, packed pins, named sink clusters and coordinates, and each routed sink's selected OPIN and first crossing edge. Each archive records one concrete pair for every witnessed cluster, kind and scope. RR descriptors store ID, type, (x,y,layer), field, field index and port label. A crossing stores its two RR descriptors and the connecting switch. The raw trace encodes pin labels. For interpreting sides on this fixed device, O[0–9] are right-side pins and O[10–19] bottom-side pins. O[0–5] and O[10–15] carry the positive layer-offset declaration. [Frozen architecture](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml)
