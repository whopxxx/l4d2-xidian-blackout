"""Manuscript and toy handoff, grounding and chapter transition fixtures."""

PAPER="""
local a=Human(1,departure),b=Human(2,departure),bot=Human(3,departure)
bot.bot=true
roster=[a,b,bot]
tick()
a.at=jobs[required[0]].at
b.at=a.at+Vector(171,0,0)
activator <- a
Press(required[0])
check(manuscriptHolder==a && index==required[1] && clockEnd>0,"pickup")
tick()
"""
FLOOR="""
// A supported flat floor, an off-edge trace miss, or too steep for a carrier.
supported <- true
steep <- false
grounded <- true
NetProps.GetPropInt=function(h,name){return name=="m_fFlags"?(grounded?1:0):1}
TraceLine=function(t){
    t.hit<-false
    if((t.end-t.start).Length2D()<0.001 && fabs(t.start.z-t.end.z-26.0)<0.01 && supported){
        t.hit=true
        t.fraction<-8.0/26.0
        t.plane_normal<-steep?Vector(0.8,0,0.6):Vector(0,0,1)
    }
}
"""
TOY="""
local a=Human(1,toyAt+Vector(-76,0,-31)),b=Human(2,departure),bot=Human(3,departure)
bot.bot=true
roster=[a,b,bot]
tick()
activator <- a
TakeParcel()
RescueToy()
check(keptToy && toyHolder==a && exitState==1 && mem.toy,"toy pickup")
"""

