# Physical pin binding in an actual VPR flow

After independent C/D certification, the adapter tested whether the binding can change a native decision. It reads a stock pack and placement, replaces affected CLBs with their checked packed-XML witnesses and updates the native digest chain. The native VPR executable reloads the packed design and placement, checks both, and routes and analyzes at width 300. To require the router to honor a physical binding, the adapter expands the output DRIVER class into singleton classes using `equivalent="none"` on both declarations of CLB.O. The pin locations, local fabric, Fc and switch delays stay the same. This is a router representation control distinct from the mask-only local C/D comparison. The experiments use stock VPR and an offline adapter. [Adapter](source/integrate.py) · [Flow receipts and artifacts](results/integration)

| Fixed placement, flow | Repacked CLBs | Native routing | CPD ns | WL | Distinct crossing edges | Peak channel use |
|---|---:|---|---:|---:|---:|---:|
| C880 s1, stock sparse classes | 0 | success | 2.93834 | 1069 | 20 | .088 |
| C880 s1, original pins locked, sparse | 0 | failure | — | — | — | — |
| C880 s1, fast pin-aware repair, sparse pins locked | 1 | success | 3.07324 | 1099 | 21 | .098 |
| C880 s1, oracle witness, sparse pins locked | 1 | success | 3.07324 | 1126 | 22 | .110 |
| C880 s1, full access, original pins locked | 0 | success | 3.07324 | 1061 | 22 | .092 |
| alu4 s7, stock sparse classes | 0 | success | 3.08660 | 8910 | 301 | .180 |
| alu4 s7, original pins locked, sparse | 0 | failure | — | — | — | — |
| alu4 s7, oracle, sparse | — | fixed assignment rejected by proof | — | — | — | — |
| alu4 s7, full access, original pins locked | 0 | success | 3.41560 | 9400 | 299 | .190 |
| apex4 s1, stock sparse classes | 0 | success | 3.15688 | 13344 | 468 | .300 |
| apex4 s1, original pins locked, sparse | 0 | failure | — | — | — | — |
| apex4 s1, oracle witness, sparse pins locked | 77 | success | 3.77496 | 14318 | 455 | .320 |
| apex4 s1, full access, original pins locked | 0 | success | 3.59251 | 13017 | 446 | .280 |
| apex4 s7, stock sparse classes | 0 | success | 3.23533 | 13680 | 466 | .300 |
| apex4 s7, oracle, sparse | — | fixed assignment rejected by proof | — | — | — | — |
| apex4 s7, full access, original pins locked | 0 | success | 3.68781 | 13371 | 446 | .290 |

The native control with full access and shared output class is also recorded for all four placements. The fast method preserves legal slot permutations, then tries a bounded intact-group local routing search. It repaired C880 and stopped at apex4 seed 1 without a witness. The more complete search repaired all 77 affected apex4 CLBs. The XML for that repair was independently re-read before native routing. Joining its final route trees with post-route local arcs found zero wrong source pins, zero wrong receiving pins and zero failed cluster checks. Stock apex4 seed 1 had 570 source-pin disagreements on the same placement. [Final pin checks](results/physical-route-check.json) · [Native and rejected attempts, runtime and congestion](results/integration.csv)

Two actual compiler decisions change under physical binding. First, an oracle-guided importer must reject alu4 seed 7 and apex4 seed 7 even though the permissive native router accepts both. Second, allowing local repair changes strict native routing failure to a checked completed route on C880 and apex4 seed 1. The two apex4 seeds give different admissible fixed assignments with identical pack membership. Counts alone would admit both. Wall times in the receipts include the route-and-analysis invocation. Precomputed witness generation has its own cost and is excluded from those times. No search was inserted into each candidate trial of the production packer. These experiments demonstrate significance for legality and routing decisions, with no claim of a timing improvement or measured silicon speedup.

## Holding every existing RR edge fixed

Changing only the XML access declarations isolated the local predicate, but regenerated device RR graphs also changed track selection. On alu4 the generated graphs had the same 39,485 nodes, yet 14,744 same-layer edge triples were unique to each graph. Consequently the QoR differences above also include regenerated track connectivity. [Edge-by-edge comparison](results/mask-edge-diff.json)

A second native experiment used singleton output classes in both arms, the same pack and placement, and the entire sparse RR graph as the base. The full control appended only CLB OPIN→remote-channel edges for O[6–9] and O[16–19]. Every old edge, node, switch table, channel and grid entry was preserved. An independent reader rebuilt the graph bytes from the base and the added-edge list, checked the hashes and the cross-layer source pins at every CLB site, and joined the final packed arcs to the physical route.

| Seed-7 design | Preserved edges | Added crossing edges | Sparse read-RR route | Full read-RR route | Checked source / input pins | CPD ns / WL |
|---|---:|---:|---|---|---|---|
| alu4 | 604,859 | 6,096 | Failed | Passed | 522 / 2,389, all consistent | 3.31683 / 9,208 |
| apex4 | 483,250 | 4,704 | Failed | Passed | 592 / 2,447, all consistent | 3.68781 / 13,248 |

The two native failures concern the original binding. The stronger conclusion after unrestricted local repacking comes from the C certificates. The successful edge-only controls establish that these full-access witnesses can also be realized in complete physical-pin-locked routes while retaining every pre-existing connection. [Native RR inputs, deltas, routes and receipts](results/paired-rr) · [Independent endpoint and graph checks](results/paired-rr-verification.json)
