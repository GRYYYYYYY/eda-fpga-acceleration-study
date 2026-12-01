#define main spatial_batch_main
#include "spatial.cpp"
#undef main
#include <set>
#include <random>
using Cell=tuple<int,int,int>;
using Index=map<Cell,set<int>>;
vector<Cell> coverage(const Box& a,int gap,int tile){
    vector<Cell> cells;
    for(int x=a.x/tile;x<=(a.u+gap)/tile;++x)
        for(int y=a.y/tile;y<=(a.v+gap)/tile;++y) cells.emplace_back(a.layer,x,y);
    return cells;
}
set<Pair> affected(const vector<Box>& boxes,const Index& idx,int i,int gap,int tile){
    set<int> neighbors;
    for(auto key:coverage(boxes[i],gap,tile)){
        auto it=idx.find(key);
        if(it!=idx.end()) neighbors.insert(it->second.begin(),it->second.end());
    }
    Out out; for(auto j:neighbors) if(j!=i) check(boxes,i,j,gap,out);
    return {out.hits.begin(),out.hits.end()};
}
set<Pair> rebuild(const vector<Box>& b,int gap,int tile){
    Index idx;set<Pair> hits;
    for(int i=0;i<(int)b.size();++i){
        auto p=affected(b,idx,i,gap,tile);hits.insert(p.begin(),p.end());
        for(auto key:coverage(b[i],gap,tile)) idx[key].insert(i);
    }
    return hits;
}
int main(int argc,char** argv){
    if(argc!=4) return 1;
    vector<Box> b;Box box;ifstream f(argv[1]);while(f>>box.net>>box.layer>>box.x>>box.y>>box.u>>box.v) b.push_back(box);
    if(b.empty()) return 1;
    int gap=stoi(argv[2]), count=stoi(argv[3]), tile=8*gap;
    auto init=Timer::now();Index idx;set<Pair> hits=rebuild(b,gap,tile);
    for(int i=0;i<(int)b.size();++i) for(auto key:coverage(b[i],gap,tile)) idx[key].insert(i);
    cout<<"init "<<ms(init)<<"\n";
    mt19937 rng(811);
    for(int batch=0;batch<6;++batch){
        vector<int> ids(count);for(auto& id:ids) id=rng()%b.size();
        auto t=Timer::now();size_t erased=0,added=0;
        for(int i:ids){
            auto before=affected(b,idx,i,gap,tile);
            for(auto key:coverage(b[i],gap,tile)) idx[key].erase(i);
            int dx=(batch%2 && b[i].x>=gap)?-gap:gap;
            b[i].x+=dx;b[i].u+=dx;
            auto after=affected(b,idx,i,gap,tile);
            for(auto key:coverage(b[i],gap,tile)) idx[key].insert(i);
            for(auto p:before) if(!after.count(p)){if(hits.erase(p)!=1) return 2;++erased;}
            for(auto p:after) if(!before.count(p)){if(!hits.insert(p).second) return 3;++added;}
        }
        double edit=ms(t);t=Timer::now();auto oracle=rebuild(b,gap,tile);
        double full=ms(t);if(oracle!=hits) return 4;
        cout<<batch<<" "<<count<<" "<<edit<<" "<<full<<" "<<added<<" "<<erased<<" "<<hits.size()<<"\n";
    }
}
