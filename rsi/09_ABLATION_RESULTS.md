# Which mechanisms contributed?

Eight open-response treatments faced identical core observations in four situations. A, C and D used the locked pilot policies; B sampled two plans. The four component variants changed one part of the baseline notes prompt or retrieval procedure. Each allowed at most 18,000 tokens, 12 completions and 900 active seconds. There was one sampled submission per treatment per case. Warm deployment costs appear below; cold-start C and D additionally incur their original outer search.

| Treatment | O1 waveform | O2 congestion | O3 seed effect | O4 literature | Actual deployment tokens |
|---|---:|---:|---:|---:|---:|
| A | 1 | 2 | 2 | 1 | 4,201 |
| B | 2 | — | 2 | — | 5,681 |
| C | 1 | 0 | — | 1 | 4,958 |
| D | 1 | 2 | 2 | 1 | 4,201 |
| Failure-memory instruction | 2 | 1 | — | 0 | 4,449 |
| Counterexample instruction | — | 2 | 1 | 1 | 4,406 |
| Literature workflow | 2 | — | — | — | 4,507 |
| EDA skill | 1 | 1 | — | 1 | 4,362 |

Cells give the independent model’s provisional experiment-discrimination ratings on a 0–2 scale. A dash is missing. The complete dimension vector, denominator and review reason are retained. The calibrated reviewer assigned **the same correctness rating to the strong and contradicted answer in all three control pairs**. It ranked the strong discriminator above the weak one for only one of three pairs. Some reasons are repeated digits. No component is selected on the strength of these ratings. [Calibration](reports/reviewer-calibration.json) · [Blinded submissions for independent adjudication](reports/blind-open-review.jsonl)

- **Memory.** The O1 memory answer proposes a receiver-state sweep. Its usefulness requires a prediction that separates state dependence from simple window width. The memory instruction carries a prior failure about summary checks and owners. Its effect on repeated *semantic* failures across long research histories is unmeasured.
- **Critic.** On O2 the answer considered a stressed-versus-unstressed difference even though only stressed timing was supplied. A control for label generation and a separate critic-removal trial on an actually qualifying edit are still needed.
- **Full text.** Only O4 triggered retrieval from both full papers. The output proposed an artifact-retention intervention and a discovery endpoint, but lacked a validated novelty judgment. The arm cannot establish full-text search recall across EDA literature.
- **EDA skill.** On O3 the output described runs with the same seed and hypothesized executable variation, contradicting the two different seeds on the same binary. A domain-specific instruction can introduce a new factual error.
- **Tree and sequential planning.** H1 retained the first draft for 17/17 tasks. H2 expanded its selected branch and scored 1/7 on new topics. The selection-format defect and longer prompt exposure prevent causal attribution to tree search. B's best-of-two oracle bound was 3/7 on those same tasks because both draws chose the same letter on each task. New runs now constrain managers to an integer selection; the release supports replay of the original behavior.
- **Regularization.** D vs C tests a package of proposal and selection restrictions. There is no accepted D edit to remove. The upstream selector replay distinguishes a cost-sensitive tie decision from C’s unregularized tie acceptance. The pilot cannot estimate separate annealing, structural pruning and long-history effects.
- **Combination.** No mechanism achieved replicated independent gains, leaving H5 ineligible. [Component gate](harness/combined/eligibility.json)

Q1–Q8 thus have measured proxies or recorded missing endpoints. Neither the visible one-case EDA improvement nor one promising proposed experiment justifies a new architecture or harness-generalization claim.
