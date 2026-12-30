"""Execute packaged VScript with deterministic stand-ins for native entities.

These are script regressions and deliberately not a substitute for running
the BSP, the native Director, input traces, or a multiplayer listen server.
Run with python src/xdu/story_check.py [directory containing relay scripts].
"""
from pathlib import Path
import sys
import squirrel

if not __package__:sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from xdu import chapters

SCENE=r'''
class Vector {
    x=0.;y=0.;z=0.
    constructor(a,b,c){x=a;y=b;z=c}
    function _mul(b){return Vector(x*b,y*b,z*b)}
    function _sub(b){return Vector(x-b.x,y-b.y,z-b.z)}
    function _add(b){return Vector(x+b.x,y+b.y,z+b.z)}
    function Length2D(){return sqrt(x*x+y*y)}
    function Length(){return sqrt(x*x+y*y+z*z)}
    function Dot(b){return x*b.x+y*b.y+z*b.z}
    function _tostring(){return x+","+y+","+z}
}
function QAngle(pitch,yaw,roll){return Vector(pitch,yaw,roll)}
class Human {
    id=0;at=null;down=false;dead=false;bot=false;key=0;eyeHeight=64
    constructor(n,p){id=n;at=p}
    function GetOrigin(){return at}
    function IsDead(){return dead}
    function SetOrigin(p){at=p}
    function SetVelocity(v){}
    held=false;health=100;buffer=0.0;rescuing=null
    function IsIncapacitated(){return down}
    function IsDominatedBySpecialInfected(){return held}
    function GetHealth(){return health}
    function GetHealthBuffer(){return buffer}
    survivor=true;zombieType=0;aim=null;vm=null
    function IsSurvivor(){return survivor}
    function GetZombieType(){return zombieType}
    function IsValid(){return true}
    function GetClassname(){return "player"}
    function GetForwardVector(){return Vector(1.,0.,0.)}
    function GetEntityIndex(){return id}
    function EyePosition(){return at+Vector(0,0,eyeHeight)}
    function EyeAngles(){
        local look=aim==null?Vector(1.,0.,0.):aim
        return {x=atan2(-look.z,look.Length2D())*57.2957795,
                y=atan2(look.y,look.x)*57.2957795,
                Forward=function(){return look}}
    }
    speed=0.0
    function GetVelocity(){return Vector(speed,0,0)}
    function GetButtonMask(){return key}
    function TakeDamage(n,t,h){if(n>500)dead=true}
}
class Entity {
    at=null;name="";angles=null;props=null;writes=0;valid=true
    constructor(tag){
        at=Vector(0,0,0);name=tag;angles=Vector(0,0,0)
        props={["m_flModelScale"]=1.0,["m_Glow.m_iGlowType"]=0,
               ["m_Glow.m_nGlowRange"]=0,["m_Glow.m_nGlowRangeMin"]=0,
               ["m_Glow.m_glowColorOverride"]=0}
    }
    function SetLocalOrigin(p){at=p}
    function SetOrigin(p){at=p}
    function GetOrigin(){return at}
    function GetName(){return name}
    function IsValid(){return valid}
    function GetCenter(){return at}
    function SetLocalAngles(q){angles=q}
    function SetAngles(q){angles=q}
    function GetAngles(){return angles}
    function SetForwardVector(v){}
    function __KeyValueFromString(k,v){}
}
class TestCan {
    id=73;at=null;lost=false;held=null;name="";props=null;writes=0
    angles=null;offset=null
    constructor(pos,home=0,serial=73){
        id=serial;at=pos
        angles=Vector(0,home*47,0);offset=Vector(0,0,0)
        props={["m_nSkin"]=1,["m_Glow.m_iGlowType"]=3,["m_Glow.m_nGlowRange"]=0,
               ["m_Glow.m_nGlowRangeMin"]=0,["m_Glow.m_glowColorOverride"]=0xFFFFFF}
    }
    function GetOrigin(){return at}
    function GetCenter(){return at+offset}
    function GetAngles(){return angles}
    function GetName(){return name}
    function GetClassname(){return "weapon_gascan"}
    function GetEntityIndex(){return id}
    function IsValid(){return !lost}
    function Kill(){lost=true}
}
function IsPlayerABot(p){return p.bot}
clock <- 1.0
Director <- {pending=0,GetPendingMobCount=function(){return pending}}
roster <- []
commands <- {}
chats <- []
objects <- {}
mem <- {}
function Time(){return clock}
function printl(s){}
wall <- false
function TraceLine(t){t.hit<-wall;if(wall)t.fraction<-0.1}
function RandomFloat(a,b){return a}
function RandomInt(a,b){return a}
function ClientPrint(target,channel,s){if(channel==3)chats.append(s)}
function RestoreTable(name,t){foreach(k,v in mem)t[k]<-v}
function SaveTable(name,t){mem=t}
function EntFire(name,act,arg="",delay=0.,activator=null){
    local k=name+"."+act
    if(!(k in commands))commands[k]<-0
    commands[k]++
}
function Fired(k){
    return k in commands?commands[k]:0
}
nearbyDanger <- false
threats <- []
crowd <- []
Entities <- {
    FindByClassnameWithin=function(e,k,p,r){
        if(nearbyDanger && e==null)return Human(64,p)
        local ready=e==null
        foreach(h in threats){
            if(ready && h.kind==k && (h.actor.at-p).Length()<=r)return h.actor
            if(h.actor==e)ready=true
        }
        return null
    },
    FindByName=function(prev,name){
        if(prev!=null || name.find("xd_dress_")==0)return null
        if(!(name in objects))objects[name]<-Entity(name)
        return objects[name]
    },
    FindByClassname=function(prev,tag){
        if(tag!="player" && tag!="infected")return null
        local ready=prev==null
        foreach(p in (tag=="player"?roster:crowd)){if(ready)return p;if(p==prev)ready=true}
        return null
    }
}
NetProps <- {
    GetPropEntityArray=function(h,name,i){return h.vm},
    GetPropEntity=function(h,name){return name=="m_reviveTarget"?h.rescuing:h.held},
    GetPropInt=function(h,name){return h instanceof Human?1:h.props[name]},
    SetPropInt=function(h,name,n){h.props[name]=n;h.writes++},
    SetPropFloat=function(h,name,n){h.props[name]=n;h.writes++}
}
function check(test,message){if(!test)throw message}
function tick(seconds=0.25){clock+=seconds;Step()}
'''

