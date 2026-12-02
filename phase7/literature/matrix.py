"""Combine primary-source readings with selected historical baselines; write CSV and BibTeX."""

import csv, json, re
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
access = {x["key"]: x for x in json.loads((here / "access.json").read_text())}
sup = {x["key"]: x for x in json.loads((here / "supplement.json").read_text())}
old = list(csv.DictReader((root.parent / "phase5/01_RELATED_WORK_MATRIX.csv").open()))
keys = list(old[0])
rows = []
for row in old:
    title = row[keys[0]]
    if title.startswith(
        (
            "SwiftSpatial",
            "R-trees",
            "PathFinder",
            "GAMER",
            "InstantGR",
            "GTA:",
            "In-Memory Interval",
            "Using Temporal",
            "Variable frequency",
            "Serpens",
            "SPEED:",
            "Multigrid on GPU",
        )
    ):
        row["Potential research difference"] = {
            "SwiftSpatial": "Native incidence survives node cleanup and feeds actual resistance chains",
            "R-trees": "Lifetime and ordering of hits across electrical passes",
            "PathFinder": "Measure visible-state update fraction and final QoR",
            "GAMER": "Exact history barriers and NDR visibility",
            "InstantGR": "Preserve ordered native consumption under physical capacity changes",
            "GTA": "Global resource state differs from detailed track conflicts",
            "In-Memory": "Circuit response tails and sensitization constrain interval exclusion",
            "Using Temporal": "Validate nonlinear false negatives under actual waveform model",
            "Variable frequency": "Receiver delay plus quiet victim noise under frozen transitions",
            "Serpens": "Endpoint construction precedes creation of a sparse matrix",
            "SPEED:": "Geometry construction upstream of assembled ECO matrices",
            "Multigrid": "Upstream connectivity and electrical publication",
        }[
            next(
                k
                for k in [
                    "SwiftSpatial",
                    "R-trees",
                    "PathFinder",
                    "GAMER",
                    "InstantGR",
                    "GTA",
                    "In-Memory",
                    "Using Temporal",
                    "Variable frequency",
                    "Serpens",
                    "SPEED:",
                    "Multigrid",
                ]
                if title.startswith(k)
            )
        ]
        rows.append(row)


def add(
    k,
    title,
    author,
    yr,
    venue,
    doi,
    url,
    app,
    problem,
    alg,
    platform,
    arch,
    data,
    scale,
    perf,
    correct,
    scope,
    lim,
    transfer,
    diff,
    conf,
):
    rows.append(
        dict(
            zip(
                keys,
                [
                    title,
                    author,
                    yr,
                    venue,
                    doi,
                    url,
                    app,
                    problem,
                    alg,
                    platform,
                    arch,
                    data,
                    scale,
                    perf,
                    correct,
                    scope,
                    lim,
                    transfer,
                    diff,
                    conf,
                ],
            )
        )
    )


def paper(k, meta, details):
    a = access.get(k, {})
    b = sup.get(k, {})
    title, auth, yr, venue, doi, url = meta
    add(
        k,
        title or a.get("title"),
        auth or a.get("authors", "Authors in linked manuscript"),
        yr or a.get("year"),
        venue or a.get("venue"),
        doi or a.get("doi", ""),
        url or b.get("url") or a.get("url"),
        *details,
    )


