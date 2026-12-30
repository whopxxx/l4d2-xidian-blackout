"""Flight 707. Practical rescue cabin, two escort jets and a banked climb.

Coordinates are relative to the parked Humvee, which stays on the ground.
The campaign has already awarded the escape when this sequence begins.
"""
from pathlib import Path
from source import HIDE,output
from .aircrew import SEAT
from .clock_cut import aim


def offset(p,q):
    return tuple(a+b for a,b in zip(p,q))


def seat(x,y,z):
    return offset(SEAT,(x,y,z))


# Keep the approach, the landing and the break over the track on the
# same side of the axis. The reverse happens inside the open cabin.
SHOTS=(
    (0,76,((-258,157,50),(-765,-820,285)),((-168,153,131),(-260,-195,192))),
    (2.42,67,((-404,163,143),(-242,-124,205)),((-231,49,126),(-258,-61,124))),
    (4.18,60,(seat(27,-56,29),seat(10,0,17)),(seat(3,-47,16),seat(8,0,17))),
    (6.44,78,((217,-707,105),(-198,-161,243)),((-170,-1182,179),(578,-550,723))),
    (8.54,69,((1165,-1245,666),(545,-610,507)),((3150,-3320,973),(2630,-2675,879))),
    (11.94,65,((2350,-1560,375),(2674,-2640,935)),((2700,-4300,495),(3665,-6960,1570))),
)
CABIN_IN=SHOTS[2][0]
CABIN_OUT=SHOTS[3][0]
RELEASE=15.95
STATS=round(RELEASE-.65,2)
CAMERA_OFF=RELEASE+5

# Time, position and attitude. Flare to a hover, yaw away from the team,
# climb nose down and roll into the long turn across the stadium.
PATH=(
    (0,(-1470,-2150,635),(8,56,-17)),
    (1.10,(-587,-848,372),(-6,55,-6)),
    (2.42,(-246,-157,136),(-10,28,4)),
    (3.50,(-254,-111,76),(-2,8,2)),
    (4.18,(-255,-103,55),(0,5,0)),
    (5.18,(-255,-103,55),(0,5,0)),
    (6.44,(-222,-155,130),(7,-24,-6)),
    (7.80,(122,-388,398),(10,-30,-14)),
    (9.00,(774,-804,555),(6,-31,5)),
    (10.50,(1807,-1510,680),(6,-42,15)),
    (11.94,(2674,-2640,844),(4,-58,18)),
    (13.25,(3270,-4050,1010),(3,-76,12)),
    (14.90,(3440,-5840,1440),(-6,-87,3)),
    (16.40,(3480,-7380,1910),(-2,-89,-4)),
)

# Beyond the pickup pad, safely below and behind the departing flight.
# Particle effects only. No blast damage, physics or game Director event.
RIPPLE=(
    (8.65,(-130,-427,14)),
    (9.02,(385,-394,24)),
    (9.48,(706,-980,28)),
    (10.10,(1178,-697,34)),
    (10.77,(1310,-1424,32)),
    (11.29,(2050,-1354,24)),
    (12.38,(4205,-3310,25)),
    (12.94,(1140,-3705,45)),
)


def script(s,vector):
    track=','.join(f'[{t},{vector(offset(s.scavenge["truck"],p))},{vector(a)}]' for t,p,a in PATH)
    yield 'airTrack <- ['+track+']'
    yield 'cabinAt <- '+str(CABIN_IN-.03)
    yield Path(__file__).with_name('airlift.nut').read_text('utf8')


def credits():
    """Restrained lettering behind the game's white statistics crawl."""
    from materials import canvas, label
    im,d=canvas('#000000',1024,256)
    red,amber='#74241f','#965923'
    label(d,(512,100),'西 电     失 联',684,140,red)
    d.ellipse((499,94,525,120),fill=amber)
    for radius in (30,45,60):
        b=(512-radius,107-radius,512+radius,107+radius)
        for a in (-36,144):
            d.arc(b,a,a+72,fill=red,width=6)
    for x in (62,804):
        d.line((x,210,x+158,210),fill=red,width=3)
        d.ellipse((x-6,204,x+6,216),fill=amber)
        d.ellipse((x+152,204,x+164,216),fill=amber)
    label(d,(444,208),'X I D I A N   B L A C K O U T',386,30,red)
    d.rounded_rectangle((675,188,759,228),6,fill=amber)
    label(d,(717,207),'707',69,32,'#100a07')
    return im


