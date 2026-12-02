# Phase 5 — EDA opportunity rediscovery

**Select one next experiment: determine whether a physical power-grid edit changes voltage-limit violations, on CPU first.** Six native via removals on each of two Nangate designs preserved node identities and changed one aggregate branch. One removal affected more than 40,000 voltages without changing any 20 mV flags. Across distinct designs the usefulness of a safe rejection bound varied from nearly all queries to zero. The current file-based integration loses to native analysis. [Decision and all 13 research answers](decisions/PHASE5_FINAL_DECISION.md)

The strongest relative FPGA lead is geometry shared across PDN construction stages. Preparing a sorted AES sweep took 80.62 ms; a four-core R-tree completed the whole predicate in 41.54 ms. Both U280-targeted tops passed RTL co-simulation. XRT enumerated no card. No end-to-end FPGA speedup was measured. [Hardware feasibility](08_FPGA_FEASIBILITY.md)

|Study|Evidence|
|---|---|
|Research history|[Audit and reusable infrastructure](00_PREVIOUS_RESEARCH_AUDIT.md)|
|Literature through 2 December 2026|[Review](02_LITERATURE_REVIEW.md) · [76-work matrix](01_RELATED_WORK_MATRIX.csv) · [BibTeX](references.bib) · [Novelty and gaps](03_NOVELTY_AND_RESEARCH_GAP.md)|
|Tools and workloads|[Pinned source paths](04_OPEN_SOURCE_TOOL_ANALYSIS.md) · [Fresh profiling](05_PROFILING_RESULTS.md)|
|Algorithm trials|[Native edits, five electrical grids, geometry and SI](06_ALGORITHMIC_PROTOTYPES.md)|
|Architecture|[Dataflow and memory](07_FPGA_ARCHITECTURE_ASSESSMENT.md) · [Cross-domain transfers](09_CROSS_DOMAIN_OPPORTUNITIES.md)|
|Investment|[Candidate scores](10_CANDIDATE_RANKING.md) · [Top three](decisions/TOP_3_RESEARCH_OPPORTUNITIES.md) · [Roadmap](decisions/RESEARCH_ROADMAP.md) · [Next experiment](decisions/NEXT_EXPERIMENTS.md)|
|Replication|[Instructions, inputs and raw storage](benchmarks/README.md) · [Raw measurement tables](results/) · [Failure and tool logs](logs/)|

The branch starts at Phase 4 commit `df82a8de7c0e5a03c7f587e960762984be587910`. Source analysis, runnable prototypes and raw measurements are additions under phase5. The four earlier phases retain their original commits and reports.
