# Phase 9 · Intelligent EDA and 3D FPGA architecture–compilation co-design

This is a standalone research repository beside the historical OpenROAD study. Its question is which physical-design decisions change when a circuit must use fixed, directed, capacity-limited programmable resources. The experimental unit is a proposed mechanism under a stated device model, budget and independent check.

Start with the [investment decision](decisions/PHASE9_FINAL_DECISION.md), [next experiments](decisions/NEXT_EXPERIMENTS.md) and [historical portfolio](00_EXISTING_RESEARCH_PORTFOLIO.md). The portfolio records both useful algorithms and unsuccessful acceleration hypotheses. All outcome claims in this repository have a scope: mathematical relaxation, native CAD observation, or physical evidence. The release study uses a two-layer architectural abstraction.

**One question advances.** Does restricted cross-die output access change which clusters can be realized after legal local repacking? On two stock VPR designs, the grouped-pin model disagreed with a scalar pin budget on alu4 and agreed on C880. Local-only controls exposed a second explanation for some binding mismatches. The resulting decision calls for a paired realizability test before an architecture change. [Native experiments](experiments/egress/RESULTS.md) · [Binding controls](experiments/binding/README.md) · [Independent evaluation](decisions/INDEPENDENT_EVALUATION.md) · [Measured run and agent resource use](experiments/resource_accounting.json)

| To inspect | Entry point |
|---|---|
| What changed between domains | [Transfer matrix](transfer/01_3DIC_TO_3DFPGA_MATRIX.md), [formulations](transfer/02_MATHEMATICAL_PROBLEM_FORMULATIONS.md), [opportunities](transfer/03_TRANSFER_OPPORTUNITIES.md) |
| 3D IC literature and reproducibility | [Taxonomy](3dic/01_ALGORITHM_TAXONOMY.md), [integration assumptions](3dic/02_PHYSICAL_ASSUMPTIONS.md), [representative methods](3dic/03_REPRESENTATIVE_METHODS.md), [open problems](3dic/04_OPEN_PROBLEMS.md), [tool audit](3dic/05_BENCHMARK_AND_TOOL_AUDIT.md), [related-work ledger](literature/RELATED_WORK_MATRIX.csv), [BibTeX](literature/references.bib) |
| Stock VTR 9 | [Capabilities](vtr/01_VTR9_3D_CAPABILITY_AUDIT.md), [source/data model](vtr/02_VPR_SOURCE_AND_DATA_MODEL.md), [physical limits](vtr/03_PHYSICAL_MODEL_LIMITATIONS.md), [build provenance](vtr/BUILD_RECORD.md) |
| AutoResearch sources | [Comparison](autoresearch/01_FRAMEWORK_COMPARISON.md), [source audit](autoresearch/02_SOURCE_CODE_AUDIT.md), [prompts](autoresearch/03_PROMPT_AND_HARNESS_ANALYSIS.md), [EDA adaptation](autoresearch/04_EDA_AUTORESEARCH_DESIGN.md), [license/dependency audit](autoresearch/05_LICENSE_AND_DEPENDENCY_AUDIT.md) |
| Research process | [Runnable harness](autoresearch/eda_research_harness/README.md), [program](autoresearch/eda_research_harness/program.md), [canonical scientific tree](hypotheses/hypothesis_tree.json), [candidate decisions](hypotheses/CANDIDATE_REGISTER.md), [independent preflight](hypotheses/INDEPENDENT_REVIEW.md), [rejections](hypotheses/REJECTED_HYPOTHESES.md) |
| Evidence | [Frozen protocol](experiments/PREREGISTRATION.md), [review amendments](experiments/PROTOCOL_ADDENDUM.md), [SHA-256 input lock](experiments/input_lock.json), [split and metric definitions](experiments/GENERALIZATION.md), [exact matching output](experiments/tier1/matching_result.json) |
| Research investment | [Algorithm](decisions/TOP_ALGORITHMIC_OPPORTUNITIES.md), [architecture](decisions/TOP_ARCHITECTURE_OPPORTUNITIES.md), [system](decisions/TOP_SYSTEM_OPPORTUNITIES.md) |

## Reproduction boundaries

Use the pinned release in the build record, the exact input bytes in the lockfile and a new directory for every run. Follow each experiment's recorded command and working directory. Tier 1 needs Python and an upstream architecture XML. Tier 2 starts from an already technology-mapped BLIF; its elapsed times exclude logic synthesis. The evaluation split reserves both designs and architecture changes. A later physical claim will require process-specific models and an interface-realization check.

To inspect the pre-outcome state, use `git show 94cd771:experiments/PREREGISTRATION.md` and `git show d346297:experiments/PROTOCOL_ADDENDUM.md`. Independent experiment branches preserve the code, positive findings, negative findings and instrumentation history. Revision 1 of this dossier is dated 2026-12-08.