def install(s):
    from . import flight_medic
    truck=s.scavenge['truck']
    def at(p):return offset(truck,p)
    events=[]
    startup=[]
    def cue(t,name,action,value=''):
        events.append((t,output('OnTrigger','xd_'+name,action,value,round(t,3),1)))
    def entity(kind,name,p,**kw):
        return s.ent(kind,*at(p),targetname='xd_'+name,**kw)
    def sprite(name,p,rgb,size,**kw):
        entity('env_sprite',name,p,model='sprites/glow01.vmt',rendercolor=rgb,
               rendermode=9,scale=size,renderamt=240,spawnflags=0,**kw)
    def light(name,p,rgb,radius,start,end,power=2,**kw):
        entity('light_dynamic',name,p,_light=rgb+' 176',rendercolor=rgb,
               brightness=power,distance=radius,angles='0 0 0',_inner_cone=0,
               _cone=0,style=0,spawnflags=0,**kw)
        startup.append(output('OnMapSpawn','xd_'+name,'TurnOff'))
        cue(start,name,'TurnOn')
        cue(end,name,'TurnOff')
    def particle(name,p,fx,t,stop=RELEASE):
        entity('info_particle_system',name,p,effect_name=fx,start_active=0)
        cue(t,name,'Start')
        cue(stop,name,'Stop')
    def fx(name,sound,t,level=7):
        entity('ambient_generic',name,(0,0,115),message=sound,
               spawnflags=49,health=level,radius=3200)
        cue(t,name,'PlaySound')

    # Build the hierarchy with zero rotation. Submodels, the signalman
    # and the light rig then all use the same local aircraft axes.
    home=PATH[0][1]
    def nose(x,y,z):return offset(home,(x,y,z))
    entity('prop_dynamic_override','pilot',home,
           model='models/props_vehicles/chopper_generic.mdl',DefaultAnim='hover',
           angles='0 0 0',StartDisabled=1,solid=0,disableshadows=1,fademindist=-1)
    entity('prop_dynamic_override','medic',offset(home,flight_medic.BOOT),
           model=flight_medic.MODEL+'.mdl',parentname='xd_pilot',DefaultAnim='brace',
           angles='0 0 0',StartDisabled=1,solid=0,disableshadows=1,fademindist=-1)
    cue(.08,'medic','Enable')
    cue(.12,'medic','SetAnimation','signal')
    cue(RELEASE,'medic','Disable')
    cue(0,'clear','HideSprite')
    cue(.04,'pilot','Enable')
    cue(.05,'pilot','SetAnimation','hover')
    for p,rgb,scale,tag in (
        ((157,0,50),'216 244 255',1.45,'nose'),
        ((-328,0,133),'255 55 24',1.28,'tail'),
        ((-92,-46,72),'62 255 206',.47,'nav'),
        ((-92,46,72),'255 69 22',.47,'nav')):
        sprite(tag,nose(*p),rgb,scale,parentname='xd_pilot')
    cue(.05,'nose','ShowSprite')
    cue(.05,'nav','ShowSprite')
    # The lens is looking straight through both hatches during the
    # pickup. Blink the far-side strobes off behind the door jamb.
    cue(SHOTS[1][0],'nav','HideSprite')
    cue(CABIN_IN,'nav','ShowSprite')
    for i in range(17):
        cue(.19+i*.91,'tail','ShowSprite')
        cue(.32+i*.91,'tail','HideSprite')
    entity('beam_spotlight','search',nose(136,-4,28),angles='50 0 0',spawnflags=0,
           parentname='xd_pilot',spotlightlength=935,spotlightwidth=102,
           rendercolor='201 233 255',renderamt=193,rendermode=5)
    cue(0,'search','LightOn')
    cue(9.1,'search','LightOff')
    light('blue_edge',nose(118,-95,93),'117 198 255',402,.04,RELEASE,4,parentname='xd_pilot')
    light('gold_edge',nose(-71,111,104),'255 124 49',370,.05,RELEASE,4,parentname='xd_pilot')

    light('windshield',nose(130,102,73),'108 200 255',325,.04,RELEASE,4,parentname='xd_pilot')
    light('door',nose(2,6,99),'255 131 58',129,.04,RELEASE,2,parentname='xd_pilot')
    # Put the moon behind the rotor, below the sky ceiling. The moving
    # helicopter and smoke obscure its additive surface in world space.
    mx,my,mz=4660,-8250,2720
    s.control('func_brush',(*at((mx-1152,my-1,mz-1152)),*at((mx+1152,my+1,mz+1152))),
              'xd_moon',HIDE,[],StartDisabled=1,Solidity=1,disableshadows=1)
    s.boxes[-1].mats[3]='xdu/signal__moon'
    s.boxes[-1].nav_skip=True
    cue(11.91,'moon','Enable')
    # Let the title fade to black before taking down the sky backdrop.
    cue(CAMERA_OFF,'moon','Disable')

    # Signal flares frame the gap between the track fence and the truck.
    for i,p in enumerate(((-395,-280,12),(-64,-145,9))):
        particle('flare'+str(i),p,'flare_burning',.02)
        sprite('smoulder',offset(p,(0,0,11)),'255 57 28',1.35)
        light('pad'+str(i),offset(p,(0,0,42)),'255 64 25',325,.05,7.90)
    cue(.02,'smoulder','ShowSprite')
    cue(8.0,'smoulder','HideSprite')

    # The belted passenger looks out of the open hatch over the field.
    for name in ('cabin_*','plush','stitch*'):
        cue(CABIN_IN-.05,name,'Enable')
        cue(CABIN_OUT+.04,name,'Disable')
    cue(CABIN_OUT+.04,'patch','Disable')
    light('seat_lamp',seat(-11,-18,35),'118 204 251',62,CABIN_IN-.04,CABIN_OUT)
    light('seat_warm',seat(14,-13,23),'255 109 43',57,CABIN_IN+.78,CABIN_OUT)
    particle('signal',seat(51,93,-48),'flare_burning',CABIN_IN-.09,CABIN_OUT)

    # The paired escorts pass left-to-right through the opening above
    # the pad. Linear travel keeps the fast crossing smooth on clients.
    for i,(delay,y,z) in enumerate(((6.48,199,1096),(7.32,708,1216))):
        tag='escort'+str(i)
        p=(-2110,y,z)
        lo=at(offset(p,(-3,-3,-3)))
        hi=at(offset(p,(3,3,3)))
        s.control('func_movelinear',(*lo,*hi),'xd_'+tag,HIDE,[],
                  movedir='0 0 0',movedistance=6900,speed=1730,spawnflags=8,
                  startposition=0,blockdamage=0)
        s.boxes[-1].nav_skip=True
        entity('prop_dynamic_override','jet'+str(i),p,model='models/f18/f18.mdl',
               angles='0 0 -8',DefaultAnim='idle',StartDisabled=1,solid=0,
               parentname='xd_'+tag,disableshadows=1,fademindist=-1)
        # Edge light on the near wing. The second jet clears both the
        # lead's exhaust and the helicopter rotor in the tracking shot.
        light('wing'+str(i),offset(p,(128,-138,-135)),'97 166 255',405,
              delay,delay+2.15,4,parentname='xd_'+tag)
        cue(delay,'jet'+str(i),'Enable')
        cue(delay+.01,tag,'Open')
        cue(delay+3.95,'jet'+str(i),'Disable')
        fx('pass'+str(i),'animation/jets/jet_by_0'+str(i+1)+'_lr.wav',delay+.25,8)

    for i,(t,p) in enumerate(RIPPLE):
        n=str(i)
        particle('flash'+n,p,'explosion_huge',t)
        particle('burn'+n,p,'fire_large_01',t+.08)
        light('hot'+n,offset(p,(0,0,134)),'255 110 35',706,t,t+.63)
        if i in (0,2,4,6):
            fx('boom'+n,'ambient/explosions/explode_'+str(1+i%3)+'.wav',t+.18,8)

    s.ent('logic_auto',*at((0,0,135)),spawnflags=0,out=startup)
    entity('ambient_generic','rotor',(0,0,138),spawnflags=17,
           message='vehicles/helicopter/helicopter_loop09louder.wav',health=8,radius=3200)
    cue(0,'rotor','PlaySound')
    cue(CABIN_IN,'rotor','Volume','4')
    cue(CABIN_OUT,'rotor','Volume','8')
    cue(RELEASE-2.8,'rotor','FadeOut','2.4')
    cue(RELEASE,'rotor','StopSound')
    fx('arrival','ambient/machines/heli_pass_quick1.wav',0)
    fx('hatch','animation/c130_door_open.wav',3.91,6)
    fx('buckle','buttons/button14.wav',5.19,6)
    for i,(start,fov,first,last) in enumerate(SHOTS):
        stop=SHOTS[i+1][0] if i+1<len(SHOTS) else RELEASE
        name='aircam'+str(i)
        for end,(eye,point) in enumerate((first,last)):
            entity('point_viewcontrol_multiplayer',name+('_to' if end else ''),eye,
                   spawnflags=end,angles=aim(eye,point),interp_time=round(stop-start,3),
                   fov=fov,fov_rate=1,**({} if end else dict(target_entity='xd_'+name+'_to')))
        cue(start+.003,name,'Enable')
        cue(start+.04,name,'StartMovement')
        cue(stop if i+1<len(SHOTS) else CAMERA_OFF,name,'Disable')
    entity('logic_relay','last_bus',(0,0,135),spawnflags=0,
           out=[event for _,event in sorted(events,key=lambda pair:pair[0])])
