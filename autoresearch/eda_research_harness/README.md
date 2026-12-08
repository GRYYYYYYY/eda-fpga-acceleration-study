# EDA research harness

Run one preregistered candidate against a frozen base in private Git worktrees, collect the raw evidence, and compare paired measurements under independent review. Loop A studies CAD algorithms and architectures. Loop B studies changes to research prompts, planning or evidence collection on fixed research tasks. A run makes one of these treatments observable at a time.

## Try it

From this directory, on Linux with Git and Python 3.10 or later, run the fixture. It creates a new repository containing a synthetic evaluator, two designs and several candidate commits. It exercises all five commands, including recovery after an actual runner process is killed. The optional directory must be new.

```sh
python3 reports/replay_fixture.py --workdir /tmp/eda-replay-001
python3 scripts/validate_result.py faster --root /tmp/eda-replay-001/harness
python3 scripts/summarize_history.py --root /tmp/eda-replay-001/harness
```

Inspect the runnable example manifest at `/tmp/eda-replay-001/faster.json` and the result at `/tmp/eda-replay-001/harness/runs/faster/result.json`. Omitting `--workdir` removes the temporary fixture when the replay exits. The published fixture report records which assertions passed. [Fixture report](reports/FIXTURE_REPORT.md)

## Register an experiment

1. Record one hypothesis in `search/hypothesis_tree.json` under `nodes`. Include an ID, parent or null, loop, owner, mechanism, prediction and falsifier. Keep scientific annotations under `metadata`. The tree can reference a larger project dossier by relative path.
2. Commit a base and candidate in a **scratch checkout**. Register separate candidate IDs in `search/candidate_registry.json` under `candidates`, both with the same hypothesis and base SHA. For the baseline, the candidate SHA equals the base SHA. For the variant, use a descendant commit and name its `editable_paths`. The runner reads the source repository and makes its own clone. It never needs the source checkout to be clean.
3. Register designs or research tasks under `benchmarks` in `evaluation/benchmark_registry.yaml`. Give each a stable ID, family, split and a map of tracked input files to SHA-256. For common architecture, constraints, evaluator and settings, use manifest `fixed_files`. When the architecture itself is the treatment, register the architectural diff on Loop A and freeze the CAD algorithm, workloads and electrical assumptions. Include the design lineage in the family registry to identify related variants. The runner rejects exact duplicate file sets, including renamed copies.
4. Specify one objective vector and the same ordered designs, seeds and command for both sides. Establish baseline noise floors before examining candidates. Complete preflight for tiers 2–4. Store the exact command for a published binary's version and checksum under `versions` if the adapter launches it indirectly. Use the explicit settings and legality checks appropriate to the study. [Experiment schema](schemas/experiment.schema.json) · [Generalization protocol](../../experiments/GENERALIZATION.md)

JSON is used throughout. The evaluation files use JSON syntax, a subset of YAML. The runner uses the Python standard library, including its own validator for the keywords in the four shipped JSON Schemas. `--root` selects a harness data directory with the same schemas, layout and policies. Each run snapshots the selected rows, policies, host, actual CPU affinity and harness script hashes. Current capture format 2 also records executable hashes. The validator can read earlier bundles with version logs alone.

## Adapter contract

`command` and each entry of `versions` are argument arrays executed directly. Each design and seed gets a separate checkout at the candidate commit. The adapter receives these environment variables.

| Variable | Value |
| --- | --- |
| `EDA_BENCHMARK` | Registered design or research-task ID |
| `EDA_SEED` | Integer seed as text |
| `EDA_INPUTS` | JSON map of relative tracked files to SHA-256, including fixed files |
| `EDA_OUTPUT` | Absolute directory for this invocation's measurements and raw artifacts |

The adapter must run the declared tool, pass through the seed and settings, check legality or correctness, and write `EDA_OUTPUT/metrics.json`. A successful packet can be `{"valid":true,"metrics":{"runtime_s":3.7,"wirelength":8109}}`. The metric keys must equal the manifest's objective names. Use a nonzero exit or `valid:false` for an invalid outcome. Preserve the diagnostic and incomplete outputs. For VPR, save the native log, pack/place/route files, model identity, physical dimensions, channel width, routing success and the measurements used for scoring. For a research task, save the adjudicated labels and trace, including calls or tokens when used as objectives. An evaluator can save supplementary counts and null measurements as separate artifacts. Trusted local adapters run with a limited environment and may write temporary files inside their own worktree. Output artifacts must be regular files.

