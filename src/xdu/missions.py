"""Campaign description, real map order and injection of local quest data."""
from pathlib import Path
import json
import nearby
from .chapters import CHAPTERS

VERSION='0.12.0'
CODE='120'
ADDONINFO=f'''"AddonInfo"
{{
    "addonSteamAppID"        "550"
    "addontitle"             "西电 · 失联 / Xidian 031"
    "addonversion"           "{VERSION}"
    "addonauthor"            "Xidian 031"
    "addonContent_Campaign"  "1"
    "addonContent_Map"       "1"
    "addonDescription"       "七章合作战役。从东门入校，听见钟声就往南跑。穿过海棠七楼，赶到北操场。"
}}
'''

def mission():
    return '''"mission"
{
    "Name"          "XidianSignal031"
    "Version"       "'''+CODE+'''"
    "Author"        "Xidian 031"
    "DisplayTitle"  "西电 · 失联"
    "Description"   "东门还亮着灯。沿路穿过尸群，在钟声停下前撤离。七章合作战役。"
    "OuttroImage"   "vgui/xd_signal_outro"
    "survivor_set"  "2"
    "meleeweapons"  "fireaxe;crowbar;katana;tonfa;baseball_bat;cricket_bat;knife;frying_pan;machete;golfclub;pitchfork;shovel"
    "poster"
    {
        "posterImage"             "xd_signal"
        "posterImage_widescreen"  "xd_signal_wide"
        "fullscreen"              "1"
    }
    "modes"
    {
        "coop"
        {
'''+''.join(f'''            "{ch.number}"
            {{
                "Map"         "{ch.name}"
                "DisplayName" "{ch.title}"
                "Image"       "maps/xd_select{ch.index}"
            }}
''' for ch in CHAPTERS)+'''        }
    }
}
'''

