# Research constitution

A proposal earns compute by naming a mechanism, a counterexample and the cheapest measurement that distinguishes it from its closest competing explanation. State which findings would justify keeping, parking or reformulating it before opening candidate outcomes. Record failures with the same identity and denominator as successes.

## Controlled interventions

In **Loop A**, the treatment is a CAD algorithm, architecture or a declared co-design change with separate algorithm-only and architecture-only ablations. Freeze the research harness, evaluator, input netlists, base commit and seed schedule. For architectural comparisons match area, switch, capacity and timing assumptions to the extent the study claims equivalence. Surface differences belong in the study record.

In **Loop B**, the treatment is one research-method change, such as a review prompt, search policy or memory rule. Freeze CAD implementations, evaluator, model version, retrieval corpus, task order, adjudication labels, metering and budget. Blind adjudicators to the candidate identity where possible. Compare duplicate proposals, supported decisions, missed failures and measured costs. Reserve distinct tasks for transfer. An improved study process earns a claim about that process.

The runner checks the committed diff against the registered candidate paths and the disjoint Loop A/B path sets in the frozen policy. Use a fresh matched pair when policy, evaluator, instrumentation, model or tool versions change. The human scientific check covers aliasing between tools, hidden helper dependencies and equivalence of physical models.

## Measurement and selection

Every pair has the same hypothesis, unmodified base, benchmark and seed order, fixed input hashes, metric vector, command, version probes and outputs of those probes, executable identities, host and core allocation, tier, policy and noise floors. A missing run, illegal output, nonfinite score, hash mismatch or unmatched cohort blocks an improvement decision. Report failed cases and raw per-design outcomes. For replicated timing include preprocessing costs when comparing end-to-end runtime.

For a positive ratio metric, the gain is (candidate − baseline) / baseline for maximization and its negative for minimization. For a bounded research-task rate the gain is a signed difference in rate points. Take the median of paired seed gains **within each design**, then the median across designs with equal design weight. Costs and quality remain separate objectives. The per-design vectors are published with the aggregate so a harmful tail remains visible. The raw Pareto relation records dominance, equality or a tradeoff using the signs of the aggregate gains. The verdict also accounts for measured noise and practical thresholds.

| Outcome | Evidence rule |
| --- | --- |
| Keep | Tier 3 or 4, at least two distinct registered designs and three paired seeds, at least one gain exceeding its noise floor and meeting its practical floor, every per-design median within the regression guard and independent approval bound to the exact comparison |
| Discard | The base dominates beyond measured noise with at least one meaningful advantage on a qualified cohort, or the independent critic rejects a comparable completed study with a documented reason |
| Reformulate | Incomplete pairing, insufficient replication, missing noise floors, an unreviewed bounded tradeoff, a tail regression, immaterial gains, requested revision or absent approval. Record the next discriminating test or park the branch |

The effective floor is the larger of the practical objective threshold in the policy and the objective's preregistered baseline noise floor. For example, a 5% runtime floor becomes 8% when repeated baseline experiments establish an 8% noise floor. Supply 0 only for a justified deterministic metric. The shipped design regression allowance is 0.02, interpreted as 2% relative for ratio metrics and two percentage points for bounded rates. A reviewer approving a bounded tradeoff must identify the affected metric, the observed cost and the reason for retaining the candidate. Keep leaves an audit record. Promotion to a broader physical or application claim requires evidence in that population, family-level checks, uncertainty and independent reproduction. A single benchmark, structural toy, or route-free proxy supports only a case observation. Increased success on the development tasks warrants heldout testing.

## Independent reviews and memory

The preflight reviewer reads the proposed scope, prior failures, matched base, feasible oracle, frozen split, budget and expected effect. They approve the manifest digest only after tracing the cited source and probing at least one alternative explanation. The post-run critic reads raw evidence for both sides, including negative outcomes, and checks representativeness, unused heldouts, model and tool validity, attribution, noise estimates and metered cost. A different author string alone does not establish procedural independence.

A failed run is a terminal, addressable event. If the failure came from a solver defect, physical infeasibility, bad adapter, stale input or machine interruption, record the distinction and the evidence. Preserve the failed branch, claim boundary and retry rationale. Never use the heldout outcome to revise the same purportedly heldout study. [Acceptance policy](evaluation/acceptance_policy.yaml) · [Project generalization design](../../experiments/GENERALIZATION.md)
