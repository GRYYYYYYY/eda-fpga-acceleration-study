// Launch-private observer. No PDNSim/ODB pointers escape their extraction epoch.
#include <map>
#include <string>
#include <vector>
#include <utility>

namespace {
struct Entry { int i, j; double g; };
struct Owner { int id, i, j, cuts; double share; };
std::map<const void*, std::vector<std::pair<int,int>>> owners;
std::vector<Entry> entries;
std::vector<Owner> edges;
std::vector<double> currents, volts;
std::vector<std::string> names;
int physical, generation, detailed=1;
}
extern "C" {
int p6_detail() { return detailed; }
void p6_control(int value) { detailed=value; }
void p6_lite(const double* v,int n) {
  volts.assign(v,v+n); physical=n; ++generation;
}
void p6_reset() { owners.clear(); }
void p6_owner(const void* ptr, int id, int cuts) { owners[ptr].emplace_back(id,cuts); }
void p6_merge(const void* keep, const void* gone) {
  auto it=owners.find(gone);
  if (it==owners.end()) return;
  auto& dst=owners[keep];
  dst.insert(dst.end(),it->second.begin(),it->second.end());
  owners.erase(it);
}
void p6_begin(int n,int real) {
  entries.clear(); edges.clear(); names.resize(n); currents.resize(n); volts.resize(n);
  physical=real; ++generation;
}
void p6_node(int i,const char* name,double j,double v) { names[i]=name; currents[i]=j; volts[i]=v; }
void p6_entry(int i,int j,double g) { entries.push_back({i,j,g}); }
void p6_edge(const void* p,int i,int j,double g,int cuts) {
  auto it=owners.find(p);
  if (it==owners.end() || cuts<=0) return;
  int total=0;
  for (auto [id,n]:it->second) total+=n;
  if (total!=cuts) return;
  for (auto [id,n]:it->second) edges.push_back({id,i,j,n,g*n/cuts});
}
int p6_size(int k) {
  switch(k) {case 0:return entries.size(); case 1:return edges.size(); case 2:return names.size(); case 3:return physical; default:return generation;}
}
const void* p6_data(int k) {
  switch(k) {case 0:return entries.data(); case 1:return edges.data(); case 2:return currents.data(); default:return volts.data();}
}
const char* p6_name(int i) { return names.at(i).c_str(); }
}
