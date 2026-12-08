# Phase 10 · Exact cluster realizability

**Decision A.** A fixed cluster can satisfy a twelve-pin scalar budget and still have no physical implementation under sparse direct cross-die access. In one alu4 CLB ten essential six-input functions occupy all ten FLEs. Nine outputs need to cross, and only six FLEs own crossing pins. A full-access witness and an independently replayable sparse refutation use precisely the same atoms and sink layers. [Final decision](decisions/PHASE10_FINAL_DECISION.md) · [Concrete certificate](proofs/alu4-s7-1540.json)

The primary study covers 708 CLB-seed instances in five designs. All 708 have full-access witnesses. Under sparse access 682 have checked witnesses and 26 have checked infeasibility proofs. Fifteen of 41 grouped-screen failures were physically realizable. A strict native re-route of apex4 seed 1 succeeds after 77 local repairs. The post-route physical join has zero input and output disagreements.

| Research question | Report |
|---|---|
| Can the starting observations be reproduced? | [Fresh Phase 9 reproduction](00_PHASE9_REPRODUCTION.md) |
| Where does physical identity enter and leave VPR? | [Lifecycle](01_VPR_CLUSTER_LIFECYCLE.md) · [Equivalence](02_PIN_EQUIVALENCE_AND_BINDING.md) · [Contract](03_PACKER_ROUTER_CONTRACT.md) |
| What exactly is proved? | [Local problem and solver](04_EXACT_CLUSTER_ORACLE.md) · [Independent validation](05_ORACLE_VALIDATION.md) |
| Can split or merged router pairs actually work? | [Native minimal examples](06_OUTPUT_PAIR_SEMANTICS.md) |
| How often does repacking help? | [Held-out results and algorithms](07_HELDOUT_GENERALIZATION.md) · [Cluster outcomes](results/conditions.csv) |
| Does a real compiler decision change? | [Native integration](08_FULL_VPR_INTEGRATION.md) · [Flow metrics](results/integration.csv) |
| What warrants further investment? | [Prior work](09_RELATED_WORK_AUDIT.md) · [Contribution](decisions/RESEARCH_CONTRIBUTION.md) · [Next experiments](decisions/NEXT_EXPERIMENTS.md) |

## Replaying the evidence

From the repository root, the independent checks use stock Python 3.10+ and the committed artifacts. A bundle may contain a reference to another condition on the same instance. The replay resolves and rechecks it against the requesting condition. [Complete replay log](logs/final-replay.log) · [Edge-only RR verification](results/paired-rr-verification.json)

```sh
python3 -B phase10/source/verify.py
python3 -B phase10/source/verify_paired_rr.py
python3 -B phase10/source/validation.py
python3 -B phase10/oracle/intact.py
python3 -B phase10/source/recheck_transfer.py
python3 -B phase10/source/validate_integration.py
```

Local solving additionally uses `python-sat==1.9.dev26` with Glucose 4. The decision tool can read the native archived design or the instance inside the standalone certificate.

```sh
python3 -B phase10/oracle/realize.py --case alu4-dense-s7 --cluster '[1540]' --mask stock
python3 -B phase10/oracle/realize.py --instance phase10/proofs/alu4-s7-1540.json --mask full
```

Reproduce the original nine executions in a **new** directory under the checkout with the frozen binary, source and release tarball specified in the Phase 9 build record. Running in a separate clone keeps previous evidence available. The Phase 10 reproduction driver checks all hashes before invoking VPR.

```sh
python3 -B phase10/source/reproduce.py "$VTR_RELEASE_DIR" "$VTR_SOURCE_ARCHIVE" phase10/results/reproduction-repeat
```

The release directory contains `bin/vpr` and `source/`. On this host it is `../../.phase9-cache/native-v9.0.0` relative to the research checkout. The native drivers record argv, return codes, elapsed times, raw logs and compressed pack/place/route files. The benchmark protocol and input files were frozen at `99d959e`. The primary procedure was frozen at `86a742c` before the misex3 holdout. A subsequent instrumentation correction recognized one ideal constant in apex4. The historical Phase 9 tree is identical to the starting commit outside `phase10/`. [Build and archive identity](../vtr/BUILD_RECORD.md) · [Toolchain lock](source/toolchain.json) · [Inspected source digests](source/VTR_SOURCE.sha256) · [Input lock](benchmarks/SHA256SUMS)

## Evidence layout

- `results/reproduction/` holds nine fresh native runs, Tier 1 enumeration and both Phase 9 reconstructions.
- `results/native/` holds new circuits, small examples and sector runs. `results/qualification/` retains early instrumentation failures and superseded endpoint interpretations.
- `results/oracle/` holds local witnesses and certificates, compressed as JSON. `proofs/` includes the independent cut audit and the readable alu4 example.
- `results/integration/` holds native reloads, accepted routes and explicit candidate rejections. `results/rr-*.json` records every grid/mask inspection. The main shared-class RR export and two strict sparse graphs with reconstructible full-access edge deltas are archived.
- `oracle/` contains the finite models, proof replay, projected counter and independent witness checker. `source/` contains native adapters and join/validation scripts. `fixtures/`, `benchmarks/` and `logs/` preserve exact inputs, controls and execution transcripts.

The quantified primary result applies to this limited-OPIN CLB, single-driver mapped hardware, fixed cluster membership and direct source crossing. Full solution counts on many large feasible instances remain lower bounds under the separate counting budget. The exact feasibility conclusions and local infeasibility certificates do not depend on those multiplicities.
