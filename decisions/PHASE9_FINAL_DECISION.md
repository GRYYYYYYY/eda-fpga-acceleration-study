# Phase 9 investment decision · 8 December 2026

**Select one next-stage question: does grouping cross-die output pins by their physical logic owner still constrain legal packing and die assignment after local repacking?** Build a checked local reference and a local-only control before investing in a placement algorithm or changing a fabric. The observed disagreement is reproducible on one of two development circuits. The stock router completes all cases. This combination makes the abstraction boundary the immediate research question.

| Decision | Recommendation | Strength of current evidence |
|---|---|---|
| A · Algorithm | Verify binding feasibility for a candidate die assignment under legal fracture, controls, feedback and admissible pin swaps | Exact result for a restricted matching model, native exposure on alu4, zero primary exposure on C880. A sound hard filter for general circuits remains unproved |
| B · Architecture | Investigate which FLEs own a fixed budget of cross-layer output access | Two equal-count masks admit mutually exclusive demand patterns. Only the stock mask has native routed measurements. An architecture change waits for a positive realization test |
| C · 3D IC transfer | Transfer hybrid-bond terminal assignment to simultaneous binding of packed outputs onto prewired directed interfaces | Geometry, die balance and shared terminal capacity remain relevant. Programmable pins carry direction, internal mode/ownership and switch reachability constraints. Pin assignment can force changing the cluster itself |
| D · Hardware acceleration | **NONE demonstrated** | No experiment measures a hardware advantage over a complete CPU flow. The ten-slot relaxation already has a cheap CPU oracle |
| E · Overall | Study the packer-to-router pin-equivalence contract under sparse cross-die access | A falsifiable next experiment can distinguish a real device constraint from a model relaxation or an ordinary local binding issue |
| Systems alternative | Optional per-flow hard NoC or fabric binding | Existing VPR places fixed logical routers. Comparable adapters, buffering costs, functional semantics and traffic validation are prerequisites. Park C1 |

## Evidence that changed the decision

The VTR limited-OPIN tile has ten pairs of outputs and twelve direct cross-layer access pins. Compare giving both pins to six FLEs with giving both to two FLEs and one to eight FLEs. Of 66 unordered demand patterns, the scalar budget admitted 46. Stock grouped ownership admitted 28, spread ownership 30. Ten were feasible only under stock and twelve only under spread. An independent slot search recovered every classification. These counts describe the space of integer demand patterns; real designs do not sample that space uniformly. [Raw matching results](../experiments/tier1/matching_result.json) · [Independent run](../experiments/tier1/INDEPENDENT_CHECK.md)

| Native VPR 9 release study | C880, seed 1 / 7 | alu4, seed 1 / 7 |
|---|---:|---:|
| Valid CLBs in each mapping | 13 / 13 | 104 / 104 |
| CLBs with remote demand | 2 / 2 | 76 / 81 |
| Distinct remotely demanded CLB-driven nets | 4 / 4 | 214 / 248 |
| Scalar-pass, intact-group-fail CLBs with stock mask | 0 / 0 | **7 / 5** |
| Same projected test with hypothetical spread mask | 0 / 0 | 0 / 1 |
| Stock routed CPD (ns) | 2.93834 / 2.73810 | 3.00544 / 3.08660 |
| Stock routed wirelength (VPR units) | 1069 / 1120 | 8727 / 8910 |

All eight stock pack/place/route/analysis cases succeeded at channel width 300. The C880 seed-1 repeat reproduced the native pack, place and route byte for byte. The two target pin-utilization settings gave identical artifacts within each circuit and seed. Treat the eight runs as four distinct mappings on two designs. Reported CPD describes a fixed CAD model; this experiment supplies no CPD, power or area gain for the spread fabric. Ten alu4 CLBs were initially excluded by the packed-netlist reader on wire-mode LUT arcs. An instrumentation correction recovered all 104 from the original files and revised the seed-7 stock count from four to five. [Native case records](../experiments/egress/audit/cases.csv) · [Repetition check](../experiments/egress/audit/repeat.json) · [Revision history](../experiments/egress/audit/history.jsonl)

The independent endpoint and binding reconstruction adds a counterexample to a stack-specific interpretation. For C880 seed 1, even among the 11 CLBs with zero remote demand, six had a split or merge of output pairs inconsistent with a single permutation of intact FLEs. For alu4 seed 1, that occurred in 16 of 28 zero-remote-demand CLBs. The remote-demand projection and preservation of an already chosen routed pin are different tests. A changed pin index alone proves neither a broken CAD result nor a physical failure. Local repacking or alternative legal output choices could satisfy the configuration. [Independent endpoint counts](../experiments/binding/evidence/cases.csv) · [Binding witnesses by scope](../experiments/binding/evidence/scopes.csv) · [Preregistered secondary test](../experiments/BINDING_DIAGNOSTIC.md)

The competing branches have explicit reasons to wait. Ordinary endpoint placement overlaps stock NoC capability. Prior work already explores post-pack die assignment, partial inter-die pin access and light packing. No calibrated stack, activity traces and temperature-dependent timing library qualify a thermal claim here. The routing-repair and source-indexed mapping results remain historical baselines. The recommendation is a research investment, with independent-design replication and physical realization as its exit tests. [Critic dispositions](../hypotheses/INDEPENDENT_REVIEW.md) · [Next experiment and stopping rules](NEXT_EXPERIMENTS.md) · [Historical portfolio](../00_EXISTING_RESEARCH_PORTFOLIO.md)

An independent post-run review approved this single pilot and tightened the causal test. Attribute a failure to sparse access only when a verifier rejects that access after legal regrouping and verifies full access on the same instance. [Independent evaluation](INDEPENDENT_EVALUATION.md)
