# Pin equivalence and physical binding

| Object | Identity the object preserves | Legal freedom |
|---|---|---|
| Atom output | BLIF net driver, function and sink incidence | Placement at any compatible primitive inside the fixed CLB |
| LUT input | Logical bit in the atom truth table | A permutation with a corresponding rotation of the LUT mask |
| Dual-mode input | A physical input letter carrying one signal | Either child may consume the signal. Both children selecting that letter see the same signal |
| FLE output | Local lane and routing lane selected by concrete muxes | A LUT6 without a resident FF can drive either routing lane with the same function. In dual mode each BLE has its own lane |
| Root O[p] | A direct from lane p mod 2 of FLE floor(p/2) | Changing the driver requires an actual legal reconfiguration behind that pin |
| Clustered net SOURCE | One driver class at a placed site | The two-stage router can select an available class OPIN. The class contains all twenty O pins |
| OPIN | Physical RR node, location, side, capacity and outgoing switches | Remote access requires an actual edge to the other layer |
| Port `instance` | Swaps of subinstances are contemplated | The global router charges unavailable pins in the class. Legalizing an arbitrary physical choice inside a particular cluster requires additional work |

The architecture puts O[0–5] and O[10–15] on cross-layer connections. Ten pairwise directs determine which FLE reaches each physical pin. Pair grouping follows those directs in a fixed packed state. A legal reconfiguration can split old groups, change input rotations or use spare LUTs as relays. A shared SOURCE in the global graph supplies none of those internal arcs. [Locked architecture](benchmarks/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml) · [Release architecture reference](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/doc/src/arch/reference.rst#L952)

The fresh alu4 RR export has 39,485 nodes and 604,859 directed edges. Every one of 127 CLB sites has all twenty SOURCE→OPIN choices, all twenty local OPIN choices and exactly the twelve expected crossing choices. The complete graph contains 12,752 OPIN→CHANY and 11,228 OPIN→CHANX interlayer edges. Every other edge stays on its layer. A signal starting in a CLB and reaching an ordinary remote sink must therefore use a crossing OPIN in this graph. An ideal global constant takes a different native path. The endpoint reader separately identifies those records. [RR audit](results/rr-alu4-stock.json) · [Graph scanner](source/rr_audit.py)

A net can have local and remote sinks. Local feasibility asks for a pin with direct cross-layer capability and a path from the primitive to that pin. Track availability and same-net fanout after the OPIN are full-router questions. The raw RR graph, source XML and two-stage fixup implement three distinct mappings that can be checked separately.
