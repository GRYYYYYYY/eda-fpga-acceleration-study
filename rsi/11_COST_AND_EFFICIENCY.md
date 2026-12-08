# Inclusive inference and EDA cost

| Core arm | Completions | Actual input + output tokens | Active request seconds | Outputs reaching length limit |
|---|---:|---:|---:|---:|
| A | 25 | 11,477 | 202.24 | 5 |
| B | 59 | 25,927 | 436.15 | 40 |
| C | 26 | 14,001 | 220.84 | 7 |
| D | 29 | 13,930 | 218.79 | 7 |
| H1 | 59 | 28,909 | 449.19 | 40 |
| H2 | 76 | 38,388 | 667.22 | 49 |
| H3 | 25 | 14,210 | 211.15 | 5 |

All seven arms received the same resource ceilings and eight development plus 17 final label opportunities. The natural-length arms consumed different resources. H2 also had a larger per-case generation cap than A because it expands a selected node. Model input and output counts include sampling, probes, critique and selection. The local scheduling interval includes concurrent workers, queueing, tokenization and inference. Active time excludes idle time between phases and is unsuitable for a precise latency ranking. No candidate could call external tools or run EDA during these packet trials.

## Exact realized budget

Four additional sealed cases used a common total of **12,000 actual model tokens per arm**, inclusive of its original training/calibration cost. A single trajectory competes with independent sampling, unregularized evolution and regularized evolution. Variable scratch space funds the differing search overhead; each sampled token is charged again when read for selection. Tool/EDA allowance and use were zero. Each schedule had the same eight development label opportunities and four terminal label opportunities. No method received intermediate final-task feedback. [Protocol](evaluation/exact-registration.md) · [Raw receipts](runs/exact-1)

| Arm | First-use training tokens | Total input | Total generated | Calls incl. training | Active seconds | Correct / 4 |
|---|---:|---:|---:|---:|---:|---:|
| A | 3,477 | 7,757 | 4,243 | 16 | 243.81 | 2 |
| B | 3,477 | 8,370 | 3,630 | 20 | 206.25 | 1 |
| C | 4,569 | 8,360 | 3,640 | 17 | 208.03 | 4 |
| D | 5,930 | 8,829 | 3,171 | 20 | 190.41 | 2 |

A solved X1 and X3; D solved X2 and X3. The same total accuracy masks a win and a loss. C solved all four. B selected A for all four and solved X2. For C−D the two discordant pairs favor C, giving two-sided exact p=0.5. One target resembles the RCX development case. Fixed-length scratch material can become repetitive, and equal token totals leave different input/output mixes. These are exact *token*-matched observations under equal runtime allowances, without an assumption of equal FLOPs or energy.

## Costs outside an individual arm

The Phase 9 fixture reports 4.986354 observed case core-seconds; it is a separate infrastructure test. Two complete single-worker VPR controls took 1.316 s and 1.291 s. Their wirelengths were 5,286 and 5,071 and CPDs 7.74027 and 7.75919 ns. They illustrate seed sensitivity and supply a frozen observation; they measure no harness-generated algorithmic speedup. A failed initial instrumentation call consumed 329 input and 89 output tokens before a missing JSON field stopped capture. It is charged to setup. Reviewer inference is reported separately and never reaches a proposer. The exact-cost arm totals reuse their recorded training receipts for first-deployment comparisons; cross-study invoice totals must count those original calls only once. [Failure receipt](history/preflight.json) · [Detailed costs](reports/cost.csv) · [Reviewer totals](reports/summary.json)

One of D's two proposed edits repeated a previous rejection. H1 discarded 17 candidate revisions. Both vetoed and merely unselected work consumed tokens. None of the trials produced an independently validated new scientific conclusion. Time-to-discovery is censored at the stop budget. Cloud cost, joules and human hours were not metered.

The blind reviewer used 68,155 tokens on 129 distinct core submissions and 16,602 on 32 distinct open submissions. Six calibration controls cost 2,503 further tokens. The repaired selector format check used 67. Literature retrieval, compilation, weight downloads and investigator time were outside the metered policy trials. The blinded core and open rationales failed a minimal three-word format check on 68/119 and 17/32 final submissions, respectively. These are format diagnostics rather than semantic quality measurements.
