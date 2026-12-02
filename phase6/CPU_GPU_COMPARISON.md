# Competing implementations on identical committed edits

Each backend receives the same OpenDB journal and publishes a caller-owned array of physical node IDs per threshold. Stock solves once per generation and answers four queries from the resulting vector. Sparse update baselines also share one solve across thresholds. The clean no-dump executable took 1,347 ms for the GCD replay and 104,344 ms for AES, including physical edits and native analysis, before external alarm publication. Binary identity, CPU model, input hashes, raw timings and full ordered-ID checks are retained.

| Nine supported commits, four queries each | GCD ms | AES ms | Output and validation |
|---|---:|---:|---|
| Stock native reconstruction, primary three-run medians | 368.65 | 29,942.69 | Native FP64 output |
| Prepared dense low-rank solution, four-thread publication, paired | 8.26 | 157.29 | Same port-response enclosure as indexed. Materialize the voltage vector once and scan for each threshold. |
| Indexed low-rank, paired with dense | 7.54 | 141.44 | Screen sorted margins and evaluate remaining rows |
| CHOLMOD factor update, full solve and four-thread scan, paired | 2.63 | 58.53 | Native-FP64 comparison, full IDs matched |
| CHOLMOD with a compiled four-thread residual certificate, paired | 4.79 | 114.20 | Fresh positive barrier, full-row current residuals and stamp uncertainty |
| Indexed in the same paired experiment as certified CHOLMOD | 7.61 | 142.42 | Same physical edits, limits, publication contract and CPU set |

Paired totals are medians of three sequential measurements per backend with process affinity fixed within each experiment. They include physical commit, response preparation on first use, verification and publication. Initial grid setup is separate. Entire-lifetime figures appear in AMORTIZATION_ANALYSIS. The ordinary CHOLMOD comparison uses FP64 predicates. The checked comparator adds an outward physical error guard and sends an ambiguous decision to the common reconstruction path. The indexed method loses the supported-prefix comparison even against the checked dense implementation on both designs. Dedicated end-to-end runs use disjoint CPU sets but share a host and memory subsystem. Record variations across fallback-heavy complete replays before interpreting small differences.

In the standalone numerical comparison, median AES times on nonzero-rank states were 115.48 ms for fresh SuperLU factorization plus 7.23 ms for its solve, 11.04 ms for CHOLMOD factorization with a reused ordering, 0.058 ms for changing the sparse Cholesky factor plus 2.18 ms for its solve, 0.73 ms for a prepared Woodbury vector, 0.39 ms for sequential rank-one vectors, and 25.12 ms for warm preconditioned CG. Building a missing response column, constructing matrix inputs and publishing alarms are outside those kernel times. Numerical controls use the same physically selected branches and independent post-edit native solutions.

IBM PG2 has 126,905 free variables. Replaying all 32 previous half-conductance changes at 1.4 V gave zero whole-grid global-bound acceptances. The per-node margin diagnostic retained 79,197 node evaluations across 4,060,960 candidate comparisons, with zero changed IDs in the independent full solves. The per-edge sorted crossing control also recovered all sets. These are matrix queries without physical transactions. Its performance cannot establish an OpenROAD ECO speedup.

The preserved Phase 5 file path for an original via deletion took median 88.34 ms on GCD and 5.21 s on AES, against about 40.28 ms and 2.74 s native. Those data include export and verification. Phase 6 reuses the original clean native fixtures and compares in-process physical transactions directly. [Phase 5 transaction results](../phase5/results/edit_transaction.csv)

The host is a two-socket Xeon Gold 6530. BLAS was limited to one thread in Python, OpenROAD used one worker and the compiled scan was measured at one and four workers. The process exposed neither an NVIDIA compute device nor an AMD KFD device. The OpenROAD binary's GPU build feature is insufficient to execute a GPU solver here. No GPU timing or superiority claim follows.

The final scan implementation also passed a constrained-team replay on both designs with four workers requested and the OpenMP team limited to two. The paired timing samples in the table use the three numbered repetitions with the requested team available. Additional raw traces retain the constrained-team publication check separately.
