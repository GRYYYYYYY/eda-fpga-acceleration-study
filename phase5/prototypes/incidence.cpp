// Replay the native shared-node predicate on immutable layer snapshots.
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>
#include <vector>
#include <boost/geometry.hpp>
#include <boost/geometry/index/rtree.hpp>
#include <omp.h>

namespace bg = boost::geometry;
namespace idx = bg::index;
using Point = bg::model::point<int, 2, bg::cs::cartesian>;
using Box = bg::model::box<Point>;
struct Node { int x, y, expected; };
struct Layer { std::vector<Box> shapes; std::vector<Node> nodes; };
struct Row {
    std::vector<int> start, end;
    std::vector<std::pair<int,int>> points;
};
using Clock = std::chrono::steady_clock;
double ms(Clock::time_point from) {
    return std::chrono::duration<double, std::milli>(Clock::now()-from).count();
}

int main(int argc, char** argv) {
    if (argc != 3) throw std::runtime_error("usage: incidence capture fixture");
    std::ifstream input(argv[1]);
    std::map<int,Layer> layers;
    char kind;
    int id,x,y,u,v;
    while (input >> kind >> id >> x >> y) {
        if (kind=='P' && input >> u) layers[id].nodes.push_back({x,y,u});
        else if (kind=='R' && input >> u >> v) layers[id].shapes.emplace_back(Point(x,y),Point(u,v));
        else throw std::runtime_error("bad capture");
    }
    if (layers.empty()) throw std::runtime_error("empty capture");
    std::ofstream fixture(argv[2]);
    std::cout << "layer,shapes,nodes,rows,intervals,shared,rtree_ms,pack_ms,scan_ms,scatter_ms,max_points,max_intervals\n";
    bool wrote=false;
    for (auto& [layer,data]:layers) {
        auto start=Clock::now();
        idx::rtree<Box,idx::quadratic<16>> tree(data.shapes.begin(),data.shapes.end());
        std::vector<unsigned char> flags(data.nodes.size());
        #pragma omp parallel for schedule(static)
        for (int i=0;i<(int)data.nodes.size();i++) {
            const auto& p=data.nodes[i];
            auto it=tree.qbegin(idx::intersects(Point(p.x,p.y)));
            flags[i]=it!=tree.qend() && ++it!=tree.qend();
        }
        double tree_ms=ms(start);
        for (size_t i=0;i<flags.size();i++) if (flags[i]!=data.nodes[i].expected) throw std::runtime_error("R-tree mismatch");
        start=Clock::now();
        std::map<int,Row> by_y;
        for (int i=0;i<(int)data.nodes.size();i++) {
            const auto& p=data.nodes[i];
            by_y[p.y].points.emplace_back(p.x,i);
        }
        size_t intervals=0;
        for (const auto& box:data.shapes) {
            auto row=by_y.lower_bound(box.min_corner().get<1>());
            for (;row!=by_y.end() && row->first<=box.max_corner().get<1>();++row) {
                row->second.start.push_back(box.min_corner().get<0>());
                row->second.end.push_back(box.max_corner().get<0>());
                intervals++;
            }
        }
        std::vector<Row*> rows;
        size_t max_points=0,max_intervals=0;
        for (auto& item:by_y) {
            rows.push_back(&item.second);
            max_points=std::max(max_points,item.second.points.size());
            max_intervals=std::max(max_intervals,item.second.start.size());
        }
        #pragma omp parallel for schedule(dynamic,4)
        for (size_t k=0;k<rows.size();k++) {
            Row& r=*rows[k];
            std::sort(r.points.begin(),r.points.end());
            std::sort(r.start.begin(),r.start.end());
            std::sort(r.end.begin(),r.end.end());
        }
        double pack_ms=ms(start);
        start=Clock::now();
        std::vector<std::vector<unsigned char>> packed(rows.size());
        #pragma omp parallel for schedule(dynamic,4)
        for (size_t k=0;k<rows.size();k++) {
            const Row& r=*rows[k];
            size_t lo=0,hi=0;
            packed[k].resize(r.points.size());
            for (size_t i=0;i<r.points.size();i++) {
                int q=r.points[i].first;
                while(lo<r.start.size() && r.start[lo]<=q) ++lo;
                while(hi<r.end.size() && r.end[hi]<q) ++hi;
                packed[k][i]=(lo-hi>=2);
            }
        }
        double scan_ms=ms(start);
        start=Clock::now();
        for (size_t k=0;k<rows.size();k++) {
            for (size_t i=0;i<rows[k]->points.size();i++) flags[rows[k]->points[i].second]=packed[k][i];
        }
        double scatter_ms=ms(start);
        size_t shared=0;
        for (size_t i=0;i<flags.size();i++) {
            if(flags[i]!=data.nodes[i].expected) throw std::runtime_error("row mismatch");
            shared+=flags[i];
        }
        for (const Row* r:rows) {
            if (wrote || r->points.size()<8 || r->start.size()>4096 || r->points.size()>4096) continue;
            fixture << r->start.size() << ' ' << r->points.size() << '\n';
            for (size_t i=0;i<r->start.size();i++) fixture<<r->start[i]<<' '<<r->end[i]<<'\n';
            for(auto p:r->points) fixture<<p.first<<' '<<data.nodes[p.second].expected<<'\n';
            wrote=true;
        }
        std::cout<<layer<<','<<data.shapes.size()<<','<<data.nodes.size()<<','<<rows.size()<<','<<intervals<<','<<shared<<','<<tree_ms<<','<<pack_ms<<','<<scan_ms<<','<<scatter_ms<<','<<max_points<<','<<max_intervals<<'\n';
    }
    return 0;
}
