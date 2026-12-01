#include "../../fpga_architecture/hls/kernels.h"
#include <chrono>
#include <algorithm>
#include <map>
#include <tuple>
#include <vector>
#include <fstream>
#include <iostream>
#include <array>
#include <stdexcept>
using namespace std;
using Clock=chrono::steady_clock;
double ms(Clock::time_point a){return chrono::duration<double,milli>(Clock::now()-a).count();}
struct Task {array<RectRec,32>a{},b{}; int na,nb,x,y;array<uint32_t,32> mask;};
int main(int argc,char**argv){
 if(argc!=5)return 1;
 int gap=stoi(argv[2]),side=stoi(argv[3]);ifstream f(argv[1]);RectRec r;int layer;
 map<tuple<int,int,int>,vector<RectRec>> groups;
 int id=0;auto start=Clock::now();
 while(f>>r.net>>layer>>r.x>>r.y>>r.u>>r.v){
   r.id=id++;
   for(int x=r.x/side;x<=(r.u+gap)/side;++x)
     for(int y=r.y/side;y<=(r.v+gap)/side;++y)groups[{layer,x,y}].push_back(r);
 }
 double index=ms(start);start=Clock::now();vector<Task> tasks;
 for(const auto& g:groups){
   const auto& v=g.second;
   if(v.size()<2)continue;
   for(size_t i=0;i<v.size();i+=32)for(size_t j=i;j<v.size();j+=32){
     tasks.emplace_back();auto& task=tasks.back();
     task.x=get<1>(g.first)*side;task.y=get<2>(g.first)*side;
     task.na=min(size_t(32),v.size()-i);task.nb=min(size_t(32),v.size()-j);
     copy_n(v.begin()+i,task.na,task.a.begin());copy_n(v.begin()+j,task.nb,task.b.begin());
   }
 }
 double pack=ms(start);start=Clock::now();
 for(auto& k:tasks)tile_join(k.a.data(),k.b.data(),k.mask.data(),k.na,k.nb,k.x,k.y,side,gap);
 double query=ms(start);start=Clock::now();vector<uint64_t> pairs;
 for(auto& k:tasks)for(int i=0;i<k.na;++i){
   uint32_t mask=k.mask[i];while(mask){
     int j=__builtin_ctz(mask);mask&=mask-1;auto& a=k.a[i];auto& b=k.b[j];
     int dx=max({0,a.x-b.u,b.x-a.u}),dy=max({0,a.y-b.v,b.y-a.v});
     if(int64_t(dx)*dx+int64_t(dy)*dy<=int64_t(gap)*gap)pairs.push_back(uint64_t(a.id)<<32|uint32_t(b.id));
   }
 }
 sort(pairs.begin(),pairs.end());double reduce=ms(start);
 ifstream ref(argv[4],ios::ate|ios::binary);
 if(!ref || size_t(ref.tellg())!=8*pairs.size())return 2;
 vector<uint64_t> expected(pairs.size());ref.seekg(0);ref.read((char*)expected.data(),8*pairs.size());
 if(pairs!=expected)return 3;
 cout<<id<<" "<<tasks.size()<<" "<<index<<" "<<pack<<" "<<query<<" "<<reduce<<" "<<pairs.size()<<"\n";
}