paper(
    "layout",
    [
        "A Layout Transformation Method for the High-Precision Parasitic Extraction and Timing Analysis of VLSI Interconnects",
        "Ming Qi; Chensu Zhao; Chao Zhang; Wenjian Yu",
        2015,
        "Journal of Computer-Aided Design & Computer Graphics",
        "",
        "https://www.jcad.cn/en/article/id/625a91e1-5a0c-46b3-ac6e-c69df1944f3e",
    ],
    [
        "PDN/PEX",
        "Convert GDSII conductors into connected 3-D geometry",
        "Sweep line and disjoint sets",
        "CPU",
        "Ordered events, connectivity lists",
        "Physical layouts",
        ">10,000 blocks",
        "4–7× versus pairwise conversion",
        "Connectivity and overlap",
        "Geometry conversion",
        "Pairwise comparator, field solve excluded",
        "Component partition and sweep",
        "Native node tie order and downstream electrical equality",
        "M, publisher abstract",
    ],
)
paper(
    "srampg",
    [None, None, None, None, None, None],
    [
        "PDN",
        "Generate power-grid benchmarks for memory",
        "SRAM design and network generation",
        "CPU",
        "Memory array grid construction",
        "SRAM-PG",
        "Largest nearly 6M nodes and >10M resistors",
        "Scale and reference solutions, no compatible construction speed ratio",
        "Reference voltage solutions",
        "Benchmark creation and analysis",
        "Electrical netlist distribution cannot reconstruct physical incidence",
        "Use as scale and boundary case",
        "Require accompanying physical inputs",
        "H, full paper",
    ],
)
paper(
    "petsc",
    [
        "PETSc/TAO Developments for GPU-Based Early Exascale Systems",
        "Richard Tran Mills et al.",
        2024,
        "arXiv:2406.08646",
        "",
        "https://arxiv.org/abs/2406.08646",
    ],
    [
        "Sparse assembly",
        "Assemble sparse operators on accelerators",
        "Preallocate COO coordinates and reuse reduction plan",
        "CPU/GPU",
        "Device backends with parallel assembly and communication",
        "Exascale machines and mini-applications",
        "Multiple device families",
        "Application-specific performance, no native PDN timings",
        "Numerical operator equivalence",
        "Assembly, solver and mini-application tests",
        "Requires known coordinates",
        "Symbolic/numeric split",
        "Establish surviving electrical endpoints before reusing coordinate plan",
        "H, full preprint",
    ],
)
paper(
    "cugr",
    [None, "Jinwei Liu et al.", 2020, "DAC", "", "https://github.com/cuhk-eda/cu-gr"],
    [
        "Routing",
        "Predict detailed routability while routing in 3-D",
        "Probabilistic supply/demand cost and rip-up",
        "CPU",
        "Grid maps plus multi-net scheduler",
        "ICCAD routing benchmarks",
        "Contest-scale designs",
        "See original router, no equivalent history-only number",
        "Detailed routability and route quality",
        "Global router with downstream scoring",
        "Different router and cost oracle",
        "Commit shared demand consistently",
        "Replay native integer prices and route outputs",
        "H for code, M for paper",
    ],
)
paper(
    "fastgr",
    [None, "Siting Liu et al.", 2023, "TCAD", "10.1109/TCAD.2022.3217668", None],
    [
        "Routing",
        "Balance quality and global route time",
        "3-D pattern route, task-graph schedule",
        "CPU/GPU",
        "Heterogeneous tasks and device kernels",
        "ICCAD 2019",
        "12 listed cases",
        "2.489× full global router, 9.324× L-pattern versus sequential CPU",
        "Short counts and routing quality",
        "Global router plus separate kernel comparisons",
        "Hardware and QoR differ",
        "Schedule with dependencies",
        "Exact resource barriers only if they dominate",
        "H, full TCAD paper",
    ],
)
paper(
    "paradro",
    [None, "Chin Hau Hoo; Akash Kumar", 2018, "FPGA", "10.1145/3174243.3174246", None],
    [
        "FPGA-target routing",
        "Deterministic parallel negotiated routing",
        "Spatial partition and scheduling",
        "Multicore CPU",
        "Spatially separated parallel access",
        "FPGA routing benchmarks",
        "Multiple worker counts",
        "5.4× average reported",
        "Determinism and QoR",
        "Router",
        "Workload is FPGA routing",
        "Visibility-safe parallel batches",
        "ASIC layer state and barrier costs",
        "H, full paper",
    ],
)
paper(
    "gangr",
    [None, "Hadi Khodaei Jooshin; Inna Partin-Vaisband", 2025, "arXiv:2511.17665", "", None],
    [
        "Routing",
        "Predict scalable batches with bounded interaction",
        "GAN prediction, conflict checking and reallocation",
        "GPU/CPU",
        "Chunked GPU tensors and CPU organization",
        "Large routing benchmarks",
        "Millions of nets targeted",
        "Reports average wirelength matching InstantGR",
        "Overflow, vias and wirelength",
        "Batch and integrated router measurements",
        "Prediction does not establish bitwise schedule equivalence",
        "Conflict checking after prediction",
        "Measure exact visibility and final detailed legality",
        "H, full preprint",
    ],
)
paper(
    "gapla",
    [
        None,
        "Chunyuan Zhao; Zizheng Guo; Zuodong Zhang; Yibo Lin",
        2026,
        "arXiv:2507.13375 v2",
        "",
        None,
    ],
    [
        "Routing",
        "Assign routed paths to layers while honoring timing",
        "Criticality-aware parallel layer assignment",
        "GPU",
        "Parallel path/layer evaluation",
        "Large timing-driven benchmarks",
        "Up to 10M nets targeted",
        "71.3% better WNS and 49.4% better TNS in reported comparison",
        "WNS, TNS and routing scores",
        "Layer assignment",
        "Not a complete detailed route",
        "Use criticality to schedule updates",
        "Preserve exact occupancy for consumers",
        "H, full v2 preprint",
    ],
)
paper(
    "timinggr",
    [None, None, None, None, None, None],
    [
        "Routing",
        "Joint timing and congestion optimization",
        "GPU global routing",
        "GPU",
        "Details unverified",
        "Unverified",
        "Unverified",
        "Unverified",
        "Timing and congestion",
        "Unverified boundary",
        "IEEE page available, manuscript not confirmed",
        "Timing-aware priorities",
        "Any novelty relative to this method remains open",
        "L, bibliographic",
    ],
)
paper(
    "switch",
    [
        None,
        "Pinhong Chen; Desmond A. Kirkpatrick; Kurt Keutzer",
        2000,
        "ICCAD",
        "10.1109/ICCAD.2000.896494",
        None,
    ],
    [
        "SI",
        "Mutually dependent switching windows",
        "Event scheduling and piecewise waveform envelopes",
        "CPU",
        "Timing dependency graph and event queue",
        "Coupled circuits",
        "Experiments in manuscript",
        "Algorithmic convergence and alignment, no modern CPU comparison",
        "Worst-case delay under driver assumptions",
        "Crosstalk-aware timing computation",
        "Single worst-case resistance and superposition",
        "Sensitive windows, circular dependency resolution",
        "Quantify nonlinear adequacy and fallback",
        "H, full manuscript via web reader",
    ],
)
paper(
    "align",
    [None, None, None, None, None, None],
    [
        "SI",
        "Worst-case aggressor alignment for delay",
        "Reduced-order interconnect and iterative adjustment of driver waveforms",
        "CPU",
        "Multiport response and driver coupling",
        "Interconnect networks",
        "Selected test cases",
        "No directly comparable full-flow runtime",
        "Delay at victim receiver",
        "Delay calculation",
        "Input slew overlap alone ignores circuit response",
        "Adjust aggressor alignment using receiver response",
        "Held-out nonlinear decision bounds",
        "H, full manuscript via web reader",
    ],
)
paper(
    "xt",
    [
        None,
        "Vidya A. Chhabria; Ben Keller; Yanqing Zhang; Sandeep Vollala; Sreedhar R. Patty; Haoxing Ren; Brucek Khailany",
        2022,
        "MLCAD",
        "10.1145/3551901.3556483",
        None,
    ],
    [
        "SI",
        "Reduce false STA aggressors and timing pessimism",
        "Dynamic gate-level GPU simulation and ML",
        "GPU",
        "Simulation vectors plus delta-delay inference",
        "Million-gate designs",
        "30,000 vectors",
        "Under 2 hours, 70% reduction in falsely reported TNS",
        "Compare timing pessimism, select nets for SPICE",
        "Simulation/inference; complete signoff cost unverified",
        "No universal safe exclusion established by the accessible abstract",
        "Functional filtering and waveform escalation",
        "Require per-victim missed violations on public transistor oracle",
        "M, NVIDIA author abstract; ACM full access failed",
    ],
)
paper(
    "graphcad",
    [None, None, None, None, None, None],
    [
        "SI",
        "Predict crosstalk-affected delay accurately",
        "Graph neural network with coupled features",
        "Learned inference",
        "Graph embedding and delay prediction",
        "Real-world designs with tool labels",
        "See manuscript",
        "Approximately 5× runtime comparison",
        "Agreement with commercial delay results",
        "Predictor compared with tool",
        "Learned prediction errors, public reproducibility of labels limited",
        "Use graph neighborhoods and conditional refinement",
        "Require bounded screening or exact fallback",
        "H, full ISPD paper",
    ],
)
paper(
    "prima",
    [
        None,
        "Altan Odabasioglu; Mustafa Celik; Lawrence T. Pileggi",
        1998,
        "TCAD",
        "10.1109/43.712097",
        "https://doi.org/10.1109/43.712097",
    ],
    [
        "SI/circuit",
        "Reduce passive multiport interconnect order",
        "Projection preserving passivity",
        "CPU",
        "Krylov subspace reduced network",
        "RLC multiports",
        "Unverified here",
        "No common signoff comparison",
        "Passivity and moments",
        "Model stage",
        "Passivity alone cannot bound threshold time",
        "Compact reusable response",
        "Nonlinear driver and decision error contract",
        "M, journal metadata",
    ],
)
paper(
    "lvs",
    [
        "Rule-Based Layout-Driven Parasitic RC Extraction for Post-Layout SPICE Simulation of CMOS ICs",
        "Oleksandr M. Grudanov; Mykola B. Grudanov; Volodymyr M. Shutko",
        2026,
        "Chips",
        "10.3390/chips5020013",
        "https://www.mdpi.com/2674-0729/5/2/13",
    ],
    [
        "RC extraction",
        "Generate simulation-ready distributed resistance from layout",
        "Directional geometric decomposition, LVS rule extraction and RC merging",
        "CPU tool flow",
        "Rule engine and SPICE netlist generation",
        "Register-file layouts",
        "Multiple extraction configurations",
        "25.97 ps read-port delay difference across tested resistance models",
        "Agreement with reference parasitics and timing",
        "Extraction plus post-layout circuit validation",
        "Technology-specific rules; speed of PDNSim publication untested",
        "Derive typed edges directly from physical geometry",
        "Preserve native merge ordering instead of recalibrating device rules",
        "H, full publisher text",
    ],
)
paper(
    "vgr",
    [
        "V-GR: 3D Global Router with Via-aware Cost Function and Multi-Strategy Rip-up and Rerouting",
        "Ping Zhang; Pengju Yao; Xingquan Li; Bei Yu; Wenxing Zhu",
        2024,
        "ASP-DAC",
        "",
        None,
    ],
    [
        "Routing",
        "Reduce vias and detailed violations",
        "Via-aware cost and multiple rerouting strategies",
        "CPU",
        "Layer-aware router",
        "ICCAD 2019",
        "Contest designs",
        "Fewer vias and detailed violations versus CUGR with similar wirelength",
        "Routability and via count",
        "Global routing plus downstream metrics",
        "Cost policy affects final solution",
        "Prioritize resources by downstream via impact",
        "Evaluate bitwise equivalence for policy-preserving changes",
        "H, full paper",
    ],
)
paper(
    "prompt",
    [
        "Crosstalk Timing Prediction via Graph Prompt Learning in Aggressor-Victim RC Networks",
        "Yuren Zhou; Fan Yang; Zihao Zeng; Yifan Wang; Yuyang Ye; Qing He",
        2026,
        "DAC",
        "10.1145/3770743.3804353",
        "https://63dac.conference-program.com/presentation/?id=RESEARCH2537&sess=sess155",
    ],
    [
        "SI",
        "Predict timing of multi-net coupled circuits",
        "Node and subgraph prompts adapt a pretrained graph model",
        "Unverified hardware",
        "Dual-level graph prompts",
        "Benchmark designs",
        "Unverified",
        "Comparative prediction improvement reported; quantitative magnitude unverified",
        "Prediction accuracy",
        "Inference; signoff boundary unverified",
        "Conference abstract, no verified conservative bound",
        "Encode coupled neighborhoods",
        "Separate model prediction from provable exclusion",
        "M, official conference abstract",
    ],
)
paper(
    "resource",
    [
        "A resource-level parallel approach for global-routing-based routing congestion estimation and a method to quantify estimation accuracy",
        "Wen-Hao Liu; Zhen-Yu Peng; Ting-Chi Wang",
        2014,
        "ICCAD",
        "10.1109/ICCAD.2014.7001381",
        "https://doi.org/10.1109/ICCAD.2014.7001381",
    ],
    [
        "Routing",
        "Estimate congestion and quantify estimation accuracy",
        "Resource-level parallel approach",
        "Unverified",
        "Unverified",
        "Unverified",
        "Unverified",
        "Unverified",
        "Congestion estimation accuracy",
        "Estimation stage",
        "DOI retrieval unsuccessful; public bibliographic record",
        "Resource-level parallelism",
        "Native cost visibility through committed routing choices",
        "L, metadata",
    ],
)
paper(
    "ding",
    [
        "Efficient Crosstalk Noise Modeling Using Aggressor and Tree Reductions",
        "Li Ding; David Blaauw; Pinaki Mazumder",
        2002,
        "ICCAD",
        "10.1145/774572.774660",
        "https://www.cecs.uci.edu/~papers/compendium94-03/papers/2002/iccad02/pdffiles/08d_3.pdf",
    ],
    [
        "SI",
        "Quick multi-aggressor noise estimation",
        "Quiet-net admittance and branch reduction, six-node two-pole template",
        "CPU",
        "Analytic template",
        "Noise-prone industrial processor interconnects",
        "Selected nets",
        "Average error 2.7%, maximum 7.8% in paper",
        "SPICE comparison",
        "Noise analysis kernel",
        "Measured errors do not provide universal threshold certification",
        "Model load and shielding of remote networks",
        "Conservative nonlinear decisions with measurable fallback",
        "H, full paper in web PDF reader",
    ],
)
with (root / "01_RELATED_WORK_MATRIX.csv").open("w") as f:
    w = csv.DictWriter(f, keys, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
with (root / "references.bib").open("w") as f:
    for i, r in enumerate(rows):
        f.write("@misc{p7ref%02d,\n" % i)
        for k, col in [
            ("title", keys[0]),
            ("author", keys[1]),
            ("year", keys[2]),
            ("howpublished", keys[3]),
            ("doi", keys[4]),
            ("url", keys[5]),
        ]:
            v = str(r[col] or "").replace("; ", " and ") if k == "author" else str(r[col] or "")
            if v:
                f.write("  " + k + " = {" + v.replace("&", "\\&") + "},\n")
        f.write("}\n" if i == len(rows) - 1 else "}\n\n")
