# What VTR 9.0.0 can test on a multi-die FPGA

**VPR can test whether a packed circuit can be placed and routed on a specified layered routing-resource (RR) graph.** The release includes different wiring rules for accessing another layer through a block pin or through a switch block. Which rule a design uses matters more to a pin-capacity experiment than the number of layers. A successful route establishes connectivity and capacity under that graph and the architecture's pin-equivalence assumptions. Package geometry, thermal response and clock skew need their own evidence. [Upstream release](https://github.com/verilog-to-routing/vtr-verilog-to-routing/releases/tag/v9.0.0) · [Released architecture descriptions](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/README.md)

## What the released examples exercise

| Question | Stock representation and evidence | Interpretation for an experiment |
|---|---|---|
| Can blocks occupy different layers? | A named `fixed_layout` supplies common width and height. Each `layer die="…"` carries its own tile rules. The simple `FPGA3D` layout puts CLBs on layer 0 and perimeter I/O on layer 1. Its `auto_layout` has no layer tags. [Simple layout](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/simple_arch/3d_k4_N4_90nm.xml#L61-L80) | Select `--device FPGA3D` explicitly for this example. An I/O-to-logic path then forces a layer crossing. |
| Can only some outputs reach a remote track? | The limited-OPIN Koios example marks `clb.O[5:0]` on the right and `clb.O[15:10]` on the bottom with `layer_offset="1"`. Twelve of twenty CLB outputs acquire direct remote access. Each still has local access. The physical port has `equivalent="instance"`. [Pin mask](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml#L134-L151) · [Layer test](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/libs/libarchfpga/src/physical_types_util.cpp#L673-L689) | Test distinct driving nets, legal FLE slot assignments and selected physical OPINs. The mask of twelve alone says little about a particular packed cluster. The full-OPIN variant supplies a control. |
| Can a net cross after travelling on its home die? | The Stratix IV-like `3d_SB_inter_die` example uses custom permutation functions such as `la` and `ru` and wire-to-wire rules for L4/L16 segments. The RR builder groups tracks through pairs of auxiliary channel nodes. [Example switch block](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/stratixiv_3d/3d_SB_inter_die_stratixiv_arch.timing.xml#L48254-L48302) · [Generated edges](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vpr/src/route/rr_graph2.cpp#L2293-L2346) | A local-only OPIN can potentially reach a remote sink via a switch block. Count shared crossing resources and routed usage at each site before imposing a source-pin budget. |
| Can the two dies have different resources? | The released base-NoC architecture sets `has_prog_routing="false"` on die 0 and puts a 10×10 hard mesh there. Die 1 carries programmable fabric. The other NoC example specifies a 7×7 mesh on each of layers 0 and 1. [Base-die layout](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/stratixiv_3d/3d_10x10_noc_base_stratixiv_up.xml#L4908-L4925) · [Two-layer mesh](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/stratixiv_3d/3d_full_OPIN_inter_die_3dnoc_stratixiv_arch.timing.xml#L48627-L48630) | Type availability and assignment to hard router sites can constrain placement independently of net cuts. NoC traffic demands and programmable nets use different routing models. |
| Can routing delay change with the interface? | In the limited-OPIN XML, the L4 local and inter-layer drivers specify `Tdel` of 98.77 and 171.77 ps. Their 73 ps difference is an input assumption. Both L4 metal parameters are zero in this file. [Switch and segment definitions](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml#L493-L518) | Vary calibrated parameters and report routed timing. A switch-delay delta alone cannot establish end-to-end latency, power, or the delay of a particular package. |

The logical and physical meanings of “3D” diverge for side-by-side dies, different pitches, and an FPGA connected to a fixed ASIC. Placement constraints can partition the grid while leaving fabric wires free to cross the boundary. A lateral experiment needs an explicit seam with inventoried links. A stacked experiment needs the intended layer pairs. An FPGA+ASIC experiment also needs a fixed endpoint and timing contract. The implementation details and physical evidence requirements are in the companion reports. [VPR source and data model](02_VPR_SOURCE_AND_DATA_MODEL.md) · [Physical model limitations](03_PHYSICAL_MODEL_LIMITATIONS.md)

## Local release and executable

The release tag resolves to `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07`. A fresh build from the verified local archive is available at `../.phase9-cache/native-v9.0.0/bin/vpr` with a clean source and input tree at `../.phase9-cache/native-v9.0.0/source`, both relative to `phase9`. Its version banner uses the release's archive fallback `9.0.0-dev+unkown`. The archive verification and build record establish its provenance. [Release tag](https://github.com/verilog-to-routing/vtr-verilog-to-routing/releases/tag/v9.0.0) · [Build and archive verification](BUILD_RECORD.md)

The earlier parser probes used the TilePlace executable below. It prints the full release revision, but its CMake tree has a local change to version stamping. The earlier trace compared 1,631 selected archive members against that expanded tree and reported zero differences. The hashes distinguish the historical probe binary from the clean experiment build. [Historical probe transcript](../../.phase9-cache/workers/vtr.log) · [Binary provenance](BUILD_RECORD.md)

Run this setup from `phase9`. All input variables then have absolute paths.

```bash
rev=8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07
third_party=$(realpath ../../FPGA_Acc/projects/tileplace/third_party)
historical_vpr="$third_party/vtr-verilog-to-routing-$rev/build_tileplace_vpr/vpr/vpr"
native=$(realpath ../.phase9-cache/native-v9.0.0)
vpr="$native/bin/vpr"
flow="$native/source/vtr_flow"
simple="$flow/arch/multi_die/simple_arch/3d_k4_N4_90nm.xml"
c17="$flow/benchmarks/blif/4/C17.blif"
noc_arch="$flow/arch/multi_die/stratixiv_3d/3d_full_OPIN_inter_die_3dnoc_stratixiv_arch.timing.xml"
clique="$flow/benchmarks/noc/Synthetic_Designs/complex_64_noc_clique/complex_64_noc_clique"
VPR_LOG_FILE= "$vpr" --version
sha256sum "$vpr" "$historical_vpr" "$third_party/downloads/vtr-$rev.tar.gz"
```

| Artifact | SHA-256 |
|---|---|
| Clean VPR executable | `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6` |
| Historical VPR executable | `a90dc1b3380ebda705e85f176db0cc3d6be1b71ab9ee887db819febc8b62bafc` |
| VTR source archive | `b606c9014099b091e1857ad546f5ac3b06d39c3a59bb5088e3edde3390edc886` |

## Observed parser checks

```bash
VPR_LOG_FILE= "$vpr" "$simple" "$c17" --device FPGA3D \
  --route_chan_width 64 --disp off --exit_before_pack on

VPR_LOG_FILE= "$historical_vpr" "$noc_arch" "$clique.blif" --device EP4SE820 \
  --noc on --noc_flows_file "$clique.flows" --exit_before_pack on --disp off
```

The C17 invocation was repeated with both binaries. Each reported 9 blocks, 7 nets and a timing graph with 17 nodes and 18 edges, then exited before packing. The earlier NoC invocation also succeeded at that exit, with 249,332 nets and about 1.6 GiB peak RSS. Both used default timing constraints after VPR could not find a circuit SDC. In `vpr_flow` this exit precedes packing, device creation, reading traffic flows, placement and routing. Consequently the NoC check confirms the architecture/circuit inputs pass initialization. Validation of flow endpoints requires continuing through device creation. [Flow order](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vpr/src/base/vpr_api.cpp#L371-L452) · [NoC setup](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vpr/src/base/vpr_api.cpp#L562-L571) · [Prior command output](../../.phase9-cache/workers/vtr.log)

## Reproducible experiments beyond the parser checks

These are commands for a new run. The audit did not measure their routing or placement outcomes. Use separate output directories to retain each graph and run's packed netlist, placement, route and timing reports.

```bash
# Small forced-crossing fabric run and matching RR graph
(
  cd "$(mktemp -d)" || exit 1
  pwd
  "$vpr" "$simple" "$c17" --device FPGA3D --seed 1 --num_workers 1 \
    --route_chan_width 64 --disp off --write_rr_graph rr.xml
)

# Hard NoC pack/place, using the inputs and stages of the release regression
(
  cd "$(mktemp -d)" || exit 1
  pwd
  "$vpr" "$noc_arch" "$clique.blif" --device EP4SE820 --noc on \
    --noc_flows_file "$clique.flows" --noc_routing_algorithm xy_routing \
    --pack --place --disp off
)
```

For the first experiment, inventory directed cross-layer RR edges by source type, sink type, layer pair and switch ID. Then join route-tree node IDs to that graph to identify which resources each routed net used. C17 forces I/O crossings on this device and exercises the graph at small scale. For a pin-class study use `blif/6/C880.blif` and `blif/6/alu4.blif` with the limited-OPIN Koios XML and a matched packing control. The Stratix IV-like switch-block regression gives a separate recipe at width 300, `--custom_3d_sb_fanin_fanout 60` and `--router_lookahead map`. Its local Titan benchmark directory contains the UCSB FIR BLIF and SDC, although the regression names more circuits. Copy or explicitly select the intended SDC for timing comparisons. [Phase 9 experiment design](../experiments/PREREGISTRATION.md) · [Switch-block regression](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/tasks/regression_tests/vtr_reg_nightly_test7/3d_sb_titan_other_auto_bb/config/config.txt) · [NoC regression](https://github.com/verilog-to-routing/vtr-verilog-to-routing/blob/8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/vtr_flow/tasks/regression_tests/vtr_reg_nightly_test5/vpr_3d_noc_clique_topology/config/config.txt)
