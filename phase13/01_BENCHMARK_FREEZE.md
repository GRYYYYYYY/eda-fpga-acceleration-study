# Cohort and decision rules before sparse observations

Use original 6-LUT-mapped VTR release BLIFs. C1908 and C2670 are new development inputs. Reserve C3540, dalu, i9 and apex2 as Phase 13 holdouts. They cover arithmetic/ALU, logic/control and distinct mapped densities. All historical circuits (C880, C6288, C1355, cm138a, alu4, apex4, misex3 and the synthetic ten) belong to the reference cohort. Use seeds 1 and 7, width 100, single-worker native VPR, stock timing with no added SDC, stack 12×12 with two layers, Phase 12 sparse direct N10. Full direct, switch-box and N8 remote-sink graphs are alternative-path controls. Use C1908, dalu and C3540 for the N8 natural checks. Freeze methods before holdout evaluation. Preserve unsuccessful placements.

Compare native free placement, fixed historical contracts, balanced hash partition, balanced communication partition, ownership-aware partition and placed feedback. Baseline groups are obtained from unconstrained native packing. Keep per-die group counts balanced separately for pad and CLB groups. Assign die only, allowing native regrouping and XY placement. Fixed ten is a distinct historical stress control. Use net hyperedge cut count, remote-owner demand beyond six per original CLB, then bounded exchanges within type. Cap search at four sweeps and 24 opposite-die partners per group per sweep. Reverse matched policy order across seeds. Use actual RR nodes and all receiving pin alternatives. Report relaxed and fixed bindings separately. A finite set of passing filters leaves structural feasibility unresolved. No post-hoc RR edge removal on natural workloads.

## Descriptive census after the freeze

These measurements describe selection coverage. The group count includes pads. Fanout counts distinct receiving blocks in the seed-1 hash placement. They were computed after locking the cohort and policies at 92cbf7d and 5dc9f5d.

| New input | Reference groups | Group members | Remote nets | Maximum observed fanout |
|---|---:|---:|---:|---:|
| C1908 | 68 | 163 | 64 | 8 |
| C2670 | 233 | 378 | 156 | 7 |
| C3540 | 103 | 408 | 170 | 24 |
| dalu | 120 | 384 | 146 | 29 |
| i9 | 164 | 278 | 96 | 12 |
| apex2 | 172 | 1,519 | 546 | 117 |
