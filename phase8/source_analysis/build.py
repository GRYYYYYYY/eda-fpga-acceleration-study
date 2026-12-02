"""Create three private PSM translation units and relink with the pinned stock archives."""

from pathlib import Path
import concurrent.futures, difflib, json, os, shlex, shutil, subprocess, sys

here = Path(__file__).resolve().parent
p7 = here.parents[1] / "phase7"
sys.path.insert(0, str(p7 / "source_analysis"))
import make_patch, refinements
from make_patch import change

src = Path(os.environ["OR_SRC"])
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
build = src / "build-cpu-20260909"
psm = src / "src/psm/src"
commands = json.loads((build / "compile_commands.json").read_text())


def network(s):
    s = refinements.network(make_patch.network(s))
    s = change(
        s,
        "  p7::Scope incidence_scope;",
        "  p7::Scope incidence_scope;\n  p8::Scope phase8_scope;\n  p8::CertificateScope certificate_scope;",
    )
    s = change(
        s,
        "  if (!p7::active) {",
        """  if(p8::active){
    // Coincident equivalence classes can depend on R-tree iteration order.
    // Native coincident cleanup ordinarily removes them; preserve its fallback.
    for(const auto& [layer,nodes]:nodes_){
      for(size_t i=1;i<nodes.size();++i)if(nodes[i]->compare(nodes[i-1].get())==0){
        p8::active=nullptr;std::fprintf(stderr,"P8_NATIVE_EQUIVALENCE_FALLBACK\\n");break;
      }
    }
  }
  if(p8::active){
    for(const auto& [layer,shapes]:shapes_){
      p8::active->prepare(layer,shapes,nodes_.at(layer),&shared_nodes);
      if(p8::auditing())p8::active->current->audit(shapes,getNodeTree(layer));
    }
    if(p8::auditing())p8::require(shared_nodes==getSharedShapeNodes(),"shared identity mismatch");
  }else if (!p7::active) {""",
    )
    for name, shapes in [("node_trees", "shapes"), ("layer_nodes", "layer_shapes")]:
        orig = f"const auto {name} = (p7::active"
        s = change(
            s,
            orig,
            f"""if(p8::active){{
      p8::active->prepare(layer,{shapes},nodes_.at(layer),nullptr);
      if(p8::auditing())p8::active->current->audit({shapes},getNodeTree(layer));
    }}
    const auto {name} = p8::active ? NodeTree() : (p7::active""",
        )
    s = change(
        s,
        "  if(p7::flat()){\n    std::unordered_set",
        """  if(p8::active){
    if(p8::active->stateless)p8::active->transient=p8::Layer{};
    else{
      std::unordered_set<Node*> dead(removes.begin(),removes.end());
      for(auto& [layer,rows]:p8::active->layers)rows.retire(dead);
    }
  }
  if(p7::flat()){
    std::unordered_set""",
    )
    s = change(
        s,
        "    conn->changeNode(remove, keep);",
        """    conn->changeNode(remove, keep);
    if(p8::auditing())p8::require(conn->getNode0()!=remove && conn->getNode1()!=remove,"retired endpoint");""",
    )
    return s.replace('#include "incidence.h"', '#include "incidence8.h"')


def shape(s):
    s = refinements.shape(make_patch.shape(s))
    s = s.replace('#include "incidence.h"', '#include "incidence8.h"')
    s = change(
        s,
        'p7::active && (p7::mode()=="fused" || p7::mode()=="flatline")',
        '(p8::active || p7::mode()=="direct" || (p7::active && (p7::mode()=="fused" || p7::mode()=="flatline")))',
    )
    s = change(
        s,
        "  const bool line = ",
        """  bool monotone=false;
  if(p8::certificates()){
    ++p8::count.connect;
    monotone=p8::separatedMonotone(sorted_nodes,0,true);
    if(monotone)++p8::count.chain;
  }
  const bool line = monotone || """,
    )
    s = change(
        s,
        "  Node::NodeSet center_nodes;",
        """  if(p8::certificates()){
    ++p8::count.cleanup;
    if(p8::separatedMonotone(sorted_nodes,min_distance/2)){
      ++p8::count.skipped;
      return {};
    }
  }
  Node::NodeSet center_nodes;""",
    )
    old = "  if(p7::flat())return perform"
    assert s.count(old) == 2
    return s.replace(
        old,
        """  if(p8::active)return perform(p8::active->current->row(getID()));
  if(p7::mode()=="direct"){
    std::vector<Node*> hits;
    layer_nodes.query(boost::geometry::index::intersects(shape_),std::back_inserter(hits));
    std::stable_sort(hits.begin(),hits.end(),Node::Compare{});
    hits.erase(std::unique(hits.begin(),hits.end(),[](Node* a,Node* b){return a->compare(b)==0;}),hits.end());
    return perform(hits);
  }
"""
        + old,
    )


