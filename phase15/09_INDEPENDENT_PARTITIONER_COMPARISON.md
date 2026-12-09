# What survives an independent partitioner?

The new panel contains **four frozen holdout designs**, each at seeds 1 and 7, plus historical spla as a separate two-seed capacity challenge. Every contracted arm used the same 648-CLB N10 grid, width 100, direct-access RR graph, VPR options, initial reference group vertices, per-class die capacities and timing reports. Reference generation and partition computation are included in the pipeline metric. Stock free-die packing has no fixed opposite-layer obligations before placement. [Freeze](experiments/FREEZE.md) · [Per-run measurements](results/design-seed.csv)

| Assignment / packer | apex1 | apex3 | ex1010 | pdc | spla | Total |
|---|---:|---:|---:|---:|---:|---:|
| Free die, stock, permutation or full forwarding | 0/2 | 0/2 | 0/2 | 0/2 | 0/2 | 0/10 each |
| External core + capacity adapter, permutation | 0/2 | 0/2 | 0/2 | 0/2 | 1/2 | 1/10 |
| Multilevel timing/cut, permutation | 0/2 | 0/2 | 1/2 | 0/2 | 0/2 | 1/10 |
| Owner/cut, permutation | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 8/10 |
| Multilevel timing/cut/owner, permutation | 2/2 | 1/2 | 2/2 | 2/2 | 2/2 | 9/10 |
| Any of the four fixed assignment methods, full forwarding | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 10/10 each |

On the four genuinely new circuits, forwarding changed the external assignment arm from **0/8 to 8/8**. Across the ten design/seed instances, median completed CPD and wirelength were respectively 6.380 ns and 31,582.5 for external + forwarding, 6.330 ns and 31,986 for timing/cut + forwarding, and 6.403 ns and 31,899.5 for timing/cut/owner + forwarding. There is no independent completion advantage for owner pressure with forwarding enabled. Pressure helped permutation-only packing under these conditions. Report joint-success timing and wirelength comparisons separately from completion. [Paired results](results/summary.json)

Only one of 22 raw external results met both discrete resource bounds. Twelve results came from development tuning and ten from final evaluation. The one legal raw final result was spla seed 7. The adapter moved 0–165 reference groups in the final panel. Nine of ten final external results therefore evaluate the released core **plus** capacity repair. Standalone FPGAPart performance under its published interposer flow remains a distinct question. The external-contract comparison isolates the packer effect at each resulting assignment. [Raw vectors, resource counts and flips](partitioning/inputs)

The free-die controls include time-limited failures. A time limit or a negotiated-congestion failure gives no structural impossibility certificate. The 10/10 results cover five designs on one enlarged direct-source fabric and include correlated seeds. They do not establish commercial-scale performance or unrestricted die-assignment generality.

The supplemental large-device controls used identical external contracts. Both incumbent reuse with full fallback and progressive repair completed 10/10. Free-die stock, permutation and forwarding each had eight ordinary routing failures and two timeouts. These 30 controls had published packings and placements. Across the ten full-forwarding external trials the median number of directed layer transitions in the verified RR trees was 619.5. The matched timing/cut and timing/cut/owner values were 676.5 and 674.5. [Resource and failure distributions](results/summary.json)
