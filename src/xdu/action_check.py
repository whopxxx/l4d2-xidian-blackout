"""Low-load, read-only interaction tests for the compiled campaign.

Run python -B src/xdu/action_check.py. Reads the BSP, NAV and staged NUT
files directly. Does not open a game process, use Python pickles or rebuild.
The parsers intentionally target quickbsp and this campaign's NAV layout.
"""
import heapq
import json
import math
import re
import struct
import sys
import time
from pathlib import Path

if not __package__:sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from xdu import chapters

ROOT = Path(__file__).resolve().parents[2] / 'build'
MAPS = ROOT / 'trial94'
SCRIPTS = ROOT / 'addon' / 'scripts' / 'vscripts'
STOPS = (6,154,310,466,622,778,934)
FLOORS = range(1,8)


def vec(s):
    return tuple(map(float, s.replace(',', ' ').split()))


def lump(data,i):
    _,start,size,_ = struct.unpack_from('<4I',data,8+16*i)
    return data[start:start+size]


def intersects(a,b):
    return a[3]>b[0] and a[0]<b[3] and a[4]>b[1] and a[1]<b[4] and a[5]>b[2] and a[2]<b[5]


def offset(b,x,y,z):
    return b[0]+x,b[1]+y,b[2]+z,b[3]+x,b[4]+y,b[5]+z


def stand(p):
    x,y,z=p
    return x-16,y-16,z+.05,x+16,y+16,z+72


def line_clear(walls,p,q,planes=None):
    # Clip against the six axial bounds first, then the extra bevels of
    # rotated brushwork. A truck next to can 10 has an oblique corner.
    for b in walls:
        start,end=0.,1.
        for i in range(3):
            d=q[i]-p[i]
            if abs(d)<.0001:
                if not b[i]<p[i]<b[i+3]:break
            else:
                a=(b[i]-p[i])/d
                c=(b[i+3]-p[i])/d
                start=max(start,min(a,c))
                end=min(end,max(a,c))
                if start>=end:break
        else:
            for nx,ny,nz,w in (planes or {}).get(id(b),()):
                a=p[0]*nx+p[1]*ny+p[2]*nz-w
                d=q[0]*nx+q[1]*ny+q[2]*nz-w-a
                if d>0:end=min(end,-a/d)
                elif d<0:start=max(start,-a/d)
                elif a>=0:break
                if start>=end:break
            else:return False
    return True


def has(e,event,target,action,param=''):
    return any(k==event and v[:3]==(target,action,param) for k,v in e['io'])


class Cut:
    def __init__(self,n):
        name='xd_signal'+str(n)
        self.n=n
        blob=(MAPS/(name+'.bsp')).read_bytes()
        assert blob[:8]==b'VBSP\x15\0\0\0'
        script=self.script=(SCRIPTS/('relay_'+name+'.nut')).read_text(encoding='utf8')
        assert script.startswith(f'chapter <- {n}\n')
        self.jobs=[(title,vec(at),act,int(rad),vec(pt) if pt else None) for title,at,act,rad,pt in
            re.findall(r'{title="(.*?)",at=Vector\((.*?)\).*?,act="(.*?)",r=(\d+),.*?,panel=(?:Vector\((.*?)\)|null)}',script)]
        assert self.jobs
        models=len(lump(blob,14))//48
        planes=list(struct.iter_unpack('<4fi',lump(blob,1)))
        sides=list(struct.iter_unpack('<Hhhh',lump(blob,19)))
        brushes=[]
        self.bevels={}
        fluids=set();ladders=set()
        for start,count,contents in struct.iter_unpack('<3i',lump(blob,18)):
            assert contents in (1,32,0x30000008) and count>=6
            if contents==0x30000008:ladders.add(len(brushes))
            if contents==32:fluids.add(len(brushes))
            d=[planes[s[0]][3] for s in sides[start:start+6]]
            brushes.append((-d[0],-d[2],-d[4],d[1],d[3],d[5]))
            if count>6:
                self.bevels[id(brushes[-1])]=[planes[s[0]][:4] for s in sides[start+6:start+count]]
        # quickbsp writes world brushes, then one brush per inline model.
        self.world=brushes[:len(brushes)+1-models]
        self.ents=[]
        self.names={}
        for record in re.findall(r'\{(.*?)\}',lump(blob,0).decode('utf8'),re.S):
            kv=re.findall(r'"([^"]+)" "([^"]*)"',record)
            ent=dict(kv)
            ent['io']=[(k,tuple(v.split('\x1b'))) for k,v in kv if '\x1b' in v]
            name=ent.get('targetname','')
            ent['p']=vec(ent.get('origin','0 0 0'))
            model=ent.get('model','')
            if model.startswith('*'):
                bid=len(self.world)-1+int(model[1:])
                if ent.get('classname')=='func_water_analog':fluids.remove(bid)
                else:assert bid not in fluids
                if ent.get('classname')=='func_simpleladder':
                    ladders.remove(bid)
                    assert ent.get('team')=='0'
                    axis=tuple(abs(float(ent['normal.'+a])) for a in 'xyz')
                    assert axis==((0.,1.,0.) if n==1 else (1.,0.,0.)),(n,axis)
                else:assert bid not in ladders
                ent['bb']=offset(brushes[bid],*ent['p'])
            self.ents.append(ent)
            self.names.setdefault(name,[]).append(ent)
        assert not fluids and not ladders
        assert sum(e['classname']=='func_simpleladder' for e in self.ents)=={1:4,15:8}.get(n,0)
        assert self.one('xd_story')['vscripts']==f'relay_xd_signal{n}.nut'
        assert has(self.one('xd_clock'),'OnTimer','xd_story','RunScriptCode','Step()')
        self.nav((MAPS/f'xd_signal{n}.nav').read_bytes(),len(blob))

    def one(self,name):
        e,=self.names[name]
        return e

    def xyz(self,symbol):
        return vec(re.search('^'+symbol+r' <- Vector\(([^)]+)\)',self.script,re.M)[1])

    def nav(self,data,bsp_size):
        assert struct.unpack_from('<4I',data)==(0xFEEDFACE,16,14,bsp_size)
        pos=34
        self.rects=[]
        self.edges=[]
        self.centres=[]
        self.flags=[]
        for i in range(struct.unpack_from('<I',data,30)[0]):
            idx,base,x,y,z,r,t,h,ne,sw=struct.unpack_from('<II8f',data,pos)
            assert idx==i+1
            self.rects.append((x,y,z-.03125,r,t,h-.03125,ne-.03125,sw-.03125))
            self.centres.append(((x+r)*.5,(y+t)*.5,(z+h)*.5-.03125))
            pos+=40
            links=[]
            for _ in range(4):
                n,=struct.unpack_from('<I',data,pos)
                links.extend(j-1 for j in struct.unpack_from(f'<{n}I',data,pos+4))
                pos+=4+4*n
            self.edges.append(links)
            flags,_,n=struct.unpack_from('<IHI',data,pos+39)
            self.flags.append(flags)
            pos+=53+5*n
        assert len(data)==pos+8

    def snap(self,p):
        u,v,w=p
        best=-1,math.inf,None
        for i,(x,y,z,r,t,h,ne,sw) in enumerate(self.rects):
            if x-u>best[1] or u-r>best[1] or y-v>best[1] or v-t>best[1]:continue
            a=min(r,max(x,u));b=min(t,max(y,v))
            q=a,b,z+(ne-z)*(a-x)/(r-x)+(sw-z)*(b-y)/(t-y)
            d=math.dist(p,q)
            if d<best[1]:best=i,d,q
            if not d:return best
        return best

    def length(self,p,q):
        start,_,p=self.snap(p)
        stop,_,q=self.snap(q)
        costs={start:0}
        prev={}
        todo=[(0,start)]
        while todo:
            cost,i=heapq.heappop(todo)
            if i==stop:break
            if cost>costs[i]:continue
            for j in self.edges[i]:
                n=cost+math.dist(self.centres[i],self.centres[j])
                if n<costs.get(j,math.inf):
                    costs[j]=n
                    prev[j]=i
                    heapq.heappush(todo,(n,j))
        else:raise ValueError(('no NAV path',self.n,p,q))
        pts=[q]
        i=stop
        while i!=start:
            j=prev[i]
            a,b=self.rects[i],self.rects[j]
            x,y=(.5*(max(a[k],b[k])+min(a[k+3],b[k+3])) for k in (0,1))
            z=a[2]+(x-a[0])*(a[6]-a[2])/(a[3]-a[0])+(y-a[1])*(a[7]-a[2])/(a[4]-a[1])
            pts.append((x,y,z))
            i=j
        pts.append(p)
        return round(sum(math.dist(a,b) for a,b in zip(pts,pts[1:])))

    def local(self,p,r=100):
        x,y,z=p
        area=x-r,y-r,z-110,x+r,y+r,z+110
        return [b for b in self.world if intersects(b,area)]

    def blocked(self,p):
        hull=stand(p)
        for b in self.local(p):
            if not intersects(hull,b):continue
            for nx,ny,nz,d in self.bevels.get(id(b),()):
                nearest=nx*hull[3 if nx<0 else 0]+ny*hull[4 if ny<0 else 1]+nz*hull[5 if nz<0 else 2]
                if nearest>=d:break
            else:return True
        return False

    def visible(self,p,at,*,nav=True):
        if nav and self.snap(p)[1]>4:return False
        walls=self.local(p)
        eye=p[0],p[1],p[2]+64
        return not self.blocked(p) and line_clear(walls,eye,at,self.bevels)


