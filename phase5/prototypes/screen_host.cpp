#include <algorithm>
#include <array>
#include <chrono>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using Clock=std::chrono::steady_clock;
double us(Clock::time_point t){return std::chrono::duration<double,std::micro>(Clock::now()-t).count();}
int main(int argc,char** argv) {
    if(argc!=2)throw std::runtime_error("usage: screen_host fixture");
    std::ifstream f(argv[1]);
    std::vector<std::array<double,4>> records;
    std::vector<unsigned char> expected;
    std::array<double,4> row;
    int flag;
    while(f>>row[0]>>row[1]>>row[2]>>row[3]>>flag) {records.push_back(row);expected.push_back(flag);}
    if(records.empty())throw std::runtime_error("empty fixture");
    size_t n=records.size();
    std::vector<double> dv(n),mag(n),ratio(n),gap(n);
    std::vector<unsigned char> out(n);
    std::vector<size_t> fallback;
    fallback.reserve(n);
    std::cout<<"rep,records,prepare_us,cpu_us,integrate_us,fallback\n";
    for(int rep=0;rep<25;rep++) {
        auto t=Clock::now();
        for(size_t i=0;i<n;i++) {
            dv[i]=records[i][0];mag[i]=records[i][1];ratio[i]=records[i][2];gap[i]=records[i][3];
        }
        double prep=us(t);
        t=Clock::now();
        for(size_t i=0;i<n;i++)out[i]=dv[i]*mag[i]<ratio[i]*gap[i];
        double compute=us(t);
        t=Clock::now();
        fallback.clear();
        for(size_t i=0;i<n;i++)if(!out[i])fallback.push_back(i);
        double scatter=us(t);
        if(out!=expected)throw std::runtime_error("mismatch");
        std::cout<<rep<<','<<n<<','<<prep<<','<<compute<<','<<scatter<<','<<fallback.size()<<'\n';
    }
}