def solver(s):
    mark = "  for (const auto& [node, node_idx] : real_node_index) {"
    return change(
        s,
        mark,
        """  if(std::getenv("P8_EXACT")){
    std::ofstream f("electrical.hex");
    f << std::hexfloat;
    for(int k=0;k<g_matrix.outerSize();++k)
      for(decltype(g_matrix)::InnerIterator it(g_matrix,k);it;++it)
        f<<"G "<<it.row()<<" "<<it.col()<<" "<<it.value()<<'\\n';
    for(int i=0;i<j_vector.size();++i)f<<"JV "<<i<<" "<<j_vector[i]<<" "<<v_vector[i]<<'\\n';
    for(const auto& node:src_nodes)f<<"SOURCE "<<node_index.at(node.get())<<" "<<src_voltage<<'\\n';
    for(const auto& [edge,c]:conductance)
      f<<"EDGE "<<node_index.at(edge->getNode0())<<" "<<node_index.at(edge->getNode1())<<" "<<c<<'\\n';
    std::vector<std::pair<size_t,double>> loads;
    for(const auto& [node,current]:currents)loads.emplace_back(node_index.at(const_cast<Node*>(node)),current);
    std::sort(loads.begin(),loads.end());
    for(auto [id,current]:loads)f<<"LOAD "<<id<<" "<<current<<'\\n';
  }
"""
        + mark,
    )


basic = "--basic" in sys.argv
changes = []
for name, transform in [
    ("ir_network.cpp", network),
    ("shape.cpp", shape),
    ("ir_solver.cpp", solver),
]:
    original = (psm / name).read_text()
    new = transform(original)
    if "--inclusive" in sys.argv or "--stock-inclusive" in sys.argv:
        if "--stock-inclusive" in sys.argv:
            new = original
        if name == "ir_network.cpp":
            start = new.index("void IRNetwork::construct()")
            a = new.index("{", start) + 1
            b = new.index("  const utl::DebugScopedTimer timer(", a)
            scopes = new[a:b]
            new = new[:a] + "\n" + new[b:]
            marker = 'logger_, utl::PSM, "timer", 1, "Construct: {}");'
            new = change(
                new,
                marker,
                marker
                + '\n  AllocationScope allocation("construct_inclusive");'
                + scopes,
            )
            new = '#include "scope.h"\n' + new
    (out / name).write_text(new)
    changes.extend(
        difflib.unified_diff(
            original.splitlines(True), new.splitlines(True), "a/" + name, "b/" + name
        )
    )
(out / "integrated.patch").write_text("".join(changes))
if basic:
    for name in ["ir_network.cpp", "shape.cpp", "ir_solver.cpp"]:
        shutil.copyfile(psm / name, out / name)
    subprocess.run(
        ["patch", "-p1", "-i", str(here / "basic.patch")], cwd=out, check=True
    )


def compile_one(name):
    f = psm / name
    row = next(r for r in commands if r["file"] == str(f))
    args = shlex.split(row["command"])
    obj = out / (name + ".o")
    args[args.index("-o") + 1] = str(obj)
    args[args.index(str(f))] = str(out / name)
    subprocess.run(
        args
        + [
            "-fopenmp",
            "-I" + str(psm),
            "-I" + str(p7 / "profiling"),
            "-I" + str(p7 / "prototypes"),
            "-I" + str(here.parent / "prototypes" / ("basic" if basic else "")),
        ],
        cwd=out,
        check=True,
    )
    return obj


if "--stock-inclusive" in sys.argv:
    objects = [compile_one("ir_network.cpp")]
elif "--oracle-only" in sys.argv:
    objects = [compile_one("ir_solver.cpp")]
else:
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        objects = list(
            pool.map(compile_one, ["ir_network.cpp", "shape.cpp", "ir_solver.cpp"])
        )
old = next(build.rglob("psm.a")).resolve()
new = out / "psm.a"
shutil.copyfile(old, new)
subprocess.run(["gcc-ar", "r", new, *objects], check=True)
root = build / "src"
link = shlex.split((root / "CMakeFiles/openroad.dir/link.txt").read_text())
output = link.index("-o") + 1
for i, a in enumerate(link):
    if i == output:
        link[i] = str(out / "openroad")
    elif a == "-flto=auto":
        link[i] = "-flto=12"
    elif a.endswith((".a", ".o")):
        path = (root / a).resolve()
        link[i] = str(new if path == old else path)
subprocess.run(link + ["-fopenmp"], cwd=out, check=True)
