"""Exercise real campaign state changes, including branch skips and handoffs."""
from xdu import chapters
INTRO=r"""
local a=Human(1,departure),b=Human(2,departure),bot=Human(3,departure)
bot.bot=true
roster=[a,b,bot]
tick()
activator <- a
function lit(tag){
    check(!focusWarned && focusNow==tag,"wrong task "+focusNow+" expected "+tag)
    if(tag!="")check(tag in focusSet && focusSet[tag].len(),"empty contour")
    foreach(key,items in focusSet){
        local on=key==tag
        check(items.len()==1 && items[0][1]==0 && items[0][2]==0 && items[0][3]==1,"range switch or enlarged objective")
        foreach(s in items){
            local p=Item(s[0]).props
            check(p["m_Glow.m_iGlowType"]==(on?3:0),"stale or missing "+s[0])
            if(!on)continue
            check(p["m_Glow.m_glowColorOverride"]==focusInk,"colour")
            check(p["m_Glow.m_nGlowRangeMin"]==s[1] && p["m_Glow.m_nGlowRange"]==s[2],"range")
            if(s[3])check(fabs(p["m_flModelScale"]-s[3])<0.001,"centering")
        }
    }
}
function chart(stage){
    for(local j=0;j<4;j++){
        local p=Vector(30*j,0,0),axes=Vector(1,0,0)
        MapGoal(j,p,axes,Vector(0,-1,0),Vector(0,0,1))
        local u=Item("xd_goal"+j).GetOrigin()*(1.0/paperScale)-p
        local x=stage<0?chartOrigin[0]+manuscriptDrop.x*chartScale:chartGoals[stage][0]
        local y=stage<0?chartOrigin[1]-manuscriptDrop.y*chartScale:chartGoals[stage][1]
        if(chapter==4 && stage==0 && streetOn){x=chartOrigin[0]+streetPanel.x*chartScale;y=chartOrigin[1]-streetPanel.y*chartScale}
        check((u-Vector(-0.34,(512-x)*0.03678,(512-y)*0.03678)).Length()<0.005,"misplaced goal")
    }
}
"""

