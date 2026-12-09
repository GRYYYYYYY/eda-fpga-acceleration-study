# What a saved local route can establish

VPR stores the last successful routing as a vector of atom-net IDs, ordered physical terminals and LB trace trees in `saved_lb_nets`. The candidate's current `intra_lb_nets` can have different terminals even if the driver atom is unchanged. At the start of native detailed routing VPR releases current route trees and resets occupancy and historical usage. A prior tree can therefore be used either as a complete positive witness or as a starting tree supplied after that reset. [Implementation](online_packer/reuse.hpp) · [Native edits](source/native.patch)

| Trial | Site choices | Handling an incomplete witness |
|---|---|---|
| Full shadow | Phase 14 permutation or resident-site plan | Reinsert the molecules into a private PB and route all required connections |
| Validated incumbent | Keep all current sites when all trees validate together | Execute the full Phase 14 shadow |
| Selective | Keep current sites, seed a private LB router with independently compatible trees | If the local router fails, leave the tentative native cluster in its original state. Final native cluster legality still applies. |
| Progressive | Try the complete incumbent, then selective routing | Rebuild the PB and run full shadow legalization |
| Last-molecule reuse control | Always construct the Phase 14 shadow at its original target sites | During detailed per-molecule packing only, validate the final saved shadow trees and route again whenever any check fails |

Each retained tree has a current physical root and sink set. The walk follows directed edges supported by the current mode, checks physical output access for guaranteed remote sinks and charges one unit of capacity at each visited node for each retained net. All-mode retries start empty. The method can conservatively discard a reusable tree, including trees touching a PB node with a recorded mode exclusion. Native detailed routing remains available. The last-molecule control isolates redundant final routing without changing which sites the planner requested. [Last-molecule control](online_packer/last_route.py)
