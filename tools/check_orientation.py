"""Proofs against the same BSP entities, NAV and script staged in the VPK."""
import argparse
import json
import math
from pathlib import Path
import pickle
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xdu import action_check as ac,orientation as place,signchart,mission_focus,scenario,direct
from xdu import chapters,room_finds,side_visits


def reach(c,origin,row):
    """Find an accessible 32x72 HU standing position with an unobstructed
    USE ray. The support is already present in the compiled collision hull."""
    item,=row['items']
    x,y,h=row['pos']
    ent=[e for e in c.ents if math.dist(e['p'],(x,y,h))<23 and
         (e['classname']=='weapon_'+item+'_spawn' or
         (e['classname']=='weapon_melee_spawn' and e.get('melee_weapon')==item))]
    assert len(ent)==1,(c.n,item,'pickup count',len(ent),(x,y,h))
    e=ent[0]
    assert e.get('count')=='1' and '2'==e['spawnflags'],(c.n,item,e.get('count'),e['spawnflags'])
    x,y,z=e['p']
    passes=0
    for r in (46,55,62,36,66,40,31,25):
        for a in range(0,360,10):
            dx,dy=math.cos(math.radians(a)),math.sin(math.radians(a))
            p=(x+dx*r,y+dy*r,h-18)
            i,d,q=c.snap(p)
            if d>44 or not h-60<=q[2]<=h+1 or math.dist(q[:2],p[:2])>4 or h-q[2]>61:continue
            eye=(q[0],q[1],q[2]+64)
            if math.dist(eye,e['p'])>80 or not c.visible(q,(x,y,z+2)):continue
            try:
                trip=c.length(origin,q),c.length(q,origin)
            except ValueError:continue
            passes+=1
            if passes>=2:return [list(map(round,q)),max(trip)]
    raise ValueError((c.n,'no usable pickup',item,e['p'],passes))


def audit(n,c,s):
    from xdu import map_help
    assert c.n==s.chapter
    assert c.one('xd_map_help')['OverlayName1']==map_help.KEY
    labels=s.chart['labels']
    assert set(labels)==set(signchart.LANDMARKS[n]),(n,'missing label',labels)
    l,b,r,t=s.chart['rect']
    x,y=s.chart['origin']
    scale=s.chart['scale']
    pad=1e9
    for a,u,z,A,V,*_ in c.rects:
        pad=min(pad,x+a*scale-l,r-x-A*scale,y-V*scale-b,t-y+u*scale)
    assert pad>=32,(n,'clipped chart',pad)
    assert len(s.chart['goals'])==1+sum(v['act'] in scenario.REQUIRED for v in s.tasks)+(n==15)
    for i,label in enumerate(s.location[0]):
        for player in range(4):c.one(f'xd_here{player}_{i}')
    if n==14:assert place.at(*s.location,next(t['pos'] for t in s.tasks if t['act']=='room'))=='海棠18　7F·707'
    for key,caption in mission_focus.OBJECTIVES.items():
        if key[0]==n:
            hint=c.one('xd_objective_'+key[1])
            assert hint['hint_caption']==caption+map_help.SUFFIX==hint['hint_activator_caption']
            assert hint['hint_forcecaption']=='1' and int(hint['hint_timeout'])>=8
            assert c.one(hint['hint_target'])['spawnflags']=='1'
    for v in c.ents:
        if v['classname']=='env_instructor_hint':
            if v.get('targetname','').startswith(('xd_cue_','xd_objective_','xd_escape_hint')):
                assert map_help.SUFFIX in v['hint_caption'],v['hint_caption']
            assert not set('?�？')&set(v['hint_caption']),(n,v['hint_caption'])
    assert all(e.get('targetname') not in ('xd_release','xd_cue_defend') for e in c.ents)
    assert not any(tag in c.script for tag in ('Emergency(', 'backupDuration','xd_release'))
    required={1:['switch','switch'],4:['alarm'],5:['lock'],9:['timer','confirm','escape'],
              11:['aid','triage'],14:['parcel','room']}
    assert [t['act'] for t in s.tasks if t['act'] in scenario.REQUIRED]==required.get(n,[]),n
    if n==5:
        lock=c.one('xd_lock')
        assert lock['classname']=='func_breakable' and int(lock['health'])>0
        assert c.one(lock['damagefilter'])['filterteam']=='2'
    if n==11: assert c.one('xd_aidbox')['Solidity']=='1'
    prizes=getattr(s,'room_finds',{})
    assert len(prizes)==sum(len(room_finds._DESKS.get(k,())) for k in s.ch.sectors)
    assert len(s.vehicle_finds)=={4:3,9:2,11:2}.get(n,0)
    assert len(s.side_visits)==sum(len(side_visits.SITES.get(k,())) for k in s.ch.sectors)
    guests=[]
    for near,rad,at,tag in s.side_visits:
        assert math.dist(near,at)>rad+210,(n,tag,'spawn too close')
        guest=c.one(tag)
        assert guest['classname']=='info_zombie_spawn' and guest['AttackOnSpawn']=='0'
        assert math.dist(guest['p'],at)<10
        for p in (near,at):
            assert c.snap(p)[1]<12 and not c.blocked(p),(n,'door site',tag,p)
        assert not ac.line_clear(c.world,(*near[:2],near[2]+64),(*at[:2],at[2]+41),c.bevels)
        guests.append([c.length(near,at),c.length(at,near)])
    finds=[]
    hidden=[q for q in s.stores if q.get('discovery')]
    assert len(hidden)==len(prizes)+len(s.vehicle_finds)
    for q in hidden:
        closest=min(s.course,key=lambda p:math.dist(q['pos'],p))
        finds.append((q['kind'],q['items'][0],*reach(c,closest,q)))
    alarms=sum(e['classname']=='prop_car_alarm' for e in c.ents)
    assert alarms==len(s.alarm_slots)
    count=sum(p.get('kind')=='car' for p in s.props)
    detour=sum(math.dist(a[:2],b[:2]) for a,b,k in s.shuts)
    return dict(chapter=n,name=s.ch.title,labels=labels,edge=round(pad,2),areas=len(c.rects),
                spots=len(s.lanes),guests=guests,finds=finds,shutters=round(detour),
                parked=count,alarm=alarms,marks=len(s.trail),**direct.audit(s.course))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--build',type=Path,default=ROOT/'build')
    ap.add_argument('--only',type=int,nargs='+')
    args=ap.parse_args()
    ac.MAPS=args.build/'trial94'
    ac.SCRIPTS=args.build/'addon/scripts/vscripts'
    rows=[]
    for k in args.only or chapters.IDS:
        s=pickle.loads((ac.MAPS/f'xd_signal{k}.pkl').read_bytes())
        c=ac.Cut(k)
        row=audit(k,c,s)
        rows.append(row)
        print(k,row['name'],row['edge'],len(row['finds']),'items',len(row['guests']),'optional encounters')
    if args.only:return
    assert sum(len(r['finds']) for r in rows)==17
    assert sum(len(r['guests']) for r in rows)==3
    report=args.build/'reports/orientation.json'
    report.parent.mkdir(exist_ok=True,parents=True)
    report.write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
    print({k:sum(r[k] for r in rows) for k in ('areas','spots','parked','alarm','length_hu','repeated_hu','marks','shutters')})
    print('Labels',sum(len(r['labels'])for r in rows),'edge margin',min(r['edge'] for r in rows))


if __name__=='__main__':main()
