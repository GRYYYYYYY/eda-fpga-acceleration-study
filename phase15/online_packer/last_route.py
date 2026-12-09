"""Reuse only a freshly validated last-molecule route on the shadow PB itself."""
from pathlib import Path
import json,subprocess,os,sys,difflib
def build(parent,forward,out):
    out.mkdir(exist_ok=True,parents=True);name='cluster_legalizer.cpp';base=(forward/name).read_text()
    mark='            if(ok){\n                t_mode_selection_status status;'
    assert base.count(mark)==1
    s=base.replace(mark,'''            bool complete=false;
            if(ok && std::getenv("P15_LAST_ROUTE") && cluster_legalization_strategy_==ClusterLegalizationStrategy::FULL
               && scratch.router_data->saved_lb_nets){
                auto trees=p15::survivors(scratch.router_data,scratch.router_data->saved_lb_nets);
                complete=!trees.empty() && trees.size()==scratch.router_data->saved_lb_nets->size()
                    && std::all_of(trees.begin(),trees.end(),[](const t_lb_trace* root){return root!=nullptr;});
                if(complete)p15::profile.scope=3;
            }
            if(ok && !complete){
                t_mode_selection_status status;''')
    (out/name).write_text(s);(out/'last.patch').write_text(''.join(difflib.unified_diff(base.splitlines(True),s.splitlines(True),'phase15/'+name,'last/'+name)))
    meta=json.loads((parent/'build.json').read_bytes());link=meta['link'][:];link[link.index('-o')+1]=str(out/'vpr')
    for f in (name,'cluster_router.cpp','net_cost_handler.cpp'):
        link[link.index(str(parent/f)+'.o')]=str((out if f==name else forward)/f)+'.o'
    args=meta['compile'][:-3]+[str(out/name),'-o',str(out/name)+'.o'];args[1]='-I'+str(forward/'include')
    subprocess.run(args,check=True);subprocess.run(link,cwd=Path(os.environ.get('P14_BUILD','/tmp/phase9-native-vpr.WG8xVScv'))/'build/vpr',check=True)
if __name__=='__main__':build(*map(lambda a:Path(a).resolve(),sys.argv[1:]))

