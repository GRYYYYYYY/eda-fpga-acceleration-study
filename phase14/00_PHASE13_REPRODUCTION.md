# Reproduction of Phase 13

A separate checkout of `d5e6cb1a88202364fec67592c74a359a5d3be678` ran the parent release driver before training a Phase 14 policy. It rebuilt the native intervention, regenerated partitions, ran VPR, reconstructed local witnesses and cuts, checked the independently routed pins and compared the physical files. All 270 native records, 931 physical-file digests, 174 certificate files and 84 partition checks agreed. The secondary checker verified 133 successful complete implementations. Timings are observations on the replay host. [Receipt](logs/phase13-replay/receipt.json) · [Stage logs](logs/phase13-replay) · [Parent reproduction program](../phase13/source/replay.py)

| Fixed-budget sparse N10 | Natural circuits × seeds | Phase 13 holdouts × seeds |
|---|---:|---:|
| Communication-aware assignment and FLE permutation | 17/26 | 6/8 |
| Owner-aware assignment and the same permutation | 25/26 | 8/8 |

C3540 gained two routes. Dalu, i9 and apex2 completed with both policies at both seeds. On fixed hybrid apex4 and misex3 placements, the 14, 12, 5 and 2 stranded CLBs respectively had no legal no-relay site partition. Publishing checked wire-LUT witnesses and rerouting at the same XY rescued all four. C6288 seed 1 was the single remaining ownership-policy failure and completed after exact local repair. Natural N8 runs reproduced wide and fractured sites, guarded feedback and remote receiver paths. These are distinct controls on physical realizability, router completion and placement. [Parent measurements](../phase13/09_NATURAL_DIE_ASSIGNMENT_RESULTS.md) · [Stranded cluster evidence](../phase13/04_HELDOUT_FAILURE_ANALYSIS.md) · [N8 sources](../phase13/10_MULTI_FABRIC_NATURAL_VALIDATION.md)

The historical decisions used here span [Phase 9](../decisions/PHASE9_FINAL_DECISION.md), [Phase 10](../phase10/decisions/PHASE10_FINAL_DECISION.md), [Phase 11](../phase11/decisions/PHASE11_FINAL_DECISION.md), [Phase 12](../phase12/decisions/PHASE12_FINAL_DECISION.md) and [Phase 13](../phase13/decisions/PHASE13_FINAL_DECISION.md). The native platform is VTR commit `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07`, with baseline VPR executable SHA-256 `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6`. [Pinned compiler and solver](../phase12/source/environment.json) · [Input manifest](experiments/inputs.sha256)
