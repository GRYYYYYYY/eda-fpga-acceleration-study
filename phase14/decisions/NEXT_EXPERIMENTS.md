# Next experiments

1. Port an external timing-driven partitioner to the same VTR 9 atom contracts, preserving multi-corner timing constraints where applicable. Freeze a new evaluation cohort before parameter selection.
2. Reduce native scratch rebuilds by reusing a validated incumbent route or progressively widening rerouting. Reuse requires a checked fallback and PB state restoration. Measure complete runtimes and per-candidate costs on a dedicated host.
3. Reproduce the alu2 seed-1 incremental bounding-box disagreement on its archived contract, minimize the placement move sequence, and compare incremental and full cost updates.
4. Evaluate spla and larger designs on a separately frozen larger device with every comparator given the same device. Preserve the original 200-CLB failure denominator.
5. Qualify an additional asymmetric local topology before enabling any architecture-specific hard filter. Sequential and hard-block extension requires endpoint-specific models and checks. Consider physical cost only after assigning actual wiring and devices to each architecture variant.
