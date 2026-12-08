# Stock VPR v9.0.0 build for P9-EGRESS

**Ready for Tier 2.** The executable below was compiled from the user-specified local Git archive for commit `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07` and copied byte-for-byte from the successful link output. Build parallelism was 12. VPR runtime is serial, as preregistered. The native-build worker ran only CLI identification and help probes.

| Run artifact | Absolute path or digest |
| --- | --- |
| Executable | `/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/EDA_FPGA_Acceleration/.phase9-cache/native-v9.0.0/bin/vpr` |
| Executable SHA-256 | `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6` |
| Clean source and run inputs | `/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/EDA_FPGA_Acceleration/.phase9-cache/native-v9.0.0/source` |
| Source archive | `/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/FPGA_Acc/projects/tileplace/third_party/downloads/vtr-8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07.tar.gz` |
| Source archive SHA-256 | `b606c9014099b091e1857ad546f5ac3b06d39c3a59bb5088e3edde3390edc886` |

## Provenance

1. The VTR archive's Git PAX comment identifies the full release commit above. The SHA-256 of the compressed archive matches the historical upstream acquisition record under `dependencies.vtr_source_archive`. [Acquisition record](../../../FPGA_Acc/projects/tileplace/experiments/vpr_eigen_build_2026-08-31.json)
2. The standard TilePlace binary at `third_party/vtr-verilog-to-routing-8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07/build_tileplace_vpr/vpr/vpr` reports the release revision and hashes to `a90dc1b3380ebda705e85f176db0cc3d6be1b71ab9ee887db819febc8b62bafc`. This matches the historical frozen correctness binary. Its CMake source tree contains an edit to `libs/libvtrutil/cmake/modules/configure_version.cmake` that embeds the caller's `VTR_ARCHIVE_REVISION`. The edited file hashes to `24a5636f7ed7c33da96c9bc1379bf209865d8f96056b3ecbda990f19bf0961eb`, and the release file hashes to `993f2ab5efc15714fae00ed0d7002d2927d180d660bce9929770a0a2c6983a90`. This verifies the historical binary's identity and leaves its pristine-source lineage unproven. A fresh build supplies the run artifact. [Historical binary record](../../../FPGA_Acc/projects/tileplace/experiments/vpr_timing_export_build_2026-08-31.json)
3. Two independent extractions supplied the published source and the compiler input. Each matched all 15,613 regular files by SHA-256 and executable bits, 110 symlink targets and 1,866 directory entries in the archive, excluding its top-level wrapper. The published source has zero additional entries. The compiler tree adds only the contents of the local Catch2 archive under the empty submodule directory `libs/EXTERNAL/libcatch2`. Those 559 files and 37 directories also passed the member check. [Archive verification](build-evidence/verify-archive.log)
4. The unmodified release sets the version suffix to `dev` and spells the revision fallback `unkown` when Git metadata is absent. The executable reports `9.0.0-dev+unkown`, build timestamp `2026-12-08T09:42:36` and `Release VTR_ASSERT_LEVEL=2`. Both the link output and the 7,945,952-byte published ELF hash to the digest above. `--version` and `--help` exited 0. The help lists the required stage, timing, device, worker, seed, packing and route-width options. The loader resolved all runtime libraries on this host. [Version output](build-evidence/version.txt) · [CLI help](build-evidence/help.txt) · [Runtime libraries](build-evidence/ldd.txt)

## Offline build

The build used the cached CMake 3.30.5, GNU Make 4.3, GCC/G++ 11.4.0, Bison 3.8.2, Flex 2.6.4, GNU M4 1.4.18, system Eigen 3.4.0 headers and zlib 1.2.11. The external Catch2 archive was `downloads/catch2-119a7bbe53ae8959f51c021c63bbd5a1734c5261.tar.gz`. Its PAX commit is `119a7bbe53ae8959f51c021c63bbd5a1734c5261` and its SHA-256 is `29f0fdb16a283f83f07972a564ac1da3632ce779e6341d4ce790dc9d68156270`. CMake selected serial execution because TBB was absent. The target was `vpr`. [Configuration](build-evidence/configure.log) · [CMake cache](build-evidence/CMakeCache.txt) · [Build transcript](build-evidence/build.log) · [Link command](build-evidence/vpr-link.txt)

The following commands reproduce the build in a fresh scratch directory. The build recorded here used `/tmp/phase9-native-vpr.WG8xVScv`. Each rebuild embeds its own timestamp.

