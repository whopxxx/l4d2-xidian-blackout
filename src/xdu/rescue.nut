// Last map only. The engine owns both cans and the interrupted-use test.
radioReady <- false
fuelCount <- 0
fuelCheck <- 0.0
fuelShort <- -1.0
fuelDeficit <- 0
fuelSeen <- {}
fuelHandles <- {}
fuelSettled <- 0
fuelTold <- {}
fuelRest <- {}
fuelOrphans <- {}
fuelOutside <- {}
fuelLast <- {}
fuelCarried <- false
fuelLive <- 0
lastPour <- -1.0
fuelSweep <- -1.0
foreignFuel <- {}
function ClearPreviousFuel(now,finalSweep=false){
    // A fast round restart can preserve a live emitter as well as its
    // unnamed, thrown weapon. Do not reuse an emitter from the previous round.
    if(radioReady || (!finalSweep && now<fuelSweep))return
    if(fuelSweep<0.0){
        EntFire("director","BeginScript","xd_signal15_approach")
        EntFire("xd_progress","TurnOff")
    }
    fuelSweep=now+1.0
    local stale=[],item=null
    while((item=Entities.FindByClassname(item,"weapon_scavenge_item_spawn"))!=null){
        local name=item.GetName()
        if(name!=null && name.find("xd_can_")==0)stale.append(item)
    }
    while((item=Entities.FindByClassname(item,"weapon_gascan"))!=null){
        local h=NetProps.GetPropEntity(item,"m_hOwnerEntity")
        if(h!=null && h.IsValid() && h.GetClassname()=="player" && !h.IsDead())continue
        local name=item.GetName(),p=item.GetOrigin()
        if(name!=null && name!=""){
            if(name.find("xd_can_")==0)stale.append(item)
        }else if(NetProps.GetPropInt(item,"m_nSkin")>0 &&
                 p.x>=fuelLimits[0] && p.x<=fuelLimits[2] && p.y>=fuelLimits[1] && p.y<=fuelLimits[3]){
            stale.append(item)
        }
    }
    // Finish both enumerations before removing a spawner or its child.
    foreach(old in stale)if(old.IsValid())old.Kill()
    if(stale.len())printl("[XD] removed previous fuel "+stale.len())
}
function Called(){
    if(exitState!=1)return
    exitState=2
    printl("[XD] radio call")
}
function PrepareFuel(i,home){
    // A quick restart preserves the old can spawners but empties the
    // point_templates. Create a new native emitter, with its own round's
    // home and owner. Older script hosts can still use the map template.
    try{
        local e=SpawnEntityFromTable("weapon_scavenge_item_spawn",{
            origin=home,angles=Vector(0,i*47,0),targetname="xd_can_"+i,
            model="models/props_junk/gascan001a.mdl",skin=0,body=0,spawnflags=2,
            disableshadows=1,solid=0,glowstate=0
        })
        if(e!=null && e.IsValid())return
    }catch(error){printl("[XD] fuel creation failed "+error)}
    EntFire("xd_refill"+i,"ForceSpawn")
}
function Depart(){
    if(exitState==1)Called()
    if(exitState!=2 || radioReady)return
    ClearPreviousFuel(Time(),true)
    DismissMapHelp()
    radioReady=true
    UpdateFocus()
    // Never claim a can brought into the field before our emitters fire.
    try{
        local can=null
        while((can=Entities.FindByClassname(can,"weapon_gascan"))!=null)
            foreignFuel[can.GetEntityIndex()]<-can
    }catch(error){}
    EntFire("xd_progress","SetTotalItems",fuelNeed.tostring())
    EntFire("xd_progress","TurnOn","",0.05)
    ResetGuide()
    reserve=0
    fieldNext=Time()+6.0
    foreach(i,home in fuelHomes)PrepareFuel(i,home)
    EntFire("xd_can_*","SpawnItem","",0.08)
    EntFire("xd_can_*","TurnGlowsOn","",0.16)
    EntFire("xd_filler","StartGlowing")
    fuelCheck=Time()+0.65
    EntFire("xd_cue_refuel","ShowHint")
    printl("[XD] fuel run "+fuelNeed)
}
function ForeignCan(can){
    local id=can.GetEntityIndex()
    return (id in foreignFuel) && foreignFuel[id]==can
}
function FuelDone(){
    if(exitState!=2 || !radioReady || fuelCount>=fuelNeed)return
    fuelCount++
    lastPour=Time()
    // A successful pour shortens only the current break. It can never
    // skip a wave, summon a Tank by itself or end a rescue pause.
    if(fieldRest && fieldNext>lastPour+4.0)fieldNext=lastPour+4.0
    // A teammate may be pouring while a different can is missing.
    // Delay only the next count for the engine to remove the used can.
    // The shortfall clock belongs to the field and clears in CheckFuel.
    fuelCheck=lastPour+0.48
    Sound()
    printl("[XD] fuel poured "+fuelCount+"/"+fuelNeed)
    if(fuelCount==fuelNeed){
        EntFire("xd_filler","StopGlowing")
        EntFire("xd_fuel_port","Kill")
        Board()
        RetireFuelOutlines()
    }
}

