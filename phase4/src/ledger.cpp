// Reuse the relation from the oracle binary and the shielding function from its exact source.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "dbEdgePairRelations.h"
#include "dbBoxScanner.h"
#include "shield.inc"
#include <array>
#include <map>
#include <set>
#include <unordered_map>
#include <unordered_set>
#include <chrono>

namespace py = pybind11;
using XY = std::array<int,4>;
using Mark = std::array<int,9>;
using Pair = std::pair<int,int>;
using Polygon = std::pair<int,std::vector<XY>>;
using Clock = std::chrono::steady_clock;
using IDs = std::unordered_set<int>;
using Pairs = std::set<Pair>;

struct Grid {
  int pitch;
  std::unordered_map<uint64_t,IDs> cells;
  std::unordered_map<int,db::Box> boxes;
  long long reads=0, probes=0;
  Grid(int p):pitch(p){}
  int bin(int x) const { return x>=0? x/pitch : -1-((-1-x)/pitch); }
  template<class Func> void visit(const db::Box &b,Func f) {
    for(int x=bin(b.left());x<=bin(b.right());++x)
      for(int y=bin(b.bottom());y<=bin(b.top());++y)
        f((uint64_t(uint32_t(x))<<32)|uint32_t(y));
  }
  void add(int id,const db::Box &b){
    boxes.emplace(id,b);visit(b,[&](auto n){cells[n].insert(id);});
  }
  void erase(int id){
    visit(boxes.at(id),[&](auto n){auto it=cells.find(n);it->second.erase(id);if(it->second.empty())cells.erase(it);});
    boxes.erase(id);
  }
  void query(const db::Box &b,IDs &out){
    visit(b,[&](auto n){
      ++probes;auto it=cells.find(n);
      if(it!=cells.end())for(int id:it->second){++reads;if(boxes.at(id).touches(b))out.insert(id);}
    });
  }
};


