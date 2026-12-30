"""Run the shipped encounters against the co-op stand-ins."""
if __package__:
    from .focus_cases import INTRO
else:
    from focus_cases import INTRO

STREET=INTRO+r"""
local entry=siteOffset+Vector(-742,4930,0)
wakeCalls <- []
function RushVictim(h,r){wakeCalls.append([h,r])}
function extra(){
    return Fired("xd_street_chaser.SpawnZombie")
}
function endCheck(){
    check(streetSpent && !streetOn && streetLeft==0 && !streetRun,"still armed")
    check(Fired("director.BeginScript")==Fired("director.EndScript"),"leaked alarm script")
    check(!Fired("director.ForcePanicEvent") && Fired("xd_gates_open.Trigger")==1,"one gate release")
    check(exitState==1 && progress==1 && required.len()==1,"unreleased street")
    check(chats.len()==0 || (chats.len()==1 && chats[0]==mapWelcome),"only the opening map keys")
    lit("")
    chart(1)
}
"""
def cases():
    result=[]
    def road(name,snippet):
        result.append((4,"street / "+name,STREET+snippet))
    def stacks(name,snippet):
        result.append((9,"library / "+name,INTRO+snippet+r"""
        lit("paper")
        chart(0)
        check(!exitState && !progress && required.len()==3 && !Fired("director.ForcePanicEvent"),"not a gate")
        check((chats.len()==0 || (chats.len()==1 && chats[0]==mapWelcome)),"no upstairs chat")
        """))
    road("reach panel before siren",r"""
        QuietStreet();QuietStreet()
        a.at=entry;tick()
        endCheck()
        check(!Fired("director.BeginScript") && !Fired("xd_street_loop.PlaySound") && Fired("xd_street_click.PlaySound")==1,"pre-empt")
    """)
    road("siren persists past the fallback budget and stops instantly",r"""
        a.at=entry;tick()
        check(streetRun && Fired("director.BeginScript")==1,"no Director mob source")
        for(local j=0;j<81;j++)tick(1)
        check(streetRun && !streetLeft && !extra() && !exitState && Fired("director.BeginScript")==1,"silent or stacked onslaught")
        QuietStreet();tick(60)
        check(Fired("director.EndScript")==1 && Fired("director.BeginScript")==1,"pursuit after switch")
        endCheck()
    """)
    road("give rescuers space then resume",r"""
        a.at=entry;tick();b.down=true;tick(1)
        check(!streetRun && streetOn && Fired("director.EndScript")==1,"rescue break")
        b.down=false;tick(4);check(!streetRun,"too soon")
        tick(5);check(streetRun && Fired("director.BeginScript")==2,"chase did not resume")
        QuietStreet();endCheck()
    """)
    road("vehicle alarm at threshold",r"""
        CarAlarm();a.at=entry;tick();tick(10)
        check(!streetRun && streetOn,"double alarm")
        tick(16);check(streetRun && Fired("director.BeginScript")==1,"old car alarm muted the whole street")
        QuietStreet();endCheck()
    """)
    road("map, remote human and cut",r"""
        bot.at=entry;tick();lit("")
        b.at=entry+Vector(0,0,132);tick()
        check(!streetOn && !streetSpent,"bot or parallel floor")
        b.at=entry;tick();lit("alarm")
        check(Fired("xd_objective_alarm.ShowHint")==1,"alarm has no objective")
        check(streetOn && !streetPast && Fired("xd_street_loop.PlaySound")==1,"client entry")
        local origin=Vector(0,0,0)
        MapGoal(2,origin,Vector(1,0,0),Vector(0,-1,0),Vector(0,0,1))
        local tx=chartOrigin[0]+streetPanel.x*chartScale,ty=chartOrigin[1]-streetPanel.y*chartScale
        check((Item("xd_goal2").GetOrigin()*(1.0/paperScale)-Vector(-0.34,(512-tx)*0.03678,(512-ty)*0.03678)).Length()<0.01,"wrong street map")
        b.at=streetPanel-Vector(0,-42,54);tick()
        QuietStreet();QuietStreet();a.at=entry;tick()
        endCheck()
        check(Fired("xd_street_loop.StopSound")==1 && Fired("xd_street_click.PlaySound")==1,"two uses")
    """)
    road("crossing a side street does not clear the alarm",r"""
        a.at=entry;tick()
        b.at=siteOffset+Vector(-6980,3520,1);tick();lit("alarm");chart(0)
        a.at=siteOffset+Vector(-8180,4710,1);tick()
        b.at=entry;tick();lit("alarm")
        check(streetOn && !streetSpent && !exitState && !Fired("xd_gates_open.Trigger"),"side exit")
        b.at=jobs[index].at;QuietStreet();endCheck()
        check(Fired("xd_street_loop.PlaySound")==1,"re-armed")
    """)
    road("hard limit while all humans are down",r"""
        a.at=entry;tick()
        a.down=true;b.down=true
        tick(streetDuration+1);check(streetOn && !exitState,"incap bypass")
        a.down=false;a.at=jobs[index].at;QuietStreet();endCheck()
        check(Fired("xd_street_loop.StopSound")==1,"unattended alarm")
    """)
    road("distant population and safety window",r"""
        wall=true
        for(local i=0;i<32;i++)crowd.append(Human(5+i,siteOffset+Vector(-6200,1286,0)))
        check(WavePressure()=="crowd" && WavePressure(true)==null,"distant population")
        a.at=entry;tick();tick(1.5)
        check(extra()==1,"local alarm was suppressed")
        QuietStreet();tick(2.5)
        check(extra()==1,"switch did not stop chase")
        endCheck()
    """)
    road("reuse nearby idlers first",r"""
        wall=true
        foreach(d in [188,290,325,420,510,580,675,710,744,771])
            crowd.append(Human(10+d,entry+Vector(d,0,0)))
        a.at=entry;tick();tick(1.5)
        check(wakeCalls.len()==1 && wakeCalls[0][0]==a && wakeCalls[0][1]<420,"wrong rush target")
        check(extra()==0 && streetLeft==3,"stacked or uncapped")
        QuietStreet();tick(9)
        check(wakeCalls.len()==1 && !extra(),"late rush")
        endCheck()
    """)
    road("two attacks on the run",r"""
        wall=true;a.at=entry;tick()
        for(local i=0;i<18;i++)tick(0.5)
        check(extra()==6 && streetWave==1,"first approach")
        a.at=siteOffset+Vector(-3610,3500,0)
        for(local i=0;i<18;i++)tick(0.5)
        check(streetWave==2 && extra()==12,"second corner "+extra())
        QuietStreet();tick(8);endCheck()
        check(extra()==12 && Fired("xd_objective_alarm.ShowHint")==1,"alarm replay")
    """)
    road("no wake beside downed teammate",r"""
        wall=true;a.at=entry
        crowd.append(Human(80,entry+Vector(285,0,0)))
        tick();b.down=true;tick(2)
        check(wakeCalls.len()==0 && !extra(),"rescue overwhelmed")
        QuietStreet();endCheck()
    """)
    road("stay on the street",r"""
        wall=true
        a.at=entry;tick()
        for(local j=0;j<110;j++)tick(0.5)
        check(extra()==12 && streetOn && !exitState,"common budget for short team "+extra())
        QuietStreet()
        endCheck()
    """)
    road("pin in sight and capped full team",r"""
        a.at=entry;roster.append(Human(4,departure));tick()
        tick(3.0)
        check(extra()==0,"exposed spawn")
        wall=true
        for(local j=0;j<90;j++)tick(0.5)
        check(extra()==20,"full team budget "+extra())
        tick(8.0);check(!exitState && streetOn,"timeout bypass");QuietStreet();endCheck()
    """)
    for name,setup in (('mob','Director.pending=5'),('rescue','b.down=true'),
            ('pinned','a.held=true'),('hurt','a.health=b.health=17'),
            ('tank','local t=Human(5,entry);t.survivor=false;t.zombieType=8;roster.append(t)'),
            ('busy','for(local j=0;j<8;j++)crowd.append(Human(12+j,entry))'),
            ('car','CarAlarm()')):
        road(name,'wall=true;a.at=entry;tick();'+setup+r"""
            tick(2.0);tick(2.5);tick(2.0)
            check(extra()==0,"extra infected under pressure")
            QuietStreet()
            endCheck()
        """)
    stacks("ground floor optional",r"""
        wall=true
        a.at=patrolOffset+Vector(-1760,3720,0);tick()
        bot.at=patrolOffset+Vector(-2218,2100,6);tick()
        check(!readingChecked,"outside or bot")
        b.at=patrolOffset+Vector(-2218,2100,6);tick();tick(2.0)
        check(readingChecked && Fired("xd_reading_guest.SpawnZombie")==1,"one encounter")
        b.at=departure;tick(40);b.at=bot.at;tick()
        check(Fired("xd_reading_guest.SpawnZombie")==1,"no refill")
    """)
    for name,setup in (('seen','wall=false'),('occupied','nearbyDanger=true'),
            ('close','bot.at=readingGuest'),('emergency','a.down=true'),
            ('director','Director.pending=8'),('vehicle','CarAlarm()')):
        stacks(name,'wall=true;b.at=patrolOffset+Vector(-2218,2100,6);'+setup+r"""
            tick()
            check(readingChecked && !Fired("xd_reading_guest.SpawnZombie"),"exposed or unsafe witch")
            wall=true;nearbyDanger=false;a.down=false;Director.pending=0;bot.at=departure
            tick(120)
            check(!Fired("xd_reading_guest.SpawnZombie"),"materialised behind team")
        """)
    return result
