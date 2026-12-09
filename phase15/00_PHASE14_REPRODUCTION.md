# Reproduction of the Phase 14 release

A new checkout at `c87d2fdc5ad7faa67dc649755ffce8b664ae2137` rebuilt the parent overlays and executed the complete Phase 14 replay against VTR `8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07`. The original executable SHA-256 is `5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6`. The native runs used the frozen architecture XML, RR files, BLIFs, width 100, original SDC/default virtual clocks, one worker and original seeds. The full replay checks both outcome metadata and deterministic physical outputs. [Replay program](../phase14/source/replay.py) · [Toolchain and input provenance](../phase12/source/environment.json) · [Fresh receipt](logs/phase14-replay/receipt.json)

| Replayed experiment | Result |
|---|---|
| N10 multilevel timing/cut vs timing/cut/owner, permutation | 5/22 and 15/22 |
| Identical assignment comparison with native forwarding | 20/22 and 20/22 |
| Original fixed N10 contracts | 3/8 permutation, 8/8 for each of four forwarding policies |
| Phase 14 held-out panel | Both forwarding arms completed 8/10. Both spla reference packings required 273 CLBs on the 200-CLB device. |
| N8 direct sparse | Forwarding completed 8/8 under each matched assignment |
| alu2 seed 1, forwarded margin contract | Native placement reproduced 4.89318 full vs 4.84188 incremental |
| C880 forced failures | 23 shadow rollbacks, successful final route |
| Independent PB/RR checks | 530 completed runs, zero checker errors |

The fresh run compared 889 native records, 40 upstream failure records, 3,955 deterministic physical digests, 536 assignments and 58 exact witness/certificate files. The 298 matched proposals were also regenerated. Native receipts under the historical release retain original full command lines and inputs. Phase 15 retains new stage logs and the comparison receipt. [Replay logs](logs/phase14-replay) · [Historical evidence](../phase14/decisions/PHASE14_FINAL_DECISION.md)
