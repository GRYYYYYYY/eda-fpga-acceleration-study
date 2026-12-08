# Registered control and hard-block boundary

Ten distinct essential six-input functions drive ten associated rising-edge FFs initialized to zero. The fixture fixes the compute tile and the output pads so that nine registered Q signals must cross. The PB graph provides one legal D predecessor for each selected wide FF. With ten occupied wide LUTs, the physical Q path reaches one first-lane output per slot and no spare wire LUT can forward another signal. Six such outlets are accessible under the concentrated mask. This gives a registered sparse refutation independently checked by native mode and path enumeration. [BLIF](fixtures/tenff.blif) · [Location constraints](fixtures/tenff.xml) · [Certificate and witnesses](proofs/registered.json)

| Two seeds, same registered fixture | Full direct | Sparse direct | Sparse + remote IPIN | Sparse + switch-box |
|---|---:|---:|---:|---:|
| Complete native routes | 2/2 | 0/2 | 2/2 | 2/2 |
| Source/input disagreements on successful routes | 0 | — | 0 | 0 |

The verifier follows the D signal, shared clock and correct Q output and checks edge polarity and initial state. Negative controls alter edge polarity, initialization and clock identity. This establishes the result for the tested associated LUT/FF case. The two seeds reuse one logical fixture. Arbitrary registered repacking, asynchronous reset, enable, multi-clock compatibility and other families require further native fixtures and adapters. [Registered checker and native launcher](source/registered.py) · [Native run log](logs/registered.log)

DSP datapath registrations, cascade ports and pipeline modes, and BRAM clocks, address/write controls and port asymmetries have no validated adapters here. Those primitive families are deferred. Neither the combinational partition cut nor the registered Q cut establishes a result for them.
