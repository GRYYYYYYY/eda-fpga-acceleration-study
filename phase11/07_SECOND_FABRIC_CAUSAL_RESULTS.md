# Paired causal results

On the primary K6/N10 fabric, 32 scalar-passing cluster instances cannot export their required signals under sparse direct access even with complete legal local repacking. All 32 have independently checked witnesses under full direct access on the same placement. Thirty belong to ordinary benchmarks and two to the controlled fixture. A further C6288 cluster exceeds the scalar limit. The edge audit isolates removal of physical source-to-channel inter-layer edges. The PB, timing XML, logic, tile, input obligations, endpoint IPINs, RR node identities and same-layer switches are identical across each pair. [Per-cluster paired records](results/clusters.csv)

| Condition, primary cohort | SAT | Checked UNSAT | Interpretation |
|---|---:|---:|---|
| Original sparse binding | 260 | — | 438 original bindings conflict with the mask |
| Intact occupied FLEs, legal permutations | 644 | — | 384 additional original bindings rescued |
| Fixed native molecules with legal repacking | 665 | 33 | Combinational molecules here are singleton LUTs |
| Full legal local repacking, sparse direct | 665 | 33 | 1 scalar, 10 mode-envelope, 22 site-partition certificates |
| Full legal local repacking, full direct | 698 | 0 | Full physical witness for every cluster |
| Sparse sources with native remote IPINs | 698 | 0 | Rescues all 33 source-only refutations |
| Sparse sources with vertical switch-box turns | 698 | 0 | Rescues all 33 using an independent crossing mechanism |

Preserving an already co-packed FLE pair freezes more than native singleton molecule membership. The intact-FLE permutation count measures this stricter intermediate comparison. The paired category is A for 665 and B for 33. All 33 B cases become D when an alternative crossing mechanism is enabled. There are no both-infeasible, incomplete or unresolved primary direct classifications. Rows for secondary unsupported switch-box experiments are explicitly unmeasured. [Raw decisions and witnesses](results/local) · [Physical path records](results/paths)

In the controlled cluster y0, ten essential six-input functions force all ten wide sites. Nine distinct outputs must cross. The twelve programmable exits are concentrated on six sites. Each occupied wide site drives only its first lane. An additional relay has no vacant LUT. The full-access witness and sparse proof refer to the same functions and coordinates. Under the switch-box control the native tree uses six direct crossings and three vertical turns. Under the remote-sink control it uses five direct crossings and four crossings into IPINs. Each solution was checked at the actual pad or cluster pin. [Full witness](proofs/ten-direct.json) · [Sparse certificate](proofs/ten-sparse.json) · [Switch-box witness](proofs/ten-switchbox.json)

The observed causal limitation therefore transfers to a second, independently specified local fabric. On this fabric, additional paths can completely reverse the direct-only result. No failed global routing attempt is used to prove a negative local classification.
