// Finite search over graph-qualified K6/N10 compute lanes and one-hop forwarders.
#pragma once
#include <algorithm>
#include <array>
#include <set>
#include <vector>

namespace p12 {
struct Job {
    int id;
    std::set<int> inputs;
    bool remote;
    int site; // Three codes per FLE: narrow 0, narrow 1, wide.
};
inline int demand(const std::vector<Job>& jobs) {
    return std::count_if(jobs.begin(), jobs.end(), [](const Job& j){return j.remote;});
}
inline bool pairable(const Job& a, const Job& b) {
    auto pins = a.inputs;
    pins.insert(b.inputs.begin(), b.inputs.end());
    return pins.size() <= 5;
}
inline int cut(const std::vector<Job>& jobs) {
    int r = demand(jobs);
    if (r > 12) return 1;
    int wide = 0, farwide = 0;
    for (auto& j : jobs) if (j.inputs.size() > 5) { ++wide; farwide += j.remote; }
    for (int on = 0; on <= 6; ++on)
        for (int off = 0; off <= 4; ++off)
            if (on + off >= wide && 12-on >= r &&
                20-on-off >= int(jobs.size()) + std::max(0,farwide-on)) return 0;
    return 2;
}
inline bool permute(const std::vector<Job>& jobs, std::vector<int>& plan) {
    std::array<bool,10> needs{};
    std::array<int,10> cost{}, destination{};
    for (int s = 0; s < 10; ++s) destination[s]=s;
    for (auto& j : jobs) {needs[j.site/3] |= j.remote; ++cost[j.site/3];}
    for (int hidden=6; hidden<10; ++hidden) if (needs[hidden]) {
        int best=-1;
        for (int s=0;s<6;++s) if (!needs[s] && (best<0 || cost[s]<cost[best])) best=s;
        if (best<0) return false;
        needs[best]=true;
        std::swap(destination[hidden],destination[best]);
    }
    for (auto& j:jobs) plan.push_back(3*destination[j.site/3]+j.site%3);
    return true;
}
struct Search {
    int budget, nodes=0, backtracks=0;
    bool exhausted=false, relay=false;
    std::vector<int> plan;
    std::array<std::vector<int>,10> slots;
    explicit Search(int limit):budget(limit){}
    // Jobs are copied only when the choice creates a forwarding obligation.
    bool visit(std::vector<Job>& jobs, int step, int originals, bool forward) {
        if (++nodes > budget) { exhausted=true; return false; }
        if (step==int(jobs.size())) {
            plan.assign(originals,-1);
            for (int s=0;s<10;++s)
                for (size_t l=0;l<slots[s].size();++l) {
                    int j=slots[s][l];
                    if (j<originals) plan[j]=3*s+(jobs[j].inputs.size()>5 ? 2 : int(l));
                }
            relay=int(jobs.size())>originals;
            return true;
        }
        Job job=jobs[step];
        // All empty sites with equal visibility are interchangeable.
        bool empty[2]={false,false};
        for (int k=0;k<10;++k) {
            int s=job.remote ? k : (k+6)%10;
            bool visible=s<6;
            bool copy=job.remote && !visible;
            if (copy && (!forward || step>=originals)) continue;
            auto& assigned=slots[s];
            if (assigned.size()>=2 || (!assigned.empty() && !pairable(job,jobs[assigned[0]]))) continue;
            if (assigned.empty()) {
                if (empty[visible]) continue;
                empty[visible]=true;
            }
            assigned.push_back(step);
            if (copy) jobs.push_back({job.id,{job.id},true,-1});
            if (visit(jobs,step+1,originals,forward)) return true;
            if (copy) jobs.pop_back();
            assigned.pop_back();
            ++backtracks;
            if (exhausted) return false;
        }
        return false;
    }
    bool run(std::vector<Job> jobs,bool forward) {
        // Use the true net ID for a relay input (which can coincide with a
        // co-resident compute input). Catalog Job.id is the output net ID.
        int n=int(jobs.size());return visit(jobs,0,n,forward);
    }
};
}
