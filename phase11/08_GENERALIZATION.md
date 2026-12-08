# Generalization across workloads and architectures

The primary population contains seven benchmark circuits and one constructed fixture, with paired seeds 1 and 7. Frozen inputs include the C6288 multiplier, C880 combinational arithmetic/control, MCNC logic benchmarks alu4, apex4 and misex3, a cm138a decoder and the C1355 error-correcting network. misex3 and C1355 were reserved before tuning. Each row below gives the number of proven direct-sparse failures out of the number of clusters in that seed. Every denominator has a full-control witness. [Protocol](experiments/protocol.md) · [Per-design records](results/designs.csv)

| Circuit | Role | Seed 1 | Seed 7 | Original sparse bindings rescued, both seeds |
|---|---|---:|---:|---:|
| C880 | Development | 0/10 | 0/10 | 5 |
| C6288 | Development | 0/41 | 2/41 | 24 |
| alu4 | Development | 3/102 | 6/102 | 106 |
| apex4 | Development | 7/88 | 5/88 | 140 |
| cm138a | Development | 0/1 | 0/1 | 1 |
| misex3 | Held out | 5/100 | 3/100 | 124 |
| C1355 | Held out | 0/6 | 0/6 | 5 |
| ten | Saturated fixture | 1/1 | 1/1 | 0 |

The seven benchmarks contribute 696 cluster-seed instances. Of these, 695 pass the scalar test, 665 have a sparse witness, and 31 have a sparse refutation. Thirty refutations pass scalar capacity. The two additional fixture rows share the same logical mapping and obligations. Across the full primary population there are 349 distinct cluster mappings, 349 distinct original bindings and 666 distinct sink-layer obligation signatures. At whole-design level there are eight mappings, eight bindings and fifteen placement-obligation signatures. The aggregate describes this cohort. Circuit counts and placement outcomes are the appropriate basis for design-level claims. [Distinctness and method counts](results/summary.json)

| Additional topology | Coverage | Outcomes |
|---|---|---|
| Original Phase 10 CLB | Previous five circuits, two seeds, then both new benchmark inputs at both seeds | 682 sparse SAT and 26 certified scalar-passing UNSAT from the original reference. Fourteen additional C1355/cm138a observations are sparse SAT. |
| K4/N4, single lane per BLE | Native LUT4 mappings for C880 and cm138a, plus four-site control, two seeds | 96 full SAT. All 92 scalar-passing instances have sparse witnesses. Four overflows have checked refutations and are rescued with remote IPINs. |
| K6/N10, held ownership | Distributed same-count direct mask on all primary circuits | 696 SAT and two refutations after independent supplementary replay. |
| K6/N10, held-out path mechanisms | Sparse direct plus native remote IPINs, or supplementary synthetic switch-box turns | All primary cases have checked physical paths on each graph. |

The K4 dataset has 48 distinct cluster mappings and 73 distinct obligation signatures. Its naturally single-lane topology is a useful boundary case. For the alternative source/sink path experiments the graph differs in die connectivity while the local fabric stays fixed. DSP- and memory-dominated designs are outside the validated primitive population. The registered fixture is analyzed separately. [Original-family extension](results/reference) · [Supplementary protocol](experiments/extension.md) · [Per-cluster atom use, pin ownership, demand, time and bindings](results/clusters.csv)
