#include "TritonPart.h"
int main(int argc, char** argv) {
    if(argc!=6) return 2;
    utl::Logger logger;
    par::TritonPart p(nullptr,nullptr,nullptr,&logger);
    p.SetFineTuneParams(200,10,50,1.6,30,0.0001,4,50,10,std::stoi(argv[4]),60,0.5,25,true,1,3,50,1000);
    p.PartitionFpgaNetlist(2,0,{0.5,0.5},std::stoi(argv[3]),argv[1],argv[2],"","",argv[5]);
}
