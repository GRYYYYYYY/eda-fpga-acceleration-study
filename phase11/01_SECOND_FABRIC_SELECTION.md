# Selecting independent CLB topologies

The primary transfer test uses the released timing/k6_frac_N10_40nm CLB. The site count happens to match Phase 10. Its feedback crossbar, fracture input organization, wide-mode exit count and FLE-to-pin ordering differ. Each property changes the legal assignment problem. A second candidate, the released multi_die/simple_arch/3d_k4_N4_90nm CLB, has one exit per BLE. It tests whether observed failures require multiple output lanes. Both local PB subtrees were frozen before primary runs. Their canonical XML hashes, release paths and complete experimental XML hashes are recorded together. [Provenance](architectures/provenance.json) · [Freeze protocol](experiments/protocol.md)

| Local property | Phase 10 reference | Primary K6/N10 | Additional K4/N4 |
|---|---|---|---|
| LUT organization | Fractured FLE, selective feedback/input banks | 10 sites, one LUT6 or two LUT5 sharing the five inputs | Four independent LUT4 sites |
| Wide output path | Two lanes on the reference wide element | Only first lane from each wide site | One output per site |
| Root pin ownership | Adjacent pairs | Two banks, indices j and j+10 | One index per BLE |
| Driver equivalence | Instance equivalent, with observed route-time rebinding | No root driver equivalence | Instance equivalent |
| Crossbar evidence | Archived paired cases with full-control witnesses | All root inputs and FLE exits reach every FLE input | All root inputs and BLE exits reach every BLE input |

The experiment changes the device wrapper for the primary released PB to provide two layers and explicit inter-layer RR edges. Each candidate uses a 12×12 grid, 200 CLB sites and width 100. Architecture development selected the concentrated mask. The distributed mask, misex3 and C1355 were held out from policy development. Both the native LUT4-mapped circuit inputs and their original six-input counterparts are retained. Comparisons across LUT technologies are descriptive. Within-fabric causal pairs always use the same mapped BLIF and placement. [Primary XML](architectures/frac.xml) · [K4 XML](architectures/simple.xml) · [Input hashes](experiments/inputs.sha256)
