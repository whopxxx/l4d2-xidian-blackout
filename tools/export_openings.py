"""Write a per-chapter doorway index from the final release build."""
import json
from pathlib import Path
import os, sys, pickle
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))

def export():
    from xdu import release,chapters
    os.chdir(ROOT)
    info=json.loads(Path('build/release120/verification.json').read_text('utf8'))
    data=dict(version=info['version'],sha256=info['sha256'],
              units='各章局部 HU，坐标为开口中心与脚下地面',chapters=[])
    total=0
    for n in chapters.IDS:
        s=pickle.loads((release.TRIALS/f'xd_signal{n}.pkl').read_bytes())
        leaves={q[0]:q for q in s.campus_doors}
        entities={e.get('targetname'):e for e in s.entities if e.get('classname')=='prop_door_rotating'}
        entries=[]
        for k,(building,x,y,z),role,kind,route,vertical,cut in s.portal_results:
            row=dict(id=k,building=building,location=[x,y,z],
                     type={'swing':'活动平开','slide':'移门固定敞开','shutter':'封闭'}[kind],
                     role=role,on_route=bool(route),across='Y' if vertical else 'X',leaves=[])
            if kind!='shutter':
                left,right,_,_,_,l,r,h=cut
                row.update(rough_width=right-left,frame_clearance=r-l,height=h)
            for ext in 'ab':
                if k+ext not in leaves:continue
                name,X,Y,Z,yaw,op,w,h,style,opened=leaves[k+ext]
                e=entities[name]
                row['leaves'].append(dict(entity=name,model=e['model'],skin=e.get('skin',0),
                     hinge=[X,Y,Z],yaw=yaw,open_direction=op,width=w,height=h,initial='开' if opened else '关'))
            assert bool(row['leaves'])==(kind=='swing')
            entries.append(row)
        assert sum(len(i['leaves']) for i in entries)==len(leaves)
        data['chapters'].append(dict(chapter=s.ch.number,map=s.ch.name,title=s.ch.title,entries=entries))
        total+=len(leaves)
    out=ROOT/'docs/门洞与通行.json'
    out.write_text(json.dumps(data,indent=1,ensure_ascii=False,default=lambda v:v.item())+'\n','utf8')
    print(out,sum(len(c['entries']) for c in data['chapters']),total)

if __name__=='__main__':
    export()