RUN=r'''
local a=Human(1,departure)
local b=Human(2,departure)
local bot=Human(3,departure)
bot.bot=true
roster=[a,b,bot]
// Drive the additional flank decisions with varying pressure, without
// firing entity outputs or suppressing normal chapter events.
if(chapter==1){
    local t=90.
    Assess(t,roster)
    check(breather==0,"healthy survivors")
    a.held=true;reserve=5;Assess(t+1,roster)
    check(breather==t+23 && reserve==0,"special grapple")
    a.held=false;b.down=true;Assess(t+2,roster)
    check(breather==t+32,"incap recovery")
    b.down=false;Director.pending=12;Assess(t+24,roster)
    check(breather==t+46,"pending mob")
    Director.pending=0;a.health=20;b.health=18;Assess(t+25,roster)
    check(breather==t+49,"low health")
    b.buffer=38;Assess(t+52,roster)
    check(breather==t+49,"pills")
    Assess(t+54,[a,b])
    check(breather==t+90,"team loss")
    a.health=100;b.health=100;b.buffer=0
    assessAt=0.;knownSurvivors=0;breather=0.
}
if(chapter==14)mem={parcel=(scenario!="nodelivery"),toy=true}
if(chapter==15)mem={parcel=true,toy=true}
if(chapter==1 && scenario=="before")Press(1)
tick()
check(printed,"startup")
local first=index
local n=chats.len()
for(local j=0;j<8;j++)tick()
check(chats.len()==n && Fired("xd_hint.ShowHint")==0,"unsolicited travel hints")
// Replay two held frames without advancing the chapter clock. USE,
// RELOAD and WALK alone, and firing while holding the map keys, stay clear.
foreach(pair in [[32,8192],[131072,131072+8192+1]]){
    a.key=pair[0];b.key=pair[1]
    PocketMaps([a,b],Time()-0.5)
    PocketMaps([a,b],Time())
    check(!Fired("xd_board0.Enable") && !Fired("xd_board1.Enable"),"unintended map")
}
a.key=32+131072
b.key=8192+131072
for(local j=0;j<4;j++)tick()
check(Fired("xd_board0.Enable")==1 && Fired("xd_board1.Enable")==1,"concurrent maps")
check(Fired("xd_spot0.Enable")==1 && !paperMapBroken,"position map")
a.key=0;b.key=0
tick()
check(Fired("xd_board0.Disable")==1 && Fired("xd_board1.Disable")==1,"map release")
if(chapter==1){
    local quiet=false
    // A busy team must still be able to open the gate immediately.
    if(scenario=="pinnedGate"){b.held=true;quiet=true}
    if(scenario=="downGate"){b.down=true;quiet=true}
    if(scenario=="weakGate"){a.health=25;b.health=18;quiet=true}
    if(scenario=="bufferGate"){a.health=28;b.health=14;a.buffer=12.0}
    if(scenario=="pendingGate"){Director.pending=4;quiet=true}
    if(scenario=="tankGate"){
        local tank=Human(9,departure)
        tank.survivor=false;tank.zombieType=8;roster.append(tank);quiet=true
    }
    if(scenario=="nearGate" || scenario=="fullGate" || scenario=="lightGate"){
        local ncommon=scenario=="fullGate"?24:scenario=="lightGate"?7:8
        local delta=ncommon>=24?3300:850
        for(local k=0;k<ncommon;k++)crowd.append(Human(40+k,departure+Vector(12*k,delta,0)))
        quiet=ncommon>=8
    }
    // Nobody ever visited the other landmarks.
    if(scenario!="before"){
        check(jobs[first].act=="switch" && required.len()==2,"switch first")
        Press(required[1])
        check(!progress && !exitState,"cannot drain before power")
        a.at=jobs[first].at
        tick()
        check(progress==0,"walking alone opened access")
        Press(first)
    }
    Press(required[0])
    check(progress==1 && index==required[1] && !exitState && Fired("xd_first_open.Trigger")==1 &&
          !Fired("xd_gates_open.Trigger") && FocusTask()=="pump","power should only unlock gym")
    check(Fired("director.ForcePanicEvent")== (quiet?0:1),"overlapping or missing event")
    if(quiet){
        check(reserve==0 && breather>=Time()+29.0,"pause supplemental spawns")
        b.held=false;b.down=false;Director.pending=0;crowd.clear()
        a.health=100;b.health=100
        tick(48.0)
        Press(required[0])
        check(Fired("director.ForcePanicEvent")==0,"skipped event must not queue")
    }
    a.at=jobs[required[1]].at
    Press(required[1]);Press(required[1])
    check(exitState==1 && progress==2 && Fired("xd_gates_open.Trigger")==1,"drain bypass / duplicate")
}else if(chapter==4){
    check(!exitState && required.len()==1 && jobs[first].act=="alarm","no street lock")
    a.at=siteOffset+Vector(-742,4930,0);tick();tick(61)
    check(streetOn && !streetSpent && !exitState,"street timed bypass")
    QuietStreet();QuietStreet()
    check(progress==1 && exitState==1 && Fired("xd_gates_open.Trigger")==1,"alarm reset")
}else if(chapter==5){
    check(!exitState && jobs[first].act=="lock","no lock")
    a.at=jobs[first].at;tick();Press(first);tick()
    check(!exitState,"use or touch broke lock")
    BreakLock();BreakLock()
    check(exitState==1 && progress==1 && Fired("xd_gates_open.Trigger")==1,"broken lock")
}else if(chapter==11){
    check(!exitState && jobs[first].act=="aid" && required.len()==2,"aid task")
    a.at=jobs[first].at;tick()
    check(aidHolder==a && !exitState && jobs[index].act=="triage","pickup")
    b.at=jobs[index].at;tick()
    check(!exitState && !aidDone,"wrong courier")
    a.at=b.at;tick();tick()
    check(aidDone && progress==2 && exitState==1 && Fired("xd_gates_open.Trigger")==1,"delivery")
}else if(chapter==9){
    check(index==required[0] && required.len()==3,"paper first")
    a.at=jobs[required[0]].at
    activator <- a
    b.at=departure+Vector(0,0,4050)
    Press(required[1])
    local heard=chats.len()
    Press(required[0])
    if(scenario=="queue"){
        check(chats.len()==heard+1,"waiting notice suppressed by early gate")
        for(local k=0;k<12;k++){tick(0.9);Press(required[0])}
        check(chats.len()==heard+3,"waiting notice repeated or cooldown starved")
    }
    check(clockEnd<0 && index==required[0],"armed out of order or separated")
    b.at=a.at+Vector(171,0,0)
    if(scenario=="counter"){
        // With everyone in range an AI, a blocked line of sight, a
        // distant operator or an un-actionable player cannot claim it.
        activator=bot;Press(required[0])
        activator=b;Press(required[0])
        activator=a
        wall=true;Press(required[0]);wall=false
        a.held=true;Press(required[0]);a.held=false
        a.key=131072+32;Press(required[0])
        a.key=32;Press(required[0])
        check(!manuscriptHolder && clockEnd<0,"invalid desk activator")
        a.key=0;tick()
        b.at=jobs[required[0]].at+Vector(0,-11,0)
    }
    if(scenario=="reach"){
        activator=null
        b.at=jobs[required[0]].at+Vector(0,-8,0)
        Press(required[0])
        a.key=32;Press(required[0])
        check(!manuscriptHolder && clockEnd<0,"nameless relay without aimed use")
        a.aim=Vector(0,-0.94,-0.342)
    }
    if(scenario=="downed"){
        b.down=true
        Press(required[0])
        check(clockEnd<0 && index==required[0],"a downed player must be rescued before pickup")
        b.down=false
    }
    Press(required[0])
    check(manuscriptHolder==a && index==required[1] && clockEnd==Time()+150,"receipt")
    check(paperRun && Fired("director.BeginScript")==1 && !Fired("director.ForcePanicEvent"),"one live chase on pickup")
    check(clockPanel==0 && Fired("xd_seconds_0.StartOverlays")==1,"timer starts on pickup")
    check(Fired("xd_folio_straps.Enable")==1,"folio webbing follows the carrier")
    check(Fired("xd_packet.Enable")==1 && Fired("xd_paper.Disable")==1,"single portable folio")
    a.key=0
    tick()
    if(scenario=="timeout"){
        a.key=131072+8192
        tick();tick(0.6)
        check(paperSlots[0]==a && cargoInk[0]==1,"personal note on open sheet")
        local before=chats.len()
        local deadline=clockEnd
        tick(deadline-Time()-0.5)
        check(lostAt<0 && secondsLeft==1 && clockPanel==14,"last second still playable")
        check(Fired("xd_seconds_14.StartOverlays")==1,"last panel exists")
        tick(deadline-Time())
        check(lostAt>0 && !a.dead && paperSlots[0]==null && !cargoInk[0],"grace and map hidden")
        check(clockPanel==-1 && Fired("xd_seconds_0.StopOverlays")==1 && Fired("xd_seconds_14.StopOverlays")==1,"timeout clears clock")
        check(!paperRun && Fired("director.EndScript")==1,"no chase during timeout cut")
        check(chats.len()==before && Fired("xd_final_cut.Trigger")==1,"one cut without chat")
        tick(failureDuration-0.12)
        check(!a.dead && !b.dead && !bot.dead,"survivors wait for final fade")
        tick(0.25)
        check(a.dead && b.dead && bot.dead && exitState==0,"timeout defeat")
        foreach(name in ["xd_cut0","xd_cut1","xd_cut2"])
            check(Fired(name+".Disable")==1,"camera released")
        return 1
    }
    if(scenario=="sheets"){
        b.at=a.at+Vector(400,0,0)
        a.key=131072+8192;b.key=a.key
        tick();tick(0.6)
        check(cargoInk[0]==1 && cargoInk[1]==2 && !cargoMark[0] && cargoMark[1],"holder vs escort")
        a.key=0;b.key=0;tick()
        check(!cargoInk[0] && !cargoInk[1] && !cargoMark[1],"erase map notes")
    }
    if(scenario=="bot")a.bot=true
    else if(scenario=="disconnect")roster=[b,bot]
    else if(scenario=="death")a.dead=true
    else a.down=true
    tick()
    check(manuscriptHolder==null && manuscriptDrop!=null,"lost paper")
    check(Fired("xd_folio_straps.Disable")>0,"no shoulder webbing on the floor")
    check((Item("xd_packet").GetOrigin()-manuscriptDrop).Length()<0.1,"visible dropped folder")
    if(scenario=="sheets"){
        b.key=131072+8192
        tick();tick(0.6)
        check(cargoInk[0]==5 && cargoMark[0],"dropped marker")
        b.key=0;tick()
    }
    b.at=manuscriptDrop-Vector(0,0,2.15)
    b.key=32
    if(scenario=="occluded"){
        wall=true;tick(0.6);wall=false
        check(!manuscriptHolder && manuscriptDrop!=null,"wall blocked recovery")
    }
    if(scenario=="controlled"){
        b.held=true
        tick(0.5)
        check(manuscriptHolder==null && manuscriptDrop!=null,"pinned recoverer")
        b.held=false
        b.key=32+131072
        tick();tick(0.4)
        check(manuscriptHolder==null && paperSlots[0]==b,"reading map over dropped paper")
        b.key=32
        tick(0.5)
        check(manuscriptHolder==null && manuscriptDrop!=null,"released Shift but still holding USE")
        b.key=0
        tick()
        b.key=32
    }
    if(scenario=="shared"){
        a.down=false
        a.held=true
        a.key=32
        a.at=b.at
    }
    tick(0.5)
    a.held=false
    a.key=0
    check(manuscriptHolder==b,"new player picked up paper")
    b.key=0
    a.bot=false;a.down=false;a.dead=false
    roster=[a,b,bot]
    b.at=jobs[required[1]].at
    activator=b
    if(scenario=="counter"){
        b.key=131072+32;Press(required[1])
        check(index==required[1],"chart bypassed power switch")
        b.key=0;tick()
    }
    Press(required[1])
    check(index==required[2],"confirm")
    if(scenario=="sheets"){
        b.key=131072+8192;tick();tick(0.6)
        check(cargoInk[0]==3,"carrier heading to depot")
        b.key=0;tick()
    }
    local dest=jobs[required[2]].at
    a.at=dest
    b.at=dest+Vector(1024,0,0)
    tick()
    check(exitState==0,"non-carrier submitted paper")
    b.at=dest;a.at=departure+Vector(0,9999,0)
    if(scenario=="occluded"){
        wall=true;tick();wall=false
        check(!manuscriptSafe && manuscriptHolder==b,"blind deposit")
        b.held=true;tick();b.held=false
        check(!manuscriptSafe && manuscriptHolder==b,"pinned delivery")
    }
    tick()
    check(exitState==0 && manuscriptSafe && manuscriptHolder==null,"deposit before team arrives")
    check(Fired("xd_folio_straps.Disable")>0,"no shoulder webbing at handover")
    check((Item("xd_packet").GetOrigin()-receiptAt).Length()<0.1,"visible delivery")
    if(scenario=="deposit"){
        b.at=jobs[required[1]].at;b.down=true
        tick()
        check(manuscriptSafe && manuscriptDrop==null && !exitState,"rescue after delivery")
        b.down=false;b.at=dest+Vector(-390,0,0)
    }
    a.at=dest
    if(scenario=="downed"){
        a.down=true
        tick()
        check(exitState==0,"do not leave a player down")
        a.bot=true
    }
    tick()
    check(clockPanel==-1 && !Fired("xd_final_cut.Trigger"),"escape clears clock without cut")
    check(manuscriptSafe && !Fired("xd_packet.Kill") && !Fired("xd_packet.Disable"),"delivery stays on display")
    check(exitState==1 && clockEnd<0 && Fired("xd_gates_open.Trigger")==1 && Fired("xd_boom3.Explode")==1,"escaped")
    check(paperRun && !Fired("director.EndScript"),"delivery is not the end of the chase")
    a.bot=false;a.down=false;a.dead=false;roster=[a,b,bot]
    b.at=platform;a.at=Vector(escapeRoom[2]+3,platform.y,6)
    tick()
    check(paperRun,"lead runner cannot end the chase")
    a.at=platform;a.held=true;tick()
    check(paperRun,"a pinned survivor needs help")
    a.held=false;tick();tick();StartPaperRun()
    check(!paperRun && Fired("director.EndScript")==1 && Fired("director.BeginScript")==1,"squad home ends the chase once")
}else if(chapter==14){
    check(exitState==0 && !keptParcel && !keptToy && required.len()==2 && FocusTask()=="parcel","stale parcel on restart")
    a.at=toyAt+Vector(-76,0,-31);activator <- a
    RescueToy()
    check(!keptToy && !progress && !exitState,"cannot skip the parcel")
    a.at=jobs[index].at;activator <- a
    TakeParcel();TakeParcel();tick()
    check(parcelHolder==a && Fired("xd_carried_mail.Enable")==1,"visible parcel")
    a.down=true;tick()
    check(parcelHolder==b && (Item("xd_carried_mail").GetOrigin()-b.at).Length()<66,"courier change")
    check(keptParcel && mem.parcel && Fired("xd_express.Kill")==1 && progress==1 && exitState==0 && Fired("xd_first_open.Trigger")==1 &&
          !Fired("xd_gates_open.Trigger") && jobs[index].act=="room","mail")
    a.down=false;activator=null
    // The initial rescue cooldown expires on the way from the parcel counter.
    tick(96.0)
    if(scenario=="lift" || scenario=="separate" || scenario=="fight" || scenario=="seat" ||
       scenario=="upstairs" || scenario=="landing" || scenario=="distant" || scenario=="special"){
        local pos=Vector(1300,0,10)
        local old=Vector(918,102,6)
        Entities.FindByName(null,"ht18_ne_car").SetOrigin(pos)
        a.at=pos+Vector(-13,5,4)
        b.at=pos+Vector(-55,49,4)
        local real=a.at
        bot.at=old
        if(scenario=="lift"){
            CabinBoard(0)
            check((bot.at-pos).Length()<90 && a.at==real,"boarded, no human displacement")
        }else if(scenario=="separate"){
            b.at=pos+Vector(-150,0,0)
            CabinBoard(0)
            check(bot.at==old && b.at.x==1150,"human waiting outside")
            b.at=pos
            b.down=true;CabinBoard(0)
            check(bot.at==old,"downed human")
            b.down=false;bot.held=true;CabinBoard(0)
            check(bot.at==old,"special grapple")
            bot.held=false;bot.down=true;CabinBoard(0)
            check(bot.at==old,"incap bot")
        }else if(scenario=="fight"){
            nearbyDanger=true
            CabinBoard(0)
            check(bot.at==old,"fight near the car")
            nearbyDanger=false
            bot.at=Vector(1288,15,163)
            CabinBoard(0)
            check(bot.at.z==163,"bot on another floor")
        }else if(scenario=="upstairs" || scenario=="landing"){
            local upper=Human(15,old+Vector(0,0,148)),close=Human(16,old+Vector(151,0,8))
            foreach(group in ["infected","witch"]){
                bot.at=old
                threats=[{kind=group,actor=upper}]
                if(scenario=="landing")threats.append({kind=group,actor=close})
                CabinBoard(0)
                if(scenario=="landing")check(bot.at==old,"same floor after upstairs")
                else check((bot.at-pos).Length()<90,"upstairs foe vetoed ride")
                bot.at=old
                close.health=0
                threats=[{kind=group,actor=upper},{kind=group,actor=close}]
                CabinBoard(0)
                check((bot.at-pos).Length()<90,"dead infected blocked lift")
                close.health=100
            }
        }else if(scenario=="special"){
            local sp=Human(49,pos+Vector(-33,0,-148))
            sp.survivor=false
            roster.append(sp)
            CabinBoard(0)
            check((bot.at-pos).Length()<90,"special on floor below")
            bot.at=old
            sp.at=pos+Vector(-178,0,3)
            CabinBoard(0)
            check(bot.at==old,"special on current floor")
        }else if(scenario=="distant"){
            local above=Human(21,old+Vector(0,0,148)),far=Human(22,pos+Vector(1881,0,1))
            above.bot=true;far.bot=true
            roster=[a,bot,above,far]
            CabinBoard(0)
            check((bot.at-pos).Length()<90,"eligible passenger left behind")
            check(above.at.z==154 && far.at.x==3181,"remote passenger teleported")
        }else{
            b.at=old;b.bot=true
            local third=Human(4,old);third.bot=true
            roster=[a,bot,b,third]
            CabinBoard(0)
            foreach(i,r in roster){
                check((r.at-pos).Length()<90,"cabinet space")
                foreach(j,t in roster)if(j<i)check((r.at-t.at).Length2D()>=39,"overlap")
            }
        }
        return 1
    }
    check(exitState==0 && progress==1 && required.len()==2,"707 gate")
    a.at=roomPoint+Vector(0,0,-156)
    tick()
    check(exitState==0,"wrong floor")
    foreach(off in [Vector(-248,-17,0),Vector(0,108,0),Vector(-544,0,0),
                    Vector(0,-194,0),Vector(0,-91,156)]){
        a.at=roomPoint+off
        tick()
        check(exitState==0,"hall, balcony or other bedroom")
    }
    a.at=roomPoint+Vector(-12,63,0)
    tick()
    check(exitState==0 && !keptToy && !Fired("xd_gates_open.Trigger"),"entry alone cannot release the gate")
    a.at=roomPoint
    tick()
    check(!keptToy && progress==1,"cannot unlock by crossing room centre")
    a.key=32+131072
    RescueToy()
    check(!keptToy && !exitState,"reading map is not use")
    a.key=0
    a.at=toyAt+Vector(-76,0,-31)
    activator <- a
    if(scenario=="low")a.health=21
    if(scenario=="busy")Director.pending=9
    if(scenario=="incap")b.down=true
    if(scenario=="picker"){
        // A is further away than B. Only A actually operates the button.
        a.at=toyAt+Vector(-91,0,-31)
        b.at=toyAt+Vector(-65,0,-31)
        activator=bot
        RescueToy();check(!keptToy,"bot cannot pick up toy")
        activator=a
        a.held=true;RescueToy();a.held=false
        check(!keptToy,"pinned user cannot donate it to bystander")
        tick()
        check("roo" in prompted,"single pickup hint")
        RescueToy()
        check(toyHolder==a,"actual button user receives toy")
    }else if(scenario=="below"){
        a.at=toyAt+Vector(-69,0,-187)
        RescueToy();check(!keptToy,"cannot pick up toy from below")
        a.at=toyAt+Vector(-76,0,-31)
    }
    RescueToy();RescueToy()
    tick()
    check(keptToy && mem.toy && exitState==1 && progress==2,"mandatory mascot")
    check(Fired("xd_mascot_straps.Enable")==1,"carry sling fastened")
    check(Fired("xd_gates_open.Trigger")==1 && Fired("xd_rescue_roo.Kill")==1,"only one unlock")
    check(!Fired("director.ForcePanicEvent"),"no uncontrolled panic")
    if(scenario=="low" || scenario=="busy" || scenario=="incap")check(pursueUntil==0.0 && reserve==0,"no added pressure")
    check(Fired("xd_courier_gift.ForceSpawn")==1,"one parcel reward")
    if(scenario=="direct"){
        check(reserve==4 && pursueUntil>Time(),"one bounded pursuit for three")
        a.down=true
        tick(3.0)
        check(reserve==0,"stop extra commons during incap")
        a.down=false
    }
    if(scenario=="toymap"){
        b.at=a.at+Vector(390,0,0)
        a.key=131072+8192;b.key=a.key
        tick();tick(0.65)
        check(cargoInk[0]==1 && cargoInk[1]==2 && cargoMark[1],"mascot owner and marked escort")
        a.key=0;b.key=0;tick()
        local before=chats.len()
        a.down=true;tick();tick()
        check(toyHolder==b && chats.len()==before+2 && Fired("xd_gates_open.Trigger")==1,"one transfer, two recipients, no new gate")
        a.down=false;roster=[a,bot];tick()
        check(toyHolder==a,"toy survives disconnect")
    }
    if(scenario=="picker"){
        a.down=true
        tick()
        check(toyHolder==b && exitState==1,"bot cannot steal, living human inherits")
    }
}else if(chapter==15){
    check(exitState==1 && keptToy && !Fired("xd_plush.Enable"),"toy exposed before boarding")
    Called();Depart();Depart()
    check(Fired("xd_refill12.ForceSpawn")==1,"13 cans only")
    if(scenario=="tracking" || scenario=="stale"){
        local dummy=TestCan(fuelPort+Vector(104,-52,-44))
        Entities.FindByClassname=function(prev,name){
            if(prev==null && name=="weapon_gascan" && !dummy.lost)return dummy
            return null
        }
        fuelCount=12
        function countAt(t){clock=t;CheckFuel(t,roster,roster)}
        if(scenario=="stale"){
            dummy.held=a
            a.down=true
            countAt(4.);countAt(240.)
            check(fuelLive==1 && !dummy.lost,"don't take a live player's can")
            a.down=false
            a.dead=true
            countAt(242.);countAt(246.)
            check(!dummy.lost && fuelCarried,"grace period for native drop")
            dummy.held=bot
            countAt(247.);countAt(256.)
            check(!dummy.lost && fuelOrphans.len()==0,"handoff to bot")
            dummy.held=a
            countAt(260.);countAt(264.)
            check(fuelLive==1 && !dummy.lost,"new timer for dead owner")
            countAt(266.)
            check(dummy.lost && fuelLive==0 && fuelShort==266.,"stale dead owner")
            local total=0
            foreach(i,_ in fuelHomes)total+=Fired("xd_can_"+i+".SpawnItem")
            countAt(267.+fuelDelay)
            foreach(i,_ in fuelHomes)total-=Fired("xd_can_"+i+".SpawnItem")
            check(total== -1 && fuelCount==12,"exactly one replacement, no implicit pours")
            return 1
        }
        countAt(4.);countAt(150.)
        check(!dummy.lost && fuelLive==1,"protect cans waiting to be poured")
        dummy.at=fuelHomes[4]+Vector(21,6,0)
        countAt(160.);countAt(305.)
        check(!dummy.lost && fuelLive==1,"protect a settled can")
        dummy.at=fuelPort+Vector(12,12,140)
        dummy.held=a
        countAt(310.);countAt(455.)
        check(!dummy.lost && fuelCarried,"never replace a carried can")
        local oldA=a.at,oldB=b.at
        a.SetOrigin(fuelPort+Vector(8,-218,-56))
        b.SetOrigin(fuelPort+Vector(6,-40,-56))
        local said=chats.len()
        countAt(456.)
        check(chats.len()==said && fuelTold.len()==0,"no pour advice for a distant carrier or empty hands")
        a.SetOrigin(fuelPort+Vector(0,-88,-56))
        countAt(457.)
        check(chats.len()==said+1 && (a.id in fuelTold) && !(b.id in fuelTold),"only the nearby carrier gets advice")
        countAt(458.)
        check(chats.len()==said+1 && fuelCount==12,"one cue per carrier with no pour credit")
        a.SetOrigin(oldA);b.SetOrigin(oldB)
        dummy.held=null
        countAt(460.);countAt(575.)
        check(!dummy.lost && !fuelCarried,"thrown can settled")
        countAt(584.)
        check(dummy.lost && fuelLive==0 && fuelShort==584.,"dislodged can on upper deck")
        countAt(583.+fuelDelay)
        check(Fired("xd_can_0.SpawnItem")==0,"respect delay")
        countAt(585.+fuelDelay)
        check(Fired("xd_can_0.SpawnItem")==1 && Fired("xd_can_0.TurnGlowsOn")==1,"replace one can")
        return 1
    }
    fuelShort=Time()
    local firstMissing=fuelShort
    for(local j=0;j<12;j++){
        clock+=2.2
        FuelDone()
        check(fuelShort==firstMissing,"unrelated pour reset refill timer")
    }
    check(exitState==2 && fieldRound==0 && fieldWave==0,"pours triggered rescue or a Tank")
    FuelDone();FuelDone();Finish()
    tick(2.0);Finish()
    check(exitState==3 && fuelCount==13 && Fired("xd_rescue.Enable")==1,"no remote escape")
    a.at=platform;b.at=platform+Vector(154,145,0)
    for(local j=0;j<10;j++)tick()
    check(exitState==4 && Fired("xd_radio.FinaleEscapeFinished")==1,"escape on foot")
}else check(required.len()==0 && exitState==1,"unnecessary journey gate")
return 1
'''

