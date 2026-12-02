"""Materialize the isolated experimental TUs and an inspectable unified diff."""

from pathlib import Path
import difflib
import os
import refinements


def change(src, old, new):
    if src.count(old) != 1:
        raise ValueError(old)
    return src.replace(old, new)


def network(s):
    s = change(
        s,
        "void IRNetwork::construct()\n{",
        "void IRNetwork::construct()\n{\n  p7::Scope incidence_scope;",
    )
    marker = "  const auto shared_nodes = getSharedShapeNodes();"
    s = change(
        s,
        marker,
        """  std::set<Node*> shared_nodes;
  if (!p7::active) {
    shared_nodes=getSharedShapeNodes();
  } else {
    const utl::DebugScopedTimer t(logger_,utl::PSM,"timer",1,"Build shared incidence: {}");
    for (const auto& [layer, shapes] : shapes_) {
      const auto tree=getNodeTree(layer);
      std::vector<std::vector<Node*>> hits(shapes.size());
      #pragma omp parallel for schedule(dynamic,16) num_threads(p7::workers()) if(p7::workers()>1)
      for (size_t i=0;i<shapes.size();++i)
        tree.query(boost::geometry::index::intersects(shapes[i]->getShape()),std::back_inserter(hits[i]));
      std::unordered_set<Node*> seen;
      for (size_t i=0;i<hits.size();++i) {
        for (Node* n : hits[i]) if (!seen.insert(n).second) shared_nodes.insert(n);
        p7::active->hits+=hits[i].size();
        if (p7::mode()!="reverse")
          p7::active->rows.try_emplace(shapes[i].get(),hits[i].begin(),hits[i].end());
      }
    }
  }""",
    )
    for name in ("node_trees", "layer_nodes"):
        old = f"const auto {name} = getNodeTree(layer);"
        s = change(
            s,
            old,
            f'const auto {name} = (p7::active && p7::mode()!="reverse") ? NodeTree() : getNodeTree(layer);',
        )
    mark = "  LayerMap<std::set<Node*>> remove_by_layer;"
    s = change(
        s,
        mark,
        """  if(p7::active && !p7::active->rows.empty()) {
    std::unordered_set<Node*> dead(removes.begin(),removes.end());
    for(auto& [shape,row] : p7::active->rows)
      p7::active->removed+=std::erase_if(row,[&](Node* n){return dead.contains(n);});
  }
"""
        + mark,
    )
    return '#include "incidence.h"\n' + s


def shape(s):
    for marker in [
        "const auto sorted_nodes = getNodes(layer_nodes);",
        "const Node::NodeSet sorted_nodes = getNodes(layer_nodes);",
    ]:
        s = change(
            s,
            marker,
            """const bool cached=p7::active && p7::mode()!="reverse";
  Node::NodeSet scratch;
  if(!cached)scratch=getNodes(layer_nodes);
  const auto& sorted_nodes=cached?p7::active->rows.at(this):scratch;""",
        )
    s = change(
        s,
        "  const auto tree = getNodeTree(sorted_nodes);",
        """  const bool line = p7::active && p7::mode()=="fused" && p7::orderedLine(sorted_nodes);
  if(p7::active){if(line)++p7::active->straight;else ++p7::active->others;}
  const auto tree = line ? IRNetwork::NodeTree() : getNodeTree(sorted_nodes);
  auto next=sorted_nodes.begin();""",
    )
    s = change(
        s,
        "    used.insert(node);",
        """    if(line) {
      ++next;
      if(next!=sorted_nodes.end())ordered_neighbors.push_back(*next);
    } else {
    used.insert(node);""",
    )
    s = change(
        s,
        "std::back_inserter(ordered_neighbors));",
        "std::back_inserter(ordered_neighbors));\n    }",
    )
    return '#include "incidence.h"\n' + s


def graph(s):
    # Keep the identical scalar recurrence, including its native narrowing/truncation.
    lo = s.index("  auto updateEdges =", s.index("void Graph2D::updateCongestionHistory"))
    hi = s.index("  updateEdges(h_used", lo)
    old = s[lo:hi]
    body = old[old.index("      const int overflow") : old.index("      maxlimit =")]
    patch = (
        """  const auto started=std::chrono::steady_clock::now();
  size_t visited=0, active=0;
  auto updateEdges = [&](const auto& grid,auto& edges) {
    auto transition=[&](int x,int y) {
"""
        + body
        + """      return int(edges[x][y].last_usage);
    };
    visited+=grid.size();
    static const bool packed=std::string_view(std::getenv("P7_MODE")?std::getenv("P7_MODE"):"")=="packed";
    static const int workers=std::max(1,std::atoi(std::getenv("P7_WORKERS")?std::getenv("P7_WORKERS"):"1"));
    if(packed){
      std::vector<std::pair<int,int>> work;
      work.reserve(grid.size());
      for(auto [x,y]:grid) {
        const auto& e=edges[x][y];
        if(e.usage>e.cap || e.congCNT || e.last_usage)work.emplace_back(x,y);
      }
      active+=work.size();
      #pragma omp parallel for reduction(max:maxlimit) num_threads(workers) if(workers>1)
      for(size_t k=0;k<work.size();++k)maxlimit=std::max(maxlimit,transition(work[k].first,work[k].second));
    }else{
      for(auto [x,y]:grid)maxlimit=std::max(maxlimit,transition(x,y));
    }
  };

"""
    )
    s = s[:lo] + patch + s[hi:]
    s = change(
        s,
        "  max_adj = maxlimit;",
        """  max_adj = maxlimit;
  std::fprintf(stderr,"P7_HISTORY %zu %zu %d %lld\\n",visited,active,maxlimit,(long long)std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count());
  if(std::getenv("P7_HISTORY_DUMP")){
    FILE* f=std::fopen("history.bin","ab");
    for(int h: {1,0}){
      auto& grids=h?h_used_ggrid_:v_used_ggrid_;
      auto& es=h?h_edges_:v_edges_;
      int header[]={h,(int)grids.size(),up_type,stop_decreasing,maxlimit};
      std::fwrite(header,sizeof(header),1,f);
      for(auto [x,y]:grids){
        auto& e=es[x][y];int data[]={x,y,(int)e.usage,(int)e.cap,(int)e.congCNT,(int)e.last_usage};
        std::fwrite(data,sizeof(data),1,f);
      }
    }
    std::fclose(f);
  }""",
    )
    return "#include <cstdio>\n#include <cstdlib>\n#include <chrono>\n#include <string_view>\n" + s


def materialize(src, out):
    files = []
    diff = []
    for path, func in [
        ("src/psm/src/ir_network.cpp", network),
        ("src/psm/src/shape.cpp", shape),
        ("src/grt/src/fastroute/src/graph2d.cpp", graph),
    ]:
        orig = src / path
        code = orig.read_text()
        new = func(code)
        if os.environ.get("P7_EXTENDED"):
            new = {
                "network": refinements.network,
                "shape": refinements.shape,
                "graph": refinements.usage,
            }[func.__name__](new)
        (out / orig.name).write_text(new)
        files.append(orig)
        diff.extend(
            difflib.unified_diff(
                code.splitlines(True), new.splitlines(True), "a/" + path, "b/" + path
            )
        )
    (out / "changes.patch").write_text("".join(diff))
    return files
