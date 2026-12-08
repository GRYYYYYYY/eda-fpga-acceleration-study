# Native VPR handoff for P9-EGRESS

**Ready for the run owner.** The clean VTR v9.0.0 archive builds a serial VPR for the preregistered study. The published ELF passed `--version` and `--help`. The native-build worker ran zero circuits.

```sh
SOURCE=/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/EDA_FPGA_Acceleration/.phase9-cache/native-v9.0.0/source
VPR=/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/EDA_FPGA_Acceleration/.phase9-cache/native-v9.0.0/bin/vpr
ARCH="$SOURCE/vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml"
BLIF_DIR="$SOURCE/vtr_flow/benchmarks/blif/6"
printf '%s  %s\n' 5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6 "$VPR" | sha256sum -c -
```

| Artifact | Identity |
| --- | --- |
| VTR commit embedded in archive | `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07` |
| VTR source tar SHA-256 | `b606c9014099b091e1857ad546f5ac3b06d39c3a59bb5088e3edde3390edc886` |
| Published VPR SHA-256 | `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6` |
| Selected XML SHA-256 | `ee7c87cef9b4047a6fafeac62e8c7d374d3e14f585a6b26b0cd02c5fc8230931` |
| C880.blif SHA-256 | `2949e57cda978687c68219b8e70e7c45574fcec3a27b7b8d6d6a0c9379417f40` |
| alu4.blif SHA-256 | `2185293592657ff0b965c5c3582bebf10d1c60dcc0e86bdf9664491febbef3c3` |

The stock archive lacks Git metadata. Its unmodified version code prints `9.0.0-dev+unkown`. The tar checksum matches the archived upstream acquisition record. All VTR members in the published source and the compiler source tree match the tar. The only extra files in the compiler source belong to the separately verified Catch2 archive. Build commands and verification logs are in [BUILD_RECORD.md](../../phase9/vtr/BUILD_RECORD.md).

## Proposed invocation for the approved Tier 2 runner

Use a fresh output directory per invocation and the run controller's 4 GiB memory review threshold. The command below illustrates one of the eight preregistered cases. Sweep `circuit` over `C880 alu4`, `seed` over `1 7` and `util` over `clb:1.0,1.0 clb:1.0,0.6`. Repeat one completed case in a separate directory for functional agreement.

```sh
circuit=C880
seed=1
util=clb:1.0,1.0
# Start in a fresh case directory under the run controller.
# time.tsv records the termination code, elapsed seconds and maximum RSS in KiB.
/usr/bin/time -f '%x\t%e\t%M' -o time.tsv \
  timeout -k 5s 300s "$VPR" "$ARCH" "$BLIF_DIR/$circuit.blif" \
  --pack --place --route --analysis --device auto --timing_analysis on \
  --route_chan_width 300 --num_workers 1 --seed "$seed" \
  --target_ext_pin_util "$util" > console.log 2>&1
```

Retain the native log, `.net`, `.place`, `.route`, device dimensions and exit status, including for incomplete cases. The automatic layout defines dies 0 and 1. The XML and stock RR builder permit remote CLB OPIN-to-channel edges on `O[0..5]` and `O[10..15]` and retain same-layer eligibility on all 20 pins. A right-side crossing goes to CHANY and a bottom-side crossing to CHANX. Actual edges depend on available channels and Fc. This is a source-derived expectation. Circuit placements, crossing incidence and routing success are unmeasured here. Use distinct source nets and sink placements for demand. Instance-equivalent output selection can differ from the packed binding.

The BLIF holdouts are `apex4.blif` and `misex3.blif` under the same BLIF directory. The external-family reserve is `vtr_flow/benchmarks/verilog/koios/softmax.v` and the complementary released architecture is `vtr_flow/arch/multi_die/stratixiv_3d/3d_SB_inter_die_stratixiv_arch.timing.xml`, both relative to SOURCE. All seven released input digests matched [input_lock.json](../../phase9/experiments/input_lock.json). See the [preregistration](../../phase9/experiments/PREREGISTRATION.md) and [pre-execution amendments](../../phase9/experiments/PROTOCOL_ADDENDUM.md).
