"""Paper, undelivered mail and a rescued mascot. No extra game modes.

The plush mesh is authored from the supplied reference and embedded as local
faces of one non-solid inline model. Nothing except the small initial use
hull is ever solid. There is no attack or inventory override.
"""
from source import HIDE,output
from materials import canvas,label,age
from random import Random


def paints():
    from . import handgoods,courier
    from . import aircrew
    yield from aircrew.paints()
    yield from handgoods.paints()
    yield from courier.inks()
    # A dormant card reader stays behind after the folder has been taken.
    im,d=canvas('#444946',256,256)
    d.rounded_rectangle((8,8,247,247),14,'#212624','#969385',5)
    d.rounded_rectangle((37,28,219,62),6,'#7b3827')
    d.rectangle((32,110,224,136),'#0d100f')
    # Pulling the folder reveals the route through the stage opening.
    ink='#d4ceb5'
    d.line([(127,103),(127,78)],ink,8)
    d.polygon([(108,85),(146,85),(127,68)],ink)
    label(d,(128,185),'往钟楼撤离',206,37,ink)
    yield 'ms_slot',age(im,.85)
 

def mobile(s,name,pos,extent,mat=HIDE,disabled=1,**kw):
    bounds=tuple(round(x+i*d) for i in (-1,1) for x,d in zip(pos,extent))
    e=s.control('func_brush',bounds,name,mat,[],StartDisabled=disabled,Solidity=1,
                disableshadows=1,disableshadowdepth=1,**kw)
    o=s.boxes[-1]
    o.nav_skip=True
    return o


def plush(s,pos,display=False,*,survey=False):
    x,y,z=map(round,pos)
    if survey:
        # The uncut viewer reads the mesh once from the marker. No Source
        # entity, mission state, button hull, pickup glow or sound belongs here.
        from source import vec
        marker=s.box(x-13,y-13,z,x+13,y+13,z+35,HIDE,
                     owner=dict(_detail='plush',_east=True,origin=vec((x,y,z))))
        marker.visual_only=True
        s.pools.append((x+37,y-4,z+45,(56,49,39),102))
        return
    s.roo=(x,y,z)
    # Height 0..33.92 and rolled sewing label. Keep the local origin at feet.
    from . import plush as geometry
    # The Source brush renderer is meant for small animated submodels.
    # Keep the detailed surface in separate material batches, with one
    # transform parent. No simplification, independent motion or collision.
    faces=list(geometry.faces(east=not display))
    for i in range(0,len(faces),88):
        key='xd_plush' if not i else f'xd_stitch{i//88}'
        owner={} if not i else {'parentname':'xd_plush'}
        mobile(s,key,(x,y,z),(13,13,35),disabled=int(display),
               _detail='plush',_east=not display,_faces=(i,i+88),**owner)
    if display:s.pools.append((x,y-24,z+59,(127,90,49),141))
    else:s.pools.append((x+37,y-4,z+45,(56,49,39),102))
    if not display:
        from .handgoods import detail
        detail(mobile(s,'xd_mascot_straps',(x,y,z),(15,9,28),parentname='xd_plush'))
        s.control('func_button',(x-12,y-12,z,x+12,y+12,z+33),'xd_rescue_roo',HIDE,
                  [output('OnPressed','xd_story','RunScriptCode','RescueToy()')],
                  spawnflags=1025,wait=.7,sounds=0,rendermode=10,renderamt=0)
        s.boxes[-1].nav_skip=True
        s.ent('ambient_generic',x,y,z+24,targetname='xd_roo_sound',
              message='buttons/button14.wav',health=6,radius=670,spawnflags=48)
        s.ent('env_sprite',x+4,y-10,z+33,targetname='xd_roo_pin',
              model='sprites/glow01.vmt',scale=.064,renderamt=146,
              rendercolor='252 208 118',rendermode=9,spawnflags=1)


def manuscript(s):
    t=next(t for t in s.tasks if t['act']=='timer')
    x,y,z=t['panel']
    rect=next(o for o in s.boxes if o.owner and o.owner.get('targetname')==t['button'])
    rect.mats[3]='xdu/ms_slot'
    obj=mobile(s,'xd_paper',(x,y+3,z),(14,2,16),'wood',disabled=0)
    from .handgoods import detail
    detail(obj)
    s.paper=(x,y+3,z)
    s.ent('env_sprite',x,y+6,z,targetname='xd_paper_light',
          model='sprites/glow01.vmt',scale=.16,renderamt=212,
          rendercolor='250 162 64',rendermode=9,spawnflags=0)


def parcel(s):
    # The racks and their two desks are EAST of the corridor. Across
    # the hall the serving trays belong to a completely different room.
    from .sector import delta
    dx,dy=delta(s,13)
    x,y,z=2732+dx,3083+dy,259
    desk=next(o for o in s.boxes if o.group=='dc' and o.b==(x-7,y-36,206,x+41,y+100,247))
    assert 'xdu/pickupdesk' in desk.mats
    s.mail=(x,y,z)
    slot=next(i for i,t in enumerate(s.tasks) if t['act']=='parcel')
    s.tasks[slot]['pos']=(x-66,y,206)
    s.waypoints[slot]=(s.tasks[slot]['label'],x-66,y,206)
    s.control('func_button',(x,y-21,z-12,x+31,y+21,z+12),'xd_express','ms_carton',
              [output('OnPressed','xd_story','RunScriptCode','TakeParcel()')],
              spawnflags=1025,wait=.7,sounds=0)
    from .handgoods import detail
    detail(s.boxes[-1])
    s.boxes[-1].nav_skip=True
    # The counter's solid USE volume never follows the courier.
    detail(mobile(s,'xd_carried_mail',(x+15,y,z),(13,10,8)))
    s.ent('env_sprite',x-2,y-18,z+8,targetname='xd_mail_pin',
          model='sprites/glow01.vmt',scale=.08,renderamt=185,
          rendercolor='255 204 112',rendermode=9,spawnflags=1)
    s.pools.append((x-29,y+12,z+63,(83,68,47),148))


def install(s):
    old=s.group,s.tier
    s.group,s.tier='scenario',0
    if s.chapter==9:manuscript(s)
    if 13 in s.ch.sectors:parcel(s)
    if s.chapter==14:
        x,y,z=next(t['pos'] for t in s.tasks if t['act']=='room')
        from .dorm_photo import TOY,DOSE
        plush(s,(x+TOY[0],y+TOY[1],z+TOY[2]))
        # Returned mail gives a small bonus without changing the 707 gate.
        s.ent('weapon_adrenaline_spawn',x+DOSE[0],y+DOSE[1],z+DOSE[2],count=1,solid=6,
            angles='0 27 90',spawnflags=2,targetname='xd_courier_dose')
        s.ent('point_template',x+DOSE[0],y+DOSE[1],z+34,targetname='xd_courier_gift',
            Template01='xd_courier_dose',spawnflags=2)
    if s.chapter==15:
        from . import aircrew
        aircrew.install(s)
    s.group,s.tier=old

