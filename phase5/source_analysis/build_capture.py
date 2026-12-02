"""Build a separate OpenROAD executable from the original read-only object files."""
import json,os,pathlib,shlex,shutil,subprocess,sys
P=pathlib.Path
src=P(os.environ['OR_SRC'])
build=src/'build-cpu-20260909'
target=P(sys.argv[1]).resolve()
target.mkdir()
original=src/'src/psm/src/ir_network.cpp'
text=original.read_text()
marker='  const auto shared_nodes = getSharedShapeNodes();'
assert text.count(marker)==1
instrument = r"""
  if (const char* path = std::getenv("P5_INCIDENCE")) {
    std::ofstream output(path);
    const auto flags = getSharedShapeNodes();
    for (const auto& [layer, shapes] : shapes_) {
      for (const auto& shape : shapes) {
        const auto rect = shape->getShape();
        output << "R " << layer->getRoutingLevel() << " " << rect.xMin() << " " << rect.yMin()
               << " " << rect.xMax() << " " << rect.yMax() << '\n';
      }
    }
    for (const auto& [layer, nodes] : nodes_) {
      for (const auto& node : nodes) {
        auto point = node->getPoint();
        output << "P " << layer->getRoutingLevel() << " " << point.x() << " " << point.y()
               << " " << flags.count(node.get()) << '\n';
      }
    }
    if (!output) throw std::runtime_error("incidence export failed");
  }
"""
patched=target/'ir_network.cpp'
patched.write_text(text.replace(marker,instrument+marker))
commands=json.loads((build/'compile_commands.json').read_text())
row=next(r for r in commands if r['file']==str(original))
args=shlex.split(row['command'])
args[args.index('-o')+1]=str(target/'ir_network.cpp.o')
args[args.index(str(original))]=str(patched)
subprocess.run(args+['-I'+str(original.parent)],cwd=target,check=True)
archive=build/'src/psm/src/psm.a'
copy=target/archive.name
shutil.copyfile(archive,copy)
subprocess.run(['gcc-ar','r',copy,'ir_network.cpp.o'],cwd=target,check=True)
link_root=build/'src'
link=shlex.split((link_root/'CMakeFiles/openroad.dir/link.txt').read_text())
out=link.index('-o')+1
for i,a in enumerate(link):
    if i==out: link[i]=str(target/'openroad')
    elif a=='-flto=auto': link[i]='-flto=12'
    elif a.endswith(('.a','.o')) and not a.startswith('/'):
        abs_path=link_root/a
        link[i]=str(copy if abs_path.resolve()==archive.resolve() else abs_path.resolve())
subprocess.run(link,cwd=target,check=True)
