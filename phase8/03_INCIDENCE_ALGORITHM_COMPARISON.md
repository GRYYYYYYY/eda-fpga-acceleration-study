# Incidence representations and matched CPU controls

Let S be the number of decomposed shapes, N the number of post-coincidence nodes on a layer, H the total memberships and D the memberships removed during proximity cleanup. Shape-number ranges are contiguous within the sorted native layer. Node handles span one construction generation. [Layer implementation](prototypes/incidence8.h) · [Integration](source_analysis/build.py)

| Mode | Sharedness, cleanup, then connection | Storage and construction costs |
|---|---|---|
| stock | Query shapes per node, query nodes per shape during cleanup, query surviving nodes per shape during connection. Native set and nearest-unused implementation. | Rebuild native spatial indexes at consumer boundaries. Sets allocate per unique member. |
| direct | Stock sharedness. Each later consumer independently queries its own native layer R-tree, stable-sorts a temporary pointer vector and deduplicates by comparator. Includes singleton and guarded collinear paths. | One shape row at a time, O(max row length) temporary output plus spatial indexes. |
| stateless | Rebuild the same two-axis join used by CSR for each of three consumers. Third build sees surviving nodes. | Builds both coordinate orders, enumerates rows, packs and releases transient layer storage. Includes all preprocessing. This controls for producer choice. |
| shared | Phase 7 shared ordered sets in a pointer-keyed map. Parallel row enumeration and serial native-order consumers. | Tree allocations per unique membership plus row/map overhead. |
| flatline | Phase 7 dense contiguous shape numbering, one pointer vector per row, stable sort, survivor erase, guarded straight chain. | Approximately 24 S bytes in vector headers plus 8 times pointer capacity on this ABI. Retains unused capacity after filtering. |
| csr | Two sorted coordinate projections, compact per-layer uint32 node IDs, size_t offsets and pointer resolver. Compact survivors in place. | 4 H + 8(S+1) + 8 N logical bytes. Metered capacities include vector growth. Row vectors plus the packed destination coexist during construction. |
| projected | Same projection join and native handle ordering, retains independent ID vectors. | Avoids copying memberships into CSR. Costs row headers and capacity slack. Retains offsets for statistics and format choice. |
| adaptive | Prespecified layer rule retains projected vectors when H > 8 S, otherwise packs IDs. | Charges enumeration and format conversion. Uses the observed relation size available at publication, with no lookahead at electrical output or timing. |

**Projection join.** The primary key of the native comparator within a layer is x then y. Keep the post-coincidence node sequence in native order and build a second sequence of handles sorted by (y, handle). For each inclusive rectangle, binary-search both axis ranges, scan the shorter range, check the full rectangle, then restore native order by sorting only the y-enumerated results. Identical comparator keys trigger the original geometry path. Handle overflow and noncontiguous shape IDs fail explicitly. The ID width limits one layer to fewer than 2³² nodes.

```text
for each layer:
    build native and y-sorted handle orders
    in parallel for each shape:
        choose shorter of x-range and y-range
        test membership, emit in native order
    publish the selected row format and count repeated handles
visit shapes in native order and keep original connection redirects
invalidate removed node slots and compact live row IDs
for each surviving row:
    use certified successor or native nearest-unused search
release all relation storage
```

Let F be the sum of shorter axis-range lengths over all shapes and hᵢ the resulting row lengths. One producer costs O(N log N + S log N + F + Σ hᵢ log hᵢ), including the upper bound for order restoration. F can approach NS when both projections are unselective. The output-sensitive lower bound Ω(H) still applies. Neither the projection nor an R-tree guarantees a small candidate set on arbitrary geometry. Reuse mainly avoids two more producer passes. Statistically similar R-tree, CSR and row traversal times cannot be ranked from their memory formula alone. [Per-layer statistics](results/layer-distributions.csv)