def test_ambient(c):
    """Compiled geometry and input traces for the two non-gating encounters."""
    if c.n==4:
        btn=c.one('xd_street_reset')
        assert btn['classname']=='func_button' and int(btn['spawnflags'])&1024
        assert has(btn,'OnPressed','xd_story','RunScriptCode','QuietStreet()')
        chaser=c.one('xd_street_chaser')
        assert chaser['population']=='default' and chaser['AttackOnSpawn']=='1'
        assert len(c.names['xd_street_loop'])==2
        assert all(o['message']=='Objects.emergency_alarm_loop' for o in c.names['xd_street_loop'])
        p=c.xyz('streetPanel')
        assert math.dist(btn['p'],p)<6
        approach=(-4834,3278,0)
        exit=(-7298,3663,6)
        spots=[(p[0]+a,p[1]+d,0) for a in (-14,0,14) for d in (38,52)]
        aim=p
    else:
        origin=c.xyz('readingGuest')
        guest=c.one('xd_reading_guest')
        assert guest['classname']=='info_zombie_spawn' and guest['population']=='witch'
        assert guest['p']==origin
        assert c.snap(origin)[1]<10 and not c.blocked(origin)
        box=c.one('xd_reading_optics')
        assert box['classname']=='upgrade_laser_sight'
        aim=box['p']
        approach=(-971,2288,6)
        exit=(-1372,1612,6)
        # Both ends of the ground-floor stacks stay open. Walk in from
        # the gallery and out through the service aisle against the windows.
        spots=[(aim[0]+a,aim[1]+b,6) for a in (50,64) for b in (-12,0,12)]
        assert math.dist(origin,aim)>300
    for p in spots:
        assert c.visible(p,aim),(c.n,p,aim,c.snap(p),c.blocked(p))
        assert math.dist((p[0],p[1],p[2]+64),aim)<78
    offset=c.xyz("siteOffset" if c.n==4 else "patrolOffset")
    approach,exit=[tuple(a+b for a,b in zip(p,offset)) for p in (approach,exit)]
    first,second=c.length(approach,spots[1]),c.length(spots[1],exit)
    assert first<2100 and second<2100,(c.n,first,second)
    print('optional',c.n,'use points',len(spots),'approach/exit HU',first,second)