Version probes have a 15-second maximum, further limited by the manifest timeout. Each manifest reserves its selected CPU cores for a serial sequence of cases. The worker applies Linux CPU affinity and thread limits for OpenMP and OpenBLAS. The requested maximum cost is designs × seeds × timeout seconds × cores. It also reports elapsed case time × allocated cores. This measures reserved capacity during completed invocations. Setup, cloning, model billing and RSS need separate records when relevant. An interrupted case can leave an invocation receipt without a completed case record.

## Run, review and recover

```sh
python3 scripts/run_experiment.py baseline.json --digest
python3 scripts/run_experiment.py baseline.json
python3 scripts/run_experiment.py candidate.json
python3 scripts/validate_result.py trial-017
python3 scripts/compare_candidates.py base-017 trial-017 --digest
python3 scripts/compare_candidates.py base-017 trial-017 --review critic.json
python3 scripts/recover_experiment.py trial-017
python3 scripts/summarize_history.py
```

Replace the example filenames and run IDs with the registered pair. Preflight `--digest` hashes the manifest with `review` set to null. The critic supplies `{"reviewer":"critic-2","subject_sha256":"<printed digest>","verdict":"approve","rationale":"<checks, evidence, reservations>"}`. Insert this object in the manifest. The comparison's `--digest` binds both terminal results and the acceptance policy. Use a separate review object for that digest. The critic can also return `revise` or `reject`. Named reviewers are attestations. Organizers assign separate people or independent Codex sessions and preserve their supporting analysis.

`runs/ID/input.json` seals the plan on admission. The private branch is `eda-run/ID` in `runs/ID/repository.git`. The named worktree is retained alongside per-case detached worktrees. Under `evidence/`, each probe and case keeps its invocation, log and receipt. Case directories include unmodified output files. `result.json` records the input digest, every raw artifact digest, per-case measurements, status and cost. A repeated identical manifest revalidates its existing result. Reusing an ID for different inputs fails. Runner exit codes are 0 for success, 1 for a sealed unsuccessful run, and 2 for invalid input, a conflicting operation or an integrity failure. Evidence validation returns 0 for a consistent bundle, including a consistently recorded scientific or technical failure.

The runner lets other scheduled cases finish after an adapter failure. A setup or pinned-input failure can terminate the batch early. All partial cases remain in the evidence directory. For an abandoned run use `recover_experiment.py ID`. It refuses to seal while a runner or invocation monitor holds the lock. After the lock is free, recovery records `interrupted` and reconciles missing terminal and failure events exactly once. Record a new ID for a retry and link the predecessor in the hypothesis history. Decision revisions remain under `decisions/revisions/`. The current decision is `runs/CANDIDATE_RUN/decisions/BASELINE_RUN.json`. Retention preserves branches for all three verdicts.

## Provenance

The original design draws on Karpathy's separation of the mutable experiment from a fixed evaluator and on RRSI's history-conditioned proposals, critic and selection gates. Local inspection covered Karpathy's program, evaluation and README at `228791fb499afffb54b46200aca536f79142f117` and RRSI's scheduling, Git and selection logic at `be50316e1db05914068a973f322770ef08ed7ba1`. Karpathy's README declares MIT and the inspected tree has no standalone license file. RRSI includes the Apache-2.0 text and identifies third-party components with separate licenses. The scripts, policies, role prompts and fixture here are original implementations. [Karpathy revision](https://github.com/karpathy/autoresearch/tree/228791fb499afffb54b46200aca536f79142f117) · [RRSI revision](https://github.com/google-research/rrsi/tree/be50316e1db05914068a973f322770ef08ed7ba1)

[Sequential operator prompts](program.md) · [Scientific rules and decision math](RESEARCH_CONSTITUTION.md) · [Exploration and tier budgets](EXPLORATION_PLAN.md)

## Cheaper-tier admission

For Tier 2 and higher, assign each earlier tier number to its reviewed receipt path in manifest `tier_evidence`. Bind those paths and SHA-256 values in `fixed_files`. One report may cover multiple stages if it records each result separately. The independent reviewer checks the actual scope and pass decision before approving the manifest digest. The runner checks completeness and verifies the files before evaluating any benchmark. The harmless harness fixture supplies labeled mock receipts for this contract.
