# Hardware decision

Keep the CPU implementation as the reference. For the ordinary M2 rules, the retained-state CPU method missed the 2× continuation target on both designs. The remaining edge work is too small to justify starting an FPGA implementation on this evidence.

|Marker-active forward p95|Observed CPU|Ideal zero-time edge stage|Maximum ratio for this stage-elimination model|
|---|---:|---:|---:|
|FIFO, 140 DBU|3.570 ms|2.951 ms|1.21×|
|MDIO, 140 DBU|2.364 ms|1.993 ms|1.19×|
|FIFO, stress 1,000 DBU|7.518 ms|2.949 ms|2.55×|
|MDIO, stress 1,000 DBU|8.531 ms|3.067 ms|2.78×|

For each original timed call, remove its measured edge/marker interval on local repairs and retain the entire time on full fallbacks. Take paired medians and percentiles **after** this subtraction. This deliberately favorable calculation sets device execution, transfer, bank conflicts and device-side result reconciliation to zero. It also gives the device credit for the CPU marker bookkeeping inside the removed interval. Raw reachability, polygon merge, materialization, validation and publication still run. A real split additionally pays initial state loading, update transport, result transport, device maintenance, host/device epoch synchronization, and recovery after fallback. These costs were not measured. The ratios apply only to this partition. [Calculation](src/bound.py) · [Derived values](results/zero-stage01.json)

A resident device would need directed edges with owner generations, postings on positive parents, partial-pair rectangles and visibility or reference counts. At 140 DBU there are approximately 10.4k and 6.6k edges on the two controlled designs and initially 13 and two partial-pair records. At 1,000 DBU there are initially 14,835 and 9,985 partial records. Measured packed array payload including CSR pointers was 0.93 MB and 0.63 MB for the partial representation at the stress distance, before an envelope index. The diagnostic grid and arrays together occupied 7.03 MB and 4.50 MB in the instrumented Python representation. Those values guide capacity estimates and are not BRAM figures. Variable third-edge fanout, random index updates and multi-producer retirement must all complete before publishing an epoch. The wider distance increases available work, but its observed frequency under an actual applicable deck is unknown. [State census](results/strata03.json)
