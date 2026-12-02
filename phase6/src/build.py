"""Recompile just the observed TUs, linking a private copy of psm.a."""
import concurrent.futures
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

src = Path(os.environ["OR_SRC"])
build = src / "build-cpu-20260909"
out = Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True)
here = Path(__file__).resolve().parent
commands = json.loads((build / "compile_commands.json").read_text())

def instrument(name):
    original = src / "src/psm/src" / (name + ".cpp")
    code = original.read_text()
    def insert(marker, replacement):
        nonlocal code
        assert code.count(marker) == 1, marker
        code = code.replace(marker, replacement)
    if name == "ir_network":
        insert("  for (odb::dbSBox* box : boxes) {\n    generateCutNodes",
               "  if (p6_reset && p6_detail()) p6_reset();\n  for (odb::dbSBox* box : boxes) {\n    size_t start = loop_via_connections.size();\n    generateCutNodes")
        marker = "        box, use_single_via, loop_via_nodes, loop_via_connections);"
        insert(marker, marker + """
    if (p6_owner && p6_detail()) for (size_t i = start; i < loop_via_connections.size(); ++i) {
      auto* c = loop_via_connections[i].get();
      int cuts = 0;
      if (sscanf(c->describe().c_str(), "Via Connection (cuts = %d)", &cuts) != 1)
        throw std::runtime_error("unrecognized cut description");
      p6_owner(c, box->getId(), cuts);
    }""")
        marker = "        keep->mergeWith(*remove_conn);"
        insert(marker, """        if (p6_merge && p6_detail() && keep->isVia() && (*remove_conn)->isVia())
          p6_merge(keep, *remove_conn);
""" + marker)
    else:
        marker = '  if (logger_->debugCheck(utl::PSM, "dump", 2)) {\n    network_->dumpNodes(node_index);'
        insert(marker, """
  if (p6_begin && !p6_detail()) p6_lite(v_vector.data(), real_node_index.size());
  if (p6_begin && p6_detail()) {
    p6_begin(num_nodes, real_node_index.size());
    for (int col = 0; col < g_matrix.outerSize(); ++col)
      for (decltype(g_matrix)::InnerIterator it(g_matrix, col); it; ++it)
        p6_entry(it.row(), col, it.value());
    for (const auto& [node, idx] : node_index)
      p6_node(idx, node->describe("").c_str(), j_vector[idx], v_vector[idx]);
    for (const auto& [conn, g] : conductance)
      if (conn->isVia()) {
        int cuts = 0;
        sscanf(conn->describe().c_str(), "Via Connection (cuts = %d)", &cuts);
        p6_edge(conn, node_index.at(conn->getNode0()), node_index.at(conn->getNode1()), g, cuts);
      }
  }
""" + marker)
    patched = out / original.name
    patched.write_text('#include "capture.h"\n' + code)
    row = next(r for r in commands if r["file"] == str(original))
    args = shlex.split(row["command"])
    obj = out / (original.name + ".o")
    args[args.index("-o") + 1] = str(obj)
    args[args.index(str(original))] = str(patched)
    subprocess.run(args + ["-I" + str(original.parent), "-I" + str(here)], cwd=out, check=True)
    return obj

with concurrent.futures.ThreadPoolExecutor(2) as pool:
    objects = list(pool.map(instrument, ["ir_network", "ir_solver"]))
archive = build / "src/psm/src/psm.a"
copy = out / archive.name
shutil.copyfile(archive, copy)
subprocess.run(["gcc-ar", "r", copy, *objects], check=True)
root = build / "src"
link = shlex.split((root / "CMakeFiles/openroad.dir/link.txt").read_text())
idx = link.index("-o") + 1
for i, arg in enumerate(link):
    if i == idx:
        link[i] = str(out / "openroad")
    elif arg == "-flto=auto":
        link[i] = "-flto=12"
    elif arg.endswith((".a", ".o")) and not arg.startswith("/"):
        path = (root / arg).resolve()
        link[i] = str(copy if path == archive.resolve() else path)
subprocess.run(link, cwd=out, check=True)
