#include <omp.h>
#include <algorithm>
#include <vector>

// Each worker owns a consecutive slice. Its IDs are already ordered.
extern "C" int p6_scan(const double* v, int n, double limit, int threads, int* ids) {
    std::vector<int> starts(threads+1,0);
    int total=0;
    #pragma omp parallel num_threads(threads)
    {
        int worker=omp_get_thread_num(), workers=omp_get_num_threads();
        int lo=static_cast<long long>(n)*worker/workers;
        int hi=static_cast<long long>(n)*(worker+1)/workers;
        int count=0;
        for(int i=lo;i<hi;++i) count+=v[i]<limit;
        starts[worker+1]=count;
        #pragma omp barrier
        #pragma omp single
        {
            for(int k=1;k<=workers;++k) starts[k]+=starts[k-1];
            total=starts[workers];
        }
        int pos=starts[worker];
        for(int i=lo;i<hi;++i) if(v[i]<limit) ids[pos++]=i;
    }
    return total;
}

#include <cmath>
#include <limits>
// A posteriori bound for the declared physical branch model, using a grounded zero sentinel.
extern "C" double p6_check(int n,const int* starts,const int* col,const double* g,
                       const double* uncertain,const double* x,const double* w,
                       const double* b,int threads) {
    long double residual=0, beta=std::numeric_limits<long double>::infinity(), maxw=0;
    const long double eps=std::numeric_limits<long double>::epsilon();
    #pragma omp parallel for reduction(max:residual,maxw) reduction(min:beta) num_threads(threads)
    for(int i=0;i<n;++i) {
        long double ax=0,aw=0,mx=std::abs(b[i]),mw=0,ex=0,ew=0;
        for(int h=starts[i];h<starts[i+1];++h) {
            int j=col[h];
            long double dx=(long double)x[i]-(j<0?0.:x[j]);
            long double dw=(long double)w[i]-(j<0?0.:w[j]);
            long double tx=g[h]*dx,tw=g[h]*dw;
            ax+=tx; aw+=tw; mx+=std::abs(tx); mw+=std::abs(tw);
            ex+=uncertain[h]*std::abs(dx); ew+=uncertain[h]*std::abs(dw);
        }
        long double gamma=(starts[i+1]-starts[i]+8)*16*eps;
        residual=std::max(residual,std::abs(ax-b[i])+ex+gamma*(mx+ex));
        beta=std::min(beta,aw-ew-gamma*(mw+ew));
        maxw=std::max(maxw,(long double)w[i]);
        if(!(w[i]>0)) beta=-1;
    }
    if(!(beta>0))return std::numeric_limits<double>::infinity();
    return std::nextafter(double(maxw*residual/beta*(1+32*eps)),INFINITY);
}