# Exercise the physical USE path, aim fallback, delegation and response
# separately from the lift cases. Ray results are controlled; spawn
# positions and floor heights come from the actual chapter's coves.
ROOM_CASES=('posture707','read707','blocked707','handoff707','pair707','full707','hurt707',
            'weakteam707','near707','crowded707','tank707','seen707','late707')
ROOM_RUN=r'''
local a=Human(1,toyAt+Vector(-76,0,-31)),b=Human(2,departure)
local c=Human(3,departure+Vector(48,0,0)),bot=Human(4,departure+Vector(96,0,0))
bot.bot=true
a.aim=Vector(1.,0.,0.)
roster=[a,bot,b,c]
blockPickup <- false
cover <- scenario!="seen707"
TraceLine=function(t){
    t.hit<-blockPickup || (cover && (t.end-t.start).Length()>400)
    t.fraction<-t.hit?0.4:1.0
}
function locked(){
    check(!keptToy && exitState==0 && progress==1 && !Fired("xd_gates_open.Trigger"),
          "invalid toy pickup")
}
function acquired(){
    check(keptToy && mem.toy && exitState==1 && progress==2,"valid pickup failed")
    check(Fired("xd_gates_open.Trigger")==1 && Fired("xd_rescue_roo.Kill")==1 &&
          Fired("xd_knock.PlaySound")==5 && !Fired("director.ForcePanicEvent"),
          "duplicate pickup or unrestricted panic")
}
if(scenario=="pair707" || scenario=="weakteam707")roster=[a,b]
if(scenario=="pair707"){a.health=8;a.buffer=21}
if(scenario=="hurt707"){a.health=8;a.buffer=19}
if(scenario=="weakteam707")b.health=28
if(scenario=="tank707"){
    local tank=Human(9,toyAt+Vector(700,0,0))
    tank.survivor=false;tank.zombieType=8;roster.append(tank)
}
if(scenario=="near707" || scenario=="crowded707"){
    local near=scenario=="near707"
    for(local i=0;i<(near?4:24);i++)
        crowd.append(Human(100+i,toyAt+Vector(45*i,near?920:3300,0)))
}
tick()
local at=a.at
a.at=jobs[index].at;activator <- a;TakeParcel()
a.at=at;activator=null
locked()
if(scenario=="read707"){
    activator <- a
    foreach(mask in [131072,262144]){
        a.key=mask+32
        RescueToy()
        tick();tick(0.4)
        check(paperSlots[0]==a,"map held while looking at toy")
        locked()
        // Shift is released first. The old USE press is still held
        // through a native button output and the polling fallback.
        a.key=32
        RescueToy();tick();tick()
        locked()
        a.key=0;tick()
    }
    a.key=131072+8192
    tick();tick(0.4)
    locked()
    a.key=8192;tick()
    locked()
    a.key=32;tick()
    acquired()
}else if(scenario=="blocked707"){
    activator <- a
    blockPickup=true
    a.key=32
    RescueToy();tick()
    activator=null
    RescueToy();tick()
    locked()
    blockPickup=false
    a.aim=Vector(-1.0,0.,0.)
    RescueToy();tick()
    locked()
    // Now facing the toy but beyond reach. Then try from the far
    // side of the east wall, physically close but outside the room.
    activator=a
    a.aim=Vector(1.,0.,0.)
    a.at=toyAt+Vector(-106,0,-31)
    RescueToy();tick()
    locked()
    a.at=roomPoint+Vector(103,toyAt.y-roomPoint.y,0)
    a.aim=Vector(-0.86,0.,-0.51)
    RescueToy();tick()
    locked()
    a.at=toyAt+Vector(-76,0,-31)
    a.aim=Vector(1.,0.,0.)
    activator=null
    RescueToy()
    acquired()
}else{
    a.key=32;tick()
    acquired()
    check(toyHolder==a,"actual user")
    a.key=0
    if(scenario=="posture707"){
        check(cargoHeight==30 && cargoGap==14.5,"standing backpack")
        a.eyeHeight=37
        clock+=0.033;CargoFrame()
        check(cargoHeight>26 && cargoHeight<28,"duck transition")
        local once=cargoHeight
        CargoFrame()
        check(cargoHeight==once,"duplicate callback")
        for(local i=0;i<6;i++){clock+=0.033;CargoFrame()}
        check(cargoHeight==11,"crouched backpack")
        blockPickup=true
        clock+=0.033;CargoFrame()
        check(cargoGap<=4,"wall behind mascot")
        blockPickup=false
        a.eyeHeight=64
        clock+=0.033;CargoFrame()
        check(cargoGap>4 && cargoGap<7 && cargoHeight>11 && cargoHeight<13,"release against wall")
        for(local i=0;i<16;i++){clock+=0.033;CargoFrame()}
        check(cargoGap==14.5 && cargoHeight==30,"returned to standing")
        acquired()
    }else if(scenario=="handoff707"){
        a.down=true;b.held=true;tick()
        check(toyHolder==c,"skip bot and pinned human")
        c.dead=true;b.held=false;tick()
        check(toyHolder==b,"dead holder")
        a.down=false;b.bot=true;tick()
        check(toyHolder==a,"idle holder changed to bot")
        c.dead=false;a.held=true;tick()
        check(toyHolder==c,"pinned holder")
        acquired()
    }else{
        local quiet=scenario=="hurt707" || scenario=="weakteam707" ||
                    scenario=="near707" || scenario=="crowded707" || scenario=="tank707"
        local expected=quiet?0:(scenario=="pair707"?4:7)
        check(reserve==expected,"incorrect pack size "+reserve)
        tick(2.45)
        check(!sequence,"spawned before the knocks finished")
        tick(0.15)
        if(scenario=="late707" || scenario=="seen707" || quiet){
            if(scenario=="late707")Director.pending=7
            tick(0.8);tick(3.);tick(4.)
            check(!reserve && sequence==(scenario=="late707"?1:0),"pressure during a fight or in view")
        }else{
            for(local i=0;i<expected;i++){
                check(sequence==i+1 && lastLane!=null,"no usable hidden seventh-floor lane")
                local delta=lastLane-toyAt
                check(fabs(delta.z)<=80 && delta.Length()>=581 && delta.Length()<=1430,
                      "incorrect pursuit floor or range")
                check(!(delta.y>=-290 && delta.y<180 && delta.x> -783 && delta.x<110),
                      "spawn inside 707")
                foreach(h in roster)check((h.at-lastLane).Length()>=570,"spawn beside survivor")
                tick(0.5)
            }
            tick(10.)
            check(!reserve && sequence==expected,"second pack from one use")
        }
        acquired()
    }
}
return 1
'''

