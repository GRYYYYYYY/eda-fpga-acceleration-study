// Temporary state for one serial IRNetwork::construct invocation.
#pragma once
#include "shape.h"
#include <chrono>
#include <cstdlib>
#include <cstdio>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
namespace psm::p7 {
struct State {
  std::vector<std::vector<Node*>> flat_rows;
  std::unordered_map<const Shape*,Node::NodeSet> rows;
  size_t hits=0, removed=0, straight=0, others=0;
};
inline thread_local State* active=nullptr;
inline std::string_view mode() {
  static const std::string_view m=std::getenv("P7_MODE")?std::getenv("P7_MODE"):"native";
  return m;
}
inline bool flat(){return mode()=="flat" || mode()=="flatline";}
inline int workers() {
  static int n=std::max(1,std::atoi(std::getenv("P7_WORKERS")?std::getenv("P7_WORKERS"):"1"));
  return n;
}
struct Scope {
  State state;
  State* previous=active;
  Scope() {active=(mode()=="shared" || mode()=="fused" || mode()=="reverse" || flat())? &state:nullptr;}
  ~Scope() {
    if(active) std::fprintf(stderr,"P7_INCIDENCE %zu %zu %zu %zu %zu\n",(flat()?state.flat_rows.size():state.rows.size()),state.hits,state.removed,state.straight,state.others);
    active=previous;
  }
};
template<class Rows> inline bool orderedLine(const Rows& nodes) {
  if(nodes.size()<2)return true;
  const auto& first=(*nodes.begin())->getPoint();
  const auto& last=(*nodes.rbegin())->getPoint();
  const bool vertical=first.x()==last.x();
  const bool ascending=vertical ? last.y()>first.y() : last.x()>first.x();
  auto prev=first;
  for(auto it=std::next(nodes.begin());it!=nodes.end();++it){
    auto p=(*it)->getPoint();
    if(vertical ? p.x()!=first.x() : p.y()!=first.y())return false;
    int a=vertical ? p.y():p.x(), b=vertical ? prev.y():prev.x();
    if(ascending ? a<=b : a>=b)return false;
    prev=p;
  }
  return true;
}
}
