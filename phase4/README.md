# Phase 4 reproducibility

The branch starts at **3427047ac0dec05fa324b629675f73f74af44b9a**. Commit b139647 contains the frozen rule benchmark implementation. Commit 9c26b47 adds compiled raw-material retrieval and publication. Commit a1d525e includes the size-limited dependency rebuild. The final revision adds a guard for order-sensitive native ties. Earlier measurements, failed retrievals, the scope adversary and the original release data are preserved. [Decision](PHASE4_RESEARCH_DECISION.md) · [Input and output checksums](SHA256SUMS)

Run from the repository root on x86-64 Linux with CPython 3.10, development headers and g++ with C++17 support. The pinned public wheel requires glibc 2.28 or later. Full-manuscript PDFs are external reading material. The branch stores access receipts and upstream references. Geometry, transactions, original outputs and validation scripts are in the repository.

```bash
work=$(mktemp -d)
python3 phase4/src/bootstrap.py "$work/deps"
export KLAYOUT_LIB="$work/deps/wheel/klayout"
bash phase3/src/build.sh "$work/p3"
bash phase4/src/build.sh "$work/deps/src/klayout-0.30.5" "$work/deps/binding" "$work/p4"
export PYTHONPATH="$work/p4:$work/p3:$work/deps/wheel"
python3 phase4/src/check_archive.py
python3 phase4/src/regression.py "$work/fuzz.gz"
python3 phase4/src/witness.py "$work/witness.json"
cmp "$work/witness.json" phase4/inputs/minimal-shield.json
python3 phase4/src/publication_test.py
python3 phase4/src/scope_test.py
```

Regenerate the held-out inputs and independent native truth, then time the final engines into new directories. The wrappers honor FIFO_CPU and ETH_CPU when a specific affinity is desired. The archived final runs used CPUs 114 / 117 for the technology rule and 108 / 110 for stress. The wrapper chooses available CPUs by default.

```bash
mkdir "$work/truth"
for design in fifo1 eth_miim; do
  python3 phase4/src/fixtures.py "phase4/inputs/$design-01" "$work/$design.json"
  cmp "$work/$design.json" "phase4/inputs/$design.json"
  python3 phase4/src/bench.py "$work/$design.json" "$work/truth/$design-oracle-1.gz" oracle 1
  python3 phase4/src/cumulative.py "$work/$design.json" "$work/$design-history.gz"
done
bash phase4/src/final_run.sh "$work/timing" ''
python3 phase4/src/verify.py "$work/timing" "$work/verified.json" "$work/truth" dependency frontier
```

For the dense diagnostic generate each stress input with src/stress.py and use '-stress' as the wrapper's second argument. Generate a fresh truth directory using these 1,000 DBU inputs. Stage times and process RSS vary with the host. To recreate the complete physical flow on the original installation, pass a new directory and design name to src/capture.sh. The inputs already include the placed ODB, two routed DEFs, guides, source SHA-256s, iterations and exported geometry. The two original route snapshots suffice for all timing and correctness runs. The study installation's paths are captured for provenance. The bootstrap avoids a dependency on the original KLayout checkout or on pip.

## Reading the results

|Artifacts|Contents|
|---|---|
|inputs/*.json and inputs/*-01|Full route shape exports, DBU, net identities, before/after operations, generator seeds, synthesis and routing receipts. The .base.json files preserve the seed-307 cohort before the predeclared extra 320 edits.|
|results/paired01, verified01.json|Frozen native comparisons, complete initial keys, absolute edit times, born/retired identities and queried-set hashes. gold is the oracle-1 stream per design.|
|results/final-tech02, final-stress02|Final same-core published dependency and frontier arms, with validation, full-fallback, tie guard and query snapshot. Summaries end in verified02.json.|
|results/stress-controls01|Four supplemental native baselines on the exact same stress edits. The full-state verifier checks all six algorithms against the clean oracle.|
|results/variants01, side-truth01, strata03.json|Phase 3 projected and cross-layer contracts, full oracles and stratum-level times, fallback and invalidation records.|
|results/records02|A–D storage and fanout for both rule distances, all old-epoch invalidations, third-edge incidence, endpoint fragmentation and lookup times.|
|results/history01, final-regression03, fanout01.gz|Historical and synthetic hierarchy, cumulative routes, rollback, native enclosure fallback, forced dependency-overflow fallback, full-state comparisons and the new minimized blocker witness.|
|results/cache01, training01, pmu01.txt|Memory-reference instrumentation, cache simulation, retrieval sensitivity and actual hardware-counter permissions.|
|results/compiled01, published01, final-tech01, final-stress01, stress01|Earlier optimizations and comparisons before the final tie guard. These remain independent runs.|
|protocol, literature|Freeze and post-selection protocols, verified source versions, hardware settings and manuscript access receipts.|

All timing output names are exclusive. The report includes single-core wall time through queryable results and the fallback costs. Conditional ideal-stage bounds in the hardware report are generated from the CPU measurements. [Full verification](src/check_archive.py) · [Selection criteria](protocol/freeze.md)
