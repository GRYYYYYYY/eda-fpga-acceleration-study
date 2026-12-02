// Compile the glibc interposer and the Tcl accessor into a single preloaded library.
#include "../../phase5/profiling/alloc.c"
#include <tcl.h>
static int snapshot(ClientData unused,Tcl_Interp* interp,int argc,Tcl_Obj* const argv[]) {
    Tcl_Obj* values[]={Tcl_NewWideIntObj(atomic_load(&calls)),Tcl_NewWideIntObj(atomic_load(&bytes))};
    Tcl_SetObjResult(interp,Tcl_NewListObj(2,values));
    return TCL_OK;
}
int Allocstage_Init(Tcl_Interp* interp) {
    Tcl_CreateObjCommand(interp,"alloc_snapshot",snapshot,NULL,NULL);
    return TCL_OK;
}
void p7_alloc_counts(unsigned long long *n,unsigned long long *b) {
    *n=atomic_load(&calls);
    *b=atomic_load(&bytes);
}
