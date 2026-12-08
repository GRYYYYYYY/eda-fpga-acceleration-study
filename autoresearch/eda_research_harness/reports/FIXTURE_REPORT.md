# Scratch Git fixture verification

The 2026-12-08 replay passed all 24 named checks on Linux with Python 3.10.12 and Git 2.34.1. The fixture generated two distinct synthetic designs, a frozen evaluator, a historical branch, a dirty source checkout and separate algorithm and research-harness variants. All measurements in this report are fixture data.

## Reproduce

From the harness root, run the following command. Supply a new directory to inspect the manifests, private Git clones, evidence and event ledgers afterward.

```sh
python3 -B reports/replay_fixture.py --workdir /tmp/eda-replay-new
python3 -B scripts/validate_result.py faster --root /tmp/eda-replay-new/harness
python3 -B scripts/summarize_history.py --root /tmp/eda-replay-new/harness
```

The audited replay used `/tmp/phase9-eda-harness-audit-01`. Absolute paths, Git commit times and measured wall times are captured, so each new replay produces its own hashes. The controlled gain, case counts, statuses and checked outcomes are reproducible. [Replay source](replay_fixture.py)

## Outcomes

| Exercised path | Observed result |
| --- | --- |
| Successful Loop A pair | Six valid cases per side, spanning two designs and seeds 1, 3 and 7. The synthetic runtime objective improved by 10% on each design. Without a post-run review the verdict was reformulate. Independent approval produced keep. |
| Baseline dominance | A synthetic 6% runtime regression yielded discard. |
| Narrow or unmatched evidence | A single-design study yielded reformulate. Changing the cohort prevented comparison. A 12% preregistered noise floor blocked the nominal 10% improvement. |
| Loop B tradeoff | Accuracy rose from 0.80 to 0.95 while model tokens rose from 100 to 110. The 10% cost regression exceeded the design guard and the decision was reformulate. |
| Gates | Self-review, missing Tier 2 preflight, an oversized timeout and a development design submitted to Tier 4 were refused. A commit touching both registered surfaces failed scope verification. |
| Adapter failure | Exit code 7 was captured on both scheduled cases. A zero ratio metric and a wall timeout each produced a failed run with evidence. |
| Actual killed controller | The test sent SIGKILL after the adapter logged its start. The surviving monitor kept the run lock. Once it finished, recovery preserved partial evidence and sealed the run as interrupted. |
| Idempotence and tamper detection | Duplicate run and recovery calls produced one terminal event. Deleting one simulated failure-ledger publication and recovering twice repaired exactly one row. Modifying a raw witness triggered a hash failure. Rebinding a run ID was rejected. |
| Git isolation | The source ref list, its historical branch, worktree list, untracked notes and uncommitted file contents survived the run. The candidate branch was present in the run-owned clone, with fresh worktrees for each case. |

The final ledger contained 14 terminal experiment events for nine successful, four failed and one interrupted run. The failure catalog held five generated events and one pre-existing fixture observation. Current comparison decisions comprised one keep, one discard and four reformulate verdicts. The history summary reported zero missing results, zero missing run events and zero unfinished runs. Completed case journals accounted for 6.849118 allocated core-seconds, including failed invocations with receipts.

## Evidence identities for the audited faster candidate

| Item | Value |
| --- | --- |
| Private candidate branch | `eda-run/faster` |
| Base commit | `3aaf2926b51a72089eeed9e939089f54a579c0b1` |
| Candidate commit | `1e958660d94a87f3d15543ea6a337e969d6c6015` |
| Frozen input SHA-256 | `2de2e3580560d99032ba2221578b3f4d6971a6ac5b2d9ef6e2db6b89c5e0ddde` |
| Case 0 raw metrics file SHA-256 | `647c2ba1181e82f5647846ff21ccb821bcdad7c7429820f01088e346ba56eae9` |
| Terminal result canonical SHA-256 | `0b46fd7cb7fbd591a231b7051ba88d1f4db27587b35a7479da1dcba1d285ff97` |
| Paired post-review subject SHA-256 | `39058369de9a9e70b02eedc0fc182ef1062a5ac18c8b165a99e1bc4f371f2295` |

The test evaluates harness behavior. Native design exposure, routed QoR and cross-family transfer require their own study records.

A second integration replay exercised the released comparator and tier-evidence checks. The ledger again reconciled all 14 runs. [Integration replay log](integration-replay.log)
