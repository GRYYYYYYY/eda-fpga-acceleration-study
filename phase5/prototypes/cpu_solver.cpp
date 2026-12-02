#include <Eigen/SparseCholesky>
#include <Eigen/Sparse>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <stdexcept>
#include <vector>
#include <omp.h>

using Matrix=Eigen::SparseMatrix<double>;
using Vector=Eigen::VectorXd;
using Factor=Eigen::SimplicialLDLT<Matrix>;
using Clock=std::chrono::steady_clock;
double ms(Clock::time_point start){return std::chrono::duration<double,std::milli>(Clock::now()-start).count();}
struct Query {int i,j; double alpha,threshold,gap;};
int main(int argc,char** argv) {
    if(argc!=2) throw std::runtime_error("usage: cpu_solver fixture");
    std::ifstream input(argv[1]);
    int n,m,count;
    double eta;
    if(!(input>>n>>m>>count>>eta)) throw std::runtime_error("missing input");
    Vector rhs(n),native(n),other(n);
    std::vector<Eigen::Triplet<double>> entries;
    for(int k=0;k<m;k++) {
        int i,j; double x;input>>i>>j>>x; entries.emplace_back(i,j,x);
    }
    for(int i=0;i<n;i++)input>>rhs[i]>>native[i]>>other[i];
    auto start=Clock::now();
    Matrix a(n,n); a.setFromTriplets(entries.begin(),entries.end());
    Factor base; base.compute(a);
    if(base.info()!=Eigen::Success) throw std::runtime_error("factor");
    Vector v=base.solve(rhs);
    eta=std::nextafter(eta+std::nextafter((v-other).cwiseAbs().maxCoeff(),INFINITY),INFINITY);
    double setup_ms=ms(start);
    if((v-native).cwiseAbs().maxCoeff()>2e-8)throw std::runtime_error("native baseline mismatch");
    std::vector<Query> queries(count);
    for(auto& q:queries)input>>q.i>>q.j>>q.alpha>>q.threshold>>q.gap;
    start=Clock::now();
    std::map<double,double> margin;
    for(auto& q:queries) {
        if(!margin.count(q.threshold))margin[q.threshold]=std::nextafter(std::nextafter((v.array()-q.threshold).abs().minCoeff(),-INFINITY)-eta,-INFINITY);
        q.gap=margin[q.threshold];
    }
    setup_ms+=ms(start);
    if(!input)throw std::runtime_error("bad query");
    // Use the same margin information and outputs for each arm. Symbolic order is reusable.
    std::vector<std::vector<int>> reference(count);
    std::cout<<std::setprecision(12)<<"workers,arm,queries,accepted,setup_ms,batch_ms,flag_changes\n";
    for(int workers:{1,4}) for(int arm=0;arm<3;arm++) {
        int accepted=0,changes=0;
        std::vector<std::vector<int>> edits(count);
        start=Clock::now();
        #pragma omp parallel num_threads(workers) reduction(+:accepted,changes)
        {
            Factor direct;
            if(arm==0) direct.analyzePattern(a);
            #pragma omp for schedule(dynamic)
            for(int k=0;k<count;k++) {
                auto q=queries[k];
                double dv=v[q.i]-v[q.j],dg=-a.coeff(q.i,q.j)*q.alpha;
                if(arm==2 && std::nextafter(std::nextafter(std::abs(dv),INFINITY)+std::nextafter(2*eta,INFINITY),INFINITY)*std::abs(q.alpha)<q.gap*std::nextafter(1+q.alpha,-INFINITY)) {
                    accepted++;
                    continue;
                }
                Vector fresh;
                if(arm==0) {
                    Matrix edit=a;
                    edit.coeffRef(q.i,q.i)+=dg; edit.coeffRef(q.j,q.j)+=dg;
                    edit.coeffRef(q.i,q.j)-=dg; edit.coeffRef(q.j,q.i)-=dg;
                    direct.factorize(edit);
                    fresh=direct.solve(rhs);
                } else {
                    Vector d=Vector::Zero(n); d[q.i]=1; d[q.j]=-1;
                    Vector z=base.solve(d);
                    fresh=v-z*(dg*dv/(1+dg*(z[q.i]-z[q.j])));
                }
                for(int i=0;i<n;i++) if((fresh[i]>=q.threshold)!=(v[i]>=q.threshold)) edits[k].push_back(i);
                changes+=edits[k].size();
            }
        }
        double batch_ms=ms(start);
        if(workers==1 && arm==0) reference=edits;
        if(edits!=reference)throw std::runtime_error("replayed decision mismatch");
        std::cout<<workers<<','<<arm<<','<<count<<','<<accepted<<','<<setup_ms<<','<<batch_ms<<','<<changes<<'\n';
    }
}
