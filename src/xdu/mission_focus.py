"""Chapter-owned glow targets. Nothing here blocks a shot or a use trace.

One event level, shared by all survivors. View distance is evaluated by
the Source client, never by distance to some arbitrary lead survivor.
"""
from source import normal, vec
from . import map_help

SWITCH='models/props_unique/generator_switch_01_outline.mdl'
MESH='models/xdu/focus/'
MODELS=('paper','drop','case','toy','switch','lock','aidbox','parcel','trolley')
def assets(root):
    """Models made from the campaign geometry by tools/build_focus_models.py."""
    from pathlib import Path
    folder=Path(__file__).with_name('focus_assets')
    target=root/MESH
    target.mkdir(parents=True,exist_ok=True)
    for key in MODELS:
        for ext in ('.mdl','.vvd','.dx90.vtx'):
            dest=target/(key+ext)
            dest.write_bytes((folder/dest.name).read_bytes())
            yield dest
    path=root/'materials'/MESH/'xd_matte.vmt'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('VertexLitGeneric\n{\n "$basetexture" "xdu/ms_carton"\n "$nodecal" "1"\n}\n','ascii')
    yield path

INK=(255,218,146)

# Show an action and its purpose once beside the actual objective. The short
# USE prompt belongs to a separate, line-of-sight limited hint.
OBJECTIVES={
    (1,'switch'):'到行政楼一楼南厅送电，打开通往体育馆的路闸',
    (1,'pump'):'到终南游泳馆地下启动排水泵，打开南侧路闸',
    (4,'alarm'):'警报会引来尸潮，冲到街角按 E 消音开闸',
    (5,'lock'):'穿过丁香14号楼中庭，打断北门左侧的挂锁',
    (9,'paper'):'到礼仪广场展台取稿，先备好高爆弹和胆汁',
    (9,'switch'):'护送持稿人去 E 楼西穿堂接通回路',
    (9,'case'):'护送持稿人到南侧林道的收件箱交稿',
    (11,'aid'):'进校医院南门右转，在西药房配药台取箱',
    (11,'triage'):'从两桌之间出药房，经北门送到雨棚推床',
    (14,'parcel'):'到老综北二楼快递站取回 707 的包裹',
    (14,'toy'):'从南楼七层走廊进 707 左室，带走肥嘟嘟',
    (15,'radio'):'用西看台下的电台呼叫救援',
}

