# Phase 14 · Realizability-aware die assignment and online packing

**The benefit of output-pressure-aware assignment depends on what the packer can legally do with a stranded signal.** On sparse N10, adding owner pressure to a timing-driven multilevel partitioner improved complete native compilation from 5/22 to 15/22 with FLE permutation. When both comparators received native local forwarding, both completed 20/22. The two failures were the same oversized design at two seeds. On N8, all five tested assignments completed 8/8 with native forwarding. [Final decision and 13 research answers](decisions/PHASE14_FINAL_DECISION.md)

| Question | Evidence |
|---|---|
| What reproduced and what does the pressure estimate measure? | [Parent replay](00_PHASE13_REPRODUCTION.md) · [Historical objective](01_PHASE13_OUTPUT_PRESSURE_RECONSTRUCTION.md) · [Guarded model](02_GENERALIZED_OUTPUT_PRESSURE_MODEL.md) · [Optimization](03_MATHEMATICAL_FORMULATION.md) |
| Is the gain independent of timing or balance? | [Baselines](04_TIMING_DRIVEN_PARTITIONING_BASELINES.md) · [Fair comparison and atom-balance control](05_FAIR_PARTITIONING_COMPARISON.md) · [Paired results](results/paired.md) |
| Does the native packer produce physical forwarding paths? | [Algorithm](06_ONLINE_FORWARDING_ALGORITHM.md) · [Transaction](07_NATIVE_PACKER_INTEGRATION.md) · [Fixed-contract results](08_ONLINE_PACKING_RESULTS.md) |
| Where does the result transfer? | [N8](09_N8_GENERALIZATION.md) · [Frozen holdouts](10_BENCHMARK_GENERALIZATION.md) · [Success-aware QoR](11_MULTI_OBJECTIVE_RESULTS.md) · [Primitive scope](12_PRIMITIVE_GENERALIZATION.md) |
| What can be claimed? | [Technology cost](13_TECHNOLOGY_COST_ASSESSMENT.md) · [Related work](14_RELATED_WORK_AND_NOVELTY.md) · [Contribution](decisions/RESEARCH_CONTRIBUTION.md) · [Paper scope](decisions/PAPER_READINESS_ASSESSMENT.md) · [Next experiments](decisions/NEXT_EXPERIMENTS.md) |

### Experiment records

The 929 trial records include 889 native invocations and 40 downstream arms whose reference packing failed. This includes tuning, repeated controls, pack-only references and route-only diagnostics. Exactly 530 successful implementations passed independent PB/RR checks. Design-level comparisons use their own paired denominators. [Design–seed CSV](results/design-seed.csv) · [All counters and stage measurements](results/trials.json.gz) · [Native artifacts and failed logs](results/native) · [Witnesses and validation](proofs)

The architecture exports identify native PB and RR inputs. The original XMLs and RR graphs remain at their historical paths, locked by the manifest. Every native receipt includes argv, policy, binary, circuit, graph and contract hashes, return status, memory, wall time and per-file content hashes. Packed netlists, placement, routes, post-fixup netlists, candidate streams and timing reports are gzip-compressed. Physical truth, pin identities, directed switches and resource capacities are checked from published outputs. [Input hashes](experiments/inputs.sha256) · [Architecture exports](architectures) · [Contracts and search histories](partitioning/assignments) · [Source changes](source/native.patch)

### Clean-clone reproduction

Use the pinned VTR 9 Phase 9 build tree with its original CMake flags and release libraries, GCC 11.4, Linux, Python 3.10 and python-sat 1.9.dev26. The tree contains `src/` and `build/`. The driver verifies the stock ELF, rebuilds both modified native executables, decompresses fresh RR files, runs the experiments in a new external directory, and compares deterministic outputs. The complete replay requires the frozen VTR build artifact. The Python-only output checkers can also inspect the saved artifacts. [Original build record](../vtr/BUILD_RECORD.md) · [Toolchain](../phase12/source/environment.json) · [Pinned native units](experiments/native-inputs.sha256)

From the root of the clean checkout, with the Python dependency installed, run the following. Replace the two example absolute paths with the release tree and a new external output directory.

```bash
native_tree=/path/to/native-v9-build-tree
replay_dir=/tmp/phase14-fresh
(cd "$native_tree" && sha256sum -c "$OLDPWD/phase14/experiments/native-inputs.sha256")
python3 -B phase14/source/replay.py "$replay_dir" "$native_tree"
python3 -B phase14/source/check_replayed_streams.py "$replay_dir/generated"
python3 -B phase14/experiments/partition_cost.py "$replay_dir/generated" "$replay_dir/partition-cost.json"
```

Timing measurements and absolute paths vary between executions. The release checks physical hashes, complete native outcomes, exact proof decisions, regenerated contracts, matched proposals and independent physical receipts. The partition-cost benchmark separately launches a fresh Python process for each measured contract and checks its XML digest. [Release receipt and logs](logs/release) · [Parent replay receipt](logs/phase13-replay/receipt.json)

The release replay at `a8ca3ec` regenerated 889 native invocations and 40 upstream failure records, matched 3,955 physical-file/atom-catalog hashes, 536 assignments and 58 offline decision files. A second clean checkout at `b72cc34` reproduced the 80 cold-process partition contracts and matched 1,547,099 native proposal records and 1,490 counterfactual evaluations, excluding elapsed-time fields. Both stages used the same generated native evidence. All deterministic analysis fields in the 929 joined rows agreed. [Native replay](logs/release/receipt.json) · [Proposal replay](logs/release/proposals.json) · [Analysis replay](logs/release/report-check.json)