def verify_jobs(c):
    prev=c.xyz('departure')
    panels=0
    for i,(_,p,act,r,button) in enumerate(c.jobs):
        x,y,z=p
        if button:
            e=c.one('xd_call'+str(i))
            assert e['classname']=='func_button' and int(e['spawnflags'])&1024
            assert has(e,'OnPressed','xd_story','RunScriptCode',f'Press({i})')
            assert 'function Press(i)' in c.script
            assert all(e['bb'][k]<=button[k]<=e['bb'][k+3] for k in range(3))
            d=math.dist((x,y,z+64),button)
            assert d<64 and c.snap(p)[1]==0 and c.visible(p,button),(c.n,i,p)
            print(f'  {e["targetname"]}: stand {p}, eye to front {d:.1f} HU')
            panels+=1
            here=p
        else:
            # Large automatic triggers often sit on a broad bend or path.
            # Accept only positions satisfying the actual test in Step.
            for dx,dy in ((0,0),(-40,0),(40,0),(0,40),(0,-40),
                          (88,88),(-88,88),(88,-88),(-88,-88)):
                _,_,here=c.snap((x+dx,y+dy,z))
                if math.dist(here[:2],p[:2])>r or abs(here[2]-z)>69:continue
                if r<=186 and not c.visible(here,(x,y,z+55)):continue
                if c.blocked(here):continue
                break
            else:raise AssertionError((c.n,i,act,p))
        c.length(prev,here)
        prev=here
    c.length(prev,c.xyz('exitPoint'))
    return panels


def test_guard(c,f):
    """Only a departure can sample occupancy. No stale contact can move a door."""
    car=c.one(f+'car')
    sensor=c.one(f+'threshold')
    busy=c.one(f+'occupied')
    depart=c.one(f+'depart')
    assert sensor['classname']=='trigger_multiple' and sensor['parentname']==f+'car'
    assert int(sensor['spawnflags'])==1 and not int(sensor['StartDisabled'])
    assert len(sensor['io'])==2
    assert has(sensor,'OnStartTouch',f+'occupied','SetValue','1')
    assert has(sensor,'OnEndTouchAll',f+'occupied','SetValue','0')
    assert busy['classname']=='logic_branch' and int(busy['InitialValue'])==0
    assert has(depart,'OnTrigger',f+'depart','Disable')
    assert has(depart,'OnTrigger',f+'occupied','Test')
    assert not has(depart,'OnTrigger',f+'current','GetValue')
    lift_id=('ne','se','sw','nw').index(f.split('_')[1])
    # Either beam result starts the exact same full-hull check. A blocked
    # sill must never request closure or departure on a blind delay.
    for event in ('OnFalse','OnTrue'):
        assert has(busy,event,'xd_story','RunScriptCode',f'CabinRequest({lift_id})')
    assert len(busy['io'])==2
    for e in c.ents:
        name=e.get('targetname','')
        for _,(dest,action,arg,delay,_) in e['io']:
            if not dest.startswith(f):continue
            if action=='MoveToFloor':assert name==f+'destination_route'
            if action=='Close':assert name==f+'current_route'
            if action=='Open':
                if dest==f+'inner':
                    assert name in [f+'arrive'+str(i) for i in range(1,8)]
                    assert has(e,'OnTrigger',f+'gate'+name[-1],'Open')
                else:assert name==f+'arrive'+dest[-1]
            if dest==f+'shut' and action=='Add':assert name.startswith(f+'gate')
            assert not (dest in (f+'current',f+'destination') and action=='GetValue')
            if dest==f+'occupied' and action=='Test':assert name==f+'depart'
    for i,h in enumerate(STOPS,1):
        ready=c.one(f+'arrive'+str(i))
        assert has(ready,'OnTrigger','xd_story','RunScriptCode',f'CabinArrived({lift_id})')
        assert [float(q[3]) for _,q in ready['io'] if q[:2]==(f+'depart','Enable')]==[1.4]
        beam=offset(sensor['bb'],0,0,h-6)
        x,y,_=car['p']
        l,d,_,r,t,_=car['bb']
        assert l<=beam[0]<beam[3]<=r and d<=beam[1]<beam[4]<=t
        assert not intersects(beam,stand((x,y,h+8)))
        for j,H in enumerate(STOPS,1):
            a=c.names[f+'gate'+str(j)][0]['p'][0]
            assert intersects(beam,stand((a,y,H+8)))==(i==j)


def test_washroom(c,mid,y0,z0):
    """Check the compiled room envelope including the glass, lintels and reveals.

    Measurements are local to the centre line of the common hallway.
    These structural brushes are axial.  An oblique replacement would need a
    different cross-section test rather than silently relying on its bounds.
    """
    from shapely import box,union_all
    walls=[]
    for bb in c.world:
        x,y,z,r,t,h=offset(bb,-mid,-y0,-z0)
        # Measure east/west in the local frame of a person facing south.
        x,y,r,t=-r,-t,-x,-y
        if r<=-180 or x>=180 or y>=1440 or t<=1160 or z>=140 or h<=0:
            continue
        assert id(bb) not in c.bevels, ('nonaxial wet wall',bb)
        walls.append((x,y,z,r,t,h))

    def opening(label,limits,covers,expected=()):
        area=box(*limits)
        voids=area-union_all([box(*rect) for rect in covers])
        diff=voids.symmetric_difference(union_all([box(*rect) for rect in expected]))
        assert diff.area<.01,(label,diff.area,diff.bounds)
    opening('exterior',(-160,0,160,140),
            [(x,z,r,h) for x,y,z,r,t,h in walls if y<1412 and t>1397])
    opening('glass',(-26,41,26,118),
            [(x,z,r,h) for x,y,z,r,t,h in walls if y<1399<t])
    for side in (-1,1):
        opening('WC '+str(side),(1299,0,1396,140),
                [(y,z,t,h) for x,y,z,r,t,h in walls if x<32*side<r],
                [(1311,0,1371,114)])
        opening('side '+str(side),(1169,0,1396,140),
                [(y,z,t,h) for x,y,z,r,t,h in walls if x<161*side<r])
    opening('shower entries',(1162,0,1299,140),
            [(y,z,t,h) for x,y,z,r,t,h in walls if x<65<r],
            [(1169,0,1223,101),(1233,0,1287,101)])
    count=0
    for line in (1196,1260):
        for delta in (-6,0,6):
            for dx in range(118):
                p=(mid-dx,y0-line-delta,z0+2)
                assert not c.blocked(p),('shower entry',p)
                assert c.snap(p)[1]<18,('shower nav',p,c.snap(p))
                count+=1
        centre=(mid,y0-line,z0+2)
        target=(mid-108,y0-line,z0+2)
        _suite_lane(c,centre,target,108,184)
    print('  707 wall sections 7 shower positions',count)