def cases():
    result=[]
    def run(ch,name,code):
        result.append((ch,name,code))
    for cause in ['a.down=true','a.dead=true','a.bot=true','roster=[b,bot]']:
        run(9,'drag / edge / '+cause,FLOOR+PAPER+"""
    local old=Item("xd_packet").GetOrigin()
    a.held=true
    a.at=a.at+Vector(480,0,0)
    tick(0.6)
    CargoFrame()
    check((Item("xd_packet").GetOrigin()-old).Length()>470 && (manuscriptLast-a.at).Length()<1 && manuscriptHolder==a && manuscriptDrop==null,"grapple desync")
    local edge=a.at
    grounded=false
    a.at=edge+Vector(90,0,45)
    tick()
    check((manuscriptLast-edge).Length()<1,"air")
    grounded=true
    supported=false
    a.at=edge+Vector(100,0,-48)
    tick()
    check((manuscriptLast-edge).Length()<1,"void")
    supported=true
    steep=true
    a.at=edge+Vector(110,0,-35)
    tick()
    check((manuscriptLast-edge).Length()<1,"steep")
    """+cause+"""
    tick()
    check((manuscriptDrop-edge).Length()<2 && (manuscriptDrop-old).Length()>470 && manuscriptHolder==null && Fired("xd_paper_light.ShowSprite")==1,"drop once at last good ground")
    tick()
    check(Fired("xd_paper_light.ShowSprite")==1,"single drop")
    local first=manuscriptDrop
    steep=false
    grounded=false
    b.at=edge+Vector(0,0,31)
    b.key=32
    tick(0.55)
    check(manuscriptHolder==b && manuscriptDrop==null,"second holder")
    b.down=true
    tick()
    check((manuscriptDrop-first).Length()<0.1,"recovery in midair lost the ground")
    """)
    run(9,'first pickup in air uses desk',FLOOR+'grounded=false\n'+PAPER.replace('a.at=jobs[required[0]].at','a.at=jobs[required[0]].at+Vector(14,0,19)')+"""
    a.dead=true
    tick()
    check((manuscriptDrop-jobs[required[0]].at).Length()<2,"desk anchor")
    """)
    run(9,'grapple not a delivery',FLOOR+PAPER+"""
    a.at=jobs[required[1]].at
    Press(required[1])
    a.at=jobs[required[2]].at
    b.at=a.at+Vector(88,0,0)
    a.held=true
    tick()
    check(!manuscriptSafe && manuscriptHolder==a && manuscriptDrop==null && exitState==0,"held delivery")
    a.held=false
    tick()
    check(manuscriptSafe && !manuscriptHolder && exitState==1 && !Fired("xd_paper_light.ShowSprite"),"released")
    """)
    run(9,'gate updates after drop, recovery, deposit; no repeat',FLOOR+PAPER+"""
    a.at=jobs[required[1]].at
    Press(required[1])
    b.at=accessAt-Vector(40,0,46)
    tick()
    check(chats.top()=="护送持稿人到南侧林道"+mapKeys,"escort")
    a.down=true
    tick()
    check(chats.top().find("论文掉落")==0,"dropped")
    local count=chats.len()
    tick()
    check(chats.len()==count,"spam")
    a.down=false
    a.key=32
    tick(0.55)
    check(chats.top()=="护送持稿人到南侧林道"+mapKeys,"recovered")
    a.key=0
    a.at=jobs[required[2]].at
    tick()
    check(chats.top()=="论文已入箱  全队撤过南线"+mapKeys && manuscriptSafe && !exitState,"deposit direction")
    count=chats.len()
    tick()
    check(chats.len()==count,"repeated deposit")
    local c=Human(2,b.at)
    roster=[a,c,bot]
    tick()
    check(chats.len()==count+1 && chats.top().find("论文已入箱")==0,"replacement gets instruction")
    """)
    run(9,'drop before power',FLOOR+PAPER+"""
    a.down=true
    tick()
    b.at=jobs[required[1]].at
    activator=b
    Press(required[1])
    check(chats.top().find("回路已接通  先")==0,"wrong power")
    """)
    for coord in ['Vector(210,0,-1.77)','Vector(0,0,154.23)','Vector(0,0,-1.77)']:
        run(9,'dropped pin in front '+coord,FLOOR+PAPER+"""
    a.down=true
    tick()
    b.at=manuscriptDrop+"""+coord+"""
    b.key=131072+8192
    tick(0.35)
    tick(0.6)
    check(cargoInk[0]==5 && cargoMark[0] && !paperMapBroken,"hidden drop")
    local front=b.EyeAngles().Forward()
    check((Item("xd_spot0").GetOrigin()-Item("xd_cargo0").GetOrigin()).Dot(front)>0.12*paperScale,"behind spot")
    b.key=0
    tick()
    check(!cargoMark[0] && !cargoInk[0],"ghost")
    """)
    run(14,'all substitutes pinned or bot then reconnect',TOY+"""
    roster=[b,bot]
    b.held=true
    tick()
    check(keptToy && toyHolder!=b && exitState==1,"handed to pinned")
    local c=Human(1,departure)
    roster=[c,b,bot]
    tick()
    check(toyHolder==c && keptToy && mem.toy && exitState==1 && Fired("xd_gates_open.Trigger")==1,"rejoin")
    """)
    run(14,'retry stale toy must pick up again',"""
    mem={parcel=true,toy=true}
    local a=Human(1,toyAt+Vector(-76,0,-31))
    roster=[a]
    tick()
    check(!keptParcel && !mem.parcel && !keptToy && !mem.toy && exitState==0,"retry bypass")
    activator <- a
    RescueToy()
    check(!keptToy && !progress,"skipped parcel on retry")
    a.at=jobs[index].at;TakeParcel()
    a.at=toyAt+Vector(-76,0,-31);RescueToy()
    check(keptToy && toyHolder==a && mem.toy && exitState==1,"retry lost")
    """)
    run(15,'continue with toy',"""
    mem={parcel=false,toy=true}
    roster=[Human(1,departure)]
    tick()
    check(keptToy && !keptParcel && !Fired("xd_plush.Enable"),"toy in flight only")
    """)
    run(15,'fresh empty table',"""
    roster=[Human(1,departure)]
    tick()
    check(!keptToy && !Fired("xd_plush.Enable"),"stale toy")
    """)
    run(9,'two simultaneous helpers favour aim',FLOOR+PAPER+"""
a.down=true
tick()
a.down=false
a.at=manuscriptDrop-Vector(0,0,2)
a.aim=Vector(1,0,0)
b.at=manuscriptDrop-Vector(28,0,2)
b.aim=Vector(0.41,0,-0.91)
a.key=32;b.key=32
tick(0.55)
check(manuscriptHolder==b,"aim beats player order")
""")
    run(9,'revive is never a pickup',FLOOR+PAPER+"""
a.down=true
tick()
b.at=manuscriptDrop-Vector(0,0,2)
b.rescuing=a;b.key=32
tick(0.55)
check(manuscriptHolder==null,"picked up during rescue")
b.rescuing=null;a.down=false
tick()
check(manuscriptHolder==null,"still holding USE")
b.key=0;tick()
b.key=32;tick()
check(manuscriptHolder==b,"fresh press ignored")
""")
    run(9,'release map keys while down',FLOOR+PAPER+"""
a.key=32+131072;tick()
a.down=true;tick()
a.key=0;tick()
a.down=false;a.key=32
tick(0.55)
check(manuscriptHolder==a,"stale latch after being helped up")
""")
    for mode in ('native','poll'):
        event='activator <- a; RescueToy()' if mode=='native' else ''
        run(14,'revive in front of case '+mode,"""
local a=Human(1,toyAt+Vector(-78,0,-31)),b=Human(2,toyAt+Vector(-42,0,-31))
roster=[a,b]
b.down=true
a.aim=Vector(0.98,0.,-0.199)
tick()
TakeParcel()
a.rescuing=b;a.key=32
"""+event+"""
tick()
check(!keptToy && !Fired("xd_gates_open.Trigger"),"revive unlocked the gate")
a.rescuing=null;b.down=false
tick()
check(!keptToy,"lingering USE picked up toy")
a.key=0;tick()
a.key=32;tick()
check(keptToy && toyHolder==a && Fired("xd_gates_open.Trigger")==1,"new use failed")
""")
    run(9,'reviving near the clock does not start a deadline',"""
local a=Human(1,departure),b=Human(2,departure)
roster=[a,b]
tick()
a.at=jobs[required[0]].at;b.at=a.at+Vector(32,0,0)
b.down=true;a.rescuing=b;a.key=32
activator <- a
Press(required[0])
check(manuscriptHolder==null && clockEnd<=0,"revive started timer")
a.rescuing=null;b.down=false
tick()
Press(required[0])
check(manuscriptHolder==null && clockEnd<=0,"stale use started timer")
a.key=0;tick()
a.key=32;Press(required[0])
check(manuscriptHolder==a && clockEnd>0,"missing start on fresh press")
""")
    return result
