# Global directed resource model

The unit of capacity is a native RR node. Each vertex retains its ID, type, location, PTC, capacity and direction. Each arc retains its directed source, destination and switch ID. The full RR XML preserves spans, tile pin classes and switches. The independent reader verifies all vertex IDs, capacities, both span endpoints, directions, PTCs and edge/switch triples used in the filters. Checking a native route also checks the physical class of each visited node and that every branch restart rejoins an existing node. [Graph](global_model/graph.py) · [Independent comparison](results/rr-comparison.json) · [Input RR XML](architectures)

| Frozen N10 graph | Nodes | Directed edges | Cross-layer edges |
|---|---:|---:|---:|
| Full direct | 34,736 | 518,234 | 86,400 |
| Sparse direct | 34,736 | 486,234 | 54,400 |
| Sparse plus switch-box | 34,736 | 493,454 | 61,620 |
| Shared-track negative | 34,736 | 517,398 | 85,615 |
| Shared-track positive | 34,736 | 517,399 | 85,616 |

A route for a net is a directed tree rooted at a legal source, reaching all required sink classes. A signal pays for a trunk once regardless of how many sinks branch below it. Distinct nets consume separate capacity on the same node. Geometric overlap alone says nothing about track identity. Arcs describe allowed switches. Independent switch capacities are used only where encoded by RR resources. The measured direct graphs have no channel-mediated crossing. The additional switch-box and remote-sink controls require different path reasoning.

Four checks have different scopes. The local oracle validates a driver and PB binding. The endpoint screen identifies admissible receiving IPINs and directed connectivity from the placed source. The allocation filter asks whether required signals can simultaneously claim at least one mandatory channel resource. A completed VPR run supplies actual net trees, all pin identities, congestion resolution and timing. A feasible allocation can still fail native routing. [Endpoint screen](global_model/endpoints.py) · [Actual RR occupancy and pin joins](results/route-verification.json)
