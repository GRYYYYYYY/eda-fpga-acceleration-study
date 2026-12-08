# Phase 13 — Natural global feasibility and die assignment

On sparse N10, the ownership-aware partition and native permutation routed **25/26 natural runs**, versus **17/26** with communication-aware partitioning and the same packer. The historical ten fixture adds two successful runs to each count. Under the original Phase 12 hybrid contracts, exact local forwarding rescued both seeds of apex4 and misex3 at fixed XY. The placed global allocation stage added zero complete routes. [Decision and research answers](decisions/PHASE13_FINAL_DECISION.md) · [Paired native experiments](09_NATURAL_DIE_ASSIGNMENT_RESULTS.md)

| Evidence | Location |
|---|---|
| Input freeze, partition method and assignment history | [Cohort](01_BENCHMARK_FREEZE.md), [model](05_JOINT_DIE_ASSIGNMENT_MODEL.md), [algorithms](06_ASSIGNMENT_ALGORITHMS.md), [partitions](partitions) |
| Natural RR search and checked structural control | [Discovery](02_NATURAL_GLOBAL_CONFLICTS.md), [certificate definitions](03_GLOBAL_CONFLICT_CERTIFICATES.md), [generalized cut](08_GLOBAL_CERTIFICATE_GENERALIZATION.md), [RR graph fixtures](architectures) |
| Failure mechanisms and minimal reproducers | [Diagnosis](04_HELDOUT_FAILURE_ANALYSIS.md), [fixtures](fixtures), [witnesses](certificates) |
| Global assignment, other fabrics and costs | [Placed matching](07_JOINT_LOCAL_GLOBAL_ALLOCATION.md), [N8](10_MULTI_FABRIC_NATURAL_VALIDATION.md), [technology gate](11_ARCHITECTURE_DSE.md) |
| Raw results | [Native logs, packed netlists, XY, routes and timing](results/native), [per-run metrics](results/compilations.json), [post-fixup audit](results/physical.json) |
| Reproducibility and scope | [Phase 12 fresh replay](00_PHASE12_REPRODUCTION.md), [related work](12_RELATED_WORK_AND_PAPER_SCOPE.md), [paper assessment](decisions/PAPER_READINESS_ASSESSMENT.md) |

### Reproduce

Use the frozen VTR source/build tree and Python dependencies from the historical release, including PySAT. The second argument below must contain src/ and build/vpr/vpr. The script checks the upstream binary hash, rebuilds the native Phase 12 patch, verifies frozen inputs, and writes all generated artifacts outside a clean checkout. Run from the repository root on Linux with g++ available. The output directory must be new.

```sh
PYTHONPATH=/tmp/p10-deps/lib python3 -B phase13/source/replay.py /tmp/phase13-fresh /tmp/phase9-native-vpr.WG8xVScv
```

Raw failures, investigation logs, controlled mutations and the original benchmark inputs remain in Git. Shared historical XML, RR graphs, PB exports and native source patches are addressed by their original paths and hashes. A placed screen passing leaves full routing unresolved until VPR and the independent physical checks complete.

For the supplementary staged-allocator setup benchmark, run the following with the same environment and decompressed RR cache as the replay. It launches five fresh Python workers. Timing and process high-water memory are measured anew.

```sh
P13_OUT=/tmp/phase13-fresh/phase13 P13_CACHE=/tmp/phase13-fresh/rr PYTHONPATH=/tmp/p10-deps/lib python3 -B phase13/source/setup_cost.py
```

The release replay regenerated 270 native trials, matched 931 pack/place/route/post-route file hashes, compared 174 certificate files and checked 84 partition decisions. The physical checker accepted all 133 completed routes. The cold-start benchmark was replayed in a separate clean checkout. [Release receipts and stage logs](logs/release)
