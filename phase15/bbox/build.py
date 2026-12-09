"""Build the per-move equivalence check on top of the pinned Phase 14 placer."""
import json,os,sys,subprocess
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def source(parent):
    s=(parent/'net_cost_handler.cpp').read_text()
    s='#include <fstream>\n'+s
    mark='    set_bb_delta_cost_(bb_delta_c);'
    assert s.count(mark)==1
    s=s.replace(mark,(P/'bbox/diagnose.inc').read_text()+'\n'+mark)
    marker='    update_bb_pin_sink_count(pin_old_loc,'
    assert s.count(marker)==1
    return s.replace(marker,'''    // The full per-layer model projects the driver onto every layer.
    if (is_output_pin && !std::getenv("P15_ORIGINAL_BB")) {
        get_layer_bb_from_scratch_(net_id, bb_edge_new, bb_coord_new, bb_pin_sink_count_new);
        bb_update_status_[net_id] = NetUpdateState::GOT_FROM_SCRATCH;
        return;
    }
'''+marker)
if __name__=='__main__':
    base=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);s=source(base);p=out/'net_cost_handler.cpp';p.write_text(s)
    meta=json.loads((base/'build.json').read_bytes());o=str(p)+'.o';subprocess.run(meta['compile'][:-3]+[str(p),'-o',o],check=True)
    link=meta['link'];link[link.index(str(base/'net_cost_handler.cpp.o'))]=o;link[link.index('-o')+1]=str(out/'vpr')
    subprocess.run(link,cwd=Path(os.environ.get('P14_BUILD','/tmp/phase9-native-vpr.WG8xVScv'))/'build/vpr',check=True)
