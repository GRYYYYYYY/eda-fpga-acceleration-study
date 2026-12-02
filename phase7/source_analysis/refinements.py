"""Refine the same incidence kernel using packed ranges indexed by native shape ID."""


def network(s):
    mark = "      for (size_t i=0;i<hits.size();++i) {"
    s = s.replace(
        mark,
        """      if(p7::flat() && !shapes.empty())
        p7::active->flat_rows.resize(std::max(p7::active->flat_rows.size(),shapes.back()->getID()+1));
"""
        + mark,
    )
    s = s.replace(
        '        if (p7::mode()!="reverse")',
        """        if(p7::flat()){
          auto& row=hits[i];
          std::stable_sort(row.begin(),row.end(),Node::Compare());
          row.erase(std::unique(row.begin(),row.end(),[](Node* a,Node* b){return a->compare(b)==0;}),row.end());
          p7::active->flat_rows[shapes[i]->getID()]=std::move(row);
        }else if (p7::mode()!="reverse")""",
    )
    s = s.replace(
        "  if(p7::active && !p7::active->rows.empty())",
        """  if(p7::flat()){
    std::unordered_set<Node*> dead(removes.begin(),removes.end());
    for(auto& row:p7::active->flat_rows)
      p7::active->removed+=std::erase_if(row,[&](Node* n){return dead.contains(n);});
  }
  if(p7::active && !p7::active->rows.empty())""",
    )
    return s


def shape(s):
    fetch = """const bool cached=p7::active && p7::mode()!="reverse";
  Node::NodeSet scratch;
  if(!cached)scratch=getNodes(layer_nodes);
  const auto& sorted_nodes=cached?p7::active->rows.at(this):scratch;"""
    assert s.count(fetch) == 2
    for func, next_func, ret in [
        ("Shape::connectNodes", "std::string Shape::describe", "Connections"),
        (
            "Shape::cleanupNodes",
            "Shape::NodeDataTree Shape::createNodeDataValue",
            "std::set<Node*>",
        ),
    ]:
        begin = s.index(func)
        end = s.index(next_func, begin)
        part = s[begin:end]
        part = part.replace(
            fetch,
            "auto perform=[&](const auto& sorted_nodes)->"
            + ret
            + " {\n    if(sorted_nodes.size()<2)return {};",
        )
        if ret == "Connections":
            part = part.replace("  Connections shape_connections;", "").replace(
                "    if(sorted_nodes.size()<2)return {};",
                "    Connections shape_connections;\n    if(sorted_nodes.size()<2)return {};",
            )
        pos = part.rindex("}")
        part = (
            part[:pos]
            + """  };
  if(p7::flat())return perform(p7::active->flat_rows.at(getID()));
  if(p7::active && p7::mode()!="reverse")return perform(p7::active->rows.at(this));
  return perform(getNodes(layer_nodes));
"""
            + part[pos:]
        )
        part = part.replace(
            'p7::mode()=="fused"', '(p7::mode()=="fused" || p7::mode()=="flatline")'
        )
        part = part.replace(
            "getNodeTree(sorted_nodes)",
            "IRNetwork::NodeTree(sorted_nodes.begin(),sorted_nodes.end())",
        )
        if func.endswith("cleanupNodes"):
            a = s.index("  // Build RTree of nodes for searching", end)
            b = s.index("\n}", a)
            build = (
                s[a:b]
                .replace("auto* node : nodes", "auto* node : sorted_nodes")
                .replace("container", "node_data")
                .replace(
                    "for (const auto& node_data : node_data)", "for (const auto& ptr : node_data)"
                )
                .replace("emplace_back(node_data.get())", "emplace_back(ptr.get())")
            )
            part = part.replace(
                "createNodeDataValue(\n      sorted_nodes, shared_nodes, node_data, shape_shared_nodes)",
                "[&](){\n" + build + "\n  }()",
            )
        s = s[:begin] + part + s[end:]
    return s


def usage(s):
    for direction in ["H", "V"]:
        arr = direction.lower() + "_edges_"
        mark = f"  {arr}[x][y].usage\n      += getCostNDRAware"
        assert s.count(mark) == 1
        pos = s.index(mark)
        end = s.index("\n}", pos)
        sub = s[pos:end].replace(mark, "  const int prior=" + arr + "[x][y].usage;\n" + mark)
        sub += (
            "\n  if(p7_events)recordEvent("
            + str(int(direction == "V"))
            + ",x,y,net,prior,"
            + arr
            + "[x][y].usage,"
            + arr
            + "[x][y].cap);"
        )
        s = s[:pos] + sub + s[end:]
    # Only enabled for diagnostic replays. Use the native net name, interned once.
    mark = "void Graph2D::init("
    pos = s.index(mark)
    return (
        s[:pos]
        + """namespace {
const bool p7_events=std::getenv("P7_EVENTS")!=nullptr;
void recordEvent(int direction,int x,int y,FrNet* net,int old,int current,int cap){
  static FILE* output=std::fopen("usage.bin","wb");
  static FILE* names=std::fopen("netnames.tsv","w");
  static std::map<FrNet*,int> ids;
  auto [it,added]=ids.try_emplace(net,ids.size());
  if(added)std::fprintf(names,"%d\\t%s\\n",it->second,net->getName());
  int row[]={direction,x,y,it->second,old,current,cap};
  std::fwrite(row,sizeof(row),1,output);
}
}
"""
        + s[pos:]
    )
