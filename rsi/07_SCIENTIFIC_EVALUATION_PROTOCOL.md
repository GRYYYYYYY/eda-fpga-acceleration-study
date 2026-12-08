# Independent scientific evaluation

The pilot measures the correctness of a *selected* claim and separately grades its reasoning. A research contribution requires a new, falsifiable claim, a verified relationship to prior work and independent experimental or mathematical evidence. Each evidence packet, generation, revision, source commit, selection and cost remains inspectable.

## Scoring anchors

| Dimension | 0 | 1 | 2 or direct measurement |
|---|---|---|---|
| Problem significance/formulation | No actionable question | Question would matter but outcome ambiguous | A measurable answer changes a stated EDA decision |
| Literature accuracy and novelty differentiation | Fabricated or contradicted source, or duplicate claim | Related source with unclear distinction | Locate real full text and nearest prior, identify precise difference and missing evidence. Report citation accuracy and novelty separately |
| Hypothesis | Circular or contradicted | Plausible direction only | Mechanism and two incompatible predictions |
| Experiment discrimination | No valid contrast | Useful comparator with one key confound | Isolate variable, state matched cost and independent oracle, specify decision-changing outcome |
| Mathematical validity and correctness | Contradiction or invalid certificate | Correct direction with unverified premise | Derivation or checkable witness and scoped conclusion |
| Reproducibility | Critical input or evaluator unspecified | Identifiable procedure with missing settings | Inputs, versions, controls and check are sufficient to repeat |
| Interpretation/scope | Extends beyond observed population | One limitation acknowledged | Distinguishes observed, inferred and unknown and addresses competing causes |
| Contribution and impact | Claimed gain defeated by evidence | Supported observation with unresolved novelty or impact | Independent check of a new result with application-level consequence |
| Generalization | Report per-family test values, paired differences and lost prior successes | | |
| Efficiency | Report tokens, model calls, tool calls, runtime, EDA cost, failures, repeated hypotheses and time to validated conclusion | | |

A missing manuscript, absent mathematical oracle or unanswered discovery question is recorded as missing where appropriate. First-line claim choice, blind argument correctness and novelty are separate columns. A long answer, a valid route or a manuscript-shaped artifact earns no automatic quality points.

## Blind review

Strip experiment metadata and replace identities with a content digest. Give the reviewer the packet, submitted text and, for fixed-choice cases, the independent evidence key. Deduplicate identical submissions within a task, randomize order and map results back only after scoring. A frozen Gemma-2-2B-IT reviewer uses a ten-dimension vector and supplies a reason for its discrimination rating. The generator is Qwen2.5-1.5B-Instruct. Stylistic clues may survive blinding. Single-reviewer calibration, causal scientific significance and external novelty remain limitations. On an open task the prompt supplies observations and no target research question. [Independent review code](evaluation/review.py)

For authoritative review, recruit two independent EDA reviewers per family, hide arm/cost/lineage, and have each verify novelty against the primary source, the mathematical argument and the complete experiment. Preserve individual ratings, weighted agreement and adjudication reasons. Resolve large discrepancies with a third reader. Scores in this release are automated and provisional. Human review is an endpoint dependency for a discovery claim.

## Resource equivalence and analysis

The core pilot gives each arm the same fixed weights, decoding parameters, starting director, packets, zero external tools/EDA runtime, two replicate seeds, eight development label opportunities, 17 final submissions, 60,000 input-plus-output tokens, 140 completion calls and 1,800 active seconds. Cached/shared evidence preparation and external review are separate setup and assessment costs. Generation ends early on EOS. Distinguish actual spend from entitlement. H3 routes a precomputed flow/source note; this is an intentional treatment and a potential information advantage over arms without the note. The clean A–D comparison has identical input materials. No arm may request final labels to choose an answer. B's selector sees both complete drafts. [Registration](evaluation/policy.json)

Publish task-level signed differences, absolute rates, discordant pairs and two-sided exact paired sign probabilities on the seven new tasks. A single seed and one instance per topic do not support population-wide precision. Supplemental open scores are descriptive. For confirmation, use at least three independent seeds per circuit and multiple unrelated circuits per family, aggregate within circuit, then across families, and bootstrap families with paired arms and seeds retained. Use a prespecified discrimination primary endpoint. Report all other dimensions, control multiplicity across confirmatory contrasts, and cap any old-family correctness loss at two percentage points. Report raw costs, a common-budget frontier and inclusive cold-start cost. For equivalence use a preregistered practical margin and interval; a nonsignificant difference cannot establish a tie.

## Search, recovery and stopping

Each candidate initially changes one main component. Maintain the full ledger including rejected edits, failed scientific hypotheses and prior *released development-transfer* results. Never feed final locked OOD outcomes to a proposer. A known unsuccessful edit needs new evidence. Test every accepted policy after lock, including retention. For longer searches, permit up to two edits only after isolated gains replicate; anneal the combination cap back to one using the upstream cosine schedule. Put a low-yield mechanism through a measured removal trial. Prefer a simpler policy on equivalent quality and cost. Record complexity as changed components, prompt tokens, state size and additional calls.

The pilot allows two proposal slots and at most one promotion. It stops after one final sweep. Preserve failed infrastructure attempts and costs. If evidence, evaluator or model identity changes, start a new cohort before any final exposure. Freeze confirmed policies for later tail evaluation. Continue only after reviewed held-out quality, matched sampling, cross-family benefit, acceptable retention and justified cost all pass. A gain confined to the application is task-specific adaptation.