def _suite_lane(c,left,right,span,limit):
    """Prove a straight, bidirectional crossing through the 707 bedroom or shower doorways.

    Long, thin NAV areas also extend down each bedroom towards its balcony.
    Joining their portal midpoints takes a needless zigzag. Instead, intersect
    every seventh-floor area with the actual horizontal line of travel.
    """
    x,y,z=left
    assert right==(x-span,y,z)
    height=c.snap(left)[2][2]
    assert 0<=z-height<=2
    lo=right[0]
    # Swept standing hull, in addition to the offset steering probes below.
    hull=(lo-16,y-16,z+.05,x+16,y+16,z+72)
    assert not any(intersects(hull,b) for b in c.world),('707 bedroom sweep',hull)
    lane=sorted((max(lo,l),min(x,r),i)
                for i,(l,b,h,r,t,H,ne,sw) in enumerate(c.rects)
                if b<y<t and l<x and r>lo and h==H==ne==sw==height)
    assert lane and lane[0][0]==lo and lane[-1][1]==x,('707 lane ends',lane)
    for (_,a,i),(b,_,j) in zip(lane,lane[1:]):
        assert a==b and i in c.edges[j] and j in c.edges[i],('707 NAV portal',i,j,a,b)
    distance=sum(r-l for l,r,_ in lane)
    assert distance==span==math.dist(left,right)<limit,('707 NAV crossing',distance)
    print('  707 direct NAV',distance,'HU across',len(lane),'areas, both directions')


