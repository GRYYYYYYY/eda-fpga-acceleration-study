#define _GNU_SOURCE
#include <execinfo.h>
#include <signal.h>
#include <unistd.h>
static void trace(int sig){void *frames[64];int n=backtrace(frames,64);backtrace_symbols_fd(frames,n,2);_exit(128+sig);}
__attribute__((constructor)) static void setup(void){signal(SIGSEGV,trace);signal(SIGABRT,trace);}