# The stock engine owns pickup, physics and the nozzle output. Deliver
# those transitions to the real chapter script, including moves that
# preserve a targetname but change the entity handle, and vice versa.
FUEL_CASES=('stack','refills','displaced','relight','native','partial',
            'chain','swap','receding','swap_pour','glow_walk','glow_recover',
            'reordered','return_home','named_refills','named_displaced','named_swap_pour',
            'fold_stable','late_extra','named_late_extra','ink_guard','rest_handle')
FUEL_RUN=r'''
stock <- []
issued <- array(fuelNeed,0)
// Native scavenge emitters keep their own names. Their usable weapons
// have no name. Keep separate variants for name-preserving spawners.
named <- scenario.find("named_")==0
if(named)scenario=scenario.slice(6)
function weapon(i){
    local can=TestCan(fuelHomes[i],i,700+stock.len())
    if(named)can.name="xd_can_"+i
    return can
}
local find=Entities.FindByClassname
Entities.FindByClassname=function(prev,kind){
    if(kind!="weapon_gascan")return find(prev,kind)
    local ready=prev==null
    foreach(can in stock){
        if(ready && !can.lost)return can
        if(can==prev)ready=true
    }
    return null
}
function materialize(){
    foreach(i,p in fuelHomes){
        local n=Fired("xd_can_*.SpawnItem")+Fired("xd_can_"+i+".SpawnItem")
        check(n==Fired("xd_can_*.TurnGlowsOn")+Fired("xd_can_"+i+".TurnGlowsOn"),"native glows")
        if(n)check(Fired("xd_refill"+i+".ForceSpawn")==1,"one emitter only")
        while(issued[i]<n){
            stock.append(weapon(i))
            issued[i]++
        }
    }
}
function scan(t){
    clock=t
    Step()
    materialize()
    check(!paperMapBroken,"map script aborted")
}
// A stock scavenge spawner can replace a burned can without any
// scripted SpawnItem. Such a return never increments issued[].
function nativeReturn(i){
    stock.append(weapon(i))
}
function noExtra(){
    foreach(i,n in issued)check(n==1,"early or duplicate SpawnItem for "+i)
}
function marks(slot,n){
    local lit=0
    for(local i=0;i<fuelNeed;i++){
        local key="xd_fold"+slot+"_"+i
        local active=(pinsOn[slot] & (1<<i))!=0
        check(Fired(key+".Enable")-Fired(key+".Disable")==(active?1:0),"pin visibility "+key)
        if(active)lit++
    }
    check(lit==n,"pin count "+slot+" got "+lit+" expected "+n)
}
function closeMaps(){
    foreach(h in roster)h.key=0
    scan(clock+1.0)
    for(local i=0;i<4;i++){
        marks(i,0)
        foreach(prefix in ["xd_board","xd_spot"]){
            local k=prefix+i
            check(Fired(k+".Enable")==Fired(k+".Disable"),"leftover map part "+k)
        }
    }
}
function unlit(can){
    can.props["m_Glow.m_iGlowType"]=0
    can.props["m_Glow.m_nGlowRange"]=512
    can.props["m_Glow.m_nGlowRangeMin"]=46
    can.props["m_Glow.m_glowColorOverride"]=0
}
function relit(can,touched=false){
    local model=TestCan(can.at)
    if(touched)model.props["m_Glow.m_glowColorOverride"]=33023
    foreach(k,v in model.props)check(can.props[k]==v,"unrestored "+k)
}
function outlines(touched=false){
    foreach(can in stock)if(!can.lost){
        local p=can.props
        check(p["m_Glow.m_iGlowType"]==(can.held==null?3:0),"loose vs held outline")
        check(p["m_Glow.m_nGlowRange"]==0 && p["m_Glow.m_nGlowRangeMin"]==0,"range cutoff")
        check(p["m_Glow.m_glowColorOverride"]==(touched && can==stock[0]?33023:0xFFFFFF),"colour changed with range")
    }
}
for(local i=0;i<4;i++){
    local h=Human(i+1,departure+Vector(i*50,0,0))
    h.key=131072+8192 // Avoid native USE dropping a held can.
    roster.append(h)
}
scan(1.);scan(2.)
check(stock.len()==0 && exitState==1,"no actual cans before departure")
for(local i=0;i<4;i++)marks(i,13)
local foreign=null
if(scenario=="ink_guard"){
    foreign=TestCan(fuelHomes[1],1,967)
    unlit(foreign)
    foreign.held=roster[0]
    stock.append(foreign)
}
Called();Depart();Depart()
if(foreign!=null){stock.remove(0);foreign.held=null}
materialize()
scan(4.)
check(stock.len()==13 && fuelLive==13,"initial stock")
foreach(n in issued)check(n==1,"one initial spawn per template")
local mat=fuelPort+Vector(0,-44,-56)
if(scenario=="fold_stable"){
    local before=[]
    for(local slot=0;slot<4;slot++){
        local row=[]
        for(local i=0;i<fuelNeed;i++)row.append(objects["xd_fold"+slot+"_"+i].at)
        before.append(row)
    }
    stock[0].held=roster[1]
    scan(4.2)
    stock[5].held=roster[2]
    scan(4.4)
    for(local slot=0;slot<4;slot++){
        marks(slot,11)
        for(local i=0;i<fuelNeed;i++){
            local key="xd_fold"+slot+"_"+i
            local visible=i!=0 && i!=5
            check((Fired(key+".Enable")-Fired(key+".Disable")==1)==visible,"wrong pin hidden")
            if(visible)check((objects[key].at-before[slot][i]).Length()<0.001,"stationary pin shifted")
        }
    }
    stock[0].held=null
    stock[0].at=mat
    scan(4.6)
    for(local slot=0;slot<4;slot++){
        marks(slot,12)
        check((objects["xd_fold"+slot+"_0"].at-before[slot][0]).Length()>0.5*paperScale,"drop not shown")
        for(local i=1;i<fuelNeed;i++)if(i!=5)
            check((objects["xd_fold"+slot+"_"+i].at-before[slot][i]).Length()<0.001,"other pin moved after drop")
    }
}else if(scenario=="late_extra" || scenario=="ink_guard"){
    stock[0].Kill()
    scan(5.);scan(5.+fuelDelay+0.1);scan(clock+2.)
    check(issued[0]==2 && fuelLive==13,"fallback failed")
    nativeReturn(0)
    local extra=stock.top()
    unlit(extra)
    scan(clock+1.)
    check(fuelLive==14 && issued[0]==2,"late native return lost")
    relit(extra)
    local guards=[]
    if(scenario=="ink_guard"){
        stock.append(foreign)
        guards.append(foreign)
        for(local i=0;i<8;i++){
            local v=weapon(i+1)
            if(i!=0)unlit(v)
            if(i==1)v.name="other_fuel"
            if(i==2)v.props["m_nSkin"]=0
            if(i==3)v.at=mat
            if(i==4)v.held=roster[2]
            stock.append(v)
            guards.append(v)
        }
        local original=NetProps.SetPropInt
        NetProps.SetPropInt=function(h,k,n){
            if(h==guards[8] && k=="m_Glow.m_iGlowType")throw "no write"
            original(h,k,n)
        }
        scan(clock+1.)
        NetProps.SetPropInt=original
        guards[4].at=fuelHomes[4]
        guards[5].held=null
        guards[6].held=roster[3]
        guards[5].props["m_Glow.m_iGlowType"]=3
        guards[7].props["m_Glow.m_glowColorOverride"]=33023
        guards[8].props["m_Glow.m_iGlowType"]=3
    }
    foreach(can in stock)if(!can.lost && fuelCount<fuelNeed){can.Kill();FuelDone()}
    scan(clock+1.)
    check(exitState==3 && Fired("xd_rescue.Enable")==1 && fuelCount==13,"escape failed")
    check(!extra.lost && extra.props["m_Glow.m_iGlowType"]==0,"late extra still lit")
    foreach(v in guards)check(!v.lost && v.props["m_Glow.m_iGlowType"]==(v==foreign?0:3),"foreign, native or held glow changed")
    for(local slot=0;slot<4;slot++)marks(slot,0)
    check(!fuelInk.len(),"unretired fuel bookkeeping")
}else if(scenario=="glow_walk"){
    // Four survivors move independently on both sides of the former distance
    // cutoff. Do not write shared model scale, duplicate the weapon, or
    // resurrect a dropped outline at its original shelf.
    local can=stock[0],fixed=can.at
    foreach(d in [7500,2451,2450,2449,1961,1960,1959,100,2451]){
        roster[0].at=fixed+Vector(d,0,0)
        roster[1].at=fixed+Vector(7770-d,0,0)
        scan(clock+0.8)
        outlines()
        check((can.at-fixed).Length()<0.01 && stock.len()==13,"shelf changed")
    }
    can.held=roster[0]
    stock[8].Kill()
    scan(clock+0.8);outlines()
    marks(1,11)
    can.held=null
    can.props["m_Glow.m_glowColorOverride"]=33023
    can.offset=Vector(0,8,2)
    can.angles=Vector(0,30,90)
    can.at=mat+Vector(75,-48,31)
    scan(clock+0.8);outlines(true)
    marks(1,12)
    can.angles=Vector(91,23,1)
    can.offset=Vector(8,1,0)
    can.at=can.at+Vector(103,-12,-12)
    nativeReturn(8)
    scan(clock+0.8);outlines(true)
    marks(1,13)
    foreach(p in stock)if(!p.lost){p.Kill();FuelDone()}
    check(exitState==3 && !fuelInk.len(),"glow prevented extraction")
}else if(scenario=="glow_recover"){
    delete stock[0].props["m_Glow.m_iGlowType"]
    stock[3].Kill()
    scan(5.);scan(5.+fuelDelay+1.);scan(clock+2.)
    check(fuelLive==13 && issued[3]==2 && fuelGlowWarning,"outline error stalled replacement")
    foreach(p in stock)if(!p.lost){p.Kill();FuelDone()}
    check(exitState==3 && Fired("xd_rescue.Enable")==1,"bad outline blocked final pour")
}else if(scenario=="native" || scenario=="partial"){
    foreach(i in [1,3,5])stock[i].Kill()
    scan(5.)
    marks(0,10)
    nativeReturn(3)
    scan(5.+fuelDelay-1.)
    noExtra()
    marks(0,11)
    if(scenario=="native"){
        // Natural respawn on the very scan the fallback is due.
        nativeReturn(1);nativeReturn(5)
    }
    scan(5.+fuelDelay)
    scan(clock+2.);scan(clock+fuelDelay+1.)
    if(scenario=="native")noExtra()
    else check(issued[1]==2 && issued[5]==2 && issued[3]==1,"fill only the remaining holes")
    check(stock.len()==16 && fuelLive==13 && fuelCount==0,"bad stock after native respawn")
    marks(0,13)
}else if(scenario=="chain"){
    // A lit pile can consume another can just before the safety net
    // fires. Never take the first fire's deadline for the next one.
    local t=5.
    stock[1].Kill();scan(t)
    foreach(i in [2,3]){
        t+=fuelDelay-3.
        stock[i].Kill();scan(t)
        nativeReturn(i-1);scan(t+4.)
        noExtra()
        marks(0,12)
    }
    scan(t+fuelDelay-1.)
    noExtra()
    nativeReturn(3);scan(t+fuelDelay+1.)
    scan(clock+fuelDelay+1.)
    noExtra()
    check(stock.len()==16 && fuelLive==13,"late native return after chain")
}else if(scenario=="swap" || scenario=="receding" || scenario=="swap_pour"){
    // Between adjacent scans, one or two cans return, another burns,
    // and optionally a carrier completes a pour. The net shortfall
    // stays level or goes down, but the latest loss needs its full wait.
    local t=5.+fuelDelay-5.
    stock[1].Kill()
    if(scenario=="receding")stock[4].Kill()
    if(scenario=="swap_pour"){stock[6].held=roster[0];roster[0].at=mat}
    scan(5.);scan(t-1.)
    nativeReturn(1)
    if(scenario=="receding")nativeReturn(4)
    if(scenario=="swap_pour"){stock[6].Kill();FuelDone()}
    stock[2].Kill()
    scan(t);scan(t+6.)
    noExtra()
    scan(t+fuelDelay-1.)
    noExtra()
    if(scenario!="swap_pour")nativeReturn(2)
    scan(t+fuelDelay+1.);scan(clock+2.)
    if(scenario=="swap_pour")check(issued[2]==2 && fuelCount==1,"lost during a pour")
    else noExtra()
    check(fuelLive+fuelCount==13,"unbalanced stock after an exchange")
}else if(scenario=="reordered" || scenario=="return_home"){
    // #2 is moved to the apron. #3 is parked on #2's shelf. Its last
    // position is closer to the replacement than #2's own last position.
    local moved=stock[2]
    stock[1].at=mat+Vector(0,-28,11)
    moved.at=fuelHomes[1]
    scan(5.)
    stock[1].Kill()
    scan(6.)
    if(scenario=="reordered")moved.at=fuelHomes[2]
    else moved.Kill()
    // Native replacement with an earlier index than the parked can.
    local replacement=weapon(1)
    stock.insert(0,replacement)
    local t=6.+fuelDelay-4.
    scan(t)
    if(scenario=="reordered")check(fuelHandles[2]==moved,"old handle displaced by a new can")
    scan(t+5.)
    noExtra()
    if(scenario=="return_home")nativeReturn(2)
    scan(t+fuelDelay);scan(clock+2.)
    noExtra()
    check(fuelLive==13 && fuelCount==0,"wrong stock after anonymous return")
}else if(scenario=="rest_handle"){
    // A previous anonymous weapon is gone. The replacement at the same
    // spot and edict index must get its own unattended interval.
    local point=Vector(-1194,1045,16)
    local used=stock[9]
    used.at=point
    scan(5.);scan(120.)
    used.Kill()
    local fresh=TestCan(point,9,used.id)
    stock.append(fresh)
    scan(126.)
    check(!fresh.lost && fuelLive==13,"reused entity inherited old recovery time")
    scan(245.)
    check(!fresh.lost && fuelLive==13,"new interval cut short")
    scan(247.)
    check(fresh.lost && fuelLive==12,"unchanged recovery timer did not expire")
    scan(247.+fuelDelay);scan(clock+2.)
    check(fuelLive==13 && issued[9]==2,"missing or duplicated replacement")
}else if(scenario=="stack"){
    local oldPin=objects.xd_fold0_0.GetOrigin()
    foreach(i,h in roster){
        h.at=mat+Vector(i*43,0,0)
        stock[i].held=h
    }
    scan(5.)
    check(fuelLive==13 && fuelCarried && fuelCount==0,"four carriers")
    foreach(i,h in roster)check(stock[i].props["m_Glow.m_iGlowType"]==0,"held outline")
    for(local i=0;i<4;i++)marks(i,9)
    foreach(i,h in roster){
        stock[i].held=null
        stock[i].at=fuelPort+Vector(12*i,-90,-44)
        h.at=departure+Vector(i*50,0,0)
    }
    scan(6.);scan(310.)
    check(stock.len()==13 && fuelLive==13 && !fuelCarried && fuelCount==0,"generator pile")
    foreach(i,h in roster)relit(stock[i])
    local pile=objects.xd_fold0_0.GetOrigin()
    check((pile-oldPin).Length()>paperScale && (pile-objects.xd_fold0_3.GetOrigin()).Length()<0.25*paperScale,
          "map pins must follow the thrown cans")
    for(local i=0;i<4;i++)marks(i,13)
    // Only the nozzle's completed use earns credit. Hold attack on
    // one client while the other three keep their map sheets open.
    local courier=roster[0]
    courier.at=mat
    courier.key=1
    for(local i=0;i<13;i++){
        stock[i].held=courier
        scan(clock+1.)
        marks(0,0)
        for(local j=1;j<4;j++)marks(j,12-i)
        check(fuelCount==i && exitState==2,"carrying cannot refill")
        clock+=2.
        FuelDone()
        stock[i].Kill()
        scan(clock+1.)
        check(fuelCount==i+1 && stock.len()==13,"one pour, no spurious replacement")
    }
    check(exitState==3 && Fired("xd_rescue.Enable")==1,"collection complete")
}else if(scenario=="refills"){
    // Two cans disappear while a third reaches the generator. Its
    // just-emptied shelf must not replace a missing can's own home.
    stock[4].Kill();stock[5].Kill()
    stock[6].held=roster[1];roster[1].at=mat
    scan(5.);scan(5.+fuelDelay-1.)
    check(stock.len()==13 && fuelCount==0,"early replacement")
    marks(0,10)
    FuelDone();stock[6].Kill()
    scan(5.+fuelDelay+1.)
    check(issued[4]==2 && issued[5]==2 && issued[6]==1,"replace both missing homes first")
    scan(clock+2.);scan(clock+fuelDelay+1.)
    check(stock.len()==15 && fuelLive==12 && fuelCount==1,"duplicate or missing replacement")
    marks(0,12)
}else if(scenario=="displaced"){
    // No unmatched free name remains. The sole empty shelf belongs
    // to the undamaged can now lying on the missing one's shelf.
    stock[1].Kill();stock[2].at=fuelHomes[1]
    scan(5.);scan(5.+fuelDelay+1.)
    check(issued[1]==1 && issued[2]==2 && stock.len()==14,"use physically clear fallback")
    check(stock[2].name==stock[13].name && !stock[2].lost,"keep the displaced original")
    scan(clock+2.);scan(clock+fuelDelay+1.)
    check(stock.len()==14 && fuelLive==13 && fuelCount==0,"two same-name cans counted once each")
    marks(0,13)
}else if(scenario=="relight"){
    local can=stock[0],other=stock[1]
    can.held=roster[0];other.held=roster[1]
    // An equipped scavenge can may retain its native colour even
    // with the outline suppressed. Do not overwrite it while carried.
    can.props["m_Glow.m_iGlowType"]=0
    can.props["m_Glow.m_glowColorOverride"]=33023
    unlit(other)
    local writes=can.writes+other.writes
    roster[0].down=true
    scan(5.)
    marks(0,0);marks(1,11)
    roster[0].down=false;roster[0].dead=true
    scan(6.)
    check(!can.lost && can.writes+other.writes==writes,"no forced glow on held weapons")
    can.held=null
    // Native drop may instead allocate a nameless weapon.
    other.Kill()
    local fresh=TestCan(other.at,1,999)
    fresh.name=""
    unlit(fresh)
    stock.append(fresh)
    scan(7.)
    relit(can,true);relit(fresh)
    marks(0,0);marks(1,13)
    scan(30.)
    check(fuelOrphans.len()==0 && fuelLive==13 && stock.len()==14,"death drop duplicated")
    // A missing optional glow field must never block stock recovery.
    delete stock[2].props["m_Glow.m_iGlowType"]
    stock[3].Kill()
    scan(32.);scan(32.+fuelDelay+1.);scan(clock+2.)
    check(fuelLive==13 && issued[3]==2,"glow error stalled fuel replacement")
}
closeMaps()
return 1
'''

