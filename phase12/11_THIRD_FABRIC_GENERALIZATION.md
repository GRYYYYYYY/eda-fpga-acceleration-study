# Third fabric with partial feedback

The upstream fixed_k6_frac_N8_22nm PB and corresponding tile ports were frozen at commit d2dabb6 before trials. Its eight BLEs have six distinct input classes, partial output feedback, separate local and routing output muxes, two lanes, and guarded 6ble/5ble modes. The two-layer test wrapper comes from the existing experiment. This hybrid is an architectural topology experiment. Timing across the two local fabric families has no calibrated technology interpretation. [Frozen inputs and hashes](experiments/third-freeze.json) · [N8 XML](architectures/n8.xml)

The native PB echo reconciled 497 pins and 1,968 local arcs. Eight distinct one-minterm functions each depend on all six inputs, hence each occupies a wide BLE. Seven have remote pad sinks and the eighth has a local pad. Under all-wide guards, graph traversal from the primitive outputs reaches O[0], O[2], …, O[14], one per site. No vacant LUT can forward a hidden output. Independently tracing backwards from the output muxes yields the same result. With eight accessible pins O[0..7], only four wide sites can export. Seven distinct signals exceed that bound under every legal local repacking. [PB export](architectures/n8-pb.json.gz) · [Certificate](proofs/n8.json) · [Independent checker](solvers/check_n8.py)

| Same packing and placement, seeds 1 and 7 | Outcome |
|---|---|
| Full direct | 2/2 complete, physical pin identity and all LUT truth-table entries checked |
| Sparse direct | 0/2 complete, independent saturated-site refutation |
| Same sparse source mask plus native remote sinks | 2/2 complete, with three and four actual channel-to-IPIN crossings respectively |

Applying the direct-only cut to the remote-sink graph deliberately rejects verified routes. The third-fabric result establishes existence on a saturated fixture and a precise counterexample to an unqualified cut. Its generalized use in the online policy and its frequency on naturally packed N8 benchmarks remain open. Native baseline export also retained a placement abort after writing PB/RR exports. The full direct positive controls completed separately. [Native runs and actual trees](results/third) · [Checker output](logs/n8-proof.log)
