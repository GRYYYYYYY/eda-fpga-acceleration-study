// Output is an unordered pair of different-net, same-layer route rectangles within gap.
// A rule-independent rectangle distance oracle; polygon DRC remains in KLayout.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <omp.h>
#include <stdexcept>
#include <tuple>
#include <vector>
using namespace std;
using Timer=chrono::steady_clock;
double ms(Timer::time_point t){return chrono::duration<double,milli>(Timer::now()-t).count();}
struct Box {int net,layer,x,y,u,v;};
using Pair=uint64_t;
struct Out {vector<Pair> hits; uint64_t visits=0,exact=0;};
void check(const vector<Box>& boxes,int i,int j,int gap,Out& out){
    const auto &a=boxes[i],&b=boxes[j];
    if(a.layer!=b.layer || a.net==b.net) return;
    int dx=max({0,a.x-b.u,b.x-a.u}),dy=max({0,a.y-b.v,b.y-a.v});
    if(dx>gap || dy>gap) return;
    ++out.exact;
    if(int64_t(dx)*dx+int64_t(dy)*dy<=int64_t(gap)*gap)
        out.hits.push_back((uint64_t(min(i,j))<<32)|uint32_t(max(i,j)));
}
int main(int argc,char** argv){
    if(argc!=6) throw runtime_error("input gap tile threads algorithm");
    auto total=Timer::now();
    ifstream f(argv[1]);vector<Box> b; Box a;
    while(f>>a.net>>a.layer>>a.x>>a.y>>a.u>>a.v){
        if(min(a.x,a.y)<0 || a.x>a.u || a.y>a.v) throw runtime_error("invalid study geometry");
        b.push_back(a);
    }
    if(b.empty()) throw runtime_error("empty");
    const int gap=stoi(argv[2]), tile=stoi(argv[3]), threads=stoi(argv[4]);
    const string alg=argv[5]; const double load=ms(total);
    auto start=Timer::now();
    vector<int> order(b.size());iota(order.begin(),order.end(),0);
    using Key=tuple<int,int,int>;
    map<Key,vector<int>> grid;
    vector<decltype(grid)::const_iterator> cells;
    size_t copies=0,peak=0;
    if(alg=="sweep") sort(order.begin(),order.end(),[&](int i,int j){
        return tie(b[i].layer,b[i].x,i)<tie(b[j].layer,b[j].x,j);});
    if(alg=="grid"){
        for(int i:order){
            const auto &r=b[i];
            for(int x=r.x/tile;x<=(r.u+gap)/tile;++x)
                for(int y=r.y/tile;y<=(r.v+gap)/tile;++y) grid[{r.layer,x,y}].push_back(i);
        }
        for(auto it=grid.begin();it!=grid.end();++it){
            cells.push_back(it);copies+=it->second.size();peak=max(peak,it->second.size());
        }
    }
    const double prep=ms(start); start=Timer::now();
    vector<Out> local(threads);
    const int tasks=alg=="grid"?cells.size():b.size();
    #pragma omp parallel for num_threads(threads) schedule(dynamic,16)
    for(int k=0;k<tasks;++k){
        auto &out=local[omp_get_thread_num()];
        if(alg=="grid"){
            auto [layer,x,y]=cells[k]->first;
            const auto& ids=cells[k]->second;
            for(size_t s=0;s<ids.size();++s) for(size_t q=s+1;q<ids.size();++q){
                int i=ids[s],j=ids[q]; ++out.visits;
                // Earliest cell shared by the two upper-expanded boxes owns their pair.
                if(max(b[i].x,b[j].x)/tile==x && max(b[i].y,b[j].y)/tile==y) check(b,i,j,gap,out);
            }
        }else{
            const int i=order[k];
            for(size_t q=k+1;q<b.size();++q){
                int j=order[q];
                if(alg=="sweep" && (b[j].layer!=b[i].layer || b[j].x>b[i].u+gap)) break;
                ++out.visits;check(b,i,j,gap,out);
            }
        }
    }
    const double query=ms(start);start=Timer::now();
    vector<Pair> all;uint64_t visits=0,exact=0;
    for(auto &o:local){all.insert(all.end(),o.hits.begin(),o.hits.end());visits+=o.visits;exact+=o.exact;}
    sort(all.begin(),all.end());
    if(adjacent_find(all.begin(),all.end())!=all.end()) throw runtime_error("duplicate pair");
    ofstream dest("pairs.bin",ios::binary);dest.write((char*)all.data(),sizeof(Pair)*all.size());dest.close();
    if(!dest) throw runtime_error("write");
    cout<<b.size()<<" "<<load<<" "<<prep<<" "<<query<<" "<<ms(start)<<" "<<ms(total)<<" "<<visits<<" "<<exact<<" "<<all.size()<<" "<<copies<<" "<<peak<<"\n";
    return 0;
}
