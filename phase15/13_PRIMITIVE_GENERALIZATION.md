# Primitive boundary

The supported online intervention uses singleton combinational .names molecules with one driven output. The independent verifier reconstructs LUT truth tables, input rotations, PB paths and pad identities. FF and hard-block semantics are outside this model. N8 and N10 validate two local routing fabrics within the combinational scope.

A registered-LUT transaction would require preserving clock, enable, reset, initial state, direct D-to-Q behavior and registered/bypass mux selection across both candidate failure and commit. The present checker explicitly rejects FF-containing validation inputs. It has no independent positive/negative sequential fixture for this intervention. We deferred registered logic at that boundary and did not open a DSP or BRAM experiment. [Independent checker](../phase13/source/physical_check.py) · [Prior primitive audit](../phase14/12_PRIMITIVE_GENERALIZATION.md)
