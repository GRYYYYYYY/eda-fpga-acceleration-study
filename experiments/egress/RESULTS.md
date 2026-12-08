# Tier 2 stock VPR exposure

Stock VPR legally routed all eight preregistered cases and the C880 dense seed-1 repeat. On alu4 the scalar pin budget admitted every cluster, while an assignment that kept each FLE's outputs together failed for 7 of 104 clusters at seed 1 and 5 of 104 at seed 7. C880 showed zero such cases among 13 clusters at either seed. Changing the target packing density reproduced the same four mappings. These observations qualified the alu4 clusters for an independent binding check. [Binding controls](../binding/README.md)

| Circuit | Target | Seed | Valid / crossing CLBs | Distinct remote nets | Stock / spread misses | CPD (ns) | Wirelength | Packed / routed OPIN mismatches¹ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| C880 | dense | 1 | 13 / 2 | 4 | 0 / 0 | 2.93834 | 1069 | 69 / 73 |
| C880 | dense | 7 | 13 / 2 | 4 | 0 / 0 | 2.73810 | 1120 | 67 / 73 |
| C880 | light | 1 | 13 / 2 | 4 | 0 / 0 | 2.93834 | 1069 | 69 / 73 |
| C880 | light | 7 | 13 / 2 | 4 | 0 / 0 | 2.73810 | 1120 | 67 / 73 |
| alu4 | dense | 1 | 104 / 76 | 214 | 7 / 0 | 3.00544 | 8727 | 499 / 522 |
| alu4 | dense | 7 | 104 / 81 | 248 | 5 / 1 | 3.08660 | 8910 | 501 / 522 |
| alu4 | light | 1 | 104 / 76 | 214 | 7 / 0 | 3.00544 | 8727 | 499 / 522 |
| alu4 | light | 7 | 104 / 81 | 248 | 5 / 1 | 3.08660 | 8910 | 501 / 522 |
| C880 | dense repeat | 1 | 13 / 2 | 4 | 0 / 0 | 2.93834 | 1069 | 69 / 73 |

¹ Distinct FLE-driven nets with a changed OPIN set / all checked FLE-driven boundary nets. All evaluated CLBs passed the scalar budget. Each of the four dense/light pairs had byte-identical native packing, placement and route. Thus the eight-case sum counts repeated packings and placements. The separate repeat also reproduced the three native files, the post-routing packed XML and both exposure analyses byte for byte. It is excluded from the primary denominator. See the [case metrics](audit/cases.csv) and [repeat hashes comparison](audit/repeat.json).

## Occupancy and endpoint checks

The automatic two-layer grid was 5 × 5 for C880 and 10 × 10 for alu4. C880 used 13 of 18 CLBs and 86 of 192 I/O sites. alu4 used 104 of 127 CLBs and 22 of 512 I/O sites. No DSP or memory blocks were used. The largest peak RSS was 65,480 KiB. Total native wall time across nine invocations was 18.49 s. All nine passed the native clustering, placement and routing consistency checks at width 300. Every case has final timing and wirelength. Per-case resource, time, exit, legality and identity records are under [evidence](evidence).

| Actual occupancy per packing | C880 | alu4 |
|---|---:|---:|
| FLE slots | 130 | 1040 |
| Occupied FLEs | 95 | 1010 |
| Six-input mode | 47 | 491 |
| Dual five-input mode with one / two LUT atoms | 29 / 19 | 356 / 163 |
| Slots with zero / one / two bound O pins | 66 / 55 / 9 | 546 / 466 / 28 |
| Distinct logical nets feeding back into their source CLB | 69 | 729 |

C880 had 69 local-only, one mixed and three remote-only outputs at either seed. At alu4 seed 1, 302 outputs had only other-cluster sinks on the same layer, 19 were mixed and 195 were remote-only. At seed 7, the counts were 268, 27 and 221. Six additional alu4 outputs routed exclusively back to their source CLB. In total, seven alu4 nets used routed feedback and 722 used an internal packed path. A net with sinks on both layers contributes one remote demand. Native boundary-pin counts include those re-entries. The audit's `by_other_cluster_kind` excludes the source CLB when classifying external sinks.