def install(s):
    old=s.group,s.tier
    s.group='scenario';s.tier=0
    s.focus={}
    s.focus_points=[]
    map_help.install(s)

    def direction(tag,point,text,seconds=8):
        text+=map_help.SUFFIX
        target='xd_cue_at_'+tag
        s.ent('info_target',*point,targetname=target,spawnflags=1)
        s.ent('env_instructor_hint',*point,targetname='xd_cue_'+tag,hint_target=target,
              hint_caption=text,hint_activator_caption=text,
              hint_icon_onscreen='icon_info',hint_icon_offscreen='icon_info',
              hint_static=0,hint_auto_start=0,hint_allow_nodraw_target=1,
              hint_forcecaption=1,hint_nooffscreen=0,hint_range=0,
              hint_color='227 219 196',hint_timeout=seconds)

    def contour(tag,model,anchor,yaw,centre):
        # One life-size silhouette per objective, with no viewer-distance
        # handoff or duplicate geometry. The eye follows the same edges
        # past the old split and right up to the use trace.
        s.focus_points.append(centre)
        caption=OBJECTIVES.get((s.chapter,tag))
        if caption:
            caption+=map_help.SUFFIX
            # Independent, networked point just above the *visible* prop.
            point=(*centre[:2],centre[2]+26)
            target='xd_objective_at_'+tag
            s.ent('info_target',*point,targetname=target,spawnflags=1)
            s.ent('env_instructor_hint',*point,targetname='xd_objective_'+tag,
                  hint_target=target,hint_caption=caption,hint_activator_caption=caption,
                  hint_icon_onscreen='icon_info',hint_icon_offscreen='icon_info',
                  hint_static=0,hint_auto_start=0,hint_allow_nodraw_target=1,
                  hint_forcecaption=1,hint_nooffscreen=0,hint_range=0,
                  hint_color='244 237 215',hint_timeout=10)
        name='xd_focus_'+tag
        s.ent('prop_dynamic_override',*anchor,targetname=name,
              model=model,angles=vec((0,yaw,0)),solid=0,disableshadows=1,
              disableshadowdepth=1,spawnflags=0,glowstate=0,glowcolor=vec(INK),
              glowrange=0,glowrangemin=0,modelscale=1,
              rendermode=1,renderamt=0,fademindist=-1)
        assert tag not in s.focus
        s.focus[tag]=[[name,0,0,1]]

    def switch(key,button,pos):
        e=next(o for o in s.entities if o.get('targetname')==button)
        f=e['_face']
        a,b,_=normal(f)
        x,y,z=pos
        centre=x-8.5*a,y-8.5*b,z+3
        contour(key,MESH+'switch.mdl',centre,(180,0,270,90)[f],centre)

    for t in s.tasks:
        if t['act'] in ('switch','confirm'):
            switch('pump' if t['sector']==2 else 'switch',t['button'],t['panel'])
    if hasattr(s,'street_alarm'):
        switch('alarm',s.street_alarm['button'],s.street_alarm['pos'])
    if s.chapter==5:
        from . import padlock
        contour('lock',MESH+'lock.mdl',padlock.AT,0,padlock.AT)
    if s.chapter==11:
        from . import pharmacy
        direction('aidrecover',pharmacy.HOME,'药箱掉了，靠近药箱重新背上')
        contour('aid',MESH+'aidbox.mdl',pharmacy.HOME,0,pharmacy.HOME)
        contour('triage',MESH+'trolley.mdl',pharmacy.TROLLEY,0,pharmacy.TROLLEY)
    if hasattr(s,'mail'):
        x,y,z=s.mail
        xyz=(x+15.5,y,z)
        contour('parcel',MESH+'parcel.mdl',xyz,0,xyz)
    if s.chapter in (1,2,4,5,11,13):
        x,y,z=s.access['lane']
        result={1:'排水泵已启动，过南侧路闸进更衣间',2:'排水泵已启动，过南侧路闸进更衣间',
                4:'警报已关闭，穿过街角向丁香走',5:'锁已打断，从北门去丁香餐厅',
                11:'药箱已交接，向西穿过竹园2号楼去餐厅',13:'包裹已取，穿过新综去海棠20号楼'}
        direction('passage',(x,y,z+78),result[s.chapter])
    if s.chapter==14:
        from .direct import cabin
        x,y,_=cabin(s,'se')
        direction('lobby',(x-192,y,69),'从院内进南楼，乘东南角电梯上七楼',10)
        # Keep the genuine call plate and its outline on the same geometry.
        for key,origin in (('up',(x-122,y-66,58)),('down',(cabin(s,'sw')[0]+122,cabin(s,'sw')[1]+66,986))):
            lamp=next(e for e in s.entities if e.get('origin')==vec(origin) and
                      e.get('model','').endswith('elevator_buttons.mdl'))
            lamp.update(targetname='xd_lobby_'+key,glowstate=0,glowcolor=vec((210,195,159)),
                        glowrange=0,glowrangemin=0)
        x,y,_=cabin(s,'sw')
        direction('lift',(x+152,y,1000),'出 707 左转，沿走廊乘西南角电梯下楼',12)
    if s.chapter==11:
        s.ent('ambient_generic',-7326,-5160,90,message='ambient/alarms/klaxon1.wav',health=6,radius=1500,spawnflags=16,targetname='xd_court_pa')
        direction('court',(-5054,-2257,86),'广播惊动了感染者，穿过内院冲进信远二区')
    if s.chapter==9:
        # Hand the eye to the actual destination once, without installing
        # a second route or glowing arrows along the evacuation.
        X,Y,_=s.outgoing['ports'][0]
        point=(X,Y,82)
        caption='穿过东穿堂和 F 楼，冲进 G 楼的安全屋'+map_help.SUFFIX
        s.ent('info_target',*point,targetname='xd_escape_door',spawnflags=1)
        s.ent('env_instructor_hint',*point,targetname='xd_escape_hint',
              hint_target='xd_escape_door',hint_caption=caption,hint_activator_caption=caption,
              hint_icon_onscreen='icon_info',hint_icon_offscreen='icon_info',
              hint_static=0,hint_auto_start=0,hint_allow_nodraw_target=1,
              hint_forcecaption=1,hint_nooffscreen=0,hint_range=0,
              hint_color='244 237 215',hint_timeout=10)
        direction('loose',s.receipt,'论文掉了，到文件夹旁按 E 拾回')
        x,y,z=s.receipt
        centre=x+11,y,42.5
        contour('case',MESH+'case.mdl',centre,0,centre)
        contour('paper',MESH+'paper.mdl',s.paper,0,s.paper)
        contour('drop',MESH+'drop.mdl',s.receipt,0,s.receipt)
        # A separated survivor also needs the dropped packet. Include
        # the playable part of the timed leg and a margin for dodging,
        # not unrelated buildings or every visibility cluster.
        a,b=(s.anchors[1+next(j for j,t in enumerate(s.tasks) if t['act']==kind)]
             for kind in ('timer','escape'))
        s.focus_walk=s.course[a:b+1]
    if s.chapter==14:
        x,y,z=s.roo
        p=(x,y,z+17)
        contour('toy',MESH+'toy.mdl',p,180,p)
    if s.chapter==15:
        x,y,z=s.scavenge['radio']
        u,v,h=s.scavenge['nozzle']
        direction('refuel',(u,v,h+28),'把 13 桶汽油搬回发电机，按住左键加油',10)
        direction('rescue',s.scavenge['rally'],'沿西看台向北，到西北门军车旁集合自动撤离',12)
        contour('radio',SWITCH,(x,y,z),270,(x-5,y-6,z-8))
        # Use the same pivot, mesh and yaw as the stock parked truck.
        # The parked rig and its outline share a single ground collision hull.
        from .incident import MODELS
        p=s.scavenge['truck']
        contour('truck','models/props_'+MODELS['supplyhumvee'][0]+'.mdl',
                p,s.scavenge['truck_yaw'],(p[0],p[1],p[2]+48))
    s.group,s.tier=old
