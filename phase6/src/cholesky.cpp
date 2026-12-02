#include <cholmod.h>
#include <vector>
#include <cstring>
#include <cmath>
#include <algorithm>

struct Solver {
    cholmod_common ctx{};
    cholmod_factor* factor=nullptr;
    std::vector<int> perm;
    Solver() { cholmod_start(&ctx); ctx.supernodal=CHOLMOD_SIMPLICIAL; ctx.final_ll=0; }
    ~Solver() { cholmod_free_factor(&factor,&ctx); cholmod_finish(&ctx); }
};
static cholmod_sparse view(int n,int m,int* p,int* i,double* x,int sym) {
    cholmod_sparse a{};
    a.nrow=n; a.ncol=m; a.nzmax=p[m]; a.p=p; a.i=i; a.x=x;
    a.stype=sym; a.itype=CHOLMOD_INT; a.xtype=CHOLMOD_REAL;
    a.dtype=CHOLMOD_DOUBLE; a.sorted=1; a.packed=1;
    return a;
}
extern "C" {
void* factor_new(int n,int* p,int* i,double* x) {
    auto* s=new Solver;
    auto a=view(n,n,p,i,x,-1);
    s->factor=cholmod_analyze(&a,&s->ctx);
    if(!s->factor) {delete s; return nullptr;}
    s->perm.resize(n);
    auto order=static_cast<int*>(s->factor->Perm);
    for(int k=0;k<n;++k) s->perm[order[k]]=k;
    return s;
}
int numeric(Solver* s,int n,int* p,int* i,double* x) {
    auto a=view(n,n,p,i,x,-1);
    return cholmod_factorize(&a,s->factor,&s->ctx) && s->factor->minor==a.nrow;
}
int modify(Solver* s,int n,int k,const int* u,const int* v,const double* delta) {
    for(int sign: {1,-1}) {
        std::vector<int> p{0},indices;
        std::vector<double> values;
        for(int t=0;t<k;++t) if(sign*delta[t]>0) {
            int i=u[t]>=0?s->perm[u[t]]:-1, j=v[t]>=0?s->perm[v[t]]:-1;
            double z=std::sqrt(sign*delta[t]);
            if(i>j){std::swap(i,j);z=-z;}
            if(i>=0){indices.push_back(i);values.push_back(z);}
            if(j>=0){indices.push_back(j);values.push_back(-z);}
            p.push_back(indices.size());
        }
        if(p.size()>1) {
            auto a=view(n,p.size()-1,p.data(),indices.data(),values.data(),0);
            if(!cholmod_updown(sign>0,&a,s->factor,&s->ctx) || s->ctx.status!=CHOLMOD_OK) return 0;
        }
    }
    return 1;
}
int solve(Solver* s,int n,double* b,double* x) {
    cholmod_dense rhs{};
    rhs.nrow=n; rhs.ncol=1; rhs.d=n; rhs.nzmax=n; rhs.x=b; rhs.xtype=CHOLMOD_REAL; rhs.dtype=CHOLMOD_DOUBLE;
    auto y=cholmod_solve(CHOLMOD_A,s->factor,&rhs,&s->ctx);
    if(!y)return 0;
    std::memcpy(x,y->x,n*sizeof(double));
    cholmod_free_dense(&y,&s->ctx);
    return 1;
}
void release(Solver* s){delete s;}
}
