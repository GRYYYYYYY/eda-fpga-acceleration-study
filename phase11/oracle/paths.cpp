// Route one cluster's named outputs to fixed physical receiving pins.
// A failed greedy route is inconclusive. The Python reader checks each returned edge.
#include <algorithm>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
int main(int argc,char**argv) {
    if(argc!=2)return 2;
    ifstream graph(argv[1]);
    int n,m;
    if(!(graph>>n>>m))return 3;
    vector<vector<int>> adj(n);
    vector<int> kind(n),pred(n),occupied(n),seen(n),target(n),queue;
    for(auto &v:kind)graph>>v;
    for(int j=0;j<m;j++){int a,b;graph>>a>>b;adj.at(a).push_back(b);}
    int count,epoch=0;
    while(cin>>count){
        fill(occupied.begin(),occupied.end(),0);
        cout<<count<<'\n';
        for(int j=0;j<count;j++){
            int nr,nt;cin>>nr>>nt;
            vector<int> roots(nr),ends(nt);
            for(auto &v:roots)cin>>v;
            for(auto &v:ends)cin>>v;
            ++epoch;queue.clear();
            for(int v:roots)if(!occupied[v]){queue.push_back(v);seen[v]=epoch;pred[v]=-1;}
            for(int v:ends)target[v]=epoch;
            int left=nt;
            for(size_t pos=0;pos<queue.size()&&left;pos++){
                int a=queue[pos];
                for(int b:adj[a]){
                    if(seen[b]==epoch||occupied[b]||(kind[b]!=1&&target[b]!=epoch))continue;
                    seen[b]=epoch;pred[b]=a;
                    if(target[b]==epoch)--left;
                    else queue.push_back(b);
                }
            }
            if(left){cout<<-1<<'\n';continue;}
            vector<int> tree;
            for(int v:ends)while(v>=0&&!occupied[v]){occupied[v]=1;tree.push_back(v);v=pred[v];}
            cout<<tree.size();for(int v:tree)cout<<' '<<v<<' '<<pred[v];cout<<'\n';
        }
    }
}
