// SPDX-License-Identifier: BSD-3-Clause
#pragma once
#include "incidence.h"
#include "monotone.h"
#include <boost/iterator/transform_iterator.hpp>
#include <cstdint>
#include <numeric>
#include <ranges>
#include <span>
#include <stdexcept>

namespace psm::p8 {
using Id = uint32_t;
inline bool auditing() { static bool flag=std::getenv("P8_AUDIT"); return flag; }
inline void require(bool condition, const char* diagnostic) {
  if (!condition) throw std::logic_error(diagnostic);
}
struct Resolve {
  const std::vector<Node*>* slots;
  Node* operator()(Id id) const { return (*slots)[id]; }
};
template<class Iterator>
struct View {
  Iterator first, last;
  Iterator begin() const {return first;}
  Iterator end() const {return last;}
  auto rbegin() const {return std::make_reverse_iterator(last);}
  size_t size() const {return last-first;}
};
struct Layer {
  size_t first=0;
  std::vector<Node*> slots;
  std::vector<size_t> offsets;
  std::vector<Id> packed;
  std::vector<std::vector<Id>> separate;
  bool keep_rows=false;

  auto row(size_t shape) const {
    const size_t i=shape-first;
    std::span<const Id> range=keep_rows ? std::span<const Id>(separate.at(i))
      : std::span<const Id>(packed).subspan(offsets.at(i),offsets.at(i+1)-offsets.at(i));
    return View{boost::make_transform_iterator(range.begin(),Resolve{&slots}),
                                 boost::make_transform_iterator(range.end(),Resolve{&slots})};
  }
  template<class Shapes,class Nodes>
  void build(const Shapes& shapes,const Nodes& nodes,std::set<Node*>* shared) {
    *this=Layer{};
    if(shapes.empty())return;
    first=shapes.front()->getID();
    require(nodes.size() < UINT32_MAX,"layer handle overflow");
    for(const auto& n:nodes)slots.push_back(n.get());
    if(!std::is_sorted(slots.begin(),slots.end(),Node::Compare{}))
      std::stable_sort(slots.begin(),slots.end(),Node::Compare{});
    std::vector<Id> y(slots.size());
    std::iota(y.begin(),y.end(),0);
    auto point=[&](Id id){return slots[id]->getPoint();};
    std::sort(y.begin(),y.end(),[&](Id a,Id b){return std::pair(point(a).y(),a)<std::pair(point(b).y(),b);});
    separate.resize(shapes.size());
    std::vector<size_t> candidates(auditing()?shapes.size():0);
    size_t shared_before=shared ? shared->size() : 0;
    // Each worker owns one output row. No cross-row mutation until publication.
    #pragma omp parallel for schedule(dynamic,16) num_threads(p7::workers()) if(p7::workers()>1)
    for(size_t i=0;i<shapes.size();++i){
      auto box=shapes[i]->getShape();
      auto& hits=separate[i];
      auto xs=std::ranges::lower_bound(slots,box.xMin(),{},[](Node* n){return n->getPoint().x();});
      auto xe=std::ranges::upper_bound(slots,box.xMax(),{},[](Node* n){return n->getPoint().x();});
      auto ys=std::ranges::lower_bound(y,box.yMin(),{},[&](Id id){return point(id).y();});
      auto ye=std::ranges::upper_bound(y,box.yMax(),{},[&](Id id){return point(id).y();});
      if(auditing())candidates[i]=std::min(xe-xs,ye-ys);
      if(xe-xs<=ye-ys){
        for(auto it=xs;it!=xe;++it)if(box.intersects((*it)->getPoint()))hits.push_back(it-slots.begin());
      }else{
        for(auto it=ys;it!=ye;++it)if(box.intersects(point(*it)))hits.push_back(*it);
        std::sort(hits.begin(),hits.end());
      }
    }
    offsets.reserve(shapes.size()+1);offsets.push_back(0);
    std::vector<unsigned char> seen(shared ? slots.size() : 0);
    size_t longest=0;double squares=0;
    for(size_t i=0;i<separate.size();++i){
      require(shapes[i]->getID()==first+i,"non-contiguous shape IDs");
      const auto& hits=separate[i]; offsets.push_back(offsets.back()+hits.size());
      longest=std::max(longest,hits.size()); squares+=double(hits.size())*hits.size();
      if(shared)for(auto id:hits)if(seen[id]<2 && ++seen[id]==2)shared->insert(slots[id]);
    }
    // Retain existing vectors on long-row layers to avoid an additional packed copy.
    keep_rows=p7::mode()=="projected" || (p7::mode()=="adaptive" && offsets.back()>8*shapes.size());
    if(!keep_rows){
      packed.reserve(offsets.back());
      for(auto& hits:separate)packed.insert(packed.end(),hits.begin(),hits.end());
      decltype(separate){}.swap(separate);
    }
    if(auditing()){
      size_t bytes=slots.capacity()*sizeof(Node*)+offsets.capacity()*sizeof(size_t)+packed.capacity()*sizeof(Id)+separate.capacity()*sizeof(std::vector<Id>);
      for(const auto& row:separate)bytes+=row.capacity()*sizeof(Id);
      std::fprintf(stderr,"P8_CAPACITY %zu %zu %zu %zu\\n",first,bytes,std::accumulate(candidates.begin(),candidates.end(),size_t(0)),shared?shared->size()-shared_before:0);
    }
    if(auditing())std::fprintf(stderr,"P8_LAYER %zu %zu %zu %zu %zu %.0f %d\n",
      first,slots.size(),shapes.size(),offsets.back(),longest,squares,keep_rows);
  }
  template<class Shapes> void audit(const Shapes& shapes,const IRNetwork::NodeTree& tree) const {
    for(const auto& shape:shapes){
      auto published=row(shape->getID());const auto predicate=boost::geometry::index::intersects(shape->getShape());Node::NodeSet native(tree.qbegin(predicate),tree.qend());
      require(std::ranges::equal(published,native),"membership identity/order differs from native");
    }
  }
  void retire(const std::unordered_set<Node*>& dead) {
    if(dead.empty() || offsets.empty())return;
    size_t removed=0;
    // Clear handles before ownership is released. No surviving row redirects to another coordinate.
    for(auto& slot:slots)if(dead.contains(slot))slot=nullptr;
    if(keep_rows){
      for(auto& hits:separate)removed+=std::erase_if(hits,[&](Id id){return !slots[id];});
    }else{
      size_t dst=0;
      for(size_t r=0;r+1<offsets.size();++r){
        const size_t src=offsets[r],end=offsets[r+1];
        offsets[r]=dst;
        for(size_t j=src;j<end;++j)if(slots[packed[j]])packed[dst++]=packed[j];
      }
      removed=packed.size()-dst;offsets.back()=dst; packed.resize(dst);
    }
    if(auditing())std::fprintf(stderr,"P8_RETIRED %zu %zu\n",first,removed);
  }
};
struct Context {
  std::unordered_map<odb::dbTechLayer*,Layer> layers;
  Layer transient;
  Layer* current=nullptr;
  bool stateless=p7::mode()=="stateless";
  bool enabled=stateless || p7::mode()=="csr" || p7::mode()=="projected" || p7::mode()=="adaptive";
  template<class S,class N> void prepare(odb::dbTechLayer* layer,const S& shapes,const N& nodes,std::set<Node*>* shared){
    current=stateless ? &transient : &layers[layer];
    if(stateless || shared)current->build(shapes,nodes,shared);
  }
};
inline thread_local Context* active=nullptr;
struct Scope {
  Context state;
  Context* before=active;
  Scope(){active=state.enabled ? &state : nullptr;}
  ~Scope(){active=before;}
};
} // namespace psm::p8