function HomeOf(can,pos,unused,was,held=false){
    // Retail spawners usually create unnamed weapons. A player can
    // carry one across the field onto a different can's original shelf.
    foreach(i,old in fuelHandles)if(old==can && unused[i])return i
    local name=can.GetName()
    foreach(i,at in fuelHomes)if(unused[i] && name=="xd_can_"+i)return i
    if(!held){
        // A newly emitted can returns to its shelf, even after someone
        // carried the old one away and parked another can in its place.
        foreach(i,at in fuelHomes){
            if(unused[i] && (at-pos).Length2D()<46 && fabs(at.z-pos.z)<25)return i
        }
    }
    local best=-1,distance=100000.0
    foreach(i,at in fuelHomes){
        if(!unused[i])continue
        local p=(i in was)?was[i]:at
        local d=(pos-p).Length()
        if(d<distance){distance=d;best=i}
    }
    return best
}
// A campaign weapon may reset its net glow on creation, a bot hand-off,
// death or a throw. Only touch our loose fuel, never the carrier or a cvar.
// Restore the colour before enabling the outline. The glow range of 0
// means unlimited; a nonzero lower bound also hides nearby cans.
// Only undo our own 0 -> 3 write on a loose, verified shelf can.
// Never retire an existing native outline, a carrier, or a reused index.
fuelInk <- {}
function WatchFuelInk(can,held,type){
    local id=can.GetEntityIndex()
    if(id in fuelInk && fuelInk[id][0]==can)return
    fuelInk[id]<-[can,false]
    if(held || type!=0 || NetProps.GetPropInt(can,"m_nSkin")!=1)return
    local name=can.GetName(),pos=can.GetOrigin()
    foreach(i,home in fuelHomes){
        if(name!=null && name!="" && name!="xd_can_"+i)continue
        if((home-pos).Length2D()<12 && fabs(home.z-pos.z)<25){
            return fuelInk[id]
        }
    }
}
function RetireFuelOutlines(){
    foreach(id,entry in fuelInk){
        try{
            local can=entry[0]
            if(!entry[1] || !can.IsValid() || can.GetEntityIndex()!=id)continue
            local h=NetProps.GetPropEntity(can,"m_hOwnerEntity")
            if(h!=null && h.IsValid())continue
            if(NetProps.GetPropInt(can,"m_nSkin")!=1 || NetProps.GetPropInt(can,"m_Glow.m_iGlowType")!=3)continue
            if(NetProps.GetPropInt(can,"m_Glow.m_glowColorOverride")==0xFFFFFF)
                NetProps.SetPropInt(can,"m_Glow.m_iGlowType",0)
        }catch(error){}
    }
    fuelInk.clear()
}
fuelGlowWarning <- false
function FuelOutline(can,held){
    try{
        local type=NetProps.GetPropInt(can,"m_Glow.m_iGlowType")
        local ink=null
        try{ink=WatchFuelInk(can,held,type)}catch(error){}
        if(held){
            if(type==3)NetProps.SetPropInt(can,"m_Glow.m_iGlowType",0)
            return
        }
        if(NetProps.GetPropInt(can,"m_Glow.m_nGlowRange")!=0)
            NetProps.SetPropInt(can,"m_Glow.m_nGlowRange",0)
        if(NetProps.GetPropInt(can,"m_Glow.m_nGlowRangeMin")!=0)
            NetProps.SetPropInt(can,"m_Glow.m_nGlowRangeMin",0)
        // Untouched cans are white. The engine marks anything that has
        // been picked up orange (0x0080ff). Never paint a drop white.
        if(NetProps.GetPropInt(can,"m_Glow.m_glowColorOverride")==0)
            NetProps.SetPropInt(can,"m_Glow.m_glowColorOverride",0xFFFFFF)
        if(type!=3){
            NetProps.SetPropInt(can,"m_Glow.m_iGlowType",3)
            if(ink!=null)ink[1]=true
        }
    }catch(error){
        if(!fuelGlowWarning)printl("[XD] fuel glow unavailable "+error)
        fuelGlowWarning=true
    }
}
// The original weapon carries its own outline through the entire field.
// Only the folded map needs stable slots. Players at opposite ends of
// the track never resize the same object for one another.
mapFuelTargets <- array(fuelNeed,null)
mapFuelTime <- -1.0
function TrackLooseFuel(){
    if(mapFuelTime==Time())return
    // Keep a stable assignment. Picking up the first can must not
    // cause twelve other outlines to interpolate across the field.
    local loose=[],can=null
    while((can=Entities.FindByClassname(can,"weapon_gascan"))!=null){
        if(ForeignCan(can))continue
        local holder=NetProps.GetPropEntity(can,"m_hOwnerEntity")
        if(holder==null || !holder.IsValid())loose.append(can)
    }
    foreach(i,previous in mapFuelTargets){
        local found=false
        foreach(j,c in loose)if(c==previous){
            found=true
            loose.remove(j)
            break
        }
        if(!found)mapFuelTargets[i]=null
    }
    // Prefer the matching paper shelf when native enumeration starts out of order.
    foreach(i,home in fuelHomes){
        if(mapFuelTargets[i]!=null)continue
        foreach(j,c in loose){
            local pos=c.GetOrigin()
            if((pos-home).Length2D()<46 && fabs(pos.z-home.z)<25){
                mapFuelTargets[i]=loose.remove(j)
                break
            }
        }
    }
    foreach(i,old in mapFuelTargets)if(old==null && loose.len())mapFuelTargets[i]=loose.remove(0)
    mapFuelTime=Time()
}
function CheckFuel(now,humans,team){
    if(now<fuelCheck || fuelCount>=fuelNeed)return
    fuelCheck=now+0.72
    local cans=[],seen={},unused=[],hand=0
    local can=null
    local missingSites=[],pending={},outside={}
    foreach(i,pos in fuelHomes)unused.append(true)
    // Existing handles have priority even if an engine replacement
    // appears first in the entity list. Resolve a new unnamed item last.
    local fresh=[],named=[],known=[],handles={}
    while((can=Entities.FindByClassname(can,"weapon_gascan"))!=null){
        if(ForeignCan(can))continue
        local tracked=false
        foreach(i,old in fuelHandles)if(old==can){tracked=true;break}
        if(tracked)known.append(can)
        else if(can.GetName()!=null && can.GetName().find("xd_can_")==0)named.append(can)
        else fresh.append(can)
    }
    known.extend(named)
    known.extend(fresh)
    foreach(item in known){
        can=item
        local pos=can.GetOrigin()
        local id=can.GetEntityIndex()
        local holder=NetProps.GetPropEntity(can,"m_hOwnerEntity")
        local held=holder!=null && holder.IsValid()
        // Dead players normally drop their carried item immediately.
        // Keep a grace window for transitions, incap and bot hand-offs.
        // Only recover an item positively tied to the same dead person
        // for the entire interval. A missing scan resets this timer.
        if(held && holder.GetClassname()=="player" && holder.IsSurvivor() && holder.IsDead()){
            local since=now
            if(id in fuelOrphans && fuelOrphans[id][0]==can && fuelOrphans[id][1]==holder)
                since=fuelOrphans[id][2]
            if(now-since>=5.0){
                can.Kill()
                if(id in fuelRest)delete fuelRest[id]
                printl("[XD] replaced stale carrier can "+id)
                continue
            }
            pending[id]<-[can,holder,since]
        }
        FuelOutline(can,held)
        if(held)pos=holder.GetOrigin()
        local home=HomeOf(can,pos,unused,fuelLast,held)
        if(!held){
            if(pos.x<fuelLimits[0] || pos.x>fuelLimits[2] || pos.y<fuelLimits[1] || pos.y>fuelLimits[3] || pos.z< -52 || pos.z>322){
                // An incapacitation can fling a can above the stands. A
                // single airborne sample is not evidence of a lost can.
                local since=now
                if(id in fuelOutside && fuelOutside[id][0]==can)since=fuelOutside[id][1]
                else printl("[XD] can crossing boundary "+home+" "+pos)
                if(now-since>=3.0){
                    can.Kill()
                    if(id in fuelRest)delete fuelRest[id]
                    printl("[XD] can out of bounds "+home+" "+pos)
                    continue
                }
                outside[id]<-[can,since]
            }
            local nearest=100000.0
            foreach(h in team){
                local d=(h.GetOrigin()-pos).Length()
                if(d<nearest)nearest=d
            }
            // Protect the actual pile on the generator apron, not the
            // stairs, gaps, or platform one storey above the fuel port.
            local park=(pos-fuelPort).Length2D()<=284 && fabs(pos.z-fuelPort.z)<=57
            foreach(origin in fuelHomes){
                if((origin-pos).Length2D()<46 && fabs(origin.z-pos.z)<25){park=true;break}
            }
            // A player must be near the can, not just on an adjacent floor.
            if(!(id in fuelRest) || fuelRest[id][2]!=can || park || nearest<158 || (pos-fuelRest[id][0]).Length()>38){
                fuelRest[id]<-[pos,now,can]
            }else if(now-fuelRest[id][1]>120.0){
                delete fuelRest[id]
                can.Kill()
                printl("[XD] recover loose "+home)
                continue
            }
        }else{
            hand++
            // A carrier can throw a can at normal interaction distance.
            // Give only that carrier a single positioning tip on approach.
            // Nothing here presses USE, advances the count or snaps a can.
            local offset=pos-fuelPort
            if(offset.y< -10 && offset.Length2D()<170 && fabs(offset.z+56)<32){
                foreach(h in humans){
                    if(h!=holder || h.IsIncapacitated())continue
                    local key=h.GetEntityIndex()
                    if(key in fuelTold || !ClearSight(h,fuelPort))continue
                    fuelTold[key]<-true
                    ClientPrint(h,3,"贴近加油口按住鼠标左键")
                }
            }
            if(id in fuelRest)delete fuelRest[id]
        }
        if(home>=0){unused[home]=false;seen[home]<-pos;handles[home]<-can}
        cans.append(pos)
    }
    fuelHandles=handles
    fuelOrphans=pending
    fuelOutside=outside
    fuelCarried=hand>0
    fuelLive=cans.len()
    local missing=fuelNeed-fuelCount-fuelLive
    // Compare occupied logical slots, not just the change in the count.
    // A replacement can arrive on the very scan another can burns. A
    // holder change can replace an entity but preserves its home slot.
    local empty=0
    foreach(i,last in fuelSeen)if(!(i in seen))empty++
    local newLoss=empty>(fuelCount-fuelSettled)
    fuelSettled=fuelCount
    fuelSeen=seen
    if(missing<=0)fuelShort=-1.0
    else if(fuelShort<0 || missing>fuelDeficit || newLoss)fuelShort=now
    // The native spawner restores burned cans itself. If a later loss
    // overlaps that wait, give the newer one its own full window too.
    // A completed pour is not a loss and does not restart this timer.
    fuelDeficit=missing
    if(missing>0){
        // Preserve the last position of a lost can *and* update items still
        // in play. The next successful pour must not look like a loss.
        foreach(k,p in seen)fuelLast[k]<-p
        local spare=[]
        foreach(i,home in fuelHomes){
            local free=true
            foreach(pos in cans)if((home-pos).Length2D()<100)free=false
            if(!free)continue
            // Another can can be parked on the missing can's mark. In
            // that case the other shelf is empty despite the name still
            // existing. Reserve these shelves as a last resort only.
            if(!unused[i]){spare.append(i);continue}
            // A disappearance in the field takes precedence over an
            // unoccupied home of a successfully poured can.
            if((i in fuelLast) && (fuelLast[i]-fuelPort).Length()>150)missingSites.insert(0,i)
            else missingSites.append(i)
        }
        if(now-fuelShort>=fuelDelay){
            missingSites.extend(spare)
            local issued=0
            foreach(i in missingSites){
                if(missing<=0)break
                EntFire("xd_can_"+i,"SpawnItem")
                EntFire("xd_can_"+i,"TurnGlowsOn","",0.12)
                Say("油桶已补到"+fuelLabels[i]+mapKeys)
                printl("[XD] fuel replacement "+i)
                missing--
                issued++
            }
            // Do not restart a full delay for a shelf that could not be
            // used. Let the native spawner finish before recounting.
            if(missing==0)fuelShort=-1.0
            if(issued)fuelCheck=now+1.2
        }
    }else fuelLast=clone seen
}
evacReadyAt <- -1.0
evacSince <- -1.0
evacPoll <- -1.0
evacMessage <- ""
function AtTruck(pos){
    foreach(box in boardingZones){
        if(pos.x>=box[0] && pos.x<=box[3] && pos.y>=box[1] && pos.y<=box[4] &&
           pos.z>=box[2] && pos.z<=box[5])return true
    }
    return false
}
function Board(){
    if(exitState!=2 || !radioReady || fuelCount<fuelNeed)return
    exitState=3
    evacReadyAt=Time()+0.5
    ResetGuide()
    EntFire("director","EndCustomScriptedStage")
    EntFire("xd_radio","FinaleEscapeVehicleReadyForSurvivors","",0.45)
    EntFire("xd_clear","ShowSprite")
    EntFire("xd_rescue","Enable","",0.1)
    EntFire("xd_rescue_entry","Enable","",0.1)
    EntFire("xd_progress","TurnOff")
    EntFire("xd_cue_refuel","EndHint")
    MapReminder()
    EntFire("xd_cue_rescue","ShowHint")
    UpdateFocus()
    printl("[XD] rescue ready")
}
// Touch outputs are only wake-ups. Poll the union on the existing 4 Hz
// mission clock too: the team may straddle brushes, have a bot behind,
// or already be standing here when the last can is poured.
function Finish(team=null){
    if(exitState!=3 || !radioReady || fuelCount!=fuelNeed || Time()<evacReadyAt)return
    if(team==null){
        team=[]
        local p=null
        while((p=Entities.FindByClassname(p,"player"))!=null){
            if(p.IsSurvivor() && !p.IsDead())team.append(p)
        }
    }
    local now=Time(),here=0,away=0,hurt=false,pinned=false,waitBot=false
    foreach(h in team){
        local inside=AtTruck(h.GetOrigin())
        if(IsPlayerABot(h)){
            if(!inside || h.IsIncapacitated() || h.IsDominatedBySpecialInfected())waitBot=true
            continue
        }
        if(h.IsIncapacitated())hurt=true
        else if(h.IsDominatedBySpecialInfected())pinned=true
        else if(!inside)away++
        else here++
    }
    if(now-evacPoll>0.8)evacSince=-1.0
    evacPoll=now
    if(!here || hurt || pinned || away>0){
        evacSince=-1.0
        if(here){
            local line=hurt?"先扶起倒地的队友":(pinned?"先救出被困的队友":"还有 "+away+" 人没到军车旁")
            if(line!=evacMessage){Say(line);evacMessage=line}
        }
        return
    }
    // Give trailing AI a short chance to catch up, never an indefinite veto.
    if(evacSince<0.0)evacSince=now
    if(now-evacSince<(waitBot?1.5:0.5))return
    exitState=4
    DismissMapHelp()
    for(local i=0;i<4;i++)HideSheet(i)
    EntFire("xd_radio","FinaleEscapeFinished")
    // Schedule stats independently so a missing prop or camera cannot stall victory.
    EntFire("xd_last_bus","Trigger")
    EntFire("xd_story","RunScriptCode","AirLift()")
    if(keptToy)EntFire("xd_patch","Enable","",cabinAt)
    EntFire("xd_stats","RollStatsCrawl","",busStats)
    EntFire("xd_rescue","Disable")
    EntFire("xd_rescue_entry","Disable")
    EntFire("xd_cue_rescue","EndHint")
    EntFire("xd_hint","EndHint")
    EntFire("xd_black","Fade","",busFade)
    UpdateFocus()
    // Retire the team at the interior cut, out of sight of both exterior cameras.
    EntFire("xd_story","RunScriptCode","Boarded()",busCut)
    printl("[XD] escape complete")
}
function Boarded(){
    if(exitState!=4)return
    local h=null
    while((h=Entities.FindByClassname(h,"player"))!=null){
        if(!h.IsSurvivor() || h.IsDead())continue
        try{
            NetProps.SetPropInt(h,"m_fEffects",NetProps.GetPropInt(h,"m_fEffects") | 32)
            local inventory={}
            GetInvTable(h,inventory)
            foreach(k,w in inventory)if(w!=null && w.IsValid())
                NetProps.SetPropInt(w,"m_fEffects",NetProps.GetPropInt(w,"m_fEffects") | 32)
        }catch(error){printl("[XD] boarding visibility "+error)}
    }
}
function Extraction(now,humans,team){
    if(exitState==1 || (exitState==2 && !radioReady)){
        ClearPreviousFuel(now)
        Prompt(now,humans,"radio"+exitState,radioAt,exitState==1 ? "按 E 呼叫救援" : "按 E 确认呼叫")
    }else if(exitState==2){
        CheckFuel(now,humans,team)
        FieldFight(now,team)
    }else if(exitState==3)Finish(team)
}

