# Fresh reproduction of Phase 9

All nine native executions passed pack, place, route and analysis. The starting tree is `25a5da2c21f9351eabf6f0b3028c9716311360f9`, the tip recorded by the Phase 9 checkout for `origin/research/phase9-autoresearch-discovery`. A separate clone owns the Phase 10 branch. The immutable Phase 9 evidence was used for comparison after running VPR.

| Design | Seed | Valid CLBs | With remote sink | Remote nets | Grouped failures among scalar passes, stock / spread | Pair witness in zero-demand CLBs | CPD ns | Wirelength |
|---|---:|---:|---:|---:|---|---|---:|---:|
| C880 | 1 | 13 | 2 | 4 | 0 / 0 | 6 / 11 | 2.93834 | 1069 |
| C880 | 7 | 13 | 2 | 4 | 0 / 0 | 7 / 11 | 2.73810 | 1120 |
| alu4 | 1 | 104 | 76 | 214 | 7 / 0 | 16 / 28 | 3.00544 | 8727 |
| alu4 | 7 | 104 | 81 | 248 | 5 / 1 | 11 / 23 | 3.08660 | 8910 |

Both utilization policies reproduced the same file triple for a given design and seed. Eight development runs therefore supply four distinct pack/place/route triples and two distinct packs. The ninth execution repeated C880 dense seed 1 in a new directory. All 36 pack, place, route and post-route pack checksums matched the archived decompressed bytes. The C880 repeat route SHA-256 is `17ff7c983f57521c6c63d5403a939048f537a3d051c60568749f7f11c1dde359`. [Per-artifact comparisons](results/reproduction/reproduced_hashes.csv) · [Repeat check](results/reproduction/audit/repeat.json)

The runner verified all seven release input digests, the upstream archive SHA-256 and the ELF SHA-256 before invoking VPR. The Git archive is VTR `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07`. The ELF digest is `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6`. The archive build prints `9.0.0-dev+unkown` and revision `unkown`. Archive and binary provenance establish the revision. Each invocation used width 300, timing on, the automatic layout, one worker and the original input paths. [Version probe and provenance](results/reproduction/evidence/qualification/provenance.json) · [Build lineage](../vtr/BUILD_RECORD.md)

The 66-state matching and independent slot enumerations regenerated the archived tables, with 46 scalar, 28 stock and 30 spread passes. The corrected egress reader recovered all 104 alu4 CLBs, including native route-through LUTs. The second implementation separately parsed primitive ownership, placed sinks and route-tree branch ancestry. Its case and scope CSVs are byte-identical to Phase 9. The spread column is a projection on stock results. [Fresh primary audit](results/reproduction/audit/cases.csv) · [Endpoint reconstruction](results/reproduction/binding/cases.csv) · [Pair tables](results/reproduction/binding/scopes.csv) · [Native logs and manifests](results/reproduction/evidence) · [Replay driver](source/reproduce.py)

A separate archive walk checked every source-tree entry against the pinned release tarball, including 15,613 regular files and 110 symbolic links. The historical harness qualification was also rerun in isolation. [Archive verification](logs/source-archive-verification.log) · [Harness execution](logs/harness-replay.log)
