// Single-thread, Linux/x86-64 leaf-PC sampler. Enable only around a named Tcl stage.
#include <tcl.h>
#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#include <fstream>
#include <cstdint>
#ifndef PY_ONLY
#include "odb/db.h"
#include "odb/dbShape.h"
#endif
static uintptr_t samples[200000];
static volatile sig_atomic_t count;
static void hit(int, siginfo_t*, void* p) {
    if (count < 200000) {
        samples[count] = static_cast<ucontext_t*>(p)->uc_mcontext.gregs[REG_RIP];
        ++count;
    }
}
static int start(void*,Tcl_Interp*,int,const char*[]) {
    count=0;
    struct sigaction sa{};
    sa.sa_sigaction=hit;
    sa.sa_flags=SA_SIGINFO|SA_RESTART;
    sigaction(SIGPROF,&sa,nullptr);
    itimerval t{{0,1000},{0,1000}};
    return setitimer(ITIMER_PROF,&t,nullptr) ? TCL_ERROR : TCL_OK;
}
static int stop(void*,Tcl_Interp*,int argc,const char* argv[]) {
    itimerval t{};
    setitimer(ITIMER_PROF,&t,nullptr);
    if(argc!=2) return TCL_ERROR;
    std::ofstream f(argv[1]);
    for(int i=0;i<count;++i) f<<std::hex<<samples[i]<<"\n";
    std::ifstream maps("/proc/self/maps");
    std::ofstream(std::string(argv[1])+".maps")<<maps.rdbuf();
    return f ? TCL_OK : TCL_ERROR;
}
extern "C" int profile_begin(){return start(nullptr,nullptr,0,nullptr);}
extern "C" int profile_end(const char* name){const char* args[]={"stop",name};return stop(nullptr,nullptr,2,args);}
#ifndef PY_ONLY
static int boxes(void*, Tcl_Interp*, int argc, const char* argv[]) {
    if(argc!=3) return TCL_ERROR;
    auto* db=odb::dbDatabase::getDatabase(std::stoul(argv[1]));
    std::ofstream f(argv[2]);
    for(auto* net:db->getChip()->getBlock()->getNets()) {
        auto* wire=net->getWire();
        if(!wire) continue;
        odb::dbWireShapeItr it;
        odb::dbShape shape;
        it.begin(wire);
        while(it.next(shape)) {
            if(shape.isVia()) continue;
            auto b=shape.getBox();
            f<<net->getId()<<' '<<shape.getTechLayer()->getRoutingLevel()<<' '
             <<b.xMin()<<' '<<b.yMin()<<' '<<b.xMax()<<' '<<b.yMax()<<'\n';
        }
    }
    return f ? TCL_OK : TCL_ERROR;
}
extern "C" int Probe_Init(Tcl_Interp* i) {
    Tcl_CreateCommand(i,"sample_start",start,nullptr,nullptr);
    Tcl_CreateCommand(i,"sample_stop",stop,nullptr,nullptr);
    Tcl_CreateCommand(i,"export_boxes",boxes,nullptr,nullptr);
    return TCL_OK;
}

#endif
