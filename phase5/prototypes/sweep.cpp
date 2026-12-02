// Offline 2D closed-rectangle stabbing with coordinate-compressed range updates.
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>
#include <vector>

struct Rect {int x,y,u,v;};
struct Query {int x,y,expected;};
struct Layer {std::vector<Rect> boxes; std::vector<Query> nodes;};
struct Event {
    int x, order, rank, delta, id;
    bool operator<(const Event& other) const {
        return x<other.x || (x==other.x && order<other.order);
    }
};
using Clock=std::chrono::steady_clock;
double elapsed(Clock::time_point t) {return std::chrono::duration<double,std::milli>(Clock::now()-t).count();}

int main(int argc,char** argv) {
    if(argc!=3) throw std::runtime_error("usage: sweep capture fixture");
    std::ifstream in(argv[1]);
    std::map<int,Layer> layers;
    int layer,x,y,u,v;
    char kind;
    while(in>>kind>>layer>>x>>y) {
        if(kind=='R' && in>>u>>v) layers[layer].boxes.push_back({x,y,u,v});
        else if(kind=='P' && in>>u) layers[layer].nodes.push_back({x,y,u});
        else throw std::runtime_error("bad capture");
    }
    if(layers.empty()) throw std::runtime_error("empty capture");
    std::ofstream fixture(argv[2]);
    std::cout<<"layer,band,nodes,levels,events,prepare_ms,kernel_ms,scatter_ms\n";
    for(const auto& item:layers) {
        const auto& data=item.second;
        // Partition by y rank to bound local state. Include packing in timed phase.
        auto start=Clock::now();
        std::vector<int> ys;
        for(auto p:data.nodes) ys.push_back(p.y);
        std::sort(ys.begin(),ys.end());
        ys.erase(std::unique(ys.begin(),ys.end()),ys.end());
        const int bands=(ys.size()+8191)/8192;
        if(!bands) continue;
        std::vector<std::vector<Event>> work(bands);
        for(const auto& r:data.boxes) {
            int lo=std::lower_bound(ys.begin(),ys.end(),r.y)-ys.begin();
            int hi=std::upper_bound(ys.begin(),ys.end(),r.v)-ys.begin();
            for(int b=lo/8192;b*8192<hi && lo<hi;b++) {
                auto& e=work[b];
                int l=std::max(0,lo-b*8192), h=std::min(8192,hi-b*8192);
                e.push_back({r.x,0,l,1,-1}); e.push_back({r.u,2,l,-1,-1});
                if(h<8192) {e.push_back({r.x,0,h,-1,-1}); e.push_back({r.u,2,h,1,-1});}
            }
        }
        for(int i=0;i<(int)data.nodes.size();i++) {
            auto p=data.nodes[i];
            int rank=std::lower_bound(ys.begin(),ys.end(),p.y)-ys.begin();
            work[rank/8192].push_back({p.x,1,rank%8192,0,i});
        }
        double shared_pack=elapsed(start);
        for(int b=0;b<bands;b++) {
            start=Clock::now();
            auto& events=work[b];
            std::sort(events.begin(),events.end());
            std::vector<int> codes,ids;
            for(auto e:events) {
                int op=e.delta+1;
                codes.push_back(4*e.rank+op);
                if(e.id>=0) ids.push_back(e.id);
            }
            double prepare=elapsed(start)+(b==0?shared_pack:0);
            start=Clock::now();
            std::vector<int> tree(8193);
            std::vector<unsigned char> flags;
            flags.reserve(ids.size());
            for(int code:codes) {
                int i=1+(code>>2),delta=(code&3)-1;
                if(delta==0) {
                    int count=0;
                    for(;i;i-=i&-i) count+=tree[i];
                    flags.push_back(count>=2);
                } else {
                    for(;i<=8192;i+=i&-i) tree[i]+=delta;
                }
            }
            double kernel=elapsed(start);
            start=Clock::now();
            std::vector<unsigned char> restored(data.nodes.size());
            for(size_t i=0;i<ids.size();i++) restored[ids[i]]=flags[i];
            double scatter=elapsed(start);
            for(int id:ids) if(restored[id]!=data.nodes[id].expected) throw std::runtime_error("native mismatch");
            std::cout<<item.first<<','<<b<<','<<ids.size()<<','<<ys.size()<<','<<codes.size()<<','<<prepare<<','<<kernel<<','<<scatter<<'\n';
            if(b==0 && item.first==layers.begin()->first) {
                size_t query=0;
                for(size_t k=0;k<std::min<size_t>(4096,codes.size());k++) {
                    int expect=-1;
                    if((codes[k]&3)==1) expect=data.nodes[ids[query++]].expected;
                    fixture<<codes[k]<<' '<<expect<<'\n';
                }
            }
        }
    }
}
