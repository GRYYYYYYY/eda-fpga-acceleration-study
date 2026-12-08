# Verification boundary and negative controls

The replay consumes serialized data. It rebuilds the PB from architecture XML, compares it to the native PB echo, reopens actual RR exports and joins the original packed atoms, post-route pin bindings and physical sink terminals. It computes legal fanin edges in each chosen mode and traces active pins to drivers. For each LUT it evaluates every truth-table word under the declared physical permutation. It verifies unique sites, complete atom membership, OPIN drivers and the data and clock paths for supported FFs. Every ordinary external signal must reach the full set of IPINs of its actual placed sinks. Every visited RR edge must exist in the specified direction. Capacity is checked jointly across the cluster's net trees. [Independent verifier](source/audit.py) · [Local physical checks](oracle/checker.py)

| Refutation | Replay |
|---|---|
| Scalar saturation | Recount distinct far nets and eligible physical outputs. |
| Mode envelope | Enumerate every mode-vector capacity independently of the producer's dynamic program. |
| Homogeneous owner partition | Enumerate packable hidden subsets from below, then try all compatible visible singles/pairs and mandatory wire copies. |
| Saturated narrow exits | Count six forced wide modes, eight narrow computations and the possible eligible exits. Enumerate all candidate forwarded signal sets independently. |
| Saturated registered outputs | Trace D and all possible Q-to-exit paths in wide mode and check forced LUT6 occupancy, clocks and far-Q count. |

The bench replay checks 698 full-supply and 665 sparse SAT witnesses on the primary topology, independently replays all 33 sparse refutations and verifies all 698 alternative-path witnesses in each alternative arm. The K4 replay checks 96 full, 92 sparse and four scalar refutations. Separate audits cover distributed and trained ownership. DIMACS files are aids for inspecting the constraints. The finite refutations are independently checkable without trusting the outcome of a SAT run. [Local witnesses and certificates](results/local) · [RR trees](results/paths) · [Example certificates](proofs)

Negative controls alter INIT, input rotation, a local predecessor, atom membership, OPIN identity, assigned primitive and active mode. The verifier also rejects an inaccessible OPIN and replay of the sparse refutation under full access. FF mutations change clock, edge or initialization. Complete native reloads additionally check post-route pin agreement. Shared infrastructure includes BLIF decoding, stable VPR IDs and the input schema. Independent construction here means independent verification of the feasible assignment or capacity argument from files. [Mutation results](logs/mutations.log) · [Registered checks](source/registered.py)