def test_lifts(c):
    room_job=next(t for t in c.jobs if t[2]=="room")
    room=room_job[1]
    a,b,z=room
    assert room_job[3]==78 and (a,b,z)==tuple(v+t for v,t in zip((4198,-2051,934),c.xyz("siteOffset")))
    count=0
    # Walk the transverse doors, not just the longitudinal bedroom lanes.
    # At the centre of the suite (-272), looking either way crosses one
    # clear opening, not the mattress or the wall behind it.
    for center in (a,a-544):
        for dx in (-14,0,14):
            for dy in range(-111,228,3):
                p=(center-dx,b-dy,z+(2 if 140<=dy<=192 else 0))
                assert not c.blocked(p),('707 through-lane',p)
                assert c.snap(p)[1]<16,('707 floor',p,c.snap(p)[1])
                if -86<=dy<=129:
                    assert c.visible(p,(center,b,z+55),nav=False)
                count+=1
        assert c.length((center,b+98,z),(center,b-215,z))<385
    for dx in range(0,545,4):
        for dy in (-10,0,10):
            p=(a-dx,b-dy,z)
            assert not c.blocked(p),('707 side door',p)
            assert c.snap(p)[1]<18,('707 crossing nav',p)
            count+=1
    _suite_lane(c,room,(a-544,b,z),544,660)
    for off in (-136,25,71,118,155):
        p=(a-272,b-off,z+1)
        assert not c.blocked(p) and c.snap(p)[1]<10,('shared hall',off)
    # Walk the axis to the window, then turn through each independent
    # door. Test the whole 32-unit survivor hull with a bit of steering
    # error, the return route, and room to stand clear of a closing leaf.
    mid=a-272
    test_washroom(c,mid,b+1128,z)
    for off in range(144,236,2):
        for dx in (-6,0,6):
            p=(mid-dx,b-off,z+2)
            assert not c.blocked(p),('707 window approach',p)
            assert c.snap(p)[1]<17,('707 passage nav',p,c.snap(p)[1])
            count+=1
    for side,door in ((-1,'xd_wc_left'),(1,'xd_wc_right')):
        e=c.one(door)
        assert e['classname']=='prop_door_rotating' and e['opendir']==('2' if side<0 else '1')
        assert vec(e['angles'])==(0,180,0),('707 WC hinge orientation',door)
        assert math.dist(e['p'],(mid-32*side,b-185,z+2.25))<.1
        for x in range(0,98,2):
            for off in (-6,0,6):
                p=(mid-x*side,b-213-off,z+2)
                assert not c.blocked(p),('707 WC threshold',side,p)
                assert c.snap(p)[1]<17,('707 WC nav',p,c.snap(p)[1])
                count+=1
        end=(mid-97*side,b-246,z+2)
        assert not c.blocked(end),('707 WC turn',end)
        assert math.hypot(abs(end[0]-e['p'][0])-16,end[1]-e['p'][1]+16)>56
        assert c.length((mid,b-102,z+1),end)<310,('707 WC entry',side)
        assert c.length(end,(mid,b-102,z+1))<310,('707 WC exit',side)
    assert c.blocked((mid,b-256,z+2)),'707 missing window collision'
    for dx,dy in ((93,69),(93,133),(93,213),(-93,213)):
        p=(a-272-dx,b-dy,z+2)
        assert not c.blocked(p),('wet room',dx,dy)
        assert c.snap(p)[1]<17,('wet nav',p,c.snap(p))
    x,y,h=c.xyz('toyAt')
    assert (x-a,y-b,h-z)==(78,0,31)
    target=c.one('xd_rescue_roo')['p']
    assert c.visible((a-116,b,z),target,nav=False),'toy not visible across room'
    assert c.visible((a+8,b,z),target)
    assert math.dist((a+8,b,z+64),target)<88
    assert c.visible((a+8,b+21,z),c.one('xd_courier_dose')['p'])
    print('  707 positions',count,'stairs in/out',c.length(c.xyz('departure'),room),
          c.length(room,c.jobs[c.jobs.index(room_job)+1][1]))
    for k in ('nw','sw','ne','se'):
        f='ht18_'+k+'_'
        sign=1 if k.endswith('w') else -1
        def get(key):return c.one(f+key)
        car=get('car')
        x,y,base=car['p']
        assert vec(car['bottom'])==(x,y,10) and vec(car['top'])==(x,y,938)
        assert has(get('init'),'OnMapSpawn',f+'arrive1','Trigger')
        assert has(car,'OnReachedBottom',f+'arrive1','Trigger')
        assert has(car,'OnReachedTop',f+'arrive7','Trigger')
        assert len(get('shut')['io'])==1
        assert get('shut')['max']=='2'
        lift_id=('ne','se','sw','nw').index(k)
        assert has(get('shut'),'OnHitMax','xd_story','RunScriptCode',f'CabinSealed({lift_id})')
        assert has(get('depart'),'OnTrigger',f+'shut','SetValueNoFire','0')
        if f+'threshold' in c.names:test_guard(c,f)
        else:assert has(get('depart'),'OnTrigger',f+'current','GetValue')
        for state in ('destination','current'):
            assert has(get(state),'OnGetValue',f+state+'_route','InValue')
        # Sweep the moving platform and cabin cap through all seven floors.
        cap=get('ceiling')
        assert cap['parentname']==f+'car'
        shaft=(*car['bb'][:3],*car['bb'][3:5],cap['bb'][5]+928)
        assert not any(intersects(shaft,b) for b in c.world),(f,'shaft')
        covers=sorted(c.names[f+'inner'],key=lambda e:e['p'][1])
        assert len(covers)==2
        for j,leaf in enumerate(covers):
            assert leaf['classname']=='func_movelinear' and leaf['parentname']==f+'car'
            assert int(leaf['spawnflags'])&8 and not has(leaf,'OnFullyClosed',f+'shut','Add','1')
            l,d,z,r,t,H=leaf['bb']
            assert (d,t,z,H)==(y-44+44*j,y+44*j,14,113)
            assert min((l-x)*sign,(r-x)*sign)==90 and max((l-x)*sign,(r-x)*sign)==93
            assert float(leaf['movedistance'])==44 and float(leaf['speed'])==50
            assert vec(leaf['movedir'])[1]==(270 if j==0 else 90)
        for extra in ['return0','return1','brow']:
            assert get(extra)['parentname']==f+'car' and int(get(extra)['Solidity'])==1
        panels=[]
        for i,h in enumerate(STOPS,1):
            key=f+'key'+str(i)
            gate=f+'gate'+str(i)
            arrival=f+'arrive'+str(i)
            case='OnCase%02d'%i
            target={1:'bottom',7:'top'}.get(i,f+'stop'+str(i))
            if 1<i<7:
                assert c.one(target)['p']==(x,y,h+4)
                assert has(c.one(target),'OnReachedFloor',arrival,'Trigger')
            assert has(get('current_route'),case,gate,'Close')
            assert has(get('current_route'),case,f+'inner','Close')
            assert has(c.one(arrival),'OnTrigger',f+'inner','Open')
            assert has(get('destination_route'),case,f+'car','MoveToFloor',target)
            assert has(c.one(arrival),'OnTrigger',f+'current','SetValueNoFire',str(i))
            assert has(c.one(arrival),'OnTrigger',gate,'Open')
            assert has(get('depart'),'OnTrigger',key,'Lock')
            keys=sorted(c.names[key],key=lambda e:'parentname' in e)
            outer,inner=keys
            assert inner['parentname']==f+'car'
            for e in keys:
                assert has(e,'OnPressed',f+'destination','SetValueNoFire',str(i))
                assert has(e,'OnPressed',f+'depart','Trigger') and int(e['spawnflags'])==3073
            panels.append(inner)
            q,r,t=outer['p']
            assert t==h+52
            at=(q+2*sign,r,t)
            approach=(q+48*sign,r-sign*30,h)
            assert c.visible(approach,at) and math.dist((*approach[:2],h+64),at)<64
            # Closed leaves cover the gap from the sill up to the lintel.
            leaves=sorted(c.names[gate],key=lambda e:e['p'][1])
            assert len(leaves)==2
            for j,e in enumerate(leaves):
                assert has(e,'OnFullyClosed',f+'shut','Add','1')
                l,d,z,r,t,H=e['bb']
                assert (d,t,z,H)==(y-44+44*j,y+44*j,h,h+99)
                dy=float(e['movedistance'])*(1 if vec(e['movedir'])[1]==90 else -1)
                assert dy==44*(2*j-1)
                sweep=l,min(d,d+dy),z,r,max(t,t+dy),H
                assert not any(intersects(sweep,b) for b in c.world)
                duration=abs(dy)/float(e['speed'])
            # The elevator sill is a step, not a NAV link. Check a centre
            # strip including both thresholds. The two eastern ground-floor
            # landings also cross a short section of the z=0 base.
            for step in range(94,174,2):
                u=x+sign*step
                assert any(b[0]<=u<=b[3] and b[1]<=y<=b[4] and h-8<=b[5]<=h for b in c.world), (k,i,'gap')
            floor=h+8
            # A standing passenger, including 8 HU step up, can cross the sill.
            safe=(min(x,q+sign*48)-16,y-16,h+.1,max(x,q+sign*48)+16,y+16,floor+72)
            assert not any(intersects(safe,b) for b in c.world),(f,i,'entry')
            lobby=q+sign*48,y,h
            assert c.snap(lobby)[1]<2 and c.visible(lobby,(q,y,h+45))
            if i==7:
                print('  lift',k,'7F lobby to 707 and back',c.length(lobby,room),c.length(room,lobby))
            for j in FLOORS:
                unlocked=[float(v[3]) for event,v in c.one(arrival)['io']
                    if event=='OnTrigger' and v[:2]==(f+'key'+str(j),'Unlock')]
                if i==j:assert not unlocked
                else:assert len(unlocked)==1 and unlocked[0]>duration
        # Test all 42 directions on each shaft. Include neighbouring caps
        # in the line test so that the ray cannot activate the wrong one.
        for i,h in enumerate(STOPS,1):
            parts=[offset(e['bb'],0,0,h-6) for e in c.ents
                   if e.get('parentname')==f+'car' and 'bb' in e and e['classname']!='trigger_multiple']
            for j,e in enumerate(panels,1):
                if i==j:continue
                u,v,z=e['p']
                p=u,v-41*sign,h+8
                eye=u,v-41*sign,h+72
                target=u,v-.5*sign,z+h-6
                assert math.dist(eye,target)<64 and c.visible(p,target,nav=False)
                assert line_clear(parts,eye,target) and not any(intersects(stand(p),b) for b in parts)


