# Reproduction of the Phase 12 baseline

A clean checkout of ae2acb2f5cf40b5989a1d42ae01031dc0d09325b rebuilt the patched packer and ran the historical release driver against the frozen native build. It compared 348 fresh regular receipts and 1,243 physical file hashes. Seven additional third-fabric runs replayed. All 10,970 policy observations on 2,194 common candidate snapshots matched after excluding clocks. The auxiliary checks compared endpoint inventories, candidate audits, graph mutations, staged assignments, offline repairs and post-route verification. [Replay commands and counts](logs/phase12-replay/receipt.json) · [Raw stage logs](logs/phase12-replay)

| Fixed sparse contract, 16 design–seed runs | Complete routes |
|---|---:|
| Stock, trace, scalar, owner | 1 each |
| Permutation, bounded, hybrid | 7 each |

Both seeds of apex4 and misex3 failed under every sparse online intervention. The constructed negative placed two separately reachable sources behind RR node 24031 of capacity one. Independent deletion disconnected both. The restored edge and coordinated binding completed the positive controls. The saturated N8 fixture reproduced its seven remote outputs, four accessible wide producers and two remote-sink rescues. [Candidate and flow results](logs/phase12-replay/metrics.log) · [Cut replay](logs/phase12-replay/cut.log) · [N8 replay](logs/phase12-replay/n8-cut.log)

The VTR source pin is 8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07. Its archive build reports revision “unkown”. The baseline build driver verifies the stock ELF SHA-256 5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6 before replacing the legalizer object. GNU 11.4, Python 3.10, PySAT 1.9.dev26, an Intel Xeon Gold 6530 and one VPR worker were used. Each Phase 13 native receipt records the arguments, ELF, physical graph, architecture, constraint and circuit digests. [Environment](logs/toolchain.txt) · [Pinned build recipe](../phase12/source/build.py) · [Input hashes](experiments/inputs.sha256)