The packed XML gives each output's atom, FLE, mode, O lane and complete driver chain. All 114 C880 and 1,173 alu4 packed LUTs agreed with their input BLIF nets after applying the native pin-rotation maps. BLIF sink-cluster sets agreed with packed external endpoints. Independently, the route decoder recovered exactly the same remote-net names, source coordinates and sink-coordinate multisets as the pack/placement analysis. It reads SOURCE and SINK layers directly from native tracebacks. Per-slot 0/1/2 demand histograms, occupied-slot histograms and every CLB's ten-element vector are in the [audited summaries](audit/summaries.json) and [case archives](audit).

## What the routes demonstrate

In alu4 seed 7, CLB `[544]` has the demand vector `[2,2,1,0,0,0,2,1,1,1]`. Its ten distinct remote nets fit the twelve-pin scalar bound. Seven FLEs need egress on stock's six positive slots. Three of them need two exits each on the spread mask's two dual slots. VPR routed this CLB. Packed FLE 1 drives `n_n725` and `[303]` on O[2] and O[3]. Their selected OPINs were O[2] and O[14], in two physical pairs. FLE 6 likewise used two routed pairs. All fifteen LUT input maps in the CLB agreed with BLIF. The route's selected OPINs are incompatible with one permutation of intact packed FLEs. The post-routing packed XML also disagrees with the selected OPIN for ten nets in this CLB. [Witness inventory](audit/witnesses.json) · [alu4 dense seed-7 bindings and branch traces](audit/alu4-dense-s7.json.gz)

Every observed remote FLE-driven net had a first crossing directly from an OPIN to a channel. Each used one source OPIN. For example, C880 dense seed 1 net `[58]` routed from RR OPIN 909 to sinks on both layers. Its local branches stayed on the source layer and its remote branch crossed at the OPIN. These observations establish which paths VPR selected. They leave the necessity of direct egress on alternative paths and physical legality of the rebound atom-to-pin assignments unproved. The witness records identify pair splits, multiple FLEs mapped to one routed pair, co-resident atoms, feedback, modes and BLIF pin rotations. [C880 mixed-net evidence](audit/C880-dense-s1.json.gz)

## Provenance and offline verification

The instrumentation and its five pre-run unit checks were frozen at `3554b2653ae32c318c510e5cb886632f2e2fe2f1` before the first scientific invocation. The gate records two independent Tier 1 evaluators agreeing on all 66 states. VPR came from the native worker's verified stock v9.0.0 archive at `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07`. Its exact binary SHA-256 is `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6`. The source archive's unmodified banner prints `9.0.0-dev+unkown`. The archive verification, ELF digest, banner, gate, development input hashes and test log are in the [qualification record](evidence/qualification/provenance.json).

The original parser flagged ten alu4 CLBs per invocation. An indexed self-reference in a wire-mode LUT sent the trace to a nonexistent child. The fix and its sixth unit test are in `504cb63`. The corrected offline audit used the retained native outputs. It restored ten CLBs per alu4 case, including `[544]`, which accounts for the extra stock and spread miss at seed 7. The initial parser outputs, errors and coverage flags are preserved in each native case directory. The corrected analysis covers all CLBs. All nine native attempts and all generated files remain in their original case records.

The scientific CLI was `python3 -B experiments/egress/runner.py --run`. Each manifest records the full args, cwd, supervisor, limits and start time. The runner requires a fresh evidence directory. Each result records both compressed and native SHA-256 hashes. To verify the existing results from the repository root, set VTR_SOURCE to the extracted v9.0.0 source tree and run the commands below. The qualification handoff preserves paths from the original worker. Its archived build records are also available in the [build dossier](../../vtr/BUILD_RECORD.md).

```sh
python3 -B -m unittest discover -v -s experiments/egress -p test_probe.py
python3 -B experiments/egress/audit.py --verify --vtr-source "$VTR_SOURCE"
```

The verifier checks compressed and decompressed hashes and the native BLIF/XML → pack → place → route identity chain, then recomputes the archived audit. The local [history handoff](audit/history.jsonl) has nine terminal records with result and manifest digests, frozen instrumentation commit, and corrected evidence paths and digests. It can be linked to the parallel harness without rerunning VPR. The native screen used only the two locked development circuits and the limited-OPIN architecture.

