"""Drive the last pour and the mission clock with real positions on map 15."""
START=r"""
local a=Human(1,departure), b=Human(2,departure), c=Human(3,departure), d=Human(4,departure)
roster=[a,b,c,d]
tick()
function pump(n){for(local i=0;i<n;i++)tick()}
function pending(){
    check(exitState==3 && Fired("xd_radio.FinaleEscapeFinished")==0 &&
          Fired("xd_last_bus.Trigger")==0 && Fired("xd_stats.RollStatsCrawl")==0 && focusNow=="truck","premature escape")
}
function win(){
    pump(10)
    check(exitState==4,"stranded survivors")
    Finish();FuelDone();Board();tick();Finish()
    check(Fired("xd_rescue.Enable")==1 && Fired("xd_rescue_entry.Enable")==1 &&
          Fired("xd_rescue.Disable")==1 && Fired("xd_rescue_entry.Disable")==1,"bad triggers")
    check(Fired("xd_radio.FinaleEscapeVehicleReadyForSurvivors")==1 &&
          Fired("xd_radio.FinaleEscapeFinished")==1 && Fired("xd_stats.RollStatsCrawl")==1 &&
          Fired("xd_last_bus.Trigger")==1 && Fired("xd_story.RunScriptCode")>=1 && Fired("xd_black.Fade")==1 && Fired("xd_cue_rescue.EndHint")==1,"victory not unique")
    check(focusNow=="" && Fired("xd_focus_truck.StopGlowing")==1,"truck still highlighted")
}
Called();Depart()
for(local i=0;i<12;i++)FuelDone()
a.at=platform+Vector(154,145,0)
b.at=platform+Vector(478,145,0)
c.at=platform+Vector(304,30,0)
d.at=platform+Vector(310,260,0)
Board();Finish()
check(exitState==2 && Fired("xd_rescue.Enable")==0 && !Fired("xd_radio.FinaleEscapeFinished"),"only 12 cans")
FuelDone();Finish();pending()
"""


def cases():
    out=[]
    def add(name,code):
        out.append((15,'rescue / '+name,START+code))
    add('already around truck before enable', 'win()')
    add('flyout follows every camera key and terminates', r"""
    keptToy=true
    win()
    check(Fired("xd_patch.Enable")==1,"missing mission patch")
    local craft=Item("xd_pilot")
    AirLift()
    local t0=Time()
    foreach(i,f in airTrack){
        clock=t0+f[0]
        AirLift()
        if(i+1<airTrack.len()){
            check((craft.GetOrigin()-f[1]).Length()<0.1,"missed flight key "+i)
            check((craft.GetAngles()-f[2]).Length()<0.1,"wrong bank "+i)
        }
    }
    local calls=Fired("xd_story.RunScriptCode")
    clock+=0.5
    AirLift()
    check(Fired("xd_story.RunScriptCode")==calls,"aircraft timer after credits")
    """)
    add('opposite sides of both volumes', 'a.at=platform+Vector(-30,-68,0);b.at=platform;win()')
    add('roof and late arrival', 'a.at=platform+Vector(315,145,98);b.at=fuelPort;pump(14);pending();b.at=platform;win()')
    add('repeated output during ready', 'tick();Finish();tick();Finish();Finish();pending();win()')
    add('one player and three distant AI', '''
    b.bot=true;c.bot=true;d.bot=true;b.at=departure;c.at=fuelPort;d.down=true
    pump(5);pending();win()
    ''')
    add('two humans and stuck AI', 'c.bot=true;d.bot=true;c.at=departure;d.at=departure;win()')
    add('spectator and dead player', 'c.survivor=false;d.dead=true;d.at=departure;c.at=departure;win()')
    add('bots alone', 'a.bot=true;b.bot=true;c.bot=true;d.bot=true;pump(10);Finish();tick(2.);Finish();pending();d.bot=false;win()')
    add('no survivors', 'roster=[];pump(10);Finish();tick(2.);Finish();pending();roster=[a];win()')
    add('late join and handoff', 'roster=[a,b];pump(3);roster=[a,b,c];c.at=departure;pump(12);pending();c.bot=true;win()')
    add('disconnected straggler', 'd.at=departure;pump(12);pending();roster=[a,b,c];win()')
    add('regroup after leaving', 'pump(3);a.at=departure;tick();pending();a.at=platform;tick();pending();win()')
    for flag in ('held','down'):
        add('delayed rescue '+flag,f'''
        pump(3);d.{flag}=true;tick();Finish();pending()
        local before=chats.len();pump(15);pending()
        check(chats.len()==before,"repeated chat")
        d.{flag}=false;tick();pending();win()
        ''')
    for pos in ('platform+Vector(400,-90,0)','platform+Vector(154,145,250)',
                'platform+Vector(305,145,-70)','fuelPort','radioAt','departure'):
        add('exclude '+pos,f'd.at={pos};pump(12);Finish();pending();d.at=platform;win()')
    out.extend(field_cases())
    return out


