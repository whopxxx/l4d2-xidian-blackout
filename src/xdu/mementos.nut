// Side events don't modify weapon slots, revive state, the check-point
// inventory or player controls. Only two small booleans follow a chapter.
reserveUsed <- false
function TryReserve(){
    if(reserveUsed || chapter!=11)return
    reserveUsed=true
    EntFire("xd_reserve_use","Kill")
    EntFire("xd_reserve_door","Open")
    Sound()
    CallWave()
    printl("[XD] opened reserve "+chapter)
}
manuscriptHolder <- null
manuscriptLast <- null
manuscriptDrop <- null
droppedAt <- -1.0
keptParcel <- false
parcelHolder <- null
keptToy <- false
storyReady <- false
toyHolder <- null
function Item(name){return Entities.FindByName(null,name)}
function Remember(){
    try {
        SaveTable("xd_signal_94",{parcel=keptParcel,toy=keptToy})
    } catch (err){printl("[XD] no chapter storage "+err)}
}
function ResumeMail(){
    storyReady=true
    if(chapter<13)return
    local t={}
    try {RestoreTable("xd_signal_94",t)} catch(err){}
    if(chapter==15){
        if("parcel" in t)keptParcel=t.parcel
        if("toy" in t)keptToy=t.toy
    }
    Remember()
    printl("[XD] mail "+keptParcel+" toy "+keptToy)
}
function TakeParcel(){
    if(mailAt==null || keptParcel)return
    Begin()
    if(index>=jobs.len() || jobs[index].act!="parcel")return
    keptParcel=true
    if("activator" in this && ActiveCarrier(activator))parcelHolder=activator
    else{
        local p=null,best=112.0
        while((p=Entities.FindByClassname(p,"player"))!=null)if(ActiveCarrier(p)){
            local dx=(p.EyePosition()-mailAt).Length()
            if(dx<best){best=dx;parcelHolder=p}
        }
    }
    EntFire("xd_express","Kill")
    EntFire("xd_mail_pin","HideSprite")
    EntFire("xd_knock","PlaySound")
    EntFire("xd_knock","PlaySound","",0.65)
    if(parcelHolder!=null){
        CarryPack(parcelHolder,true)
        EntFire("xd_carried_mail","Enable")
        TellCarrier(parcelHolder,"你带上了 707 的包裹","带上了 707 的包裹")
    }
    Remember()
    Advance()
    printl("[XD] parcel collected")
}
// Shift+E is a map read for the whole press, including when Shift is
// released one tick before E. Giving a teammate a hand takes precedence
// over every cargo pickup, even when the same E is held after the revive.
mapUse <- {}
function MapUseHeld(p){
    local keys=p.GetButtonMask(),slot=p.GetEntityIndex()
    if((keys & 32)==0){
        if(slot in mapUse)delete mapUse[slot]
    }else if((keys & 393216)!=0)mapUse[slot]<-p
    else if(!(slot in mapUse) || mapUse[slot]!=p){
        try{
            local friend=NetProps.GetPropEntity(p,"m_reviveTarget")
            if(friend!=null && friend.IsValid())mapUse[slot]<-p
        }catch(e){}
    }
    return (keys & 393216)!=0 || ((slot in mapUse) && mapUse[slot]==p)
}
function CanReachToy(p,aimed){
    if(p==null || !p.IsValid() || p.GetClassname()!="player" || !p.IsSurvivor() ||
       p.IsDead() || IsPlayerABot(p) || p.IsIncapacitated() ||
       p.IsDominatedBySpecialInfected() || !InLeftRoom(p.GetOrigin()))return false
    if(MapUseHeld(p))return false
    local u=toyAt+Vector(0,0,18)-p.EyePosition()
    local d=u.Length()
    if(d>104.0 || d<0.05 || fabs(u.z)>47)return false
    // Stop the trace just in front of the button. Testing to the back
    // of the button sometimes rejected the model's own USE surface.
    if(!ClearSight(p,p.EyePosition()+u*(1.0-17.0/d)))return false
    return !aimed || u.Dot(p.EyeAngles().Forward())>0.94*d
}
function ToyUser(){
    if("activator" in this && activator!=null)
        return CanReachToy(activator,false)?activator:null
    // Some map relays do not preserve the activator.
    local it=null
    while((it=Entities.FindByClassname(it,"player"))!=null)
        if(UseOnly(it) && CanReachToy(it,true))return it
    return null
}
function RescueToy(){
    if(chapter!=14 || keptToy)return
    BindMascot(ToyUser())
}
function BindMascot(h){
    if(chapter!=14 || keptToy || h==null)return
    // One usable pickup is the mission. Walking into either room, standing
    // at a route node or carrying the parcel cannot unlock the exit.
    if(MapUseHeld(h))return
    if(!storyReady)ResumeMail()
    Begin()
    if(index>=jobs.len() || jobs[index].act!="room")return
    // This trip now begins at the parcel counter on the same map.
    // Stop following the courier before starting the mascot loop.
    EntFire("xd_carried_mail","Disable")
    parcelHolder=null
    keptToy=true
    UpdateFocus()
    if("roo" in prompted)ResetGuide()
    toyHolder=h
    AttachCargo(h,true)
    EntFire("xd_mascot_straps","Enable")
    Remember()
    Advance()
    AfterKnocks(h)
    EntFire("xd_rescue_roo","Kill")
    EntFire("xd_roo_sound","PlaySound")
    EntFire("xd_roo_pin","HideSprite")
    if(keptParcel){
        EntFire("xd_courier_gift","ForceSpawn")
        Say("707 已签收  小行李箱上有肾上腺素")
    }
    printl("[XD] mascot rescued "+h.GetEntityIndex())
}
function UseOnly(p){
    local keys=p.GetButtonMask()
    return !MapUseHeld(p) && (keys & 32)!=0
}
// Map relay fallback for the manuscript. An overlapping teammate can
// never receive it merely by standing closer. A native OnPressed already
// records a deliberate press, including a tap released inside one tick.
function CarrierBody(p){
    return p!=null && p.IsValid() && p.GetClassname()=="player" && p.IsSurvivor() &&
           !p.IsDead() && !IsPlayerABot(p) && !p.IsIncapacitated()
}
function ActiveCarrier(p){
    return CarrierBody(p) && !p.IsDominatedBySpecialInfected()
}
function ReachesDesk(p,pos,nativePress){
    if(!ActiveCarrier(p) || MapUseHeld(p))return false
    local eye=p.EyePosition(),v=pos-eye,d=v.Length()
    if(d>111 || d<0.05 || fabs(v.z)>65)return false
    if(d>16 && !ClearSight(p,eye+v*(1.0-14.0/d)))return false
    return nativePress || (UseOnly(p) && v.Dot(p.EyeAngles().Forward())>d*0.88)
}
function DeskUser(pos){
    if("activator" in this && activator!=null && activator.IsValid() && activator.GetClassname()=="player")
        return ReachesDesk(activator,pos,true)?activator:null
    local p=null
    while((p=Entities.FindByClassname(p,"player"))!=null)
        if(ReachesDesk(p,pos,false))return p
    return null
}
function RoleName(p){
    // Use a stable, localized survivor name rather than printing Steam
    // nicknames, punctuation, tags or unsupported user-entered glyphs.
    if(p==null || !p.IsValid())return "队友"
    local names=["尼克","罗谢尔","教练","埃利斯","比尔","佐伊","弗朗西斯","路易斯"]
    local n=NetProps.GetPropInt(p,"m_survivorCharacter")
    return n>=0 && n<names.len()?names[n]:"队友"
}
function TellCarrier(p,mine,other){
    local h=null
    while((h=Entities.FindByClassname(h,"player"))!=null){
        if(!h.IsSurvivor() || IsPlayerABot(h))continue
        ClientPrint(h,3,h==p?mine:(RoleName(p)+other))
    }
}
cargoOwner <- null
cargoAt <- -1.0
cargoHeight <- 0.0
cargoGap <- 0.0
function RoomBehind(h,origin,f,gap,tail){
    local tr={start=origin,end=origin-f*(gap+tail),mask=1,ignore=h}
    TraceLine(tr)
    if("hit" in tr && tr.hit && "fraction" in tr){
        local limit=(gap+tail)*tr.fraction-tail-0.45
        if(limit<gap)return limit<3.5?3.5:limit
    }
    return gap
}
function Back(h,name,toy=false){
    local e=Item(name)
    if(e==null || h==null || !h.IsValid())return
    local f=h.GetForwardVector()
    f.z=0.0
    if(f.Length2D()<0.001)return
    f=f*(1.0/f.Length2D())
    local o=h.GetOrigin(),now=Time()
    local folded=(h.EyePosition().z-o.z)<49
    local gap=toy?14.5:11.0
    local height=toy?(folded?11.0:30.0):(folded?27.0:44.0)
    // Duck and stand animate over several server frames. Follow that
    // change without pulling the object through the map on a hand-off.
    local follow=cargoOwner==h && now-cargoAt>=0.0 && now-cargoAt<0.22
    if(follow){
        // Standing takes longer to blend than crouching in the third-person model.
        local step=(now-cargoAt)*(height>cargoHeight?37.5:100.0)
        if(height>cargoHeight+step)height=cargoHeight+step
        if(height<cargoHeight-step)height=cargoHeight-step
    }
    local origin=o+Vector(0,0,height)
    // The folder fits in a standing hull. The toy protrudes beyond the
    // backpack and has a longer muzzle than its feet. Check separately
    // at the nose, ears, two arms and feet, including narrow door jambs.
    if(toy){
        local across=Vector(-f.y,f.x,0)
        gap=RoomBehind(h,origin+Vector(0,0,20),f,gap,11.4)
        gap=RoomBehind(h,origin+Vector(0,0,29),f,gap,6.1)
        foreach(side in [-1.0,1.0]){
            gap=RoomBehind(h,origin+across*(side*7)+Vector(0,0,3),f,gap,8.8)
            gap=RoomBehind(h,origin+across*(side*10)+Vector(0,0,11),f,gap,5.5)
        }
    }else gap=RoomBehind(h,origin,f,gap,1.75)
    // Compress immediately against a wall, release gently after the turn.
    if(follow && gap>cargoGap+(now-cargoAt)*63.0)gap=cargoGap+(now-cargoAt)*63.0
    cargoOwner=h
    cargoAt=now
    cargoHeight=height
    cargoGap=gap
    // The 707 doll and its straps now face -X at rest, toward the room.
    e.SetForwardVector(f)
    e.SetOrigin(origin-f*gap)
}
// The normal logic timer samples at 4 Hz. An item updated only there
// would trail by up to a body length or cross the owner's camera on turns.
// Exactly one short follow loop runs, only while something is carried.
cargoNext <- -1.0
cargoTick <- -1.0
function CargoFrame(){
    // A late queued callback can coincide with recovery by the main
    // timer after server lag. Only one may queue the next update.
    if(cargoTick==Time())return
    cargoTick=Time()
    cargoNext=-1.0
    if(lostAt>=0)return
    local toy=chapter==14 && keptToy
    if(mailAt!=null && !keptToy){
        if(!keptParcel || !CarrierBody(parcelHolder))return
        CarryPack(parcelHolder,true)
        cargoNext=Time()+0.16
        EntFire("xd_story","RunScriptCode","CargoFrame()",0.031)
        return
    }
    if(chapter==11){
        if(aidHolder==null || !ActiveCarrier(aidHolder) || aidDone)return
        CarryPack(aidHolder)
        cargoNext=Time()+0.16
        EntFire("xd_story","RunScriptCode","CargoFrame()",0.031)
        return
    }
    local h=toy?toyHolder:manuscriptHolder
    // A grapple suspends the courier's actions, not the carried folder.
    if(!(toy?ActiveCarrier(h):CarrierBody(h)))return
    Back(h,toy?"xd_plush":"xd_packet",toy)
    cargoNext=Time()+0.16
    EntFire("xd_story","RunScriptCode","CargoFrame()",0.031)
}
function AttachCargo(h,toy){
    Back(h,toy?"xd_plush":"xd_packet",toy)
    if(cargoNext<=Time())CargoFrame()
}
manuscriptSafe <- false
manuscriptUp <- Vector(0,0,1)
function RememberFooting(h){
    // Use the last supported walkable surface. A hull can still report
    // ONGROUND at a ledge where there is no floor under its centre.
    if((NetProps.GetPropInt(h,"m_fFlags") & 1)==0)return
    local p=h.GetOrigin(),up=Vector(0,0,1)
    local tr={start=p+up*8.0,end=p-up*18.0,mask=1,ignore=h}
    TraceLine(tr)
    if(!("hit" in tr && tr.hit && "fraction" in tr) || tr.fraction<=0 || tr.fraction>=1)return
    if("plane_normal" in tr){
        if(tr.plane_normal.z<=0.73)return
        up=tr.plane_normal
    }
    manuscriptLast=tr.start+(tr.end-tr.start)*tr.fraction
    manuscriptUp=up
}
function TakeManuscript(h){
    if(manuscriptSafe || manuscriptHolder!=null || !ActiveCarrier(h))return
    manuscriptHolder=h
    // A jump pickup must not replace the previous floor with mid-air.
    if(manuscriptLast==null)manuscriptLast=jobs[index].at
    RememberFooting(h)
    manuscriptDrop=null
    EntFire("xd_paper_light","HideSprite")
    if(droppedAt>=0){
        UpdateFocus()
        ResetGuide()
        Sound()
        TellCarrier(h,"你拾回了论文","拾回了论文")
    }else{
        EntFire("xd_paper","Disable")
        EntFire("xd_packet","Enable")
    }
    droppedAt=-1.0
    AttachCargo(h,false)
    EntFire("xd_folio_straps","Enable")
    printl("[XD] manuscript held "+h.GetEntityIndex())
}
// Delivery is permanent for this attempt. Once the file has reached the
// case the carrier may turn back to help. Every living human must still
// cross the south line, and the deadline continues until they do.
function SecureManuscript(){
    if(manuscriptSafe || manuscriptHolder==null)return
    manuscriptSafe=true
    UpdateFocus()
    manuscriptHolder=null
    manuscriptDrop=null
    local e=Item("xd_packet")
    if(e!=null){e.SetForwardVector(Vector(1,0,0));e.SetOrigin(receiptAt)}
    EntFire("xd_folio_straps","Disable")
    EntFire("xd_paper_light","Kill")
    Sound()
    printl("[XD] manuscript secured "+receiptAt)
}
function LostManuscript(now){
    if(manuscriptSafe || manuscriptLast==null)return
    manuscriptHolder=null
    local up=manuscriptUp
    manuscriptDrop=manuscriptLast+up*1.77
    EntFire("xd_folio_straps","Disable")
    local e=Item("xd_packet")
    if(e!=null){e.SetForwardVector(up*(-1.0));e.SetOrigin(manuscriptDrop)}
    local light=Item("xd_paper_light")
    if(light!=null)light.SetOrigin(manuscriptDrop+Vector(0,0,6))
    EntFire("xd_paper_light","ShowSprite")
    droppedAt=now
    UpdateFocus()
    local pin=Item("xd_cue_at_loose")
    if(pin!=null){
        pin.SetOrigin(manuscriptDrop+Vector(0,0,21))
        EntFire("xd_cue_loose","ShowHint")
    }else Cue(manuscriptDrop+Vector(0,0,6),"按 E 拾回论文",3.5)
    printl("[XD] manuscript dropped "+manuscriptDrop)
}
function Present(players,p){foreach(h in players)if(h==p)return true;return false}
// While two survivors reach for the same loose folder, prefer the one
// actually looking at it.  Leave help-up USE alone through its release.
function LooseFolderUser(humans){
    local choice=null,best=-1000.0
    foreach(h in humans){
        if(!ActiveCarrier(h) || !UseOnly(h))continue
        local delta=manuscriptDrop-h.EyePosition(),d=delta.Length()
        if(d>108 || d<0.01)continue
        if(!ClearSight(h,manuscriptDrop))continue
        local score=delta.Dot(h.EyeAngles().Forward())/d-d*0.0015
        if(score>best){best=score;choice=h}
    }
    return choice
}
function Mementos(now,humans,team){
    // A survivor may release the map keys while down or being revived.
    if(chapter==9 || chapter==14)foreach(p in team)if(!IsPlayerABot(p))MapUseHeld(p)
    if(!storyReady)ResumeMail()
    if(mailAt!=null && keptParcel && !keptToy){
        if(!Present(humans,parcelHolder)){
            foreach(p in humans)if(ActiveCarrier(p)){
                parcelHolder=p
                CarryPack(p,true)
                EntFire("xd_carried_mail","Enable")
                TellCarrier(p,"你接过了 707 的包裹","接过了 707 的包裹")
                break
            }
        }
        if(cargoNext<=now)CargoFrame()
    }
    if(chapter==14){
        if(keptParcel && !keptToy && exitState==0 && toyAt!=null){
            // Native OnPressed handles taps. A deliberate aimed USE also
            // works during the 0.7 s button reset after a pocket-map read.
            foreach(p in humans){
                if(UseOnly(p) && CanReachToy(p,true)){BindMascot(p);break}
            }
            if(!keptToy)Prompt(now,humans,"roo",toyAt+Vector(-7,0,52),"按 E 带上肥嘟嘟",96)
        }
        if(keptToy && humans.len()>0){
            if(!Present(humans,toyHolder) || toyHolder.IsDominatedBySpecialInfected()){
                foreach(p in humans)if(ActiveCarrier(p)){
                    toyHolder=p
                    TellCarrier(p,"你接过了肥嘟嘟","接过了肥嘟嘟")
                    printl("[XD] mascot passed "+p.GetEntityIndex())
                    AttachCargo(p,true)
                    break
                }
            }
            if(cargoNext<=now)CargoFrame()
        }
    }
    if(chapter!=9 || clockEnd<0.0)return
    if(manuscriptHolder!=null){
        if(!Present(humans,manuscriptHolder)){LostManuscript(now);return}
        local h=manuscriptHolder
        RememberFooting(h)
        if(cargoNext<=now)CargoFrame()
    }else if(manuscriptDrop!=null && now>droppedAt+0.40){
        local picker=LooseFolderUser(humans)
        if(picker!=null)TakeManuscript(picker)
    }
}

