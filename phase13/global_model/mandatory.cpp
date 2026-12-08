// For a nominated separator, test the union of all alternative roots against
// each mandatory receiving class. A single disconnected class suffices.
#include <algorithm>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
vector<int> integers(istream& in) {
    int n; in >> n; vector<int> values(n);
    for (int& v : values) in >> v;
    return values;
}
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    ifstream file(argv[1]); int nodes, edges; file >> nodes >> edges;
    vector<vector<int>> adj(nodes);
    for (int j=0; j<edges; ++j) { int a,b; file >> a >> b; adj[a].push_back(b); }
    int requests; cin >> requests;
    vector<int> seen(nodes,0);
    for (int step=1; step<=requests; ++step) {
        auto cut=integers(cin), roots=integers(cin);
        int classes; cin >> classes;
        vector<vector<int>> ends(classes);
        for (auto& e : ends) e=integers(cin);
        for (int v : cut) seen[v]=step;
        vector<int> q;
        for (int v : roots) if (seen[v]!=step) { seen[v]=step; q.push_back(v); }
        for (size_t h=0; h<q.size(); ++h)
            for (int v : adj[q[h]]) if (seen[v]!=step) { seen[v]=step; q.push_back(v); }
        int failed=-1;
        for (int j=0; j<classes; ++j) {
            bool reached=false;
            for (int v : ends[j]) if (seen[v]==step && find(cut.begin(),cut.end(),v)==cut.end()) reached=true;
            if (!reached) { failed=j; break; }
        }
        cout << failed << '\n';
    }
}
