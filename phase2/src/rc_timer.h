#pragma once
#include <array>
#include <cstdio>
#include <ctime>
// Single-thread native replay. Inline state is shared by all instrumented translation units.
namespace p2 {
enum Stage { neighbor, context, segment, table, resistance, pair, reconcile, dbwrite, dispatch, count };
inline const char* labels[]={"neighbor","context","segment","table","resistance","pair","reconcile","dbwrite","dispatch"};
struct Stats {
  std::array<unsigned long long,count> ns{}, calls{};
  ~Stats(){ for(int i=0;i<count;++i) std::fprintf(stderr,"EXCLUSIVE %s %llu %llu\n",labels[i],calls[i],ns[i]); }
};
inline Stats stats;
inline unsigned long long now(){ timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts); return ts.tv_sec*1000000000ull+ts.tv_nsec; }
struct Scope {
  static inline thread_local Scope* active=nullptr;
  Scope* parent;
  Stage id;
  unsigned long long start, child=0;
  explicit Scope(Stage s):parent(active),id(s),start(now()){ active=this; }
  ~Scope(){ auto elapsed=now()-start; active=parent; if(parent) parent->child+=elapsed;
            stats.ns[id]+=elapsed-child; ++stats.calls[id]; }
};
}