def field_cases():
    setup=r"""
    local a=Human(1,fuelPort),b=Human(2,radioAt),c=Human(3,fuelHomes[2]),d=Human(4,fuelHomes[7])
    roster=[a,b,c,d]
    tick()
    check(Fired("director.BeginScript")==1,"no approach boss guard")
    Called();Depart();Depart()
    check(!Fired("director.ForcePanicEvent"),"unbounded panic on call")
    function runFor(t){for(local i=0;i<t*4;i++)tick()}
    function tanks(){
        local n=0
        foreach(i,p in tankPlaces)n+=Fired("xd_fuel_tank"+i+".SpawnZombie")
        return n
    }
    function countPacks(expected,clowns,chargers,bosses){
        local n=0
        for(local j=0;j<4;j++)n+=Fired("xd_spawn"+j+".SpawnZombie")
        check(Fired("xd_field_male_clown.SpawnZombie")==clowns,"clown count")
        check(Fired("xd_field_charger.SpawnZombie")==chargers,"charger count")
        check(n+clowns+chargers==expected && tanks()==bosses,"wrong pack or tank count")
    }
    """
    modes=[]
    for difficulty,delta in [('Easy',-6),('Normal',0),('Hard',4),('Impossible',4)]:
        modes.append((15,'fuel / quotas on '+difficulty,setup+f"""
        Convars <- {{ GetStr=function(k){{return "{difficulty}"}} }}
        for(local j=0;j<800 && fieldFirstTank<0;j++)tick()
        countPacks({154+5*delta},5,2,2)
        check(fieldTarget=={34+delta},"wrong last wave quota")
        """))
    return modes+[
        (15,'fuel / difficulty vote during a wave',setup+r"""
        Convars <- { mode="Hard", GetStr=function(k){return mode} }
        for(local j=0;j<120 && fieldSent<26;j++)tick()
        check(fieldTarget==32 && fieldSent==26,"hard wave did not start")
        Convars.mode="Easy"
        for(local j=0;j<200 && tanks()==0;j++)tick()
        countPacks(58,2,1,1)
        check(fieldTarget==26,"vote did not reach next wave")
        Convars.mode="Impossible"
        for(local j=0;j<140 && fieldSent==0;j++)tick()
        check(fieldTarget==32 && fieldSent>0,"new round ignored vote")
        """),
        (15,'fuel / two waves, single, three waves, live pair, repeat',setup+r"""
        for(local i=0;i<12;i++)FuelDone()
        runFor(5);countPacks(0,0,0,0)
        runFor(12);countPacks(28,1,0,0)
        runFor(7);countPacks(28,1,0,0)
        runFor(13);countPacks(60,2,1,0)
        runFor(9);countPacks(60,2,1,1)
        local tank=Human(10,tankPlaces[0])
        tank.survivor=false;tank.zombieType=8;roster.append(tank)
        runFor(90);countPacks(60,2,1,1)
        tank.dead=true
        runFor(9);countPacks(60,2,1,1)
        runFor(12);countPacks(88,3,1,1)
        runFor(21);countPacks(120,4,2,1)
        runFor(21);countPacks(154,5,2,1)
        for(local i=0;i<60 && tanks()<2;i++)tick()
        countPacks(154,5,2,2)
        local lane=fieldFirstTank,uses=Fired("xd_fuel_tank"+lane+".SpawnZombie")
        check(lane>=0,"pair lost its lead")
        tank.dead=false
        runFor(1);countPacks(154,5,2,2)
        runFor(2);countPacks(154,5,2,3)
        check(Fired("xd_fuel_tank"+lane+".SpawnZombie")==uses,"stacked Tanks")
        local other=Human(11,tankPlaces[1])
        other.survivor=false;other.zombieType=8;roster.append(other)
        runFor(45);countPacks(154,5,2,3)
        tank.dead=true
        runFor(45);countPacks(154,5,2,3)
        other.dead=true
        runFor(75);countPacks(248,8,3,4)
        check(exitState==2 && fuelCount==12,"combat completed the fuel objective")
        FuelDone()
        runFor(120);countPacks(248,8,3,4)
        check(exitState==3,"missing extraction")
        """),
        (15,'fuel / far end of the courts',setup+r"""
        foreach(h in roster)h.at=fuelHomes[12]
        runFor(17);countPacks(28,1,0,0)
        """),
        (15,'fuel / pour shortens only an active intermission',setup+r"""
        runFor(16);countPacks(28,1,0,0)
        check(fieldRest && fieldNext-Time()>8.0,"missing rest")
        FuelDone();FuelDone()
        runFor(3);countPacks(28,1,0,0)
        runFor(1);countPacks(30,1,0,0)
        local next=fieldNext
        FuelDone()
        check(fieldNext==next && !fieldRest,"overrode an active wave")
        runFor(13);countPacks(60,2,1,0)
        """),
        (15,'fuel / the rear of a wave reaches the fuel port late',setup+r"""
        runFor(16);countPacks(28,1,0,0)
        for(local i=0;i<5;i++)crowd.append(Human(40+i,fuelPort))
        FuelDone()
        runFor(7);countPacks(28,1,0,0)
        crowd.clear()
        runFor(3);countPacks(28,1,0,0)
        runFor(1);countPacks(30,1,0,0)
        """),
        (15,'fuel / a few stragglers cannot cancel later waves',setup+r"""
        runFor(16)
        for(local i=0;i<4;i++)crowd.append(Human(40+i,fuelPort))
        runFor(18);countPacks(28,1,0,0)
        runFor(12);countPacks(60,2,1,0)
        """),
        (15,'fuel / pressure and early completion',setup+r"""
        a.down=true;runFor(65)
        a.down=false;b.held=true;runFor(50)
        b.held=false
        for(local i=0;i<9;i++)crowd.append(Human(40+i,radioAt))
        runFor(21);countPacks(0,0,0,0)
        crowd.clear()
        runFor(12);countPacks(28,1,0,0)
        for(local j=0;j<fuelNeed;j++)FuelDone()
        runFor(90);countPacks(28,1,0,0)
        check(exitState==3 && Fired("xd_rescue.Enable")==1,"early escape blocked")
        """),
        (15,'fuel / live Charger never freezes a dispatch',setup+r"""
        local ch=Human(12,tankPlaces[0])
        ch.survivor=false;ch.zombieType=6;roster.append(ch)
        runFor(46);countPacks(60,2,0,1)
        """),
        (15,'fuel / finished in the gap between Tanks',setup+r"""
        for(local i=0;i<600 && fieldFirstTank<0;i++)tick()
        countPacks(154,5,2,2)
        for(local j=0;j<fuelNeed;j++)FuelDone()
        runFor(45);countPacks(154,5,2,2)
        check(exitState==3,"pending pair blocked escape")
        """),
        (15,'fuel / can flung above the stands or lost across the fence',setup+r"""
        local prop=TestCan(fuelHomes[7],7)
        Entities.FindByClassname=function(prev,kind){
            return prev==null && kind=="weapon_gascan" && !prop.lost ? prop : null
        }
        fuelCount=12
        function scan(t){clock=t;CheckFuel(t,roster,roster)}
        scan(3.)
        prop.at=fuelPort+Vector(0,0,345)
        scan(4.);scan(6.)
        check(!prop.lost && fuelLive==1 && fuelOutside.len()==1,"deleted mid-air")
        prop.at=fuelPort+Vector(30,0,-40)
        scan(7.)
        check(fuelOutside.len()==0 && !prop.lost,"can landed inside")
        prop.at=Vector(fuelLimits[2]+80,20,10)
        scan(12.);scan(14.)
        prop.held=a
        scan(15.)
        check(fuelOutside.len()==0 && !prop.lost,"can picked up")
        prop.held=null
        scan(17.);scan(19.)
        check(!prop.lost && fuelLive==1,"restarted crossing timer")
        scan(20.)
        check(prop.lost && fuelLive==0 && fuelShort==20. && fuelCount==12,"persistent boundary loss")
        scan(21.+fuelDelay)
        local issued=0
        foreach(i,at in fuelHomes)issued+=Fired("xd_can_"+i+".SpawnItem")
        check(issued==1 && fuelCount==12,"wrong refill count")
        """),
        (15,'fuel / checkpoint retry',r"""
        local a=Human(1,departure)
        roster=[a]
        local emitter=TestCan(fuelHomes[0]),other=TestCan(fuelHomes[1])
        emitter.name="xd_can_0";other.name="other_emitter"
        local shelf=TestCan(fuelHomes[0]),thrown=TestCan(fuelPort),late=TestCan(fuelHomes[2])
        local imported=TestCan(fuelHomes[3],3,871),held=TestCan(fuelPort,4,872)
        imported.props["m_nSkin"]=0;held.held=a
        local items=[shelf,thrown,imported,held],original=Entities.FindByClassname
        Entities.FindByClassname=function(prev,kind){
            if(kind!="weapon_gascan" && kind!="weapon_scavenge_item_spawn")return original(prev,kind)
            local ready=prev==null
            foreach(item in kind=="weapon_gascan"?items:[emitter,other]){
                if(ready && !item.lost)return item
                if(prev==item)ready=true
            }
            return null
        }
        tick()
        check(emitter.lost && shelf.lost && thrown.lost && !other.lost,"stale mission or foreign emitter")
        check(!imported.lost && !held.lost && !radioReady && fuelCount==0,"checkpoint inventory")
        items.append(late)
        local created={}
        SpawnEntityFromTable <- function(kind,keys){
            if(kind!="weapon_scavenge_item_spawn" || keys.targetname in created)
                throw "wrong or duplicate emitter"
            created[keys.targetname]<-keys
            return TestCan(keys.origin)
        }
        Called();Depart();Depart()
        check(late.lost && Fired("xd_can_*.SpawnItem")==1,"late stale can or second release")
        foreach(i,p in fuelHomes){
            // A real quick restart empties these templates. Only a fresh
            // native spawner can issue a new can in that case.
            check(!Fired("xd_refill"+i+".ForceSpawn"),"relied on empty restart template")
            local kv=created["xd_can_"+i]
            check((kv.origin-p).Length()<0.1 && kv.spawnflags==2 && kv.angles.y==i*47,"incorrect replacement emitter")
            items.append(TestCan(p,i,900+i))
        }
        tick(1.0)
        check(fuelCount==0 && fuelLive==13 && !fuelCarried,"foreign fuel counted")
        TrackLooseFuel()
        foreach(item in mapFuelTargets)check(item!=null && item!=imported && item!=held,"stale pin")
        """)
    ]
