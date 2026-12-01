"""Build a separate OpenROAD executable from the original read-only object files."""
import json,os,pathlib,shlex,shutil,subprocess,sys
P=pathlib.Path
src=P(os.environ['OR_SRC'])
build=src/'build-cpu-20260909'
target=P(sys.argv[1]).resolve()
target.mkdir()
original=src/'src/rcx/src/gs.cpp'
text=original.read_text()
marker='  seqcol = GS_NONE;\n\n  // take care of start'
assert text.count(marker)==1
# Record entire first input word and offset, independent of the oracle's answer.
instrument=r'''
  static FILE* trace = std::getenv("RC_TRACE") ? std::fopen(std::getenv("RC_TRACE"), "wb") : nullptr;
  static bool fast = std::getenv("RC_FAST") != nullptr;
  static uint64_t calls = 0;
  if (trace && calls++ % 32 == 0) {
    uint64_t record[2] = {pl->lword, static_cast<uint64_t>(str)};
    if (std::fwrite(record, sizeof(record), 1, trace) != 1) std::abort();
  }
  if (fast) {
    const uint64_t word = pl->lword;
    const bool color = (word & middle_[str]) != 0;
    const uint64_t transitions = (color ? ~word : word) & start_[str];
    if (transitions) {
      seqcol = color ? GS_BLACK : GS_WHITE;
      epix = sto * PIXMAPGRID + __builtin_clzll(transitions) - 1;
      return true;
    }
  }
'''
patched=target/'gs.cpp'
patched.write_text(text.replace(marker,instrument+marker))
commands=json.loads((build/'compile_commands.json').read_text())
row=next(r for r in commands if r['file']==str(original))
args=shlex.split(row['command'])
args[args.index('-o')+1]=str(target/'gs.cpp.o')
args[args.index(str(original))]=str(patched)
subprocess.run(args+['-I'+str(original.parent)],cwd=target,check=True)
archive=build/'src/rcx/src/librcx_lib.a'
copy=target/archive.name
shutil.copyfile(archive,copy)
subprocess.run(['gcc-ar','r',copy,'gs.cpp.o'],cwd=target,check=True)
link_root=build/'src'
link=shlex.split((link_root/'CMakeFiles/openroad.dir/link.txt').read_text())
out=link.index('-o')+1
for i,a in enumerate(link):
    if i==out: link[i]=str(target/'openroad')
    elif a=='-flto=auto': link[i]='-flto=12'
    elif a.endswith(('.a','.o')) and not a.startswith('/'):
        abs_path=link_root/a
        link[i]=str(copy if abs_path==archive else abs_path.resolve())
subprocess.run(link,cwd=target,check=True)
