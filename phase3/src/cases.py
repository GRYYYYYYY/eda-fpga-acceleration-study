"""Small witnesses. DBU are arbitrary. All polygons are specified by integer rectangles."""
from pathlib import Path
import json,sys

def spec(name,boxes,steps,window,cut=None,masters=None,instances=None):
    def group(bs,layer):
        return {key:[layer,box] for key,box in bs.items()}
    return dict(name=name,routes={**group(boxes,'met1'),**group(cut or {},'mcon')},masters=masters or {},
                instances=instances or {},steps=steps,probe=window)
def op(key,box=None,layer='met1'):return ['route',key,'',[layer,box] if box else None]
rails={'lower':[0,0,12000,240],'upper':[0,320,12000,560]}
block=[6000,250,6090,310]
ring={'bottom':[0,0,1800,160],'left':[0,160,160,240],'top':[0,240,1800,400],'right':[1640,160,1800,240]}
cases=[
 spec('01-long-partial',{**rails,'far':[10800,240,11200,320]},[[op('mid',[1800,240,1840,320])]], [1650,-20,1990,570]),
 spec('02-blocker-disappears',{**rails,'block':block},[[op('block')]], [5750,220,5970,345]),
 spec('03-blocker-appears',rails,[[op('block',block)]],[5750,220,5970,345]),
 spec('04-remote-bridge',rails,[[op('bridge',[11850,220,11900,340])]], [0,200,400,360]),
 spec('05-split-narrow-neck',{**rails,'bridge':[4000,235,4040,325]},[[op('bridge')]], [3840,210,4180,370]),
 spec('06-partial-to-complete',{**rails,'cover':[6100,240,12000,320]},[[op('cover')]], [6050,220,6200,340]),
 spec('07-hole-opens',ring,[[op('right')]], [1590,120,1850,1010]),
 spec('08-shared-master',{'r0':[0,210,800,400],'r1':[5000,-400,5800,-210],'r2':[10000,210,10800,400]},
      [[['master','cell','p',['met1',[0,0,800,100]]]]],[0,-30,820,430],
      masters={'cell':{'p':['met1',[0,0,800,160]]}},instances={'a':['cell',0,0,0],'b':['cell',4,5000,0],'c':['cell',0,10000,0]}),
 spec('09-diagonal',{'a':[0,0,300,300],'b':[420,420,720,720]},[[op('b',[385,385,685,685])]], [290,290,310,310]),
 spec('10-via-enclosure',{'plate':[0,0,600,600]},[[op('cut',[550,260,620,340],'mcon')]], [535,200,650,380],cut={'cut':[520,260,590,340]}),
 spec('11-intermediate-valid',{'a':[0,0,400,200]},[[op('b',[0,400,400,600])],[op('b',[0,285,400,485])]], [-10,215,410,390]),
 spec('12-rollback-expanded',rails,[[op('bridge',[4000,200,4050,360])],[op('extra',[8000,200,8050,360]),op('bridge')]], [3880,200,4200,380]),
 spec('13-truncated-chain',{**{f'l{i}':[1000*i,0,1000*i+1000,200] for i in range(9)},
                            **{f'u{i}':[1000*i,280,1000*i+1000,480] for i in range(9)}},
      [[op('join',[4400,190,4440,300])]], [4200,170,4550,330]),
 spec('14-diagonal-L1',{'a':[0,0,300,300],'b':[390,390,690,690]},[[op('b',[360,360,660,660])]], [290,290,310,310])]
if __name__=='__main__':
    with Path(sys.argv[1]).open('x') as f: json.dump(cases,f,indent=1)
