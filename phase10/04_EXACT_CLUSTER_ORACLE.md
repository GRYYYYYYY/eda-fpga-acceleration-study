# Exact local realizability

For cluster C, fix the BLIF atoms A, their functions F, sink incidence, driver and sink dies, the physical tile type, and the location. Let B contain every BLE site in every allowed FLE mode. P contains physical root O pins, E contains distinct exported signals, X contains the directed, mode-guarded intra-CLB mux arcs, and S is the direct cross-layer access mask. An ordinary signal is remote if any external sink is on the other die. An ideal VPR global has no routed crossing obligation. The instance key includes the circuit, pack and placement hashes, cluster name and mask.

**REALIZABLE(C,S)** holds iff there exist a placement M of *all* atoms, a consistent hierarchy of modes, a choice of local routing arcs, and a binding Q of ordinary exported signals to physical OPINs satisfying the following constraints.

1. Place each atom once at a compatible primitive. Select one mode per active parent. A fractured FLE exposes two LUT5 sites on shared inputs A–E. The wide mode exposes one LUT6 on A–F. The BLIF cover is fixed. Rotate all used input pins bijectively and implement the correspondingly permuted INIT.
2. A resident FF uses its native D, Q and clock arcs and preserves edge and initial state. A shared clock pin carries one net. Selectors on D, on input C and on local/routing outputs have their XML fan-ins. No supplementary sequential state is introduced to transport a combinational net.
3. Give a used physical input bit or local mux output one driver and one signal. Fanout of the same signal is legal. Each root bank has ten bits. The six input-letter muxes have different allowed banks and feedback sources. Local reentry consumes both a driven root output and an input bit, following VPR's external reentry node. The secondary device route must realize that connection.
4. A vacant LUT can select an input as an identity wire. It cannot compute an unrelated truth table at the same time. Trace each sink to the right BLIF source through enabled arcs. A cycle of equal labels without a driver is invalid. The two routing outputs of an active wide BLE can carry two distinct signals when both the LUT and FF are present.
5. Bind each external net to its real root pin. Charge pin capacity, enforce the ten direct FLE-to-root connections, and require Q(e) in S for each ordinary remote obligation. Local outputs may use all twenty pins. Preserve internally consumed signals even when they have no remote sinks.

The boundary allows the cluster to change which input bank bits it uses. It preserves the circuit, cluster membership and die obligations. It does not freeze a global routing tree or an old pin permutation. General device routing and timing are measured separately.

## Implemented decision procedure

The main cohort contains entirely combinational CLBs. The specialized SAT model chooses atom sites, wide/dual modes, cell signals, six shared input letters, bank occupancy, local feedback, wire-mode relays and output exits. A candidate with cyclic wire labels receives a no-good confined to that net's assignment. Rooted paths are expanded into every actual mux and direct before acceptance. Every solution allows internal-only drivers to reenter via a charged OPIN. The no-relay pass provides a fast witness search. A failed pass proceeds to the model with relays. [Finite-domain model](oracle/search.py)

The explicit-pin model covers the LUT and rising-edge FF primitives of the locked CLB. It expands both FLE modes and the generated wire/compute LUT modes, guards each edge by its parent selections, allows one predecessor per used destination, and enforces atom data, control and pin rotations. It can constrain an individual output to the OPIN observed in a route file. The registered fixture exercises a native wide LUT plus FF. Unsupported control models return an incomplete-model result at the public interface. Hard blocks, alternative local fabrics, retiming, resynthesis and relays through other clusters lie outside this CLB problem. [Pin-graph solver](oracle/pin_graph.py) · [CLI](oracle/realize.py)

For a pure LUT cluster every nonempty local cell output in a legal implementation is either the assigned atom's output or a selected wire-mode input. Each FLE input is supplied by one of the listed banks or by an allowed FLE feedback lane. These cases exhaust the XML paths when FFs are absent. Under the paired masks, choosing the even exit of a wide LUT is a symmetry for existential access. Counting individual OPIN assignments and replaying actual OPINs enable both wide-mode choices. The exact decision couples packing, binding and routing. The grouped matching test alone omits wire relays as well as mode and routing constraints.

## Refuting every legal local repacking

For the stock mask, let U be the subset of atoms placed in the four FLEs with inaccessible outputs. In any legal solution every remote driver in U must appear again at an accessible FLE. A combinational relay there consumes a LUT wire site. Grant it **any** input path carrying the required signal, regardless of feedback and bank connectivity. Every other atom outside U still needs its own computing site. Each side can place one item in a wide FLE or two in a dual FLE when the union of their required inputs fits five. A relay's required set is the single forwarded signal. The resulting problem is easier than physical routing, so exhausting it without a fit proves physical infeasibility. A fit returns control to witness search.

The generator enumerates U and computes a minimum FLE cover by memoized pairing. The independent checker builds the subsets reachable with four inaccessible sites, appending singleton or compatible dual occupants, then searches the accessible sites afresh. Both include possible relays even when the packer used none. No primary UNSAT decision depends on SAT solver exhaustion, ordering, wall time, or a hypothetical fixed grouping. [Cut generator](oracle/cut.py) · [Independent refutation](oracle/replay.py) · [Certificates](proofs)

## Experimental conditions and status

| Condition | Additional restriction |
|---|---|
| A | Keep the original packed internal arcs, LUT locations, inputs and physical packed output indices. Failures have an offending pin certificate. The original routed indices are inspected separately. |
| B, fixed molecules | Every packed molecule in these combinational CLBs is a singleton. Preserving its atom membership leaves the same domain as C. |
| B, intact FLE diagnostic | Additionally preserve co-residence, mode, and the distinctness of originally occupied FLEs. Permit input rerouting, legal lane permutation and use of vacant relays. This distinguishes mere slot moves from re-fracturing. |
| C | Grant every legal local repacking under stock sparse access. |
| D | Use C with all twenty root O pins accessible. The original pack supplies a candidate that undergoes the independent physical and truth-table check. |

A reported SAT row has a serialized witness, or an explicit reference to another witness for the same case and cluster. An UNSAT row has a separately replayable cut, a fixed-binding violation or a checked proof. UNKNOWN means no checked conclusion. TIMEOUT retains the search statistics. INCOMPLETE MODEL flags an unsupported primitive or contract. Counting projections is a separate task with separate deadlines.
