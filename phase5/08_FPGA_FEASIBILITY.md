# U280 feasibility and complete cost

Both new tops passed C simulation, HLS synthesis and Verilog C/RTL co-simulation for **xcu280-fsvh2892-2L-e**, target period 5 ns. Vivado and Vitis HLS are 2022.2. XRT 2.14.354 enumerated **zero devices**. Local GPU device nodes were absent. Vivado MCP reported no active sessions; the HLS flow used headless 2022.2 Tcl and XSim. The unified-IDE `vitis-run` workflow in the Ross skill is unavailable in this installation. These experiments used memory ports, without a shell bitstream, routed timing or physical measurements. [Inventory](logs/host.txt) · [Flow](fpga/flow.tcl) · [Testbench](fpga/check.cpp)

|Top|Independent fixture comparison|Verilog co-sim cycles|HLS estimated period|BRAM18 / DSP / FF / LUT / URAM|
|---|---|---:|---:|---:|
|incidence_sweep|4,096 actual ordered AES records and 1,637 native point flags. Split the stream into two calls, reset first, retain state for second.|62,285 total; 30,880–31,404 per call|3.410 ns|18 / 0 / 1,113 / 3,271 / 0|
|rail_screen|2,048 actual branch/strength operands compared with the conservative host predicate; full numeric reference checks are a separate test.|2,055|3.363 ns|0 / 16 / 1,119 / 408 / 0|

Synthesis estimates exclude accelerator-shell logic and DMA. Simulated cycle counts include test transactions with ideal memory interfaces. The geometry top's variable loop bounds yield no universal latency in synthesis. The rail scan requests II=1. A single co-sim result cannot establish achieved sustained PCIe throughput. [Geometry reports](fpga/incidence_sweep) · [Rail reports](fpga/rail_screen)

### Transaction models

Model at the requested **200 MHz**, assuming sequential transfers, an *assumed* effective 12 GB/s each way, zero queue time, and the observed host representations. H2D and D2H below are estimates. HBM/PCIe stalls, launches, any pinning or allocation, ABI conversion and shell integration would add time. All actual H2D, D2H, on-card execution, physical throughput and physical end-to-end speedup fields are unmeasured.

|Boundary|Host preparation|H2D|Device|D2H|Integration|Comparison|
|---|---:|---:|---:|---:|---:|---|
|Nangate AES sharedness, 561,147 events / 203,727 queries|80.62 ms measured x-sweep packing|2,244,588 B ≈0.187 ms|≈42.7 ms if the co-sim prefix's 15.21 cycles/event extrapolates|203,727 B ≈0.017 ms|0.09 ms scatter, measured|≈123.6 ms before launches. Packed 4-core R-tree takes 41.54 ms. Even free device execution loses on this host representation.|
|2,048 prepared rail proposals|≈4.0 µs transpose on host|65,536 B ≈5.46 µs|10.275 µs from RTL cycles|2,048 B ≈0.17 µs|≈1.6 µs to collect rejections|≈21.5 µs plus fallback. CPU compare ≈1.3 µs on the same packed arrays; preparation, integration and fallback apply to both.|

For an illustrative cold AES IR/EM transaction, substitute the classified stage into the native 3,061 ms measurement: 3,061 − 190 + 123.6 ≈ **2,995 ms** for the modeled device path versus **2,913 ms** with the measured R-tree substituted instead. This assumes identical in-process object conversion and publication costs, and the estimated device time can change with event order. The model gives no end-to-end FPGA advantage. On Sky130, the faster measured row-index CPU makes the device comparison harder. [Measured stage costs](05_PROFILING_RESULTS.md) · [Host scatter/scan](results/sweep_totals.csv)

For rail queries, add baseline construction, factor/barrier setup amortized across the actual query count, physical edit-to-stamp validation, rejected solves, output assembly and any epoch change. In the final 2,048-record fixture, 834 records require fallback. At the measured batch scale of only 32 independent AES queries, the complete warmed four-worker CPU screening plus fallback took 17.33 ms against 23.90 ms for unconditional rank-one responses. Replacing the comparison cannot remove solve and state-management costs. The native physical-edit/export transaction is still slower than ordinary native reanalysis. [Host measurements](results/screen_host.csv) · [Native edit-to-answer costs](results/edit_transaction.csv)

A board test of these exact standalone kernels has low research priority. A changed decision would require an integrated representation that eliminates CPU preparation and exposes enough same-epoch work; a successful board comparison would include warmed CPU indexes, device startup, transfers, fallback, final flags/voltages and native EDA commit.
