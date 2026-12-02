#include <fstream>
#include <iostream>
void incidence_sweep(const int*,unsigned char*,int,bool);
void rail_screen(const double*,const double*,const double*,const double*,unsigned char*,int);
int main() {
    static unsigned char result[4096],expected[4096];
    int n=0,outputs=0,reference=0;
#ifdef GEOMETRY
    std::ifstream input("sweep.txt");
    static int codes[4096];
    while(n<4096 && input>>codes[n]>>reference) {
        n++;
        if(reference>=0) expected[outputs++]=reference;
    }
    static int second[4096];
    static unsigned char tail[4096];
    int split=n/2,first_outputs=0;
    for(int i=0;i<split;i++) if((codes[i]&3)==1) first_outputs++;
    for(int i=split;i<n;i++) second[i-split]=codes[i];
    incidence_sweep(codes,result,split,true);
    incidence_sweep(second,tail,n-split,false);
    for(int i=first_outputs;i<outputs;i++) result[i]=tail[i-first_outputs];
#else
    std::ifstream input("screen.txt");
    static double dv[4096],mag[4096],ratio[4096],gap[4096];
    while(n<4096 && input>>dv[n]>>mag[n]>>ratio[n]>>gap[n]>>reference) {
        expected[outputs++]=reference;
        n++;
    }
    rail_screen(dv,mag,ratio,gap,result,n);
#endif
    if(!n || !outputs) return 2;
    for(int i=0;i<outputs;i++) if(result[i]!=expected[i]) return 1;
    std::cout<<"Verified "<<outputs<<" outputs over "<<n<<" records\n";
    return 0;
}
