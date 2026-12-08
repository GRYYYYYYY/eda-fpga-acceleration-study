# Partial-feedback N8 on naturally mapped logic

C1908, C3540 and dalu were frozen for this comparison. The N8 block has guarded 5ble/6ble modes, separate local and routing outputs, and four top-level input banks. Native complete post-route PBs include both wide and fractured logic. The checker resolves each physical pin's PTC through the N8 RR block type, checks the enabled predecessor arcs, input permutations and truth tables, and joins the final pins to the route. Local-output feedback arcs occurred at both seeds of every circuit. [Physical verification](results/physical.json) · [Guarded PB graph](../phase12/architectures/n8-pb.json.gz)

| Design | Full direct route | Sparse direct, same placement | Sparse plus remote IPIN, same placement | Actual channel-to-remote-IPIN transitions, seeds 1 / 7 |
|---|---:|---:|---:|---:|
| C1908 | 2/2 | 0/2 | 2/2 | 126 / 136 |
| C3540 | 2/2 | 0/2 | 2/2 | 424 / 445 |
| dalu | 2/2 | 0/2 | 2/2 | 341 / 346 |

Fresh remote-IPIN pack/place runs aborted during native placement on all six trials. The fixed-placement intervention reloads the full-direct netlist and coordinates for both sparse graphs. Its six positive routes establish usable alternative sink paths at those positions. They do not establish successful free placement on the remote graph. A failed sparse native route supplies no all-bindings local proof. The saturated controlled N8 refutation and its invalid remote-sink mutation also replayed separately. No N10 hard-rejection rule was applied on N8. [Native runs, including placement failures](results/native) · [Replayed controlled proof](logs/phase12-replay/n8-cut.log)
