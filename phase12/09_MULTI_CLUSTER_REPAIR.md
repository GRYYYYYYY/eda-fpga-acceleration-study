# Joint repair under a shared track budget

The original proposed experiment expected shared first-entry tracks. Reading the native graph found 5,498 eligible wide-output first entries on layer zero of the full direct graph and zero shared between CLBs. The revised fixture preserves two distinct private entries and constrains their outgoing edges to a common receiving-die channel. This deliberately deletes planar edges from the parent graph. The positive and negative arms have identical planar topology. They differ by exactly one original directed cross-layer arc. [Frozen protocol and amendment](experiments/protocol.md) · [Parent and interventions](architectures/global.json)

| Signal | Source | Private entry in negative | Compulsory downstream track | Positive alternative |
|---|---|---:|---:|---:|
| a | (4,3,0) | 32485 | 24031 | 24709 via OPIN node 3534 |
| b | (4,4,0) | 32511 | 24031 | Same options as negative |

Each signal drives its own remote output pad and the remote third LUT. Each can route in isolation. The joint negative would require occupancy two on node 24031. The augmented graph adds edge (3534,24709,4), including the native switch ID. Independent deletion of the original separator then fails for a, as required by the positive mutation test.

Independent original bindings select O[9] at both sources and fail even in the positive graph. Global assignment reserves the unique shared track for b and changes a to O[0]. One legal FLE move suffices. Direct deletion proofs used every possible source pin. Matching success required an actual PB change, a native complete route and capacity checks on the resulting trees. The positive routed at both seeds. Delay and wirelength were 2.605 ns and 135 at seed 1, 2.749 ns and 134 at seed 7. [Seed 1](proofs/global-1.json) · [Seed 7](proofs/global-7.json) · [Native flows](results/global)

The general staged driver tries a low-disturbance permutation against a joint allocation, then a common accessible mask and a second matching check. It commits a changed packed netlist only when the resulting bindings pass that check, otherwise it defers to native routing on the incumbent. The general driver reproduced the constructed repair without receiving the desired FLE index. Its natural benchmark outcomes matched independent online repair. No benchmark prevalence estimate follows from the deliberately constructed pair. [Staged algorithm](global_model/staged.py) · [Staged decisions](results/staged)
