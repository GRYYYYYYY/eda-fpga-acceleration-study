# Fixed-cluster physical realizability

An instance fixes a cluster's atom multiset and functions, external source nets, tile and layer, native root inputs, and the receiving physical IPINs of its ordinary output nets. The input BLIF and the architecture must match the packed netlist IDs. For the observed cohorts the other clusters' receiving pin choices come from one successful full-access native route. REALIZABLE asks whether there is a legal implementation of those atoms and jointly capacity-respecting source trees to those endpoints on the supplied graph. A local UNSAT survives relaxing endpoint choices when its certificate uses only a necessary source-side bound. Positive local witnesses can compete for tracks when combined across clusters. [Instance extraction](oracle/domain.py) · [Native flow comparison](10_NATIVE_VPR_INTEGRATION.md)

| Variable or restriction | Evidence required |
|---|---|
| Atom placement and PB modes | Assign each immutable LUT or supported FF to exactly one active primitive. All ancestors select compatible modes. |
| Boolean function | Select an input permutation, route every connected BLIF input, and reproduce the truth table at every physical input word. |
| Local selectors | One selected predecessor per used pin, in the active mode. A shared input carries a single signal. Every selected chain reaches its actual driver. |
| Feedback and forwarding | An existing signal can drive reachable local inputs. An additional exported copy through a wire-mode LUT consumes a compatible unused physical lane. |
| Output binding | Each exported signal is sourced at an actual OPIN routed from its PB driver. Source-only arms require each far net to use an eligible exit. |
| External path | From the physical source build a connected tree to all required terminals, respecting edge direction, track capacity and signal identity. |
| Registered case | Follow D, Q and the shared clock, retain rising edge and initial state. Unqualified sequential repacking has explicit incomplete status. |

The solver interface takes guarded pins and arcs, site modes, templates, device edges and logical obligations. A fabric adapter qualifies complete input and feedback reachability, maps LUT primitive inputs to slot wires and identifies active per-mode exits. A different input network, multiple internal output alternatives, a dedicated carry or a hard primitive needs a new adapter or a graph solver. Rejection of an unsupported shape cannot prove infeasibility. The reference Phase 10 implementation stays separate.

For single crossing mode, homogeneous site classes and unrestricted feedback there is an exact site-partition reduction. Otherwise mode selection, pairability, physical lane assignment, local paths and external routing are coupled. Matching computes one projection or subproblem. The general formulation is joint constrained packing, binding and routing. Arbitrary whole-device multicommodity routing is outside this local decision procedure. [Solver](oracle/solver.py) · [Partition derivation and verifier](oracle/partition.py)
