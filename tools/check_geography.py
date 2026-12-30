"""Cross-check the authored survey and the maps in the distributable VPK.

Run from the repository root after rebuild.py. This reads only this project's
own pickle caches. A coordinate in a public label is a projected roof or icon,
not a ground survey. All angles in the UI use the measured campus axes.
"""
import argparse
import base64
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import pickle
import struct
import sys

import numpy as np
import shapely as sh
from shapely import Point, LineString, box
from srctools.vpk import VPK

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xdu import campus_chart, missions, outdoors
from xdu.world import SCALE
from source import HIDE, SKY
from compiled_props import trim

BUILD=ROOT/'build'
REGISTRY=ROOT/'docs'/'校图楼位.json'

def require(condition, *context):
    if not condition:
        raise ValueError(context)

# Subdivide multi-use complexes by the same component footprints as the game.
# The tower, the old and new shop buildings, and the fifth extension are not
# inferred by loose substring matches on house numbers.
SITE_PARTS={
    30:('5号续建楼',),39:('一站式服务大厅',),43:('校史馆',),44:('校友之家',),
    55:('观光塔',),123:('后勤基地灰顶楼',),124:('中心厨房',),125:('教苑服务中心',),
    137:('暖气中心',),138:('后勤维修站','后勤基地北翼','后勤基地西翼','后勤基地东铺'),
    139:('南库房',),140:('污水处理',)
}
# Adjoining relief, fields and separate entrances share a group. The mask
# distinguishes them. Final presence is determined from BSP vertices below.
REGIONS={
    47:(943,568,998,627),48:(-16,690,16,717),
    50:(-1,372,119,513),
    # The official pool label is over the lanes. The changing building
    # occupies only the south edge of this same compound (courts.pool).
    51:(4,717,79,776),52:(-5,843,113,993),57:(477,665,599,820),
    59:(78,714,116.5,778),60:(-4,782,117,837),61:(2,197,123,367),
    132:(649,406,693,451),141:(797,238,845,320),
    142:(506,989,554,1018),145:(889,591,905,606),
    150:(-12,983,21,1012),151:(116,-17,153,21),
    152:(979,819,1010,856),153:(775,-171,812,-128),
    154:(531,594,540,620),155:(594,594,604,620)
}
def footprints(a,records):
    outlines={g:(height,geom) for g,height,geom in campus_chart._outlines(a)}
    missing=set(outlines)-{k for r in records for k in r['groups']}
    require(not missing,'Unlisted building groups',sorted(missing))
    geometry={}
    for r in records:
        n=r['id']
        gs=[outlines[g] for g in r['groups'] if g in outlines]
        height=max((h for h,q in gs),default=0)
        if n in SITE_PARTS:
            sites=[s for s in a.footprints if s.key in r['groups']
                   and any(pattern in s.name for pattern in SITE_PARTS[n])]
            require(sites,'Part not found',r['name'])
            geom=sh.union_all([box(*(np.array(s.rect)/SCALE)) for s in sites])
            height=max(s.h for s in sites)
        elif n in REGIONS:
            geom=box(*REGIONS[n])
            if n==132:height=435
        elif n==58:geom=Point(535,514).buffer(37.5)
        elif n==144:geom=Point(*r['xy']).buffer(10.5)
        elif n==53:geom=Point(213,451).buffer(31)
        elif n==56:geom=Point(298,467).buffer(29)
        else:geom=sh.union_all([q for h,q in gs])
        require(not geom.is_empty and geom.is_valid,'Invalid geometry',n,r['name'])
        gap=Point(*r['xy']).distance(geom.convex_hull)
        require(gap<=5.5,'Location off its own site',r['name'],gap)
        geometry[n]=geom
        r['h']=height
    return geometry

