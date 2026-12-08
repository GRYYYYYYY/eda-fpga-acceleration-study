// Independent projection onto six visible sites and four hidden sites.
// Cover each class with a minimum number of compatible singles or pairs.
#include <algorithm>
#include <chrono>
#include <iostream>
#include <unordered_map>
#include <vector>
#include <set>
using Mask=unsigned long long;
struct Cover {
    std::vector<Mask> partner;
    std::unordered_map<Mask,int> memo{{0,0}};
    int minimum(Mask bits) {
        auto found=memo.find(bits);
        if(found!=memo.end()) return found->second;
        int i=__builtin_ctzll(bits);
        Mask rest=bits & (bits-1);
        int best=1+minimum(rest);
        for(Mask choices=partner[i]&rest;choices && best>(__builtin_popcountll(bits)+1)/2;choices&=choices-1)
            best=std::min(best,1+minimum(rest^(choices&-choices)));
        return memo[bits]=best;
    }
};
int main(){
    int n;
    while(std::cin>>n){
        if(n<1 || n>25)return 1;
        std::vector<std::set<int>> in(n*2);
        Mask far=0;
        for(int j=0;j<n;++j){
            int id,r,count;std::cin>>id>>r>>count;
            if(r)far|=1ull<<j;
            in[n+j].insert(id);
            for(int k=0;k<count;++k){int v;std::cin>>v;in[j].insert(v);}
        }
        auto start=std::chrono::steady_clock::now();
        Cover dp;dp.partner.resize(n*2);
        for(int i=0;i<2*n;++i)for(int j=0;j<i;++j){
            auto pins=in[i];pins.insert(in[j].begin(),in[j].end());
            if(pins.size()<=5){dp.partner[i]|=1ull<<j;dp.partner[j]|=1ull<<i;}
        }
        Mask all=(1ull<<n)-1;
        bool sat=false;
        for(Mask hidden=0;hidden<=all && n<=20;++hidden){
            Mask exposed=(all^hidden)|((hidden&far)<<n);
            if(__builtin_popcountll(hidden)>8 || __builtin_popcountll(exposed)>12)continue;
            if(dp.minimum(hidden)<=4 && dp.minimum(exposed)<=6){sat=true;break;}
        }
        std::cout<<sat<<" "<<dp.memo.size()<<" "<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count()<<"\n";
    }
}