struct RawIndex {
  Grid fine,coarse;
  std::unordered_map<int,bool> large;
  RawIndex(int pitch):fine(pitch),coarse(pitch*8){}
  static db::Box box(const XY &p){return db::Box(p[0],p[1],p[2],p[3]);}
  void put(int id,const XY &p){
    auto b=box(p);bool wide=std::max(b.width(),b.height())>8*fine.pitch;
    large.emplace(id,wide);(wide?coarse:fine).add(id,b);
  }
  void erase(int id){(large.at(id)?coarse:fine).erase(id);large.erase(id);}
  IDs closure(const std::vector<XY> &seeds,size_t limit){
    std::vector<db::Box> queue;for(const auto &p:seeds)queue.push_back(box(p));
    IDs found;
    while(!queue.empty() && found.size()<=limit){
      auto b=queue.back();queue.pop_back();IDs hits;
      fine.query(b,hits);coarse.query(b,hits);
      for(int id:hits)if(found.insert(id).second)
        queue.push_back((large.at(id)?coarse:fine).boxes.at(id));
    }
    return found;
  }
};
struct OrderTie : std::runtime_error { using std::runtime_error::runtime_error; };
struct Edge {db::Edge geom;int owner;};
struct Record {int id;Pair parents;Mark key;bool visible;};
struct Result {Mark key;db::Box box;bool visible;};
struct Ledger {
  int d,next_edge=0,next_record=0;
  bool maintain;
  Grid edges,spans;
  db::EdgeRelationFilter width,space;
  std::unordered_map<int,Edge> records;
  std::map<int,std::vector<int>> owners;
  std::map<int,db::Box> bounds;
  std::map<Pair,std::vector<int>> by_pair;
  std::unordered_map<int,IDs> incident;
  std::unordered_map<int,Record> positives;
  std::map<Mark,int> counts;
  std::map<std::string,long long> stats;
  bool auditing=false;
  py::list rows;
  Ledger(int distance,bool cached,int pitch):d(distance),maintain(cached),edges(pitch),spans(pitch),
    width(db::WidthRelation,d,db::EdgesCheckOptions()),space(db::SpaceRelation,d,db::EdgesCheckOptions()){}
  static XY xy(const db::Edge &e){return {e.p1().x(),e.p1().y(),e.p2().x(),e.p2().y()};}
  static db::Edge edge(const XY &p){return db::Edge(db::Point(p[0],p[1]),db::Point(p[2],p[3]));}
  db::Box halo(const db::Box &b) const {return b.enlarged(db::Vector(d,d));}
  static Pair pair(int a,int b){return std::minmax(a,b);}
  void insert(const Polygon &poly,IDs &ids){
    for(const XY &p:poly.second){
      auto e=edge(p);int id=++next_edge;
      owners[poly.first].push_back(id);bounds[poly.first]+=e.bbox();
      records.emplace(id,Edge{e,poly.first});edges.add(id,e.bbox());ids.insert(id);
    }
  }
  void adjacent(int id,Pairs &pairs){
    IDs hits;auto box=edges.boxes.at(id);edges.query(halo(box),hits);
    for(int h:hits)if(h!=id && db::bs_boxes_overlap(box,edges.boxes.at(h),d))pairs.insert(pair(id,h));
  }
  bool member(const Edge &q,int subject) const {
    if(q.owner==subject)return true;
    auto b=bounds.at(subject);
    if(!db::bs_boxes_overlap(b,bounds.at(q.owner),d))return false;
    auto clip=halo(b);
    return q.geom.bbox().touches(clip) && (q.geom.is_ortho() || q.geom.clipped(clip).first);
  }
  std::vector<Result> evaluate(Pair ij){
    std::vector<Result> out;
    const auto &a=records.at(ij.first),&b=records.at(ij.second);
    for(int rule=1;rule<=2;++rule){
      if(rule==1 && a.owner!=b.owner)continue;
      db::EdgePair ep;
      ++stats["relation_tests"];
      if(!(rule==1?width:space).check(a.geom,b.geom,&ep)){
        if(auditing)rows.append(py::make_tuple(ij.first,ij.second,rule,py::none(),py::list(),false));
        continue;
      }
      ep.set_symmetric(true);
      auto u=xy(ep.first()),v=xy(ep.second());
      if(v<u)std::swap(u,v);
      Mark m{rule,u[0],u[1],u[2],u[3],v[0],v[1],v[2],v[3]};
      db::Box box=ep.first().bbox()+ep.second().bbox();
      const auto normalized=ep.normalized();
      const auto reversed=db::EdgePair(ep.second(),ep.first()).normalized();
      IDs hits;edges.query(box,hits);
      bool blocked_a=false,blocked_b=false;
      std::vector<int> blockers;
      for(int id:hits){
        if(id==ij.first || id==ij.second)continue;
        const auto &q=records.at(id);
        if(rule==1 && q.owner!=a.owner)continue;
        auto qb=q.geom.bbox();
        if(!db::bs_boxes_overlap(qb,a.geom.bbox(),d) && !db::bs_boxes_overlap(qb,b.geom.bbox(),d))continue;
        ++stats["shield_tests"];
        const bool blocked=shields(normalized,q.geom);
        if(blocked!=shields(reversed,q.geom))throw OrderTie("shield depends on native parent visitation order");
        if(!blocked)continue;
        const bool ca=rule==1 || member(q,a.owner),cb=rule==1 || member(q,b.owner);
        if(auditing && (ca||cb))blockers.push_back(id);
        blocked_a|=ca;blocked_b|=cb;
        if(blocked_a && blocked_b && !auditing)break;
      }
      bool visible=!(blocked_a&&blocked_b);
      out.push_back({m,box,visible});
      if(auditing)rows.append(py::make_tuple(ij.first,ij.second,rule,m,blockers,visible));
    }
    return out;
  }
  void add_pair(Pair p,std::map<Mark,int> &delta){
    for(const auto &r:evaluate(p)){
      if(r.visible)++delta[r.key];
      if(!maintain)continue;
      int n=++next_record;positives.emplace(n,Record{n,p,r.key,r.visible});
      incident[p.first].insert(n);incident[p.second].insert(n);
      by_pair[p].push_back(n);spans.add(n,r.box);
    }
  }
  void drop_pair(Pair p,std::map<Mark,int> &delta){
    auto it=by_pair.find(p);if(it==by_pair.end())return;
    for(int n:it->second){
      auto r=positives.at(n);if(r.visible)--delta[r.key];
      for(int id:{p.first,p.second}){
        auto &adj=incident.at(id);adj.erase(n);if(adj.empty())incident.erase(id);
      }
      spans.erase(n);positives.erase(n);
    }
    by_pair.erase(it);
  }
  // Same coordinate windows before and after ensure cancellation of stable pairs.
  Pairs frontier(const std::vector<db::Box> &changed){
    IDs first;for(const auto &b:changed)edges.query(halo(b),first);
    Pairs candidates;for(int id:first)adjacent(id,candidates);return candidates;
  }
  py::tuple apply(std::vector<int> gone,const std::vector<Polygon> &added){
    stats.clear();edges.reads=edges.probes=spans.reads=spans.probes=0;
    std::vector<db::Box> changed;IDs dead,born,affected;Pairs dirty;
    std::map<Mark,int> delta;
    for(int k:gone)for(int id:owners.at(k)){
      dead.insert(id);changed.push_back(edges.boxes.at(id));
      auto i=incident.find(id);if(i!=incident.end())affected.insert(i->second.begin(),i->second.end());
    }
    for(const auto &p:added)for(const auto &e:p.second)changed.push_back(edge(e).bbox());
    bool cold=records.empty();
    size_t pair_limit=std::max<size_t>(2048,12*records.size());
    auto fallback=[&](){
      stats["scope_fallback"]=1;
      return py::make_tuple(std::vector<Mark>{},std::vector<Mark>{},stats);
    };
    if(maintain){
      for(const auto &b:changed)spans.query(b,affected);
      if(!cold && affected.size()>std::max<size_t>(1024,records.size()/2))return fallback();
      for(int n:affected)dirty.insert(positives.at(n).parents);
      for(auto p:dirty)drop_pair(p,delta);
    }else if(!cold){
      auto previous=frontier(changed);
      if(previous.size()>pair_limit)return fallback();
      for(auto p:previous)for(auto r:evaluate(p))if(r.visible)--delta[r.key];
    }
    for(int id:dead){edges.erase(id);records.erase(id);}
    for(int k:gone){owners.erase(k);bounds.erase(k);}
    for(const auto &poly:added)insert(poly,born);
    Pairs fresh;
    if(maintain || cold){
      for(int id:born)adjacent(id,fresh);
      for(auto p:dirty)if(!dead.count(p.first) && !dead.count(p.second))fresh.insert(p);
    }else fresh=frontier(changed);
    if(!cold && fresh.size()>pair_limit)return fallback();
    for(auto p:fresh)add_pair(p,delta);
    auto start=Clock::now();std::vector<Mark> births,retirements;
    for(auto [m,inc]:delta){
      if(!inc)continue;
      int old=counts[m],now=old+inc;
      if(now<0)throw std::runtime_error("negative producer count");
      if(!old)births.push_back(m);
      if(!now){retirements.push_back(m);counts.erase(m);}else counts[m]=now;
    }
    stats["ref_commit_ns"]=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
    stats["retained"]=positives.size();stats["edge_count"]=records.size();stats["updated_edges"]=changed.size();
    stats["span_invalidation"]=affected.size();stats["pairs_after"]=fresh.size();stats["grid_id_reads"]=edges.reads+spans.reads;
    stats["bucket_lookups"]=edges.probes+spans.probes;
    return py::make_tuple(births,retirements,stats);
  }
  py::tuple audit(){
    auditing=true;rows=py::list();Pairs all;for(auto &kv:records)adjacent(kv.first,all);
    for(auto p:all)evaluate(p);
    auditing=false;
    std::map<int,XY> coordinates;for(auto &kv:records)coordinates.emplace(kv.first,xy(kv.second.geom));
    py::list result=rows;rows=py::list();return py::make_tuple(result,coordinates);
  }
};
PYBIND11_MODULE(ledger,m){
  py::register_exception<OrderTie>(m,"OrderTie");
  py::class_<RawIndex>(m,"RawIndex").def(py::init<int>()).def("put",&RawIndex::put)
    .def("erase",&RawIndex::erase).def("closure",&RawIndex::closure);
  py::class_<Ledger>(m,"Ledger").def(py::init<int,bool,int>())
    .def("apply",&Ledger::apply).def("audit",&Ledger::audit);
}
