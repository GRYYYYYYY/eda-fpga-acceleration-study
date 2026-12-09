# Where the extra packing time goes

A separate full-shadow executable measured 39,404 native candidate evaluations on the 16 fixed design/seed contracts. The principal additional expense was **producing a routed shadow at the proposed sites**. Allocating the PB and LB router accounted for about 10 ms combined over this panel. Repeated local routing consumed seconds. [Fine-grain instrumentation](source/detail.py) · [Per-run data](results/design-seed.csv)

| Full-shadow profile, pooled across the 16 runs | Seconds | Timing boundary |
|---|---:|---|
| Collect incumbent sites and incoming atoms | 0.109 | Part of proposal preparation |
| Resolve layer masks, net obligations and input sets | 0.146 | Part of proposal preparation |
| Initial native candidate LB route region | 7.318 | Inside the ordinary candidate attempt, with forwarding-specific restrictions active |
| Allocate shadow PB and stats | 0.001 | After shared-mode checkpoint |
| Allocate shadow LB router | 0.009 | Separate from detailed routing |
| Allocate shadow placement statistics | 0.024 | Separate from routing and lookup staging |
| Reinsert all requested molecules | 1.816 | Inclusive |
| Native per-insertion LB routing inside reinsertion | 1.599 | Nested within 1.816 s |
| Explicit final shadow local route | 3.108 | After reinsertion |

The measured non-LB remainder of reinsertion was roughly 0.217 s. Summing reinsertion and final checking gives about 4.924 s, of which 4.707 s lay inside native LB routing windows. The initial 7.318 s includes ordinary packer work and depends on the chosen policy's proposal trajectory. A difference from stock clock time includes changed proposals, endpoint-domain checks and route choices. It cannot all be charged to an individual wrapper operation.

The fixed-performance release records separate preparation, ownership filtering, site-plan search, initial native call, shadow setup, routing, commit and rollback counters for every proposal. Its `route_ns` is the inclusive shadow reinsertion plus final routing interval. `native_route_ns` includes detailed routing called inside either native molecule path. `restore_ns` lies within the outer commit/rollback interval. The selective scan counter can also run inside the selective routing window. Wall-clock comparisons use the measured top-level VPR process time. Full-flow timing analysis is cumulative across packing, placement and routing, and post-fixup is reported separately when emitted. [Physical timing scopes](source/native.patch) · [Stage summaries](results/summary.json)

Over these same profiling runs, the ownership-filter window used 3.54 ms, site-plan search 0.84 ms, shared-mode checkpoint 41.4 ms, combined successful shadow commit 31.0 ms, and failed shadow rollback 2.91 ms. Restoration accounted for 4.43 ms nested in the latter two windows. All ordinary initial candidate calls totaled 8.748 s inclusive, with 7.318 s in the instrumented native route region. These accumulated times count the measured candidate population on this run. [Counters in nanoseconds](results/summary.json)
