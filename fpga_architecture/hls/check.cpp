#include "kernels.h"
#include <fstream>
#include <iostream>
#include <algorithm>
int main(){
#ifdef TEST_WORD
    uint64_t words[256];uint8_t offs[256],out[256];std::ifstream f("words.txt");
    for(int trial=0;trial<3;++trial){
        for(int i=0;i<256;++i){
            if(trial==0){unsigned p;if(!(f>>words[i]>>p))return 1;offs[i]=p;}
            else {words[i]=trial==1?~uint64_t(0):0xaaaaaaaaaaaaaaaaull;offs[i]=i%64;}
        }
        word_run(words,offs,out);
        for(int i=0;i<256;++i){
            int p=offs[i],k=p+1;
            while(k<64 && ((words[i]>>(63-k))&1)==((words[i]>>(63-p))&1))++k;
            if(out[i]!=k-p)return 2;
        }
    }
#else
    std::ifstream f("tiles.txt");int na,nb,ox,oy,side,gap,n=0;
    while(f>>na>>nb>>ox>>oy>>side>>gap){
        RectRec a[32]={},b[32]={};uint32_t out[32];
        for(int k=0;k<na+nb;++k){auto &r=k<na?a[k]:b[k-na];if(!(f>>r.x>>r.y>>r.u>>r.v>>r.net>>r.id))return 3;}
        tile_join(a,b,out,na,nb,ox,oy,side,gap);
        for(int i=0;i<32;++i)for(int j=0;j<32;++j){
            auto l=a[i],r=b[j]; int ownerx=std::max(l.x,r.x)/side,ownery=std::max(l.y,r.y)/side;
            bool ref=i<na && j<nb && l.id<r.id && l.net!=r.net && ownerx==ox/side && ownery==oy/side &&
                l.x<=r.u+gap && r.x<=l.u+gap && l.y<=r.v+gap && r.y<=l.v+gap;
            if(ref!=bool((out[i]>>j)&1))return 4;
        }
        ++n;
    }
    if(n<3)return 5;
#endif
    std::cout<<"all outputs match\n";return 0;
}
