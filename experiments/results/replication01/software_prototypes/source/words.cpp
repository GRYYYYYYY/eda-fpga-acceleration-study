#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <omp.h>
struct Sample {uint64_t word,offset;};
int main(int argc,char** argv){
    if(argc!=3)return 1;
    int threads=std::stoi(argv[2]);
    std::ifstream f(argv[1],std::ios::binary|std::ios::ate);
    if(!f || f.tellg()%sizeof(Sample))return 2;
    std::vector<Sample> samples(f.tellg()/sizeof(Sample));f.seekg(0);f.read((char*)samples.data(),samples.size()*sizeof(Sample));
    std::vector<uint8_t> ref(samples.size()),out(samples.size());
    for(int rep=0;rep<8;++rep)for(int alg=0;alg<2;++alg){
        auto t=std::chrono::steady_clock::now();
        #pragma omp parallel for num_threads(threads) schedule(static)
        for(size_t i=0;i<samples.size();++i){
            auto s=samples[i];unsigned p=s.offset;
            bool color=(s.word>>(63-p))&1;
            if(alg==0){
                while(++p<64 && bool((s.word>>(63-p))&1)==color){}
                ref[i]=p-s.offset;
            }else{
                uint64_t change=(color?~s.word:s.word)&(~uint64_t(0)>>p);
                out[i]=(change?__builtin_clzll(change):64)-p;
            }
        }
        double us=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-t).count();
        if(alg && ref!=out)return 3;
        std::cout<<rep<<" "<<alg<<" "<<samples.size()<<" "<<us<<"\n";
    }
}