```sh
set -eu
tp=/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/FPGA_Acc/projects/tileplace/third_party
archive="$tp/downloads/vtr-8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07.tar.gz"
catch="$tp/downloads/catch2-119a7bbe53ae8959f51c021c63bbd5a1734c5261.tar.gz"
cm="$tp/cmake-3.30.5-linux-x86_64/bin/cmake"
scratch=$(mktemp -d /tmp/phase9-native-vpr.XXXXXXXX)
mkdir "$scratch/src"
tar -xzf "$archive" --strip-components=1 -C "$scratch/src"
tar -xzf "$catch" --strip-components=1 -C "$scratch/src/libs/EXTERNAL/libcatch2"
export GIT_CEILING_DIRECTORIES="$scratch"
"$cm" -S "$scratch/src" -B "$scratch/build" -G 'Unix Makefiles' \
  -DCMAKE_C_COMPILER=/usr/bin/gcc -DCMAKE_CXX_COMPILER=/usr/bin/g++ \
  -DCMAKE_BUILD_TYPE=Release -DVTR_IPO_BUILD=off -DVTR_ASSERT_LEVEL=2 \
  -DVPR_USE_EZGL=off -DVPR_USE_SERVER=OFF -DVPR_USE_SIGNAL_HANDLER=OFF \
  -DVPR_ANALYTIC_PLACE=OFF -DVPR_ENABLE_INTERCHANGE=OFF \
  -DVTR_ENABLE_CAPNPROTO=OFF -DWITH_ABC=OFF -DWITH_ODIN=OFF -DWITH_PARMYS=OFF
"$cm" --build "$scratch/build" --target vpr --parallel 12
cd "$scratch"
VPR_LOG_FILE=/dev/null build/vpr/vpr --version
VPR_LOG_FILE=/dev/null build/vpr/vpr --help > help.txt
sha256sum build/vpr/vpr
```

To check the published binary and revalidate the extraction against the local archive on this host, run the following commands with `tp` and `archive` defined as above. The original compiler and build directories were temporary. All input data and executable paths required for the actual run are under the persistent cache.

```sh
release=/inspire/hdd/project/siinovarch-fpga-chip/guoruiyuan-253208540291/EDA_FPGA_Acceleration/.phase9-cache/native-v9.0.0
(cd "$release" && sha256sum -c logs/vpr.sha256)
python3 "$release/logs/verify-archive.py" "$archive" "$release/source"
```

## Preregistered architecture and circuits

The development architecture is `vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml`, SHA-256 `ee7c87cef9b4047a6fafeac62e8c7d374d3e14f585a6b26b0cd02c5fc8230931`. Its automatic layout defines dies 0 and 1. The development circuits are `vtr_flow/benchmarks/blif/6/{C880,alu4}.blif`. All seven materialized development and reserve assets match the frozen input digests. The handoff gives the proposed invocation, run controls and holdout paths. [Preregistration](../experiments/PREREGISTRATION.md) · [Input lock](../experiments/input_lock.json) · [Run handoff](../../.phase9-cache/workers/native-interface.md)

The XML gives `layer_offset="1"` to `clb.O[5:0]` on the right and `clb.O[15:10]` on the bottom. Each FLE drives two consecutive CLB outputs. Slots 0, 1, 2, 5, 6 and 7 each have two directly crossing pins. The remaining four slots have zero. The stock parser assigns the 40 inputs before the 20 outputs, so the eligible physical CLB OPIN PTCs are 40–45 and 50–55. [Architecture](../../.phase9-cache/native-v9.0.0/source/vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml) · [Pin numbering and offset parsing](../../.phase9-cache/native-v9.0.0/source/libs/libarchfpga/src/read_xml_arch_file.cpp)

The stock layer predicate accepts the source layer for every pin and accepts the offset layer modulo the layer count. The unidirectional RR builder enumerates those layers, locates channel nodes on each target layer and uses the between-dice OPIN switch for a remote edge. This predicts selective physical OPIN-to-channel crossing in either direction, subject to segment, location and Fc. No graph was generated or routed in this build task. In the XML, `equivalent="instance"` gives the output port a shared RR SOURCE. A physical crossing alone cannot identify the packed driving FLE. [Layer predicate](../../.phase9-cache/native-v9.0.0/source/libs/libarchfpga/src/physical_types_util.cpp) · [OPIN fanout](../../.phase9-cache/native-v9.0.0/source/vpr/src/route/rr_graph.cpp) · [RR edge creation](../../.phase9-cache/native-v9.0.0/source/vpr/src/route/rr_graph2.cpp) · [Instance-equivalence semantics](../../.phase9-cache/native-v9.0.0/source/doc/src/arch/reference.rst)