def test(folder):
    if __package__:
        from .cargo_cases import cases as escort_cases
        from .focus_cases import cases as focus_cases
        from .rescue_cases import cases as rescue_cases
        from .encounter_cases import cases as encounter_cases
        from .side_cases import cases as side_cases
        from .crossfire_cases import cases as crossing_cases
        from .pressure_cases import cases as pressure_cases
        from .lift_cases import cases as lift_cases
    else:
        from cargo_cases import cases as escort_cases
        from focus_cases import cases as focus_cases
        from rescue_cases import cases as rescue_cases
        from encounter_cases import cases as encounter_cases
        from side_cases import cases as side_cases
        from crossfire_cases import cases as crossing_cases
        from pressure_cases import cases as pressure_cases
        from lift_cases import cases as lift_cases
    count=0
    for i in chapters.IDS:
        src=(Path(folder)/f'relay_xd_signal{i}.nut').read_text('utf8')
        cases=['direct']
        if i==1:cases.extend(['before','pinnedGate','downGate','weakGate','bufferGate','pendingGate','tankGate','nearGate','fullGate','lightGate'])
        if i==9:cases.extend(['death','disconnect','bot','timeout','downed','controlled','shared','queue','counter','reach','occluded','sheets','deposit'])
        if i==14:cases.extend(['toymap','low','busy','incap','nodelivery','lift','separate','fight','seat','picker','below','upstairs','landing','distant','special',*ROOM_CASES])
        if i==15:cases.extend(['tracking','stale',*FUEL_CASES])
        for case in cases:
            vm=squirrel.SQVM()
            try:
                run=FUEL_RUN if i==15 and case in FUEL_CASES else RUN
                if i==14 and case in ROOM_CASES:run=ROOM_RUN
                assert vm.execute(SCENE+f'\nscenario <- "{case}"\n'+src+'\n'+run)==1
                count+=1
            except Exception:
                print('Script regression failed',i,case,flush=True)
                raise
    for chapter,name,code in escort_cases()+focus_cases()+rescue_cases()+encounter_cases()+side_cases()+crossing_cases()+pressure_cases()+lift_cases():
        src=(Path(folder)/f'relay_xd_signal{chapter}.nut').read_text('utf8')
        vm=squirrel.SQVM()
        try:
            assert vm.execute(SCENE+'\nscenario <- "review"\n'+src+'\n'+code+'\nreturn 1\n')==1
        except Exception:
            print('Interaction regression failed',chapter,name,flush=True)
            raise
        count+=1
    # Run the shipped onslaught as a separate Director scope. The relay
    # tests above already exercise its start, timeout, handoff and stop.
    run_script=Path(folder)/'xd_signal9_escape.nut'
    if not run_script.is_file():
        run_script=Path(__file__).with_name(run_script.name)
    run_src=run_script.read_text('utf8')
    for diff,lo,hi,cap,interval in [('Easy',10,15,24,8),('Normal',18,24,36,4),
                                   ('Hard',20,26,39,4),('Impossible',20,26,39,4),('',18,24,36,4)]:
        harness=r"""
resets <- 0
SPAWN_IN_FRONT_OF_SURVIVORS <- 7
Director <- { ResetMobTimer = function(){ ::resets++ } }
function printl(t){}
"""
        if diff:harness+='Convars <- { GetStr = function(k){return "'+diff+'"} }\n'
        vm=squirrel.SQVM()
        ok=vm.execute(harness+run_src+f"""
local opt=DirectorOptions
return (resets==1 && opt.ProhibitBosses && opt.PreferredMobDirection==7 && opt.MobMinSize=={lo} &&
        opt.MobMaxSize=={hi} && opt.CommonLimit=={cap} &&
        opt.MobSpawnMinTime>0 && opt.MobSpawnMaxTime=={interval} &&
        opt.MobMaxPending<=opt.CommonLimit) ? 1 : 0
""")
        assert ok==1,('escape director',diff)
        count+=1
    alarm=Path(folder)/'xd_signal4_alarm.nut'
    assert 'BeginScript","xd_signal4_alarm"' in (Path(folder)/'relay_xd_signal4.nut').read_text('utf8')
    for diff,lo,hi,cap in [('Easy',6,10,20),('Normal',14,19,30),('Hard',16,21,33),('Impossible',16,21,33)]:
        harness='resets <- 0\nDirector <- { ResetMobTimer = function(){ ::resets++ } }\nfunction printl(t){}\n'
        harness+='Convars <- { GetStr = function(k){return "'+diff+'"} }\n'
        vm=squirrel.SQVM()
        ok=vm.execute(harness+alarm.read_text('utf8')+f"""
local opt=DirectorOptions
return (resets==1 && opt.ProhibitBosses && opt.MobMinSize=={lo} &&
        opt.MobMaxSize=={hi} && opt.CommonLimit=={cap} &&
        opt.MobSpawnMinTime>0 && opt.MobSpawnMinTime<=opt.MobSpawnMaxTime &&
        opt.MobMaxPending<=opt.CommonLimit) ? 1 : 0
""")
        assert ok==1,('street director',diff)
        count+=1
    for stage,extra in (
        ('approach','true'),
        ('field','resets==1 && opt.MobMinSize==0 && opt.MobMaxSize==0 && opt.MegaMobSize==0'),
        ('finale','!opt.EscapeSpawnTanks && opt.A_CustomFinale_StageCount==1 && '
                  'opt.A_CustomFinale1==3 && opt.A_CustomFinaleValue1=="xd_signal15_field"'),
    ):
        code=(Path(folder)/f'xd_signal15_{stage}.nut').read_text('utf8')
        harness='resets <- 0\nDirector <- { ResetMobTimer = function(){ ::resets++ } }\nfunction printl(t){}\n'
        if stage!='approach':
            extra+=' && opt.MaxSpecials==0 && opt.TankLimit==2 && opt.CommonLimit==36 && opt.MobSpawnSize==0 && opt.MobMaxPending==0'
        ok=squirrel.SQVM().execute(harness+code+'\nlocal opt=DirectorOptions\nreturn (opt.ProhibitBosses && '+extra+') ? 1 : 0')
        assert ok==1,('finale director',stage)
        count+=1
    print('Passed',count,'co-op script scenarios in a stand-in Squirrel VM')
    return count

if __name__=='__main__':
    test(sys.argv[1] if len(sys.argv)>1 else 'build/addon/scripts/vscripts')

