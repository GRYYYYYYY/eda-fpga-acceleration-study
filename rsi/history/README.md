# Experiment history

| Order | Immutable record | Decision |
|---|---|---|
| 1 | 5419d69, 22 packets and keys | Freeze before inference |
| 2 | e4023ad, budget, endpoints, native controls and seed prompt | Register seven pilot arms |
| 3 | 05279be and preflight.json | Restart once after the completion recorder failed on a server field |
| 4 | runs/pilot-2/<arm>/state.json and frozen.json | Preserve every probe, veto and promotion before final dispatch |
| 5 | 2c729b6, four open packets, ablations and independent rubric | Freeze before supplemental model calls |
| 6 | b7fbe25, four exact-budget cases | Freeze before equal-realized-cost dispatch |
| 7 | reports/selector-audit.json and selector-format-check | Preserve the original scores and support constrained selection for new studies |
| 8 | decisions/RSI_FINAL_DECISION.md | Close this search with decision F |

The setup attempt has its only cost receipt here. The original response was lost at serialization. No candidate or held-out answer was selected from that attempt. Full primary model messages, seeds and raw completions for the successful cohort live in the arm's calls directory.
