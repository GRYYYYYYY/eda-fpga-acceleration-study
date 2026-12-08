# Local resources and crossing semantics

In K6/N10 a CLB input or any FLE exit can drive each of six FLE input wires through local interconnect. In wide mode all six wires feed one LUT6. In narrow mode both LUT5s see the same five wires, in possibly different logical input orders. Two narrow functions fit together only if their combined input set fits. The physical selectors route a LUT result or associated register Q to its lane. A wire-mode LUT can forward a distinct signal onto an available exit. The solver charges that site and its input wire. An occupied computing LUT cannot forward an unrelated value at the same time. These constraints explain why counting programmable output pins overestimates capacity. [Expanded primary PB](architectures/frac/local_fabric_graph.json)

K4/N4 has four separately routable LUT4s, associated FFs and a single driver lane per site. Root outputs are instance-equivalent for native routing. A logical driver class alone does not identify which programmable mux can cross dies. Our secondary positive witnesses lock a concrete PB exit and start a checked RR tree at the corresponding physical OPIN. Any negative secondary result here also violates the scalar count and holds under driver permutation. [Expanded K4 PB](architectures/simple/local_fabric_graph.json)

| Crossing opportunity | Directed inter-layer arc | What must be connected |
|---|---|---|
| Direct source | OPIN → CHANX or CHANY | The computed signal or paid relay reaches an eligible physical source pin. A track tree reaches all actual sinks. |
| Remote-capable sink | CHANX or CHANY → IPIN | A same-die source can reach a track driving the physical sink across layers. Each other sink still needs a branch. |
| Switch-box mediated | CHANX → CHANY or CHANY → CHANX | The source can reach a vertical turn and the receiving track can reach the required IPIN. |
| IO or global net | IO source uses its own node, global nets are flagged in the native route | IO crossing edges are held fixed. An ideal global connection has a separate obligation and does not consume an ordinary CLB data OPIN crossing. |

Local PB pin capacities are one independently selected signal per physical pin. A net can branch, with the same driver on each branch. A physically admissible inter-layer edge alone establishes neither a complete net tree nor whole-chip routability. Local tests jointly charge all trees emerging from one cluster, with the other clusters' sink terminals fixed. Device-wide competition for tracks is tested by the native router. [Physical tree constructor](oracle/paths.cpp) · [Independent endpoint audit](source/audit.py)
