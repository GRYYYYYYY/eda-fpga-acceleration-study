# When a cross-die obligation becomes knowable

The AtomNetlist contains each driver's logical sinks before seed selection. Region constraints can supply a lower bound on the required crossings at the first molecule trial. Without a prior partition, the ordinary flow first fixes actual layers during placement. Native connectivity gain alone cannot determine the final layer of an unplaced sink.

For each native partition, take the union of its permissible layers. An unconstrained atom admits both layers. Intersect these sets across current members and the candidate. For every ordinary driven net, count it once if at least one sink's allowed layers are disjoint from the prospective source set. A mixed or empty source intersection goes to native floorplanning as appropriate. Constants and ignored nets bypass extraction. This condition deliberately misses some forced choices with correlated sink domains. Disjoint layers suffice for a hard obligation. Existing output identity and sink sets come directly from the netlist.

| Stage | What can change |
|---|---|
| Before the candidate | A constrained net can already have a remote sink even if its driver is the first seed. Tile-specific routing resource identities remain unknown. |
| Prepare | New drivers can add remote nets. The source domain can narrow and expose a previously uncertain remote sink. Adding a sink changes cluster membership and boundary use. A sink forced onto a different die cannot legally become local to this cluster. |
| Validate / rollback | Prospective obligations are recomputed from resident molecules. No permanent counter or OPIN reservation is decremented on failure. A newly allowed subsequent trial sees the restored membership and PB. |
| After placement | Both endpoint locations and per-tile physical RR paths become available. Only then does the staged algorithm select specific channel IDs. |

The primary trial supplies each benchmark atom and pad a precomputed layer from the historical full-access mapping. XY remains free except for the fixed-tile fixtures. This simulates an upstream partitioner and can change stock packing. Both experimental arms receive identical constraints. For six unconstrained circuit/seed comparisons, the online and stock completion outcomes agree, including the five failures. These controls delimit the benefit of an externally supplied partition. [Layer contracts](experiments) · [Actual native atom catalog and trial streams](results/flows) · [Obligation replay](source/streams.py)
