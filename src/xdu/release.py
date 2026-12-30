"""Package verified original scenes. Never read any smoke-test or probe file."""
import hashlib,json,pickle,struct
from pathlib import Path
from srctools.vpk import VPK
from . import assets,missions,pack
from .chapters import CHAPTERS
from .scenario import REQUIRED
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'dist'
TRIALS=ROOT/'build'/'trial94'
STAGE=ROOT/'build'/'addon'

def check_script(path,code):
    # Apply the same check before packing and when reading an existing VPK.
    # Even a small loader for a local playtest must not reach a public map.
    for term in ('SendToConsole','RUN93','QA94','qaElapsed','RunLiveTick',
                 'SetHealth(','QaStart(','xd_707_local_run','[QA]'):
        if term in code:
            raise ValueError(f'{path} contains {term}')


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

def release(screens=None,target=OUT,level_dir=TRIALS,root=STAGE):
    target.mkdir(exist_ok=True,parents=True)
    images=root/'materials'
    if screens:assets.posters(root,previews=screens)
    missions.install(root)
    files=[root/'addoninfo.txt',root/'missions/xd_signal.txt',root/'addonimage.jpg']
    scripts=root/'scripts'/'vscripts'
    files.extend(scripts/name for name in missions.DIRECTOR_SCRIPTS)
    import reflections
    from . import watch, mission_focus, window_frames, trim_models, map_help, flight_medic
    files.extend(mission_focus.assets(root))
    files.extend(watch.assets(root))
    files.extend(map_help.assets(root))
    files.extend(flight_medic.assets(root))
    files.extend(reflections.indoor_probes(root))
    palette=assets.read()
    files.extend(trim_models.materials(root,palette))
    for tex in palette:
        for ext in ('vtf','vmt'):files.append(images/(tex+'.'+ext))
    for name in ('xd_signal','xd_signal_wide','xd_signal_outro','maps/xd_signal',*['maps/xd_select'+str(c.index) for c in CHAPTERS]):
        for ext in ('vtf','vmt'):files.append(images/'vgui'/(name+'.'+ext))
    result={'version':missions.VERSION,'stages':len(CHAPTERS),'required_kills':0,'maps':[]}
    shapes=set()
    previous=None
    (root/'maps').mkdir(exist_ok=True,parents=True)
    for ch in CHAPTERS:
        name=ch.name
        s=pickle.loads((level_dir/(name+'.pkl')).read_bytes())
        assert s.chapter==ch.index and s.ch.name==name and s.tasks
        batches=list(window_frames.batches(s))
        shapes.update(p['frame'] for p in batches)
        shapes.update(p['frame'] for p in s.fitting_props)
        s.bay_report['static_batches']=len(batches)
        missions.write(s,root)
        files.append(scripts/('relay_'+name+'.nut'))
        maps=[]
        for ext in ('bsp','nav'):
            src=level_dir/(name+'.'+ext)
            path=root/'maps'/src.name
            blob=src.read_bytes()
            if ext=='bsp':
                assert blob[:4]==b'VBSP'
                size=len(blob)
            else:assert struct.unpack_from('<4I',blob)==(0xFEEDFACE,16,14,size)
            path.write_bytes(blob)
            maps.append(len(blob))
            files.append(path)
        cubes=list((images/'maps'/name).glob('*.vtf'))
        assert len(cubes)>=2
        files.extend(cubes)
        points=lambda q:[round(s.campus_origin[i]+v) for i,v in enumerate(q[:2])]
        assert previous is None or previous==points(s.course[0]),name
        previous=points(s.course[-1])
        result['maps'].append(dict(name=name,title=ch.title,bsp=maps[0],nav=maps[1],windows=s.bay_report,fittings=s.fitting_report,length_hu=round(sum(s.distances)),
          rescues=len(s.rescues),supplies=len(s.stores),alarms=len(s.alarm_slots),objectives=[t['label'] for t in s.tasks if t['act'] in REQUIRED],
          landmarks=[t['label'] for t in s.tasks if t['act'] not in REQUIRED],boards=len(s.boards),
          sha256={ext:sha(level_dir/(name+'.'+ext)) for ext in ('bsp','nav')}))
    files.extend(window_frames.assets(root,shapes))
    assert s.scavenge['need']==len(s.scavenge['cans'])==13
    for f in files:
        assert f.is_file() and f.stat().st_size,f
        if f.suffix=='.nut':
            check_script(f,f.read_text('utf8'))
    path=target/'xd_signal.vpk'
    n=pack.package(root,path,files)
    arc=VPK(str(path))
    assert arc.verify_all() and n==len(files)==len(list(arc))
    result.update(entries=n,sha256=sha(path),vpk_size=path.stat().st_size,crc='passed',
        timed_seconds=watch.DURATION,gas_cans=13,verified_full_playthrough=False)
    (target/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    print('Verified',n,path.stat().st_size,result['sha256'],flush=True)
    return result

if __name__=='__main__':release(Path(__file__).with_name('cards'), ROOT/'build'/'release120')
