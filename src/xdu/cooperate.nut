// Map-local cooperative logic. Keep native incapacitation, closets, revival,
// checkpoint transitions and Director pacing. No kill quota or stage timer
// apart from the single manually initiated evacuation.
index <- 0
progress <- 0
prompted <- {}
exitState <- 0
printed <- false
hintTime <- 0.0
clockPanel <- -1
awaitingTeam <- false
target <- departure
pulseAt <- 0.0
noteTime <- 0.0
waitNotice <- 0.0
gateNotice <- {}
clockEnd <- -1.0
secondsLeft <- 1000
lostAt <- -1.0
panicTime <- 0.0
nextRush <- 0.0
nextSpawn <- 0.0
reserve <- 0
sequence <- 0
breather <- 0.0
burstEnd <- 0.0
lastLane <- null
laneUntil <- 0.0
function Sound() { EntFire("xd_ping","PlaySound") }
function Say(s){ ClientPrint(null,3,s) }
function Directions(s){ MapReminder();Say(s+mapKeys) }
function Cue(pos,caption,duration=10.0){
    local marker=Entities.FindByName(null,"xd_hint")
    local point=Entities.FindByName(null,"xd_beacon")
    if(point==null || marker==null)return
    // At arm's reach the local use prompt replaces the distant explanation.
    HideObjective()
    target=pos
    marker.__KeyValueFromString("hint_caption",caption)
    point.SetOrigin(pos)
    EntFire("xd_hint","EndHint")
    EntFire("xd_hint","ShowHint","",0.06)
    hintTime=Time()+duration
}
function StopClock(){
    if(clockPanel>=0)EntFire("xd_seconds_"+clockPanel,"StopOverlays")
    clockPanel=-1
}
function ShowClock(secs){
    DismissMapHelp()
    local position=timerLength.tointeger()-secs
    local panel=(position/10).tointeger()
    local name="xd_seconds_"+panel
    local changed=panel!=clockPanel
    if(changed){
        StopClock()
        clockPanel=panel
        EntFire(name,"StartOverlays")
    }
    local face=position%10+1
    if(face!=1 || !changed)EntFire(name,"SwitchOverlay",face.tostring(),changed?0.05:0.0)
}
paperRun <- false
paperRunFinished <- false
function StartPaperRun(){
    if(chapter!=9 || paperRun || paperRunFinished || lostAt>=0.0)return
    // One Director script owns the whole chase. Don't stack ForcePanicEvent
    // or the optional small packs on top of it.
    reserve=0
    paperRun=true
    SetPaperLeg(0)
    EntFire("director","BeginScript","xd_signal9_escape")
    printl("[XD] pursuit armed")
}
function StopPaperRun(){
    if(!paperRun)return
    paperRun=false
    paperRunFinished=true
    reserve=0
    paperLeft=0
    EntFire("director","EndScript")
    EntFire("xd_escape_hint","EndHint")
    printl("[XD] pursuit released")
}
function CheckPaperRun(team){
    if(!paperRun || exitState!=1)return
    // This is the real info_changelevel volume, not the 510 HU rest
    // radius. One runner cannot switch off the horde for a split team.
    local real=0
    foreach(h in team){
        if(IsPlayerABot(h) || h.IsDead())continue
        real++
        local v=h.GetOrigin()
        if(h.IsIncapacitated() || h.IsDominatedBySpecialInfected())return
        if(v.x<escapeRoom[0] || v.y<escapeRoom[1] || v.x>escapeRoom[2] ||
           v.y>escapeRoom[3] || v.z<0 || v.z>escapeRoom[4])return
    }
    if(real>0)StopPaperRun()
}
function CarAlarm(){
    if(chapter==4)streetCarUntil=Time()+22.0
    if(chapter==9)paperRest=Time()+22.0
    panicTime=Time()+105.0
    breather=Time()+43.0
    reserve=0
    printl("[XD] car alarm")
}
function TankAlive(){
    local it=null
    while((it=Entities.FindByClassname(it,"player"))!=null)
        if(!it.IsSurvivor() && !it.IsDead() && it.GetZombieType()==8)return true
    return false
}
// Check actual pressure at the instant a switch is used.  Director
// waves, special attacks and the objective itself are never cancelled.
function WavePressure(localEvent=false){
    if(TankAlive())return "tank"
    local team=[],weak=0,p=null
    while((p=Entities.FindByClassname(p,"player"))!=null){
        if(!p.IsSurvivor() || p.IsDead())continue
        if(p.IsIncapacitated() || p.IsDominatedBySpecialInfected())return "rescue"
        if(p.GetHealth()+p.GetHealthBuffer()<=28)weak++
        team.append(p)
    }
    if(team.len()<2 || weak>=2 || (team.len()==2 && weak>0))return "injured"
    if(nativeCrowd){
        try{if(Director.GetPendingMobCount()>0)return "pending"}
        catch(ex){nativeCrowd=false}
    }
    local near=0,total=0,it=null
    while((it=Entities.FindByClassname(it,"infected"))!=null){
        total++
        foreach(h in team)if((h.GetOrigin()-it.GetOrigin()).Length()<1100){near++;break}
        // Ambient actors several blocks away should not suppress a local
        // choice. Major switches keep the original whole-map budget.
        if(near>=8 || (!localEvent && total>=24))return "crowd"
    }
    return null
}
function CallWave(localEvent=false){
    if(Time()<panicTime)return
    local pressure=WavePressure(localEvent)
    if(pressure!=null){
        PauseExtras(Time(),30.0)
        printl("[XD] director already engaged "+pressure)
        return
    }
    reserve=0
    breather=Time()+45.0
    panicTime=Time()+RandomFloat(107.0,136.0)
    EntFire("director","ForcePanicEvent")
    printl("[XD] director event "+index)
}
function Shelter(v){
    return (v-departure).Length2D()<510 || (v-platform).Length2D()<510
}
function ClearSight(h,v){
    local tr={start=h.EyePosition(),end=v,ignore=h,mask=1}
    TraceLine(tr)
    return !("hit" in tr) || !tr.hit || (("fraction" in tr) && tr.fraction>0.994)
}
function Hidden(h,v){
    local eye=h.EyePosition()
    foreach(height in [12,60]){
        local tr={start=eye,end=v+Vector(0,0,height),ignore=h,mask=1}
        TraceLine(tr)
        if(!("hit" in tr) || !tr.hit || (("startsolid" in tr) && tr.startsolid))return false
        if(("fraction" in tr) && tr.fraction>0.98)return false
    }
    return true
}
assessAt <- 0.0
knownSurvivors <- 0
nativeCrowd <- true
function PauseExtras(now,seconds){
    reserve=0
    if(breather<now+seconds)breather=now+seconds
}
function Assess(now,team){
    // Observe the whole fight, including time between supplemental packs.
    // Only the map's extra commons back off. Never change DirectorOptions,
    // stop an active alarm, or ask the director to reset its timers.
    if(now<assessAt)return
    assessAt=now+0.75
    if(team.len()<knownSurvivors)PauseExtras(now,36.0)
    knownSurvivors=team.len()
    local weak=0
    foreach(h in team){
        if(h.IsIncapacitated()){PauseExtras(now,30.0);return}
        if(h.IsDominatedBySpecialInfected()){PauseExtras(now,22.0);return}
        if(h.GetHealth()+h.GetHealthBuffer()<=28)weak++
    }
    if(team.len()<2 || weak>=2 || (team.len()==2 && weak>0)){
        PauseExtras(now,24.0);return
    }
    if(nativeCrowd){
        try{if(Director.GetPendingMobCount()>0)PauseExtras(now,22.0)}
        catch(ex){nativeCrowd=false}
    }
}
pursueUntil <- 0.0
function AfterKnocks(carrier){
    // An optional response to the noise, never a defence timer. It uses
    // the existing hidden spawn lanes, not a second Director panic event.
    local now=Time()
    if(chapter!=14 || !keptToy)return
    // A quiet pickup must stay quiet when the team's injured. A pending
    // ordinary street pack is also cancelled in the middle of the suite.
    reserve=0
    if(nextRush<now+34.0)nextRush=now+34.0
    if(now<panicTime || now<breather || TankAlive())return
    local team=[],p=null
    while((p=Entities.FindByClassname(p,"player"))!=null){
        if(!p.IsSurvivor())continue
        if(p.IsDead() || p.IsIncapacitated() || p.IsDominatedBySpecialInfected())return
        team.append(p)
    }
    if(team.len()<2 || carrier.GetHealth()+carrier.GetHealthBuffer()<=27)return
    assessAt=0.0
    Assess(now,team)
    if(now<breather)return
    local near=0,total=0,it=null
    while((it=Entities.FindByClassname(it,"infected"))!=null){
        total++
        foreach(h in team)if((h.GetOrigin()-it.GetOrigin()).Length()<1140){near++;break}
        if(near>=4 || total>=24)return
    }
    local k=team.len()==4?7:4
    nextRush=now+46.0
    nextSpawn=now+2.55
    pursueUntil=now+9.4
    burstEnd=pursueUntil
    reserve=k
    printl("[XD] 707 pursuit scheduled "+k)
}
function Flank(now,team){
    // Regular road packs and the seventh-floor withdrawal never overlap.
    if(exitState>=2 || lostAt>=0.0 || coves.len()==0 || crossPhase==1 || crossPhase==2)return
    Assess(now,team)
    if(now<breather || now<nextSpawn)return
    if(now>=burstEnd)reserve=0
    if(reserve==0 && now<nextRush)return
    nextSpawn=now+2.3
    local outside=false,lead=null
    foreach(h in team){
        if(!IsPlayerABot(h) && !Shelter(h.GetOrigin())){
            outside=true
            if(lead==null || (reserve>0 && h==roadLead))lead=h
        }
        if(h.IsIncapacitated() || h.IsDominatedBySpecialInfected()){PauseExtras(now,30.0);return}
    }
    if(!outside){PauseExtras(now,6.0);return}
    if(TankAlive()){PauseExtras(now,24.0);return}
    if(now>=pursueUntil){
        RoamingPack(now,team,lead)
        return
    }
    local pop=0,close=0,it=null
    while((it=Entities.FindByClassname(it,"infected"))!=null){
        pop++
        foreach(h in team){
            if((it.GetOrigin()-h.GetOrigin()).Length()<1100){close++;break}
        }
        if(close>=8){PauseExtras(now,RandomFloat(11.0,17.0));return}
        // Distant idlers block generic additions. They must not silence a
        // street alarm streets away. Check local pressure separately there.
        if(pop>=38){reserve=0;nextRush=now+RandomFloat(9.0,14.0);return}
    }
    if(reserve==0)return
    if(!SendCommon(now,team,toyAt,true)){
        reserve=0
        return
    }
    reserve--
    nextSpawn=now+RandomFloat(0.46,0.96)
}
function SendCommon(now,team,origin,pursuit,alarm=false,sameFloor=false){
    if(coves.len()==0)return false
    local start=RandomInt(0,coves.len()-1)
    local choice=null
    for(local k=0;k<coves.len();k++){
        local v=coves[(k+start)%coves.len()]
        local d=(v-origin).Length()
        if(pursuit && (fabs(v.z-origin.z)>80 || d>1430))continue
        if(sameFloor && fabs(v.z-origin.z)>88)continue
        // No infected materialising inside 707, including the shared wash bay.
        if(chapter==14 && fabs(v.z-toyAt.z)<86 && v.y>=toyAt.y-290 && v.y<toyAt.y+180 && v.x>toyAt.x-783 && v.x<toyAt.x+110)continue
        if(Shelter(v) || d<581 || d>1720 || (v.z-origin.z)>244 || (origin.z-v.z)>260)continue
        if(lastLane!=null && (lastLane-v).Length()<100 && now<laneUntil)continue
        local good=true
        foreach(h in team){
            if((v-h.GetOrigin()).Length()<570 || !Hidden(h,v)){good=false;break}
        }
        if(good){choice=v;break}
    }
    if(choice==null)return false
    local name=alarm?"xd_street_chaser":"xd_spawn"+(sequence%4)
    local spawn=Entities.FindByName(null,name)
    if(spawn==null)return false
    spawn.SetOrigin(choice)
    EntFire(name,"SpawnZombie")
    if(pursuit)printl("[XD] pursuing 707 "+choice)
    lastLane=choice
    laneUntil=now+1.45
    sequence++
    return true
}
function ResetGuide(){
    EntFire("xd_hint","EndHint")
    hintTime=0.0
}
function Prompt(now,humans,id,pos,text,range=255){
    // A single, local, short hint at an actual interaction. Never issue
    // off-screen instructions to follow a teammate to a walking checkpoint.
    if(id in prompted || now<hintTime)return
    foreach(h in humans){
        local to=pos-h.EyePosition()
        if(to.Length()>range || !ClearSight(h,pos))continue
        if(to.Length()>88 && to.Dot(h.EyeAngles().Forward())<0.42*to.Length())continue
        prompted[id]<-true
        // Keep the icon off the reticle, especially for a breakable lock.
        local rise=id=="lock"?26:(id=="roo" || id=="street"?10:16)
        Cue(pos+Vector(0,0,rise),text,3.8)
        return
    }
}
function InLeftRoom(pos){
    // The cross-aisle door is at midspan. Stay inside the room walls.
    // The common hall, right room and neighbouring floors cannot release it.
    if(chapter!=14)return false
    local v=pos-roomPoint
    return fabs(v.z)<90 && fabs(v.x)<100 && v.y<=140 && v.y> -161
}
function Goal(){
    if(index>=jobs.len())return chapter==15?"到西看台下呼叫救援":"前往安全屋集合"
    local j=jobs[index]
    if(j.act=="timer")return "到礼仪广场展台取回论文"
    if(chapter==9 && manuscriptDrop!=null)return "论文掉落  到折图的纸张标记处按 E 拾回"
    if(chapter==9 && manuscriptSafe)return "论文已入箱  全队撤过南线"
    if(j.act=="confirm")return "在 E 楼一层西穿堂接通回路"
    if(j.act=="escape")return "护送持稿人到南侧林道"
    if(j.act=="room")return "去 707 左室带上肥嘟嘟"
    if(chapter==1)return progress==0?"在行政楼南厅接通电源":"到游泳馆地下设备层启动排水"
    if(j.act=="lock")return "射击北门左侧的挂锁"
    if(j.act=="alarm")return "到街角关闭联防警报"
    if(j.act=="aid")return "进西药房　从配药台带上药箱"
    if(j.act=="triage")return aidLost!=null?"找回掉落的药箱":"把药箱送到北门外雨棚的推床"
    if(j.act=="parcel")return "去老综北二楼取 707 的包裹"
    return j.title
}
function ShowJob(){
    ResetGuide()
    index=progress<required.len()?required[progress]:jobs.len()
    UpdateFocus()
    if(index>=jobs.len()){
        if(exitState!=0)return
        exitState=1
        if(chapter<15){
            if(accessAt!=null){
                EntFire("xd_gates_open","Trigger")
                Sound()
                if(chapter==14){
                    TellCarrier(toyHolder,"你背上了肥嘟嘟","背上了肥嘟嘟")
                    EntFire("xd_cue_lobby","EndHint")
                    EntFire("xd_lobby_up","StopGlowing")
                    EntFire("xd_lobby_down","StartGlowing")
                    cabinFloorCue=true
                    MapReminder()
                    EntFire("xd_cue_lift","ShowHint","",0.25)
                }
                else if(chapter==9){
                    MapReminder()
                    EntFire("xd_escape_hint","ShowHint","",0.2)
                }else{
                    gateMessageAt=Time()
                    MapReminder()
                    EntFire("xd_cue_passage","ShowHint","",0.3)
                }
            }
        }else{
            local radio=Entities.FindByName(null,"xd_radio")
            if(radio!=null)radio.SetOrigin(radioAt)
        }
        printl("[XD] exit enabled "+chapter)
        return
    }
    if(jobs[index].panel!=null)EntFire("xd_call"+index+"_light","ShowSprite")
}
function Begin(){
    if(printed)return
    printed=true
    nextRush=Time()+RandomFloat(10.0,18.0)
    ShowJob()
    mapHelpStart=Time()+2.5
    printl("[XD] campaign "+chapter+" live "+required.len()+" required")
}
function Advance(){
    if(lostAt>=0 || index>=jobs.len())return
    local job=jobs[index]
    if((chapter==1 && progress==0) || job.act=="parcel"){
        EntFire("xd_first_open","Trigger")
        Sound()
        if(chapter==1)Directions("南厅已通电  穿过远望谷主副馆去泳馆地下排水")
        else Directions("穿过新综去海棠 18 号楼  从东南角电梯上七楼")
    }
    if(job.act=="timer"){
        StartPaperRun()
        clockEnd=Time()+timerLength
        secondsLeft=timerLength.tointeger()
        ShowClock(secondsLeft)
        EntFire("xd_blink","Enable")
        EntFire("xd_warning","PlaySound")
        EntFire("xd_warning","StopSound","",2.5)
        TellCarrier(manuscriptHolder,"你带着论文  去 E 楼西穿堂通电"+mapKeys,"带着论文  护送到 E 楼西穿堂"+mapKeys)
        printl("[XD] evacuation armed "+clockEnd)
    }else if(job.act=="confirm"){
        if(paperRun)SetPaperLeg(1)
        EntFire("xd_bell","PlaySound")
        Directions(manuscriptDrop!=null?"回路已接通  先按折图找回论文":"回路已接通  把论文送到南侧林道收件箱")
        printl("[XD] circuit confirmed")
    }else if(job.act=="escape"){
        if(paperRun)SetPaperLeg(2)
        clockEnd=-1.0
        Burst(false)
        StopClock()
        printl("[XD] evacuation clear "+secondsLeft)
    }else if(job.act=="room"){
        EntFire("xd_knock","PlaySound","",0.2)
        EntFire("xd_knock","PlaySound","",0.85)
        EntFire("xd_knock","PlaySound","",2.24)
    }
    if(job.panel!=null){
        EntFire("xd_call"+index+"_click","PlaySound")
        if(job.act=="confirm"){
            EntFire("xd_call"+index+"_wait","HideSprite")
            EntFire("xd_call"+index+"_done","ShowSprite")
        }
        EntFire("xd_call"+index+"_light","HideSprite")
        EntFire("xd_call"+index,"Lock")
    }
    if(job.wave && !paperRun)CallWave()
    printl("[XD] action "+chapter+" "+index+" "+job.act)
    progress++
    ShowJob()
}
function Press(i){
    if(lostAt>=0.0 || i<0 || i>=jobs.len() || jobs[i].panel==null)return
    Begin()
    if(i!=index){
        if(i>index && Time()>=noteTime){
            Directions(chapter==1?"先到行政楼南厅送电":"先到礼仪广场展台取回论文")
            noteTime=Time()+18.0
        }
        return
    }
    if(jobs[i].act=="timer"){
        local taker=DeskUser(jobs[i].panel)
        if(taker==null)return
        local p=null
        while((p=Entities.FindByClassname(p,"player"))!=null){
            if(!p.IsSurvivor() || p.IsDead() || IsPlayerABot(p))continue
            if((p.GetOrigin()-jobs[i].at).Length()>2100 || p.IsIncapacitated()){
                if(Time()>=waitNotice){
                    Say("等队友到齐再取论文")
                    waitNotice=Time()+5.0
                }
                return
            }
        }
        TakeManuscript(taker)
        if(manuscriptHolder!=taker)return
    }else if(jobs[i].act=="confirm" && DeskUser(jobs[i].panel)==null)return
    Advance()
}
function Burst(failed){
    EntFire("xd_blink","Disable")
    EntFire("xd_red","TurnOff","",0.48)
    EntFire("xd_warning","StopSound")
    if(failed){
        for(local i=0;i<paperSlots.len();i++)HideSheet(i)
        EntFire("xd_final_cut","Trigger")
        return
    }
    EntFire("xd_roll","PlaySound")
    EntFire("xd_rumble","StartShake")
    EntFire("xd_ember","Fade")
    for(local j=0;j<4;j++){
        EntFire("xd_boom"+j,"Explode","",j*0.18)
        EntFire("xd_smoulder"+j,"Start","",j*0.18)
        EntFire("xd_smoulder"+j,"Stop","",j*0.18+40.0)
    }
}
function Wipe(now,team){
    if(now<lostAt+failureDuration || now<pulseAt)return
    if(pulseAt==0.0){
        foreach(tag in ["xd_cut0","xd_cut1","xd_cut2"])EntFire(tag,"Disable")
        printl("[XD] end cut "+(now-lostAt))
    }
    pulseAt=now+0.5
    // This is an ordinary cooperative defeat. Do not issue a map command,
    // edit the save, touch server cvars or impose an individual death count.
    foreach(h in team)if(!h.IsDead())h.TakeDamage(10000,32,null)
}
function Timer(now,team){
    local remain=clockEnd-now
    if(remain<=0){
        lostAt=now
        StopPaperRun()
        UpdateFocus()
        clockEnd=-1.0
        Burst(true)
        EntFire("xd_hint","EndHint")
        StopClock()
        printl("[XD] evacuation timeout")
        return false
    }
    local secs=ceil(remain).tointeger()
    if(secs!=secondsLeft){
        if(secs==120 || secs==60 || secs==30 || secs==10 || secs<=5){
            EntFire("xd_bell","PlaySound")
            // The clock remains visible. Avoid duplicate chat countdowns.
        }
        secondsLeft=secs
        ShowClock(secs)
    }
    if((manuscriptHolder!=null || manuscriptSafe) && jobs[index].act=="escape"){
        local out=0,total=0
        foreach(h in team){
            if(IsPlayerABot(h))continue
            total++
            local p=h.GetOrigin()
            if(p.y>south || p.z>92 || p.z< -32 || h.IsIncapacitated())continue
            out++
            if(h==manuscriptHolder && ActiveCarrier(h) &&
                (p-jobs[index].at).Length2D()<=jobs[index].r &&
                ClearSight(h,receiptAt-Vector(4,0,0)))SecureManuscript()
        }
        if(total>0 && out==total && manuscriptSafe){Advance();return true}
        if(manuscriptSafe && !awaitingTeam){
            awaitingTeam=true
            Directions("论文已入箱  等队友撤过南线")
        }
    }
    return true
}
function Step(){
    if(exitState==4)return
    local now=Time(),p=null
    local humans=[],team=[]
    while((p=Entities.FindByClassname(p,"player"))!=null){
        if(!p.IsSurvivor() || p.IsDead())continue
        team.append(p)
        if(!IsPlayerABot(p) && !p.IsIncapacitated())humans.append(p)
    }
    if(lostAt>=0.0){Wipe(now,team);return}
    if(humans.len()>0){Begin();MapHelpTick(now)}
    GateTick(now,humans)
    if(chapter==11)AidTick(humans)
    if(chapter==14)CabinTick(now,humans)
    if(printed)PatrolTick(now,humans,team)
    if(chapter==4 && printed)StreetTick(now,humans,team)
    if(patrolSector==8 && printed && !paperRun && !paperRunFinished)CheckStacks(now,humans,team)
    PocketMaps(humans,now)
    Mementos(now,humans,team)
    if(clockEnd>0.0 && !Timer(now,team))return
    if(paperRun){
        CheckPaperRun(team)
        if(paperRun)PressPursuit(now,humans,team)
    }
    if(humans.len()==0)return
    if(crossPhase!=1 && crossPhase!=2)VisitSideRoom(now,humans,team)
    NearbyThings(humans,now)
    if(index<jobs.len()){
        local task=jobs[index]
        if(task.act=="parcel")Prompt(now,humans,"parcel",mailAt-Vector(3,0,0),"按 E 取走 707 的包裹",170)
        if(task.act=="lock")Prompt(now,humans,"lock",accessAt-Vector(0,6,0),"射击或近战打断挂锁",360)
        if(task.panel!=null){
            local line="按 E 送电开闸"
            if(chapter==1 && progress>0)line="按 E 启动排水泵"
            if(task.act=="confirm")line="按 E 接通疏散回路"
            if(task.act=="timer")line="按 E 取稿会引来尸潮  @@PAPER_TIME@@内交稿并全队过线"
            Prompt(now,humans,index,task.panel,line)
        }
        if(index<jobs.len() && accessAt!=null){
            // A team that missed the primary objective gets one in-world
            // reminder on arrival, never a second control or a trail of pins.
            if(chapter!=9 && chapter!=4 && chapter!=5 && focusNow!="" && 
               now>=objectiveAgain && focusNow in objectiveShown && !(focusNow in gateNotice) &&
               !(chapter==11 && aidLost!=null)){
                foreach(h in humans)if((h.GetOrigin()-gateCentre).Length()<320){
                    gateNotice[focusNow]<-true
                    objectiveLive=focusNow
                    EntFire("xd_objective_"+focusNow,"ShowHint")
                    break
                }
            }
            if(now>=noteTime && chapter==9){
                foreach(h in humans){
                    if((h.GetOrigin()-accessAt).Length()>360)continue
                    local code=h.GetEntityIndex(),line=Goal()
                    if(code in gateNotice && gateNotice[code].who==h && gateNotice[code].line==line)continue
                    ClientPrint(h,3,line+mapKeys)
                    gateNotice[code]<-{who=h,line=line}
                }
            }
        }
    }else if(chapter==15)Extraction(now,humans,team)
    ObjectiveTick(now,humans)
    if(!paperRun && !paperRunFinished && (chapter!=4 || !streetOn))Flank(now,team)
}