def chapter_vertices(data):
    # L4D2 uses version, offset, length, fourCC in the directory.
    require(data[:4]==b'VBSP' and struct.unpack_from('<I',data,4)[0]==21,'Not L4D2 BSP')
    offset,length=struct.unpack_from('<II',data,12+16*3)
    require(length%12==0 and 0<length//12<65536,'Invalid vertex buffer')
    a=np.frombuffer(data,dtype='<f4',count=length//4,offset=offset).reshape((-1,3))
    vs=set(map(tuple,np.round(a.astype(float),1)))
    # Detail batches are embedded in this same BSP. Include only those
    # vertices whose static props and corresponding VVD/VTX both exist.
    for _,_,xyz,_,_,_ in trim(data):
        vs.update(map(tuple,np.round(xyz,1)))
    return vs

def model_points(s,keys,vs=None):
    """Read corner signatures, including faceted buildings and field surfaces.

    Link the group IDs to compiled vertex positions. Count neither brush
    volumes with no visible sides nor mere props, text labels or path nodes.
    Check coordinates before applying the chapter's inverse translation.
    """
    out=defaultdict(set)
    ox,oy=getattr(s,'campus_origin',(0,0))
    def add(g,x,y,z):
        if vs is not None and (round(x,1),round(y,1),round(z,1)) not in vs:return
        out[g].add((round((x+ox)/SCALE,3),round((y+oy)/SCALE,3),round(z,1)))
    for o in s.boxes:
        if o.owner or getattr(o,'base',False) or o.group not in keys:continue
        if not any(m not in (HIDE,SKY) for m in o.mats):continue
        x,y,z,r,t,h=o.b
        for a,b in ((x,y),(x,t),(r,y),(r,t)):
            add(o.group,a,b,z)
            add(o.group,a,b,h)
    for g,t,pts,m in s.surfaces:
        if g not in keys or m.startswith('tools/'):continue
        for a,b,h in pts:add(g,a,b,h)
    return {k:np.array(list(v)) for k,v in out.items() if v}

def signature(r,geom,points):
    cloud=[points[k] for k in r['groups'] if k in points]
    if not cloud:return np.empty((0,3))
    xyz=np.vstack(cloud)
    mask=sh.contains_xy(geom.buffer(1.4),xyz[:,0],xyz[:,1])
    if r['id'] in (154,155):
        # No polygon across the passage is expected. Read the two jambs.
        mask=sh.contains_xy(geom.buffer(4.25),xyz[:,0],xyz[:,1])
    return xyz[mask]

def comparisons(records,ctrl,pins,report=False):
 # Take the nearest sufficiently separated landmark along each bearing.
 # Fit only the surveyed control points. Roof labels are held out.
 U=np.array(ctrl);A=np.c_[U[:,:2],np.ones(len(U))]
 fit=np.linalg.lstsq(A,U[:,2:],rcond=None)[0]
 inv=np.linalg.inv(fit[:2])
 hats=[(r['id'],(pins[r['gis'][0]]-fit[2])@inv) for r in records if r['gis']]
 pairs=set()
 for i,p in hats:
  choices={}
  for j,q in hats:
   delta=q-p
   axis=int(np.argmax(np.abs(delta)))
   dt=delta[axis]
   if abs(dt)<35 or abs(dt)>226 or abs(dt)<abs(delta[1-axis])*1.35:continue
   order=(axis,int(dt>0));norm=float(np.linalg.norm(delta))
   if order not in choices or choices[order][0]>norm:
    choices[order]=(norm,(i,j,axis) if dt>0 else (j,i,axis))
  pairs.update(k for d,k in choices.values())
 bad=[]
 for i,j,k in sorted(pairs):
  if records[j]['xy'][k]-records[i]['xy'][k]<=0:bad.append((i,j,k))
 if report:print(len(pairs),len({n for i,j,k in pairs for n in [i,j]}),len(bad),[(records[i]['name'],records[j]['name'],k) for i,j,k in bad][:6])
 return pairs,fit,bad

def pin_distance(r,points,geom,fit):
    # A roof marker is elevated, and a text anchor can lie near either edge.
    # Compare with the vertical projection envelope, not with a presumed
    # latitude/longitude point at the centre of the sign.
    from shapely.affinity import affine_transform
    b=affine_transform(geom,[*fit[:2,0],*fit[:2,1],*fit[2]])
    u,v=np.linalg.svd(fit[:2],compute_uv=False)
    rise=max(1.0,float(r['h'])*float(np.sqrt(u*u-v*v))/SCALE)
    return {name:round(LineString([(x,y),(x,y+rise)]).distance(b),1)
            for name in r['gis'] for x,y in [points[name]]}

def coords(points):
    return [[round(float(x),2),round(float(y),2)] for x,y in points]

def rings(geom):
    out=[]
    for part in sh.get_parts(geom.simplify(.21,preserve_topology=True)):
        if part.geom_type!='Polygon':continue
        for ring in [part.exterior,*part.interiors]:
            out.append(coords(list(ring.coords)[:-1]))
    return out

def camera_link(r,points):
    # Only offer a link when there is a real free-walk bookmark nearby.
    x,y=r['xy']
    # Do not let the generic 穿堂 alias choose the parallel east passage.
    targets={55:'观光塔 · 楼间街东侧',154:'E楼 · 钟楼南侧首层穿厅',
             155:'E楼 · 东穿堂与实验楼中廊交叉口'}
    if r['id'] in targets:
        label=targets[r['id']]
        i=next(i for i,p in enumerate(points) if p[0]==label)
        require(np.hypot(points[i][1]/SCALE-x,points[i][2]/SCALE-y)<40,
                'Camera far from passage',r['name'])
        return ['p'+str(i),label]
    labels=[r['name'],*r['aliases'],*r['gis']]
    labels=[s for s in labels if len(s)>1 and s!='游泳馆']
    allowed=[]
    for i,p in enumerate(points):
        name=p[0].replace(' ','')
        d=float(np.hypot(p[1]/SCALE-x,p[2]/SCALE-y))
        if d>85:continue
        matches=any(k.replace(' ','') in name for k in labels)
        if not matches and d>24:continue
        allowed.append((not matches,d,i,p[0]))
    if allowed:
        _,_,n,label=min(allowed)
        return ['p'+str(n),label]
    return None

def check_anchors(a,geometry,records,controls,pins,keys):
    require(len(records)==len(set(o['name'] for o in records)),'duplicate label')
    require([r['id'] for r in records]==list(range(len(records))),'site order')
    titles=[s for o in records for s in o['gis']]
    require(Counter(titles)==Counter(pins.keys()),'missing GIS label')
    cloud=model_points(a,keys)
    require(set(cloud)==keys,'No renderable objects',sorted(keys-set(cloud)))
    pairs,fit,bad=comparisons(records,controls,pins)
    official={r['id'] for r in records if r['gis']}
    require(not bad,'Reversed neighbours',bad)
    require({n for i,j,k in pairs for n in (i,j)}==official,'Uncompared place')
    error=np.linalg.norm(np.c_[np.asarray(controls)[:,:2],np.ones(len(controls))]@fit
                         -np.asarray(controls)[:,2:],axis=1)
    gaps={}
    for r in records:
        n=r['id']
        shape=geometry[n]
        gaps.update(pin_distance(r,pins,shape,fit))
        all_points=signature(r,shape,cloud)
        require(len(all_points)>=6,'Missing site geometry',n,r['name'])
        r['parts']=rings(shape)
        r['cuts']=[]
        r['near']=[]
        r['compared']=[j if i==n else i for i,j,k in sorted(pairs) if n in (i,j)]
        r['spot']=list(map(lambda t:round(t,2),shape.centroid.coords[0]))
        # Test against actual building geometry as well as the manually
        # annotated entrance/landmark, which need not be at the centroid.
    reverse=[(i,j,k) for i,j,k in pairs if records[i]['spot'][k]>=records[j]['spot'][k]]
    require(not reverse,'Check the actual component centres',reverse)
    require(max(gaps.values())<=max(error),'Marker outside the control residual',max(gaps,key=gaps.get))
    return dict(gis_names=len(pins),labelled_places=len(official),sites=len(records),
                groups=len(cloud),order_pairs=len(pairs),controls=len(controls),
                control_max_px=round(max(error),2),max_pin_to_envelope_px=max(gaps.values()),
                projection=fit.tolist(),pairs=sorted(pairs),pin_gaps_px=gaps)

def packed_scene(path,entry,vpk):
    # Both BSP and NAV must be the ones from which the cut was exported.
    name=entry['name']
    for ext in ['nav','bsp']:
        key=name+'.'+ext
        data=vpk['maps/'+key].read()
        require(sha256(data).hexdigest()==entry['sha256'][ext] and
                data==(path/key).read_bytes(),'different staged map',key)
    s=pickle.loads((path/(name+'.pkl')).read_bytes())
    require(s.ch.name==name and s.path_hu==entry['length_hu'],'cache mismatch',name)
    vs=chapter_vertices(data)
    return s,vs

def locate_chapter(s,vertices,records,geometry,keys):
    cloud=model_points(s,keys,vertices)
    path=LineString((np.asarray(s.course)[:,:2]+s.campus_origin)/SCALE)
    counts={}
    for r in records:
        n=r['id']
        geom=geometry[n]
        part=signature(r,geom,cloud)
        # Three corners of trim alone do not establish a building.
        if len(part)<6 or (r['h']>=100 and np.max(part[:,2])<88):
            continue
        counts[n]=len(part)
        r['cuts'].append(s.ch.number)
        if geom.distance(path)<=7.5:
            r['near'].append(s.ch.number)
    return dict(n=s.ch.number,map=s.chapter,title=s.ch.title,points=coords(path.simplify(.22).coords),
                sites=counts,hu=s.path_hu)

def register_bay(s,chapter,records,geometry):
    from room_sites import SITE_IDS, ROOMS
    for j,room in s.rooms.items():
        i=SITE_IDS[j-1]
        place=records[i]
        require(room['host'] in place['groups'] and i in chapter['sites'],
                'missing checkpoint host',s.chapter,j,place['name'])
        ox,oy=s.campus_origin
        def at(x,y):
            return [round((x+ox)/SCALE,4),round((y+oy)/SCALE,4)]
        point=at(*room['center'])
        require(geometry[i].covers(Point(point)),'checkpoint outside host',j,point)
        l,b,r,t=room['inside']
        bay=dict(n=s.ch.number-int(j==s.ch.inlet),xy=point,part=ROOMS[j-1][1],title=ROOMS[j-1][2],
                 perimeter=[at(l,b),at(l,t),at(r,t),at(r,b)],
                 doors=[at(x,y) for x,y,yaw in room['ports']])
        require(place.setdefault('bay',bay)==bay,'mismatched checkpoint',j)
        chapter['finish' if j==s.ch.outlet else 'start']=i


def landmark_check(s,cloud,chapter,in_frame):
    # Verify what can be seen back across map boundaries as well as the
    # primary interior. The tower has its own 66-part structural signature.
    n=chapter['n']
    expected={
        1:[43,44,45,47,129,145],2:[47,129,130,131],3:[129,130,131,132,133],
        4:[62,67,74,89,122,144],5:[11,13,23,61],6:[49,50,51],7:[31,32,33,51],
        8:[38,55,58],9:[24,34,35,36,55,57,154,155],10:[37,41,42],
        11:[20,26,27,28,143],12:[1,22,143],13:[24,25],14:[4,15,18,21,24,51],
        15:[51,52,150]
    }
    # A former standalone sector can include remote scenery beyond
    # the combined map's sky walls. Also check all in-bounds sites across
    # the campaign below, regardless of the viewing distance.
    wanted={place for key in s.ch.sectors for place in expected[key] if place in in_frame}
    require(wanted<=set(chapter['sites']),'lost landmark in chapter',n,
            wanted-set(chapter['sites']))
    if 9 in s.ch.sectors:
        ox,oy=s.campus_origin
        elements=[(o.b[0]+ox,o.b[1]+oy,o.b[2],o.b[3]+ox,o.b[4]+oy,o.b[5],tuple(o.mats))
                  for o in s.boxes if getattr(o,'clock_tower',False)]
        require(elements and len(elements)==len(cloud) and sorted(elements)==cloud,'truncated tower',n)
        require(sum(1 for k,_,_,_ in s.surfaces if k=='dial_depth')>=200,'missing dial',n)

def pack(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'),default=lambda v:v.item())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=BUILD/'release120')
    p.add_argument('--build',type=Path,default=BUILD)
    p.add_argument('--audit-only',action='store_true')
    args=p.parse_args()
    build=args.build.resolve()
    out=args.output.resolve()
    meta=json.loads((out/'verification.json').read_text('utf8'))
    package=out/'xd_signal.vpk'
    with package.open('rb') as f:
        h=sha256()
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    require(h.hexdigest()==meta['sha256'] and meta['version']==missions.VERSION,'wrong package')
    reg=json.loads(REGISTRY.read_text('utf8'))
    records=reg['places']
    keys={k for r in records for k in r['groups']}
    a=outdoors.atlas()
    geometry=footprints(a,records)
    summary=check_anchors(a,geometry,records,reg['controls'],reg['pins'],keys)
    # visit.py and the playable chapters both use the detailed housing,
    # cantilever and clock faces on this survey scaffold.
    from xdu import dial_depth
    dial_depth.install(a)
    tower=sorted((*o.b,tuple(o.mats)) for o in a.boxes if getattr(o,'clock_tower',False))
    require(len(tower)>=60,'clock survey')
    chapters=[]
    playable_sites=set()
    points=json.loads((build/'walk'/'places').read_text('utf8'))
    for r in records:
        r['cam']=camera_link(r,points)
        r['range']=[]
        r['line']=[]
    p=VPK(str(package))
    for entry in meta['maps']:
        s,vs=packed_scene(build/'trial94',entry,p)
        ch=locate_chapter(s,vs,records,geometry,keys)
        frame=box(*[(v+s.campus_origin[j%2])/SCALE for j,v in enumerate(s.sky_frame)])
        in_frame={i for i,shape in geometry.items() if frame.intersects(shape)}
        playable_sites.update(in_frame)
        landmark_check(s,tower,ch,in_frame)
        register_bay(s,ch,records,geometry)
        n=ch['n']
        corridor=sh.transform(s.cordon_zone,lambda xy:(xy+s.campus_origin)/SCALE)
        fog=float(next(e['fogend'] for e in s.entities if 'fogend'in e))
        path=LineString((np.asarray(s.course)[:,:2]+s.campus_origin)/SCALE)
        ch['fog_hu']=int(fog)
        for r in records:
            i=r['id']
            # The route is not guaranteed to have sight of a landmark.
            # Mark only distance. Occluders and height are deliberately
            # ignored for the conservative forward test.
            if i in in_frame and geometry[i].intersection(frame).distance(path)*SCALE < fog:
                require(i in ch['sites'],'gap in chapter scenery',n,r['name'])
                r['line'].append(n)
            if i in ch['sites'] and geometry[i].distance(corridor)*SCALE < fog:
                r['range'].append(n)
        chapters.append(ch)
    require([q['n'] for q in chapters]==list(range(1,8)),'chapter order')
    require(sum('bay' in r for r in records)==len(chapters)-1,'unlocated checkpoint')
    require(all(a['finish']==b['start'] for a,b in zip(chapters,chapters[1:])),'bay pairs')
    missing=[r['name'] for r in records if not r['cuts'] and r['id'] in playable_sites]
    require(not missing,'sites inside the seven bounds but absent from the package',missing)
    require(len(playable_sites)>=132,'campaign coverage regressed',len(playable_sites))
    roads=[dict(name=w.name,kind=w.kind,width=w.width,points=coords(w.path.coords)) for w in a.plan.ways]
    summary.update(version=meta['version'],sha256=meta['sha256'],clock_parts=len(tower),
                   checkpoints=sum('bay' in r for r in records),
                   routes=len(chapters),roads=len(roads),near=sum(bool(r['near']) for r in records),
                   in_range=sum(bool(r['range']) for r in records),
                   at_route=sum(bool(r['line'])for r in records),
                   range_checks=sum(len(r['line']) for r in records),
                   compiled=sum(bool(r['cuts']) for r in records),
                   path_hu=sum(c['hu'] for c in chapters))
    report=build/'reports'/'geography100.json'
    report.parent.mkdir(parents=True,exist_ok=True)
    db=dict(summary=summary,places=records,chapters=chapters,roads=roads,source=reg['source'],
            bounds=campus_chart.FRAME,frame=reg['frame'],units=SCALE)
    report.write_text(pack(db),'utf8')
    print('Relative order',summary['order_pairs'],'pairs on',summary['labelled_places'],
          'unique sites using',summary['gis_names'],'names;',summary['groups'],'model groups')
    print('Compiled',summary['compiled'],'near',summary['near'],'cordon range',summary['in_range'],
          'route range',summary['at_route'],'checks',summary['range_checks'],'roads',len(roads),
          'clock',len(tower),flush=True)
    if args.audit_only:return
    db['base']=base64.b64encode((build/'walk'/'paper_base.webp').read_bytes()).decode('ascii')
    source=Path(__file__).with_name('geography.html').read_text('utf8')
    require(source.count('@@DB@@')==1,'template')
    page=out/'全校楼位核对.html'
    page.write_text(source.replace('@@DB@@',pack(db).replace('</','<\\/')),'utf8')
    print('Saved',page,page.stat().st_size)

if __name__=='__main__':
    main()