def test_camera(c):
    relay=c.one('xd_final_cut')
    assert relay['classname']=='logic_relay' and not int(relay['StartDisabled'])
    def io(tag,verb):
        ts=[float(args[3]) for event,args in relay['io'] if event=='OnTrigger'
            and args[0]==tag and args[1]==verb and int(args[4])==1]
        assert len(ts)==1,(tag,verb,ts)
        return ts[0]
    end=0.0
    defeat=float(re.search(r'^failureDuration <- ([\d.]+)',c.script,re.M)[1])
    total=0
    for i in range(3):
        tag='xd_cut'+str(i)
        cam=c.one(tag)
        target=c.one(cam['target_entity'])
        for e in (cam,target):
            assert e['classname']=='point_viewcontrol_multiplayer'
            assert 54<=float(e['fov'])<=91 and all(abs(a)<=360 for a in vec(e['angles']))
        start=io(tag,'Enable')
        assert abs(start-end)<.005 and start<=io(tag,'StartMovement')<start+.1
        end=io(tag,'Disable')
        assert 1.15<end-start<3 and abs(float(cam['interp_time'])+start-end)<.06
        assert math.dist(cam['p'],target['p'])>96
        for frame in range(65):
            eye=tuple(x+(y-x)*frame/64 for x,y in zip(cam['p'],target['p']))
            bounds=tuple(q+r for r in (-14,14) for q in eye)
            assert not any(intersects(bounds,b) for b in c.local(eye)),(i,frame,eye)
            total+=1
    blasts=[io('xd_boom'+str(i),'Explode') for i in range(4)]
    assert all(b-a>.35 for a,b in zip(blasts,blasts[1:]))
    fade=c.one('xd_flare')
    assert fade['classname']=='env_screenoverlay'
    seq=[io('xd_flare','StartOverlays')]+sorted(float(v[3]) for k,v in relay['io']
             if v[:2]==('xd_flare','SwitchOverlay'))
    dark=seq[-1]
    assert len(seq)==8 and blasts[-1]<seq[0]<dark<end<defeat<io('xd_flare','StopOverlays')
    assert 0<float(fade['OverlayTime8'])<5 and all(a<b for a,b in zip(seq,seq[1:]))
    assert 'Say(' not in c.script.split('if(remain<=0){',1)[1].split('return false',1)[0]
    assert '撤离超时' not in c.script and '返回本章安全屋' not in c.script
    print('  3 timeout camera tracks,',total,'clear samples, blackout',dark,'release',end,'defeat after',defeat)


def test_timer(c):
    test_camera(c)
    sequence=[job for job in c.jobs if job[2]!="pass"]
    arm,confirm,escape=(job[1] for job in sequence)
    assert [job[2] for job in sequence]==['timer','confirm','escape']
    south=float(re.search(r'^south <- ([-\d]+)',c.script,re.M)[1])
    limit=float(re.search(r'^timerLength <- ([\d.]+)',c.script,re.M)[1])
    assert limit==150.0,('paper deadline',limit)
    radius=sequence[2][3]
    assert escape[1]+radius<south and -32<=escape[2]<=92
    first=c.length(arm,confirm)
    second=c.length(confirm,escape)
    print('  evacuation',first,second,'HU',limit,'s, required mean',
          round((first+second)/limit,1),'HU/s')
    # Check the middle of the approach, the bend and the outgoing walkway.
    slot=c.xyz("receiptAt")
    assert c.one("xd_packet")["p"]==slot and radius<=220
    assert c.one("xd_packet")["Solidity"]=="1" and c.one("xd_packet")["StartDisabled"]=="1"
    # Approach along asphalt. The last three traces are on the raised
    # sidewalk. Require ground in contact with the soles at each station.
    pts=[(escape[0]+x,escape[1]+y,z) for x,y,z in
         [(-144,-20,0),(-70,-10,0),(0,0,5),(0,68,5),(0,125,5)]]
    front=(slot[0]-4,slot[1],slot[2])
    for p in pts:
        eye=p[0],p[1],p[2]+64
        assert math.dist(p,escape)<radius and not c.blocked(p) and line_clear(c.world,eye,front,c.bevels),p
        assert c.blocked((p[0],p[1],p[2]-.15)),('unsupported approach',p)
    for token in ('clockEnd=Time()+timerLength','if(total>0 && out==total && manuscriptSafe)',
                  'DeskUser(jobs[i].panel)','ClearSight(h,receiptAt','ActiveCarrier(h)',
                  'if(remain<=0)','Wipe(now,team)','if(i!=index)'):
        assert token in c.script,token


