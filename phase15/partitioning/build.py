"""Extract the FPGA entry point of upstream FPGAPart without the OpenDB frontend."""
from pathlib import Path
import re,sys,shutil,subprocess as sp
P=Path(__file__).resolve().parent;src=Path(sys.argv[1]).resolve()/'FPGAPart/src';dep=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve();out.mkdir(exist_ok=True,parents=True)
for f in src.iterdir():
    if f.suffix in ('.h','.cpp') and f.stem not in ('PartitionMgr','MakePartitionMgr'):shutil.copy(f,out)
stage=out/'TritonPart.cpp';s=stage.read_text();s=s[:s.index('void TritonPart::PartitionHypergraph')]+s[s.index('void TritonPart::MultiLevelPartition()'):s.index('void TritonPart::informFiles')]+'\n}\n'
s=s.replace('int num_threads = std::thread::hardware_concurrency();','int num_threads = 1;')
mark='  // Step 1 : create all the coarsening'
assert mark in s
s=s.replace(mark,'''  // VPR 9 contract capacities are integer CLB and pad group counts.
  for (auto& row : upper_block_balance) for (auto& x : row) x=std::ceil(x);
  for (auto& row : lower_block_balance) for (auto& x : row) x=std::floor(x);
'''+mark)
for f,data in [(stage,s),(out/'TritonPart.h',(out/'TritonPart.h').read_text())]:
    f.write_text('namespace sta {class dbSta;} namespace ord {class dbNetwork;} namespace odb {class dbDatabase;class dbBlock;class dbInst;}\n'+re.sub(r'^#include "(?:sta|db_sta|odb)/.*?$','',data,flags=re.M))
(out/'utl').mkdir(exist_ok=True);shutil.copy(P/'Logger.h',out/'utl');shutil.copy(P/'main.cpp',out)
(out/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.18)\nproject(port CXX)\nset(CMAKE_CXX_STANDARD 17)\nfind_package(ortools CONFIG REQUIRED)\nfile(GLOB sources *.cpp)\nadd_executable(fpga-part ${sources})\ntarget_include_directories(fpga-part PRIVATE .)\ntarget_link_libraries(fpga-part PRIVATE ortools::ortools)\n')
sp.run(['cmake','-S',out,'-B',out/'build','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_PREFIX_PATH='+str(dep)],check=True)
sp.run(['cmake','--build',out/'build','-j','8'],check=True)
