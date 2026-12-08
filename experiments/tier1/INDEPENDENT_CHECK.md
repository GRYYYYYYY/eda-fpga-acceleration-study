# Independent Tier 1 reproduction

The 12-pin scalar budget accepts 46 of the 66 unordered demand states. A scalar miss is a state the budget accepts for which no assignment of intact FLEs to slots exists. Each state counts once.

| Mask | Dual / single / zero slots | Feasible states | Scalar misses | Distinct slot orders checked |
| --- | --- | ---: | ---: | ---: |
| Stock | 6 / 0 / 4 | 28 | 18 | 210 |
| Spread | 2 / 8 / 0 | 30 | 16 | 45 |

At total demand eight, **six singles and one dual fit only spread**. They need seven occupied slots and stock has six with direct egress. **Two singles and three duals fit only stock**. Spread has just two slots that can each serve a dual. This gives both the equal-total stock feasibility difference (A1) and a reversal between the masks (B1).

The pinned XML maps FLE `i` directly to `clb.O[2i+1:2i]`. The positive-offset declarations cover pins 0–5 on the right and 10–15 on the bottom. The other eight outputs have offset zero. A positive offset still permits same-layer access. For the counterfactual spread mask I gave every slot its lower-numbered pin and added the second pin on slots 0 and 5, preserving six egress pins per side.

The slot search starts with an empty assignment. For each physical slot it extends every reachable prefix by each demand that fits there, including zero. Prefixes with equal single and dual counts have the same available suffix, so they can be merged. On every state, this exhaustive search agrees with a separately implemented augmenting-path matcher and with both thresholds taken together. Dual demands must fit in dual slots, and all nonzero demands must fit in positive-capacity slots. Placing duals first shows these conditions suffice. Assigning each demanded output its own freely interchangeable pin reproduced the scalar result on both masks. Moving intact pairs and their access bits through all distinguishable capacity orders preserved the feasible sets.

## Reproduce

From the assigned worktree root, run the following with Python 3.10 or later. The protocol and input lock were read at commit `d34629751cb0109a81d2fbc6dcb5bbef17a7b15b`. The log records UTC start and finish times, the resolved input, the invocation and SHA-256 digests. The CSV records each method's decision and each scalar miss by state.

```sh
vtr=../../../FPGA_Acc/projects/tileplace/third_party/vtr-verilog-to-routing-8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07
xml="$vtr/vtr_flow/arch/multi_die/koios_3d/3d_limited_OPIN_inter_die_k6FracN10LB_mem20k_complexDSP_customSB_7nm.xml"
python3 experiments/tier1/check_independent.py "$xml" --output experiments/tier1/check_independent.csv > experiments/tier1/check_independent.log 2>&1
```

These counts describe the fixed-group, direct-egress model with one CLB, no relays, and free permutation of FLEs and their two outputs. Workload exposure and routing feasibility remain unmeasured.