def test_shuttle(c):
    # Read the compiled I/O timeline. A later cut must not leave a previous
    # player's view controller enabled, even if the helicopter model fails.
    from xdu import last_bus
    relay=c.one('xd_last_bus')
    assert relay['classname']=='logic_relay'
    def time_of(name,verb):
        times=[float(a[3]) for event,a in relay['io'] if event=='OnTrigger'
               and a[:2]==('xd_'+name,verb) and a[4]=='1']
        assert len(times)==1,(name,verb,times)
        return times[0]
    assert c.script.count('EntFire("xd_last_bus","Trigger")')==1
    end=0
    clearance=[tuple(q+(-6 if j<3 else 6) for j,q in enumerate(box)) for box in c.world]
    for i in range(len(last_bus.SHOTS)):
        tag='aircam'+str(i)
        cam=c.one('xd_'+tag)
        dest=c.one(cam['target_entity'])
        assert cam['classname']==dest['classname']=='point_viewcontrol_multiplayer'
        assert math.dist(cam['p'],dest['p'])>20
        # A swept lens, not just the two endpoints. The pickup gate
        # has a pole close to the dolly's path at the end of shot one.
        assert line_clear(clearance,cam['p'],dest['p']),('camera obstruction',tag)
        start=time_of(tag,'Enable')
        assert end<=start<end+.04 and start<time_of(tag,'StartMovement')<start+.1
        end=time_of(tag,'Disable')
        landed=start+float(cam['interp_time'])
        if i+1<len(last_bus.SHOTS):assert abs(landed-end)<.05
    fade=float(re.search(r'^busFade <- ([\d.]+)',c.script,re.M)[1])
    stats=float(re.search(r'^busStats <- ([\d.]+)',c.script,re.M)[1])
    cut=float(re.search(r'^busCut <- ([\d.]+)',c.script,re.M)[1])
    assert abs(cut-time_of('aircam2','Enable'))<.04
    assert fade<stats<landed<end and end-stats>=4
    assert abs(landed-fade-float(c.one('xd_black')['duration']))<.05
    assert 'xd_sling' not in c.names and 'xd_winch' not in c.names
    assert not any(k.startswith('xd_shuttle_') for k in c.names)
    assert 'AirLift()' in c.script and 'pilot.SetLocalOrigin' in c.script
    assert c.one('xd_pilot')['solid']=='0' and c.one('xd_pilot')['DefaultAnim']=='hover'
    assert c.one('xd_search')['parentname']=='xd_pilot'
    from xdu import flight_medic
    pilot=c.one('xd_pilot')
    assert vec(pilot['angles'])==(0,0,0)
    medic=c.one('xd_medic')
    assert medic['model']==flight_medic.MODEL+'.mdl' and medic['parentname']=='xd_pilot'
    assert medic['StartDisabled']=='1' and medic['solid']=='0' and medic['DefaultAnim']=='brace'
    assert medic['p']==last_bus.offset(pilot['p'],flight_medic.BOOT)
    assert time_of('medic','Enable')<time_of('medic','SetAnimation')<time_of('aircam1','Enable')
    assert has(relay,'OnTrigger','xd_medic','SetAnimation','signal')
    assert abs(time_of('medic','Disable')-landed)<.05
    for name in ('xd_blue_edge','xd_gold_edge','xd_door','xd_windshield'):
        lamp=c.one(name)
        assert lamp['parentname']=='xd_pilot' and not int(lamp['spawnflags'])&2
    assert time_of('moon','Enable')<time_of('aircam5','Enable')<landed<time_of('moon','Disable')<=end
    assert c.one('xd_moon')['StartDisabled']=='1'
    assert time_of('rotor','PlaySound')<time_of('rotor','StopSound')<=end
    for i in range(2):
        jet=c.one(f'xd_jet{i}')
        assert jet['parentname']==f'xd_escort{i}' and jet['solid']=='0'
        assert time_of(f'jet{i}','Enable')<time_of(f'escort{i}','Open')<time_of(f'jet{i}','Disable')
    # Passenger and seat share a pivot and a single cut. Neither is
    # visible on the ground, nor through the exterior aircraft.
    seat=c.one('xd_cabin_0')
    toy=c.one('xd_plush')
    assert toy['p']==seat['p'] and toy['p'][2]>300
    # The keepsake hangs from the panel, to the right of the passenger.
    assert c.one('xd_patch')['p']==last_bus.offset(seat['p'],(23,9,19))
    for name in ('plush','stitch*','cabin_*'):
        assert time_of(name,'Enable')<time_of('aircam2','Enable')<time_of('aircam2','Disable')<time_of(name,'Disable')
    assert all(e['StartDisabled']=='1' for e in c.ents if e.get('targetname','').startswith(('xd_cabin_','xd_plush','xd_stitch')))
    for i,(t,_) in enumerate(last_bus.RIPPLE):
        flash=c.one('xd_flash'+str(i))
        assert flash['classname']=='info_particle_system' and not int(flash['start_active'])
        assert time_of('flash'+str(i),'Start')==t<fade


