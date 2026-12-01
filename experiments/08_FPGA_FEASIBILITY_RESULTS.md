# Two FPGA feasibility experiments

Both top functions passed native C simulation and Verilog C/RTL co-simulation with Vitis HLS/XSim 2022.2. Both fit easily on the U280 target as out-of-context logic. Both tested organizations have a substantial system-level disadvantage on the measured inputs. There is **no physical-card speedup measurement** for either one.

## Experiment and implementation results

|Metric|RCX first-word run length|Tile candidate filter|
|---|---:|---:|
|Invocation|256 × (64-bit word, 6 useful offset bits)|32 left × 32 right slots, each record six 32-bit fields|
|Output|256 one-byte lengths|32 × 32-bit masks, then host exact integer Euclidean refinement|
|HLS clock constraint / estimated period|5.000 / 3.649 ns|5.000 / 3.571 ns|
|HLS top latency / interval|259 / 260 cycles|1064 / 1065 cycles|
|Verilog cosim latency / interval|257 / 259 cycles|1060 / 1061 cycles|
|Testbench|3 transactions, 775 cycles total|18 transactions, 19,097 cycles total|
|HLS LUT / FF|498 / 96|1618 / 447|
|Placed OOC LUT / FF|253 / 93|842 / 436|
|HLS and placed BRAM / URAM / DSP|0 / 0 / 0|0 / 0 / 0|
|Router's estimated setup / hold slack at 5 ns|+0.913 / +0.050 ns|+1.941 / +0.042 ns|
|Measured operating clock or board throughput|Unavailable|Unavailable|

The first kernel identifies the contiguous same-color run in the first bitmap word, including offsets and no-transition cases. The native extractor owns cross-word continuation. It was selected because row/context traversal appeared in both real extraction profiles. The second kernel owns candidates by canonical shared tile, skips same-net or reversed IDs, and applies an L∞ distance bound in integer DBUs. The host refines Euclidean distance. It was selected because the x-sweep visited 46 million pairs and the grid lowered query cost substantially. The initial on-chip tests exercise geometric candidate generation, not KLayout's rule predicate.

Both use synchronous ap_memory arrays. The HLS loop target II=1 was achieved for the inner scans. Top-level intervals also charge task setup and output. No PCIe endpoints, HBM controllers, DMA overlap, board shell or bitstream are included. Vivado MCP in Tcl mode verified the target part. The route step reported completion and zero total negative slack, then Vivado aborted before the post-route report was written. Separate local batch runs reproduced the allocator error, including route from a saved placed checkpoint. The stacks mention the system device/license libraries. The exact cause is unresolved. Placed resources and the router's own **estimated** slack are retained. No formal post-route timing summary, achieved Fmax or measured clock is claimed. [HLS projects and reports](../fpga_architecture/synthesis/hls01/) · [word placement/route logs](../fpga_architecture/synthesis/split-word_run/) · [tile placement/route logs](../fpga_architecture/synthesis/split-tile_join/)

## Whole-input traffic and useful throughput

For the AES word trace, the host read 121,345 records, padded to 475 batches. Median warm read, pack, native C++ top and unpack took about 0.791, 0.595, 0.700 and 0.151 ms. All outputs matched a scalar bit oracle. At an assumed 200 MHz, one lane issues 256/259 × 200M ≈ 198 million results/s under ideal local memory. The full trace would require about 0.615 ms in this model. The optimized four-core CPU already took 0.0640 ms [0.0622,0.0652] for the same in-memory words. Packed H2D payload is 1,094,400 B, returned payload 121,600 B before protocol overhead. The measured extraction trace samples 1/32 calls and is a replay input. Its modeled clocks cannot be added to a measured extraction time to create an FPGA flow result. [Word pack/unpack and correctness](results/wordpack01/) · [in-memory CPU baseline](../profiling/summary02/words.csv)

|Input|Full-design tile tasks|Host parse + index, ms|Host pack, ms|Native C++ top, ms|Refine + sort, ms|Projected single-lane time at 200 MHz|
|---|---:|---:|---:|---:|---:|---:|
|GCD|430|0.94|0.50|0.83|0.20|2.28 ms|
|AES|43,522|96.32|63.53|82.05|15.01|230.88 ms|
|Ibex|53,754|99.66|69.75|95.21|12.55|285.16 ms|

Host values are medians after one warm-up, three process runs on one pinned core. AES pack range 63.47–66.18 ms, native top 81.89–83.46 ms and refine/sort 14.99–15.18 ms. The host reproduced the exact sorted lower-level rectangle-pair reference for each whole routed layout. Its measured C++ top time is a functional host execution of the hardware-oriented loops. The competing software design is the more efficient four-core grid at 122.16 ms total, with only 11.40 ms spent searching AES. Each hardware task pads to 1,024 pair slots, even if few are valid. At AES size, the two input blocks cost at least 66,849,792 B and masks 5,570,816 B, before scalar controls. Some records appear in several padded blocks. The cost remains even with a perfect arithmetic pipeline, unless the representation or scheduling changes. The HLS feasibility test uses denser blocks generated with its own fixture grid. Whole-design packing uses the same 8R grid as the CPU comparison. [Host records and resources](results/pack01/) · [HLS code and independent checks](../fpga_architecture/hls/)

Actual H2D, kernel time, D2H, device queue wait, HBM stalls and end-to-end elapsed are unavailable because XRT enumerated zero cards. Accordingly both requested ratios, CPU kernel time / measured FPGA kernel time and CPU complete time / measured FPGA complete time, are **unmeasured**. The estimates assume one active lane at the requested 200 MHz, continuous transactions and no memory stalls. No estimate of power or energy is inferred. The observed costs support retiring the standalone row scan and fixed padded tile checker. A future architecture must demonstrate a reduction in data prepared, moved or revisited. [Hardware discovery](../logs/environment.txt) · [architecture alternatives](../fpga_architecture/07_FPGA_ARCHITECTURE_OPPORTUNITIES.md)

The remote Inspire resource-discovery request also encountered an expired authentication session. Local results establish device visibility only on this node. Remote GPU availability could not be verified. [Scheduler diagnostic](../logs/inspire-doctor.log)
