#pragma once
#include <cstdio>
#include <dlfcn.h>
struct AllocationScope {
  using Counter=void(*)(unsigned long long*,unsigned long long*);
  static Counter counter(){
    static auto fn=reinterpret_cast<Counter>(dlsym(RTLD_DEFAULT,"p7_alloc_counts"));
    return fn;
  }
  const char* label;
  unsigned long long calls=0,bytes=0;
  explicit AllocationScope(const char* name):label(name){if(counter())counter()(&calls,&bytes);}
  ~AllocationScope(){
    if(!counter())return;
    unsigned long long n,b;
    counter()(&n,&b);
    std::fprintf(stderr,"SCOPE_ALLOC %llu %llu %s\n",n-calls,b-bytes,label);
  }
};