def test_finale(c):
    test_shuttle(c)
    radio=c.one('xd_radio')
    port=c.one('xd_fuel_port')
    assert radio['type']=='4' and 'A_CustomFinaleValue1 = "xd_signal15_field"' in (SCRIPTS/'xd_signal15_finale.nut').read_text('utf8')
    for stage in ('approach','field'):
        assert (SCRIPTS/f'xd_signal15_{stage}.nut').is_file()
    for population in ('male_clown','charger'):
        spawn=c.one('xd_field_'+population)
        assert spawn['classname']=='info_zombie_spawn' and spawn['population']==population
        assert spawn['AttackOnSpawn']=='1'
    for i in range(4):
        assert c.one(f'xd_fuel_tank{i}')['population']=='river_docks_trap'
    assert has(radio,'UseStart','xd_story','RunScriptCode','Called()')
    assert has(radio,'FinaleStart','xd_story','RunScriptCode','Depart()')
    assert has(port,'OnUseFinished','xd_story','RunScriptCode','FuelDone()')
    assert c.one(port['nozzle'])['model'].endswith('radio_generator_fillup.mdl')
    x,y,z=c.xyz('radioAt')
    assert c.visible((x,y-42,6),(x,y,z))
    x,y,z=c.xyz('fuelPort')
    pour=x,y-44,6
    assert port['p']==(x,y,z) and c.visible(pour,port['p'])
    assert c.length(c.xyz('exitPoint'),pour)
    homes=[vec(p) for p in re.findall(r'Vector\(([^)]+)\)',re.search(
        r'^fuelHomes <- (.+)',c.script,re.M)[1])]
    limits=vec(re.search(r'fuelLimits <- \[([^\]]+)\]',c.script)[1])
    assert len(homes)==13 and 'fuelNeed <- 13' in c.script
    for token in ('radio.SetOrigin(radioAt)','SpawnEntityFromTable("weapon_scavenge_item_spawn"', 'EntFire("xd_refill"+i,"ForceSpawn")','EntFire("xd_can_*","SpawnItem"','EntFire("xd_can_*","TurnGlowsOn"',
                  'fuelCount++','EntFire("xd_rescue","Enable"',
                  'EntFire("xd_radio","FinaleEscapeVehicleReadyForSurvivors"',
                  'EntFire("xd_radio","FinaleEscapeFinished"'):
        assert token in c.script,token
    for i,at in enumerate(homes):
        x,y,z=at
        assert limits[0]<x<limits[2] and limits[1]<y<limits[3] and -52<=z<=322
        name='xd_can_'+str(i)
        assert c.one(name)['p']==at and c.one(name)['classname']=='weapon_scavenge_item_spawn'
        tpl=c.one('xd_refill'+str(i))
        assert tpl['Template01']==name and tpl['p']==at and tpl['spawnflags']=='2'
        home=x,y,z-22
        assert c.snap(home)[1]<=1
        # A pickup at rest is lower than its template. Use a near stance
        # and require a clear line to BOTH the initial and settled centres.
        approaches=[]
        for j in range(16):
            theta=math.tau*j/16
            pos=x+32*math.cos(theta),y+32*math.sin(theta),z-22
            if c.visible(pos,at) and c.visible(pos,(x,y,z-11.6)):
                approaches.append(pos)
        assert approaches,(i,'cannot reach can')
        p=approaches[0]
        print('  can',i+1,'approaches',len(approaches),'outbound/return HU',
              c.length(pour,p),c.length(p,pour))
    zones=json.loads(re.search(r'^boardingZones <- (.*)$',c.script,re.M)[1])
    assert len(zones)==2
    for tag,b in zip(('xd_rescue','xd_rescue_entry'),zones):
        rescue=c.one(tag)
        assert (rescue['StartDisabled'],rescue['entireteam'],rescue['allowincap'])==('1','2','0')
        assert has(rescue,'OnEntireTeamStartTouch','xd_story','RunScriptCode','Finish()')
        assert tuple(b)==rescue['bb'] and f'EntFire("{tag}","Enable"' in c.script
    timer=c.one('xd_clock')
    assert timer['StartDisabled']=='0' and float(timer['RefireTime'])==.25
    assert has(timer,'OnTimer','xd_story','RunScriptCode','Step()')
    assert 'if(exitState==3)Finish(team)' in c.script
    x,y,z=c.xyz('platform')
    truck=c.one('xd_focus_truck')
    assert truck['p']==(x+305,y+145,2) and truck['solid']=='0'
    assert truck['model'].endswith('/hmmwv_supply.mdl')
    assert any(intersects(stand(truck['p']),w) and w[5]>90 for w in c.world)
    cue=c.one('xd_cue_rescue')
    assert c.one(cue['hint_target'])['p']==c.xyz('rallyAt') and '自动撤离' in cue['hint_caption']
    # Four clear standing positions, the previous beacon and its apron.
    for dx,dy in ((154,145),(478,145),(304,30),(310,260),(0,0),(-30,-68)):
        p=x+dx,y+dy,z
        assert not any(intersects(stand(p),w) for w in c.world),p
        i,d,_=c.snap(p)
        assert d<2 and c.flags[i]&32768 and c.length(pour,p),p
        assert any(all(b[j]<=p[j]<=b[j+3] for j in range(3)) for b in zones)
    assert not c.flags[c.snap((x+400,y-90,z))[0]]&32768
    hit=0
    for i,f in enumerate(c.flags):
        if not f&32768:continue
        x,y,z,r,t,h,*_=c.rects[i]
        assert any(x>=b[0] and y>=b[1] and r<=b[3] and t<=b[4] and
                   min(z,h)>=b[2] and max(z,h)<=b[5] for b in zones)
        assert c.length(pour,c.centres[i])
        hit+=1
    assert hit
    print('  rescue NAV inside trigger',hit,'escape HU',c.length(pour,c.xyz('platform')))


def preview_lift_source():
    """Test revised relay wiring against the existing map 14, without a rebuild."""
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from source import Scene,collision_brush
    import htlift
    c=Cut(14)
    updated=Scene()
    updated.pools=[]
    for k in ('nw','sw','ne','se'):
        sign=1 if k.endswith('w') else -1
        x,y,_=c.one('ht18_'+k+'_car')['p']
        htlift.add(updated,x+8*sign,y,k,sign)
    # Replace only named lift entities in memory. Every solid lift brush must
    # match the old map before reusing its collision field and NAV.
    old={e['targetname'] for e in c.ents if e.get('targetname','').startswith('ht18_')}
    by_id={id(o.owner):o for o in updated.boxes if o.owner}
    for o in updated.boxes:
        if not o.owner:
            if collision_brush(o):assert o.b in c.world,o.b
        elif o.owner['classname']=='trigger_multiple':
            assert not collision_brush(o)
        else:
            assert any(o.b==entry['bb'] for entry in c.names[o.owner['targetname']])
    c.ents=[e for e in c.ents if e.get('targetname','') not in old]
    for name in old:del c.names[name]
    for src in updated.entities:
        if 'targetname' not in src:continue  # Existing call button models.
        e={key:str(value) for key,value in src.items() if not key.startswith('_')}
        e['io']=[(key,tuple(value.split('\x1b'))) for key,value in src.get('_io',[])]
        e['p']=vec(e['origin'])
        if id(src) in by_id:e['bb']=by_id[id(src)].b
        c.ents.append(e)
        c.names.setdefault(e.get('targetname',''),[]).append(e)
    assert sum(n.endswith('_threshold') for n in c.names)==4
    test_lifts(c)
    print('uncompiled map 14 lift overlay passed, entities (incl. world):',len(c.ents),
          'models (incl. world):',1+sum('bb' in e for e in c.ents))


def main():
    global MAPS,SCRIPTS
    if '--trials' in sys.argv:MAPS=Path(sys.argv[sys.argv.index('--trials')+1])
    if '--scripts' in sys.argv:SCRIPTS=Path(sys.argv[sys.argv.index('--scripts')+1])
    if '--lift-source' in sys.argv:
        preview_lift_source()
        return
    total=panels=0
    for n in chapters.IDS:
        c=Cut(n)
        print('map',n,'jobs',len(c.jobs))
        total+=len(c.jobs)
        panels+=verify_jobs(c)
        if n in (4,9):test_ambient(c)
        if n==9:test_timer(c)
        if n==14:test_lifts(c)
        if n==15:test_finale(c)
        time.sleep(.035)
    print('offline checks passed:',total,'objectives,',panels,'task panels')


if __name__=='__main__':
    main()
