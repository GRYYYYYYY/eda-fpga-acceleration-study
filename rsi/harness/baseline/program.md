# A sequential Codex research round

Run one role per turn or session. Pass relative evidence paths, commit hashes and unresolved questions forward. Keep the independent critic's context limited to the frozen protocol, public sources, raw evidence and review history. The following prompts can be pasted in sequence. Replace the bracketed identifiers with the current records. Start from the last terminal event when resuming.

| Step | Prompt to Codex | Output handed to next role |
| --- | --- | --- |
| 1 | Read agents/research_director.md. For [research question] inspect the tree, candidate registry and failure catalog. Choose one loop, the nearest baseline, a cost ceiling and a stopping condition. | Mandate, frozen counterpart and allowed path set |
| 2 | Read agents/literature_researcher.md. Trace the mechanism to primary sources and actual tool paths. Identify the nearest published experiment and one result that would defeat the novelty claim. | Evidence table with pinned passages, implementation and gaps |
| 3 | Read agents/hypothesis_proposer.md. Compare the mandate with prior failures. Add one schema-valid node, its predicted direction, falsifier, counterfactual and proposed control. | Hypothesis ID and one cheapest discriminator |
| 4 | Read agents/algorithm_planner.md. Formalize the algorithm or search-policy intervention, its complexity, baseline and invariants. Specify objective vector, paired cases and noise calibration. | Executable comparison plan and asymmetric failure modes |
| 5 | Read agents/architecture_researcher.md. Audit the physical assumptions or the frozen physical artifacts for Loop B. Identify an impossible or unsupported case and a negative control. | Constraints, frozen file list and scope of physical claims |
| 6 | Read agents/experiment_engineer.md. Prepare the base and candidate commits in a scratch checkout and register both. Generate the two manifests with matching fixed inputs and settings. Return their preflight digests and estimated costs. | Immutable commits and prereview manifests |
| 7 | In a fresh session read agents/independent_critic.md. Independently inspect each proposed diff, evaluator, pair and heldout split. Return a verdict and rationale bound to each preflight digest. | Independent preflight review or request for revision |
| 8 | As experiment engineer, insert approved reviews, run the admitted manifests, validate every terminal bundle, and compute the paired comparison digest. On interruption, recover and report the terminal status. | Both result paths, raw traces, costs, failures and pair digest |
| 9 | In a fresh critic session inspect the baseline, candidate, raw artifacts, residual confounds and effective floors. Check a representative witness and the worst design. Return the digest-bound post-run review. | Reviewed decision evidence |
| 10 | As director run the comparator with the post-run review. As knowledge curator append the scientific decision, counterexamples and reusable checks with evidence paths. Select a fresh sibling only if the budget and stopping rule allow it. | Decision revision, curated event and next frontier |

For a negative result, carry the failed measurement and its cause into the next round. For a favorable development result, freeze the candidate before opening the heldout study. Treat a request to modify both a CAD change and a research policy as two separate experiments with separate baselines. [CLI examples](README.md) · [Role directory](agents)