def cases():
    result=[]
    def add(ch,name,body):
        result.append((ch,'focus / '+name,INTRO+body))
    for n in chapters.IDS:
        if n in (9,14,15):continue
        if n in (4,5,11):
            target={4:'alarm',5:'lock',11:'aid'}[n]
            start='lit("");a.at=siteOffset+Vector(-742,4930,0);tick()' if n==4 else ''
            steps={4:'QuietStreet()',5:'BreakLock()',11:'a.at=jobs[index].at;tick();lit("triage");chart(1);a.at=jobs[index].at;tick()'}[n]
            add(n,'single active marker',start+f"""
            lit("{target}");chart(0)
            tick(3.0)
            check(Fired("xd_objective_{target}.ShowHint")==1,"missing instruction")
            {steps}
            tick();lit("");chart({2 if n==11 else 1})
            check(exitState==1,"goal still locked")
            """)
            continue
        if n!=1:
            add(n,'walk only',r"""
            lit("")
            check(!focusSet.len() && chartGoals.len()==1,"stray objective")
            chart(0)
            """)
            continue
        add(n,'purpose on first highlight',r"""
        tick(1.4);check(!Fired("xd_objective_switch.ShowHint"),"before opening fade")
        tick(1.3);tick(8.0)
        check(Fired("xd_objective_switch.ShowHint")==1,"missing or repeated goal")
        a.at=jobs[index].panel;tick()
        check(Fired("xd_objective_switch.EndHint")==1,"overlapping use prompt")
        """)
        add(n,'early use cancels pending purpose',r"""
        a.at=jobs[index].at;Press(index);tick(4.0)
        check(!Fired("xd_objective_switch.ShowHint"),"stale intro")
        """)
        for target in ['jobs[index].at','jobs[index].panel']: 
            add(n,target,r"""
            lit("switch")
            chart(0)
            check(!("release" in focusSet) && focusSet.len()==2,"both switches")
            local count=Fired("xd_focus_switch.StartGlowing")
            for(local j=0;j<20;j++)tick()
            check(count==1 && count==Fired("xd_focus_switch.StartGlowing"),"replayed glow")
            a.at="""+target+r"""
            local first=index
            Press(first);Press(first);tick()
            lit("pump");chart(1)
            check(!exitState && Fired("xd_focus_switch.StopGlowing")==1,"duplicate gate")
            tick(0.35)
            check(Fired("xd_objective_pump.ShowHint")==1,"missing drain instruction")
            a.at=jobs[index].at;Press(index);tick();lit("");chart(2)
            check(exitState==1 && Fired("xd_focus_pump.StopGlowing")==1,"last gate")
            """)
    add(9,'one objective per new stage',r"""
    tick(2.7)
    check(Fired("xd_objective_paper.ShowHint")==1,"pickup")
    a.at=jobs[required[0]].at;b.at=a.at+Vector(145,0,0)
    Press(required[0]);tick(0.35)
    check(Fired("xd_objective_switch.ShowHint")==1,"power")
    a.at=jobs[required[1]].at;Press(required[1]);tick(0.35)
    check(Fired("xd_objective_case.ShowHint")==1,"case")
    """)
    for n,tag in [(14,'toy'),(15,'radio')]:
        add(n,'caption for '+tag,r"""
        if(chapter==14){
            tick(3.0)
            check(!Fired("xd_objective_toy.ShowHint"),"too soon for upstairs")
            lit("parcel");chart(0)
            check(Fired("xd_objective_parcel.ShowHint")==1,"missing parcel instruction")
            a.at=jobs[index].at;TakeParcel();chart(1)
            a.at=siteOffset+Vector(4350,-1090,6);tick();tick()
            check(Fired("xd_cue_lobby.ShowHint")==1,"once at the lift junction")
            a.at=siteOffset+Vector(4804,-935,934);tick()
        }
        tick(2.6);tick(6.0)
        check(Fired("xd_objective_KEY.ShowHint")==1,"main goal")
        """.replace('KEY',tag))
    add(9,'handoff before and after power',r"""
    lit("paper");chart(0)
    Press(required[1]);lit("paper")
    a.at=jobs[required[0]].at;b.at=a.at+Vector(170,0,0)
    Press(required[0]);lit("switch");chart(1)
    a.down=true
    tick()
    lit("drop");chart(-1)
    b.at=jobs[required[1]].at;activator=b
    Press(required[1]);lit("drop");chart(-1)
    b.at=manuscriptDrop-Vector(0,0,2.15);b.key=32
    tick(0.61);lit("case");chart(2)
    b.key=0;b.down=true
    a.down=false
    tick();lit("drop");chart(-1)
    a.at=manuscriptDrop-Vector(0,0,2.15);a.key=32
    tick(0.65);lit("case");chart(2)
    a.key=0;a.at=jobs[required[2]].at;b.down=false
    b.at=jobs[required[0]].at
    tick();lit("")
    check(manuscriptSafe && exitState==0,"case stays lit until handoff, then waits")
    b.at=a.at+Vector(42,0,0)
    tick();lit("");chart(3)
    check(exitState==1 && Fired("xd_gates_open.Trigger")==1,"final state")
    """)
    for condition in ['','a.at=jobs[required[1]].at;Press(required[1])','a.down=true;tick()']:
        add(9,'wipe '+condition,r"""
        a.at=jobs[required[0]].at;b.at=a.at+Vector(140,0,0)
        Press(required[0])
        """+condition+r"""
        b.key=131072+8192
        tick();tick(0.6)
        check(Fired("xd_goal0.Enable")==1 && !paperMapBroken,"live map")
        tick(150.0)
        lit("")
        check(lostAt>0 && Fired("xd_goal0.Disable")==1,"cut hides map")
        """)
    add(14,'batches release on pickup',r"""
    lit("parcel");TakeParcel();lit("");a.at=siteOffset+Vector(4198,-2051,934);tick();lit("toy");chart(1)
    a.at=toyAt+Vector(-76,0,-31)
    RescueToy();lit("");chart(2)
    check(keptToy && toyHolder==a,"backpack")
    a.down=true
    tick();lit("")
    """)
    add(15,'switch to native fuel',r"""
    lit("radio");chart(0)
    Called();lit("radio")
    Depart();lit("");chart(0)
    check(Fired("xd_filler.StartGlowing")==1,"filler")
    for(local j=0;j<fuelNeed;j++)FuelDone()
    lit("truck");chart(1)
    check(Fired("xd_filler.StopGlowing")==1,"empty")
    a.at=platform;b.at=platform+Vector(478,145,0)
    for(local j=0;j<10;j++)tick()
    lit("")
    """)
    add(1,'outline failure never locks access',r"""
    NetProps.SetPropInt=function(entity,key,n){throw "mock unavailable"}
    Press(index)
    tick()
    Press(index)
    tick()
    check(focusWarned && exitState==1 && Fired("xd_gates_open.Trigger")==1,"failed lamp")
    """)
    return result