def textfile(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(value,encoding='utf8',newline='\r\n')

DIRECTOR_SCRIPTS=('xd_signal15_approach.nut','xd_signal15_finale.nut','xd_signal15_field.nut',
                  'xd_signal9_escape.nut','xd_signal4_alarm.nut')

def install(addon):
    for file in DIRECTOR_SCRIPTS:
        textfile(addon/'scripts'/'vscripts'/file,Path(__file__).with_name(file).read_text('utf8'))
    textfile(addon/'addoninfo.txt',ADDONINFO)
    textfile(addon/'missions'/'xd_signal.txt',mission())

def v(p):
    return 'Vector('+','.join(str(round(float(x),2)).removesuffix('.0') for x in p)+')'
def vs(pts):
    return '['+','.join(map(v,pts))+']'

def script(s):
    from .scenario import world, REQUIRED
    from . import watch, clock_cut, mission_focus, lane_gate, map_help
    q=lambda a:json.dumps(a,ensure_ascii=False,separators=(',',':'))
    room=next((t['pos'] for t in s.tasks if t['act']=='room'),None)
    from .sector import site
    patrol=next((n for n in s.ch.sectors if n in (1,3,6,8,11)),0)
    lines=['chapter <- '+str(s.chapter),'patrolSector <- '+str(patrol),
          'patrolOffset <- '+v((*site(s,patrol),0) if patrol else (0,0,0)),
          'siteOffset <- '+v((*getattr(s,'site_offset',(0,0)),0)),
          'roomPoint <- '+(v(room) if room else 'null'),
          'departure <- '+v((*s.start,6)),
          'exitPoint <- '+v((*s.target,6)),'platform <- '+v((*s.end,6)),
          'gateCentre <- '+(v(s.access['lane']) if hasattr(s,'access') else 'null'),
          'gateInto <- '+(v(tuple(-s.access['side'] if i==s.access['axis'] else 0 for i in range(3))) if hasattr(s,'access') else 'null'),
          'accessAt <- '+(v(s.access['pos']) if hasattr(s,'access') else 'null'),
          'aidAt <- '+(v(s.aidbox['home']) if s.chapter==11 else 'null'),
          'aidEnd <- '+(v(s.aidbox['drop']) if s.chapter==11 else 'null'),
          'mailAt <- '+(v(s.mail) if hasattr(s,'mail') else 'null'),
          'toyAt <- '+(v(s.roo) if hasattr(s,'roo') else 'null'),
          'receiptAt <- '+(v(s.receipt) if hasattr(s,'receipt') else 'null'),
          'south <- '+str(world(s,535,573,0)[1]),'timerLength <- '+str(float(watch.DURATION)),
          'failureDuration <- '+str(clock_cut.DEFEAT),'jobs <- [']
    for t in s.tasks:
        lines.append('  {title='+q(t['label'])+',at='+v(t['pos'])+
            ',act='+q(t['act'])+',r='+str(t['radius'])+',wave='+q(t['wave'])+
            ',panel='+(v(t['panel']) if t['panel'] else 'null')+'},')
    lines.append(']')
    needed=[i for i,t in enumerate(s.tasks) if t['act'] in REQUIRED]
    assert bool(needed)==hasattr(s,'access') and not (s.outgoing and s.outgoing['seal'])
    lines.append('required <- '+q(needed))
    window=[*s.outgoing['inside'],s.outgoing.get('clearance',162)] if s.outgoing else []
    lines.append('escapeRoom <- '+q(window))
    from .guideboards import PAPER_SCALE
    lines.append('paperScale <- '+str(PAPER_SCALE))
    lines.append('mapKeys <- '+q(map_help.SUFFIX))
    lines.append('mapWelcome <- '+q('西电失联  ')+'+'+q(VERSION)+'+'+q(f'    第 {s.ch.number} / 7 章    按住 Shift + R 看地图   蓝箭头表示朝向'))
    lines.extend(['chartOrigin <- '+q(s.chart['origin']),'chartScale <- '+str(round(s.chart['scale'],8)),
                  'chartFrame <- '+q(s.chart['rect'])])
    lines.append('focusInk <- '+str(sum(c<<(i*8) for i,c in enumerate(mission_focus.INK))))
    lines.append('focusSet <- {'+','.join('['+q(k)+']='+q(a) for k,a in s.focus.items())+'}')
    lines.append('objectiveKeys <- '+q([tag for tag in s.focus if (s.chapter,tag) in mission_focus.OBJECTIVES]))
    lines.append('chartGoals <- '+q(s.chart['goals']))
    lines.append('chartZones <- '+q(s.location[1]))
    lines.append('coves <- '+vs(s.lanes))
    lines.append('roomSites <- ['+','.join('['+','.join((v(pt),str(dist),v(pos),q(name)))+']'
                                               for pt,dist,pos,name in s.side_visits)+']')
    lines+=nearby.write(s)
    from . import encounters
    lines+=encounters.lines(s,q,v)
    if s.chapter==9:
        from . import escape_lanes
        lines.append(escape_lanes.emit(s,v,q))
        lines.append(Path(__file__).with_name('paper_pursuit.nut').read_text('utf8'))
    if s.chapter==14:lines.append(Path(__file__).with_name('boarding.nut').read_text('utf8'))
    for key in ('cooperate','road_packs','mementos','focus','pocket','side_visits','crossfire','transit','rescue'):
        if key=='rescue':
            if s.chapter!=15:break
            from . import last_bus
            lines.append(Path(__file__).with_name("field.nut").read_text("utf8"))
            lines.extend(last_bus.script(s,v))
            lines.append('busCut <- '+str(last_bus.CABIN_IN))
            lines.append('busStats <- '+str(last_bus.STATS))
            lines.append('busFade <- '+str(round(last_bus.RELEASE-1.3,2)))
            f=s.scavenge
            lines.extend(['radioAt <- '+v(f['radio']),'fuelPort <- '+v(f['nozzle']),
                'boardingZones <- '+q(f['boarding']),'rallyAt <- '+v(f['rally']),
                'fuelHomes <- '+vs(f['cans']),'fuelDelay <- '+str(f['respawn']),
                'fuelLimits <- '+q(f['limits']),'fuelLabels <- '+q([label.replace(' · ','') for label in f['labels']]),
                'tankPlaces <- '+vs(f['tanks']),'fuelNeed <- '+str(f['need'])])
        lines.append(Path(__file__).with_name(key+'.nut').read_text('utf8'))
    return '\n'.join(lines).replace('@@PAPER_TIME@@',watch.DURATION_TEXT)+'\n'

def write(s,addon):
    textfile(addon/'scripts'/'vscripts'/('relay_'+s.ch.name+'.nut'),script(s))

