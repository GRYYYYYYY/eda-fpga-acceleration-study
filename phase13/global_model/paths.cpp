// Directed vertex cuts and individual paths on the actual VPR RR node inventory.
#include <algorithm>
#include <iostream>
#include <fstream>
#include <map>
#include <queue>
#include <set>
#include <vector>
using namespace std;
using Vec=vector<int>;
struct Arc{int to,rev,cap;};
struct Flow{
 vector<vector<Arc>> g; Vec level,pos;
 explicit Flow(int n):g(n),level(n),pos(n){}
 void edge(int a,int b,int cap){int i=g[a].size(),j=g[b].size();g[a].push_back({b,j,cap});g[b].push_back({a,i,0});}
 bool bfs(int src,int dst){fill(level.begin(),level.end(),-1);queue<int> q;q.push(src);level[src]=0;while(!q.empty()){int v=q.front();q.pop();for(auto e:g[v])if(e.cap && level[e.to]<0){level[e.to]=level[v]+1;q.push(e.to);}}return level[dst]>=0;}
 int dfs(int v,int dst,int f){if(v==dst)return f;for(int &j=pos[v];j<(int)g[v].size();j++){auto &e=g[v][j];if(e.cap && level[e.to]==level[v]+1){int d=dfs(e.to,dst,min(f,e.cap));if(d){e.cap-=d;g[e.to][e.rev].cap+=d;return d;}}}return 0;}
 int solve(int src,int dst,int limit){int f=0;while(f<limit && bfs(src,dst)){fill(pos.begin(),pos.end(),0);while(f<limit){int add=dfs(src,dst,limit-f);if(!add)break;f+=add;}}return f;}
};
Vec readvec(istream& in){int n;in>>n;Vec a(n);for(int &v:a)in>>v;return a;}
void output(const Vec& xs){cout<<" "<<xs.size();for(int v:xs)cout<<" "<<v;}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 ios::sync_with_stdio(false);ifstream graph(argv[1]);int n,m;graph>>n>>m;Vec cap(n);for(int &v:cap)graph>>v;
 vector<Vec> rev(n),adj(n);for(int j=0;j<m;j++){int a,b;graph>>a>>b;rev[b].push_back(a);adj[a].push_back(b);}
 map<Vec,Vec> cache;char op;
 while(cin>>op){
  if(op=='P'){Vec current=readvec(cin),roots=readvec(cin);int num;cin>>num;vector<const Vec*> tables;
   for(int j=0;j<num;j++){Vec ends=readvec(cin);auto [it,fresh]=cache.try_emplace(ends);
    if(fresh){Vec &next=it->second;next.assign(n,-1);queue<int> q;for(int e:ends){next[e]=e;q.push(e);}while(!q.empty()){int v=q.front();q.pop();for(int a:rev[v])if(next[a]<0){next[a]=v;q.push(a);}}}
    tables.push_back(&it->second);}
   Vec allowed;for(int v:roots)if(all_of(tables.begin(),tables.end(),[v](auto t){return (*t)[v]>=0;}))allowed.push_back(v);
   int root=-1;for(int v:current)if(find(allowed.begin(),allowed.end(),v)!=allowed.end()){root=v;break;}
   cout<<"P";output(allowed);if(root<0 && !allowed.empty())root=allowed.front();
   for(auto t:tables){Vec path;if(root>=0){int v=root;path.push_back(v);while((*t)[v]!=v){v=(*t)[v];path.push_back(v);}}output(path);}cout<<"\n";
  }else if(op=='C'){
   int need;cin>>need;Vec roots=readvec(cin),ends=readvec(cin);
   // Bidirectional reachability restricts the split graph to the actual corridor.
   Vec active(n),can(n);queue<int> q;for(int v:ends){q.push(v);can[v]=1;}
   while(!q.empty()){int b=q.front();q.pop();for(int a:rev[b])if(!can[a]){can[a]=1;q.push(a);}}
   for(int v:roots)if(can[v]){q.push(v);active[v]=1;}
   while(!q.empty()){int a=q.front();q.pop();for(int b:adj[a])if(can[b]&&!active[b]){active[b]=1;q.push(b);}}
   Flow f(2*n+2);int s=2*n,t=s+1;
   for(int a=0;a<n;a++)if(active[a]){f.edge(2*a,2*a+1,cap[a]);for(int b:adj[a])if(active[b])f.edge(2*a+1,2*b,need+1);}
   for(int a:roots)if(active[a])f.edge(s,2*a,need+1);for(int b:ends)if(active[b])f.edge(2*b+1,t,need+1);
   int val=f.solve(s,t,need);Vec cut;if(val<need)for(int a=0;a<n;a++)if(f.level[2*a]>=0&&f.level[2*a+1]<0)cut.push_back(a);
   cout<<"C "<<val;output(cut);cout<<"\n";
  }else return 3;
 }
}
