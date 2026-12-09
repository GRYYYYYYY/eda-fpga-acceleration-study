"""Exercise real native no-path returns and undo an already-swapped shadow publication."""
import sys,subprocess,os,json,concurrent.futures,difflib
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'source'))
from work import *
def replace(s,old,new):
    assert s.count(old)==1;return s.replace(old,new)
def main(parent,audit,dest,target):
    dest.mkdir(parents=True,exist_ok=True);target.mkdir(parents=True,exist_ok=True)
    meta=json.loads((parent/'build.json').read_bytes());link=meta['link'][:]
    old=(audit/'cluster_legalizer.cpp').read_text()
    l=replace(old,'if(!fault.empty())ok=false;','if(!fault.empty() && fault!="no_path" && fault!="swapped")ok=false;')
    l=replace(l,'if(ok){\n                t_mode_selection_status status;', '''if(ok){
                if(fault=="no_path")setenv("P15_DENY_OPINS","1",1);
                t_mode_selection_status status;''')
    l=replace(l,'            obs.route=p12::ns(t);','''            if(fault=="no_path" && getenv("P15_DENY_OPINS")){
                unsetenv("P15_DENY_OPINS");if(ok)std::abort();
                static std::ofstream events("no_path.tsv");events<<m.serial+1<<std::endl;
            }
            obs.route=p12::ns(t);''')
    l=replace(l,'                std::swap(cluster,scratch);','''                std::swap(cluster,scratch);
                if(fault=="swapped"){
                    static std::ofstream events("swapped.tsv");events<<m.serial+1<<std::endl;
                    std::swap(cluster,scratch);
                    std::swap(cluster.pb->name,scratch.pb->name);
                    std::swap(cluster.pb->pb_stats,scratch.pb->pb_stats);
                    std::swap(a->lookahead_output_pins_used,b->lookahead_output_pins_used);
                    std::swap(a->lookahead_input_pins_used,b->lookahead_input_pins_used);
                    std::swap(a->output_pins_used,b->output_pins_used);
                    std::swap(a->input_pins_used,b->input_pins_used);
                    ok=false;
                }''')
    router=(audit/'cluster_router.cpp').read_text()
    r=replace(router,'if (exp_inode != lb_net->terminals[itarget] && !(remote && p14::blocked(router_data,exp_inode))) {','''auto* trial_pin=(*router_data->lb_type_graph)[exp_inode].pb_graph_pin;
                bool denied=remote && trial_pin && trial_pin->parent_node->is_root() && trial_pin->port->type==OUT_PORT && getenv("P15_DENY_OPINS");
                if (exp_inode != lb_net->terminals[itarget] && !denied && !(remote && p14::blocked(router_data,exp_inode))) {''')
    jobs=[];patch=''
    for name,s,original in [('cluster_legalizer.cpp',l,old),('cluster_router.cpp',r,router)]:
        path=dest/name;path.write_text(s);obj=str(path)+'.o'
        args=meta['compile'][:-3]+[str(path),'-o',obj];args[1]='-I'+str(audit/'include');jobs.append(args)
        link[link.index(str(parent/name)+'.o')]=obj
        patch+=''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),'audit/'+name,'atomic/'+name))
    (target/'atomic.patch').write_text(patch);link[link.index('-o')+1]=str(dest/'vpr')
    link[link.index(str(parent/'net_cost_handler.cpp.o'))]=str(audit/'net_cost_handler.cpp.o')
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for rc in pool.map(subprocess.call,jobs):assert not rc
    subprocess.run(link,cwd=native.BUILD/'build/vpr',check=True)
    native.OUT=target;g='frac-sparse';c='C880';s=1
    import join
    join.checker.bench=bench;join.CACHE=RR
    result={}
    for fault in ('swapped','no_path'):
        rec=run(c,s,g,fault,'full',ROOT/'phase12/experiments/C880-1.xml',dest/'vpr',env={'P15_FAULT':fault,'P14_AUDIT':'1'})
        d=folder(c,s,g,fault);assert rec['route'],d
        events=read(d/(fault+'.tsv.gz')).decode().splitlines()
        rows=[line.split('\t') for line in read(d/'fingerprints.tsv.gz').decode().splitlines()]
        assert events and set(events)<=set(row[0] for row in rows) and all(a==b for _,_,a,b in rows)
        phys=join.group((g,[(d,rec)]))[d.name];assert 'error' not in phys
        result[fault]=dict(events=len(events),rollbacks=len(rows),physical=phys,fingerprints=rec['files']['fingerprints.tsv'],outputs={n:h for n,h in rec['files'].items() if n.endswith(('.place','.net','.route','.post_routing'))})
    dump(target/'verified.json',result);print({f:(v['events'],v['rollbacks']) for f,v in result.items()})
if __name__=='__main__':main(*(Path(a).resolve() for a in sys.argv[1:]))

