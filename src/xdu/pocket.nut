// One set of non-solid chart layers per reader. The predicted view model
// follows the local camera on every rendered frame, including sideways
// movement and pitching the camera. Only the ink needs server updates.
paperSlots <- [null,null,null,null]
paperOwners <- [null,null,null,null]
paperAnchors <- [null,null,null,null]
paperSince <- {}
paperReaders <- []
paperMapBroken <- false
paperWarnAt <- 0.0
chartNextPoll <- -1.0
paperTick <- -1.0
function PutOnPaper(obj,pos,front){
    obj.SetLocalOrigin(pos*paperScale)
    if(front.x==1.0)obj.SetLocalAngles(QAngle(0,0,0))
    else obj.SetForwardVector(front)
}
// Bit i belongs to this viewer's individual fold pin i, even with gaps.
pinsOn <- [0,0,0,0]
function HideFuelPins(slot,keep=0){
    local gone=pinsOn[slot] & (~keep)
    for(local i=0;gone && i<fuelNeed;i++){
        if((gone & (1<<i))!=0)EntFire("xd_fold"+slot+"_"+i,"Disable")
    }
    pinsOn[slot]=keep
}
function MapFuel(slot,center,forward,right,up){
    // Mark the home shelves only until the radio starts the collection.
    // Thereafter take a live snapshot. No marks remain on empty shelves.
    local points=[]
    if(!radioReady){
        points=fuelHomes
    }else if(fuelCount<fuelNeed){
        TrackLooseFuel()
        foreach(item in mapFuelTargets)points.append(item==null ? null : item.GetOrigin())
    }
    local keep=0
    foreach(i,p in points){
        if(p==null)continue
        local x=chartOrigin[0]+p.x*chartScale
        local y=chartOrigin[1]-p.y*chartScale
        if(x<chartFrame[0]+13)x=chartFrame[0]+13
        if(x>chartFrame[2]-13)x=chartFrame[2]-13
        if(y<chartFrame[1]+13)y=chartFrame[1]+13
        if(y>chartFrame[3]-13)y=chartFrame[3]-13
        local name="xd_fold"+slot+"_"+i,sign=Item(name)
        if(sign==null)continue
        PutOnPaper(sign,center-forward*(0.24+i*0.007)+right*((x-512)*0.03683)+up*((512-y)*0.03683),forward)
        local bit=1<<i
        if((pinsOn[slot] & bit)==0)EntFire(name,"Enable")
        keep=keep | bit
    }
    HideFuelPins(slot,keep)
}
// Update the instruction strip on an open paper map. A live marker is
// needed only for somebody else's cargo or a dropped manuscript.
cargoInk <- [0,0,0,0]
cargoMark <- [false,false,false,false]
function HideNote(slot){
    if(cargoInk[slot]){
        EntFire("xd_slip"+slot+"_"+cargoInk[slot],"Disable")
        cargoInk[slot]=0
    }
    if(cargoMark[slot]){
        EntFire("xd_cargo"+slot,"Disable")
        cargoMark[slot]=false
    }
}
function CargoMap(h,slot,center,forward,right,up){
    local ink=0,tracked=null
    if(chapter==9){
        if(manuscriptSafe)ink=exitState==0?6:7
        else if(manuscriptDrop!=null){ink=5;tracked=manuscriptDrop}
        else if(manuscriptHolder!=null && manuscriptHolder.IsValid()){
            ink=manuscriptHolder==h?1:2
            if(index<jobs.len() && jobs[index].act=="escape")ink+=2
            if(manuscriptHolder!=h)tracked=manuscriptHolder.GetOrigin()
        }
    }else if(chapter==14 && keptToy && toyHolder!=null && toyHolder.IsValid()){
        ink=toyHolder==h?1:2
        if(toyHolder!=h)tracked=toyHolder.GetOrigin()
    }
    if(chapter==14 && keptParcel && !keptToy)ink=3
    if(chapter==1)ink=progress
    if((chapter==5 || chapter==11) && exitState==1)ink=1
    if(chapter==11 && aidHolder!=null && aidHolder.IsValid() && !aidDone){
        ink=aidHolder==h?2:3
        if(aidHolder!=h)tracked=aidHolder.GetOrigin()
    }
    if(chapter==4)ink=streetSpent?2:(streetOn?1:0)
    // A teammate may already be at the hospital when the courtyard fires.
    if(chapter==11 && !ink && aidLost==null && (crossPhase==1 || crossPhase==2))ink=4
    if(chapter==15 && radioReady)ink=fuelCount>=fuelNeed?2:1
    if(ink!=cargoInk[slot])HideNote(slot)
    if(!ink)return
    local name="xd_slip"+slot+"_"+ink,slip=Item(name)
    if(slip!=null){
        PutOnPaper(slip,center-forward*0.18-up*15.08,forward)
        if(cargoInk[slot]!=ink){
            cargoInk[slot]=ink
            EntFire(name,"Enable")
            printl("[XD] chart note "+chapter+" "+slot+" "+ink)
        }
    }
    local pin="xd_cargo"+slot
    // A dropped folder can still be out of reach on the floor below.
    local dropped=chapter==9 && ink==5
    if(tracked!=null && (dropped || (tracked-h.GetOrigin()).Length2D()>225)){
        local tag=Item(pin)
        if(tag==null)return
        local x=chartOrigin[0]+tracked.x*chartScale
        local y=chartOrigin[1]-tracked.y*chartScale
        if(x<chartFrame[0]+14)x=chartFrame[0]+14
        if(x>chartFrame[2]-14)x=chartFrame[2]-14
        if(y<chartFrame[1]+14)y=chartFrame[1]+14
        if(y>chartFrame[3]-14)y=chartFrame[3]-14
        // Keep the paper symbol in front of the player dot at 0.46.
        PutOnPaper(tag,center-forward*(dropped?0.62:0.31)+right*((x-512)*0.03676)+up*((512-y)*0.03676),forward)
        if(!cargoMark[slot]){
            EntFire(pin,"Enable")
            cargoMark[slot]=true
        }
    }else if(cargoMark[slot]){
        EntFire(pin,"Disable")
        cargoMark[slot]=false
    }
}
// One ring on each open map. Use the displaced *printed* icon for fixed
// tasks, and the real floor position for the moving/drop marker.
function MapGoal(slot,center,forward,right,up){
    local pin=Item("xd_goal"+slot)
    if(pin==null)return
    local stage=chapter==15?(fuelCount==fuelNeed?1:0):progress
    local xy=chartGoals[stage],x=xy[0],y=xy[1]
    local actual=chapter==9?manuscriptDrop:null
    if(chapter==4 && streetOn && !streetSpent)actual=streetPanel
    if(chapter==11 && aidLost!=null)actual=aidLost
    if(actual!=null){
        x=chartOrigin[0]+actual.x*chartScale
        y=chartOrigin[1]-actual.y*chartScale
        if(x<chartFrame[0]+14)x=chartFrame[0]+14
        if(x>chartFrame[2]-14)x=chartFrame[2]-14
        if(y<chartFrame[1]+14)y=chartFrame[1]+14
        if(y>chartFrame[3]-14)y=chartFrame[3]-14
    }
    PutOnPaper(pin,center-forward*0.34+right*((x-512)*0.03678)+up*((512-y)*0.03678),forward)
}
paperTab <- [-1,-1,-1,-1]
function ZoneFor(p){
    foreach(z in chartZones){
        if(p.z>=z[4] && p.z<=z[5] && p.x>=z[0] && p.x<=z[2] && p.y>=z[1] && p.y<=z[3])return z[6]
    }
    return 0
}
function FoldTab(slot){
    if(paperTab[slot]<0)return
    EntFire("xd_here"+slot+"_"+paperTab[slot],"Disable")
    paperTab[slot]=-1
}
function FieldTab(p,slot,center,forward,right,up){
    local i=ZoneFor(p)
    if(i!=paperTab[slot])FoldTab(slot)
    local which="xd_here"+slot+"_"+i,tab=Item(which)
    if(tab==null)return
    // Area x=274..600. Leave chapter number and door legend uncovered.
    PutOnPaper(tab,center-forward*0.19-right*2.76+up*16.21,forward)
    if(paperTab[slot]<0){
        paperTab[slot]=i
        EntFire(which,"Enable")
    }
}
function BindPaper(i,anchor){
    // SetParent is queued before the first enabled frame. Clear all
    // layers on release so no page follows a departing player's weapon.
    local action=anchor!=null?"SetParent":"ClearParent"
    local who=anchor!=null?"!activator":""
    foreach(prefix in ["xd_board","xd_spot","xd_bearing","xd_goal","xd_cargo","xd_slip","xd_here","xd_fold"]){
        if(prefix=="xd_fold" && chapter!=15)continue
        local many=prefix=="xd_slip" || prefix=="xd_here" || prefix=="xd_fold"
        EntFire(prefix+i+(many?"_*":""),action,who,0.0,anchor)
    }
    paperAnchors[i]=anchor
}
function HideSheet(i){
    FoldTab(i)
    HideNote(i)
    if(chapter==15)HideFuelPins(i)
    if(paperSlots[i]!=null){
        EntFire("xd_board"+i,"Disable")
        EntFire("xd_spot"+i,"Disable")
        EntFire("xd_bearing"+i,"Disable")
        EntFire("xd_goal"+i,"Disable")
        paperSlots[i]=null
    }
    if(paperAnchors[i]!=null)BindPaper(i,null)
    paperOwners[i]=null
}
function DrawSheet(h,slot,localView){
    local map=Item("xd_board"+slot),dot=Item("xd_spot"+slot)
    if(map==null || dot==null)return false
    local view=h.EyeAngles(),heading=view.Forward()
    local d=heading.Length2D()
    if(d<0.001)d=0.001
    // Only the arrow is in geographic coordinates. Never rotate the
    // paper itself to compensate for the camera a second time.
    local forward=Vector(1,0,0),right=Vector(0,-1,0),up=Vector(0,0,1)
    local center=Vector(38.0,6.5,2.5)
    if(!localView){
        // A spectator taking over a bot may have no view model for a
        // few frames. Keep a world-space fallback until one is ready.
        forward=heading
        right=Vector(heading.y/d,-heading.x/d,0)
        up=Vector(-heading.z*heading.x/d,-heading.z*heading.y/d,d)
        center=h.EyePosition()*(1.0/paperScale)+forward*38.0+up*2.5-right*6.5
    }
    local p=h.GetOrigin()
    local x=chartOrigin[0]+p.x*chartScale
    local y=chartOrigin[1]-p.y*chartScale
    if(x<chartFrame[0])x=chartFrame[0]
    if(y<chartFrame[1])y=chartFrame[1]
    if(x>chartFrame[2])x=chartFrame[2]
    if(y>chartFrame[3])y=chartFrame[3]
    local pin=center-forward*0.46+right*((x-512)*0.03665)+up*((512-y)*0.03665)
    PutOnPaper(map,center,forward)
    PutOnPaper(dot,pin,forward)
    // The tip is drawn up (+Z). Positive roll turns it to screen
    // right, so yaw 0 points east and yaw 90 points north. Normalise
    // the offset separately so looking up never shrinks the arrow.
    local nib=Item("xd_bearing"+slot)
    if(nib!=null){
        local plane=center-forward*0.55
        nib.SetLocalOrigin((plane+right*((x-512+24*heading.x/d)*0.03656)+up*((512-y+24*heading.y/d)*0.03656))*paperScale)
        nib.SetLocalAngles(QAngle(localView?0.0:view.x,localView?0.0:view.y,90.0-view.y))
    }
    FieldTab(p,slot,center,forward,right,up)
    MapGoal(slot,center,forward,right,up)
    if(chapter==15)MapFuel(slot,center,forward,right,up)
    CargoMap(h,slot,center,forward,right,up)
    if(paperSlots[slot]==null){
        paperSlots[slot]=h
        EntFire("xd_board"+slot,"Enable")
        EntFire("xd_spot"+slot,"Enable")
        EntFire("xd_bearing"+slot,"Enable")
        EntFire("xd_goal"+slot,"Enable")
        printl("[XD] read map "+slot)
    }
    return true
}
// The mission clock updates the roster at 4 Hz. Poll only its live human
// readers between ticks, even when the map is closed, to catch a short
// Shift+R press. A delayed or lost callback is recovered on the next Step.
function PaperFrame(){
    local now=Time()
    if(paperTick==now)return
    paperTick=now
    chartNextPoll=-1.0
    local readers=[]
    if(exitState!=4 && lostAt<0.0){
        foreach(h in paperReaders){
            if(h==null || !h.IsValid() || !h.IsSurvivor() || h.IsDead() ||
               h.IsIncapacitated() || IsPlayerABot(h))continue
            readers.append(h)
        }
    }
    PocketMaps(readers,now)
}
function PocketMaps(humans,now){
    local keep={},held={}
    paperReaders=humans
    paperMapBroken=false
    foreach(h in humans){
        try{
            local code=h.GetEntityIndex(),buttons=h.GetButtonMask()
            if((buttons & 393216)==0 || (buttons & 8224)==0 || (buttons & 1)!=0)continue
            local slot=-1
            for(local i=0;i<4;i++){
                if(paperOwners[i]==h){slot=i;break}
            }
            if(slot<0){
                // The engine can remove the children of a viewmodel
                // that disappears mid-frame on disconnect. Skip that
                // set when another reader joins this map.
                for(local j=0;j<4;j++)if(paperOwners[j]==null &&
                    Item("xd_board"+j)!=null && Item("xd_spot"+j)!=null &&
                    Item("xd_bearing"+j)!=null){slot=j;break}
            }
            if(slot<0)continue
            local vm=null
            try{vm=NetProps.GetPropEntityArray(h,"m_hViewModel",0)}
            catch(unavailable){vm=null}
            if(vm!=null && !vm.IsValid())vm=null
            if(paperAnchors[slot]!=vm){
                HideSheet(slot)
                if(vm!=null)BindPaper(slot,vm)
            }
            paperOwners[slot]=h
            local same=code in paperSince && paperSince[code].player==h && paperSince[code].vm==vm
            held[code]<-same?paperSince[code]:{player=h,vm=vm,since=now}
            // Give the parent input one engine tick to settle. The
            // alternative Shift+Use chord keeps its hold-to-read delay.
            local delay=(buttons & 8192)!=0 ? 0.031 : 0.34
            if(now<held[code].since+delay || DrawSheet(h,slot,vm!=null))keep[slot]<-true
        }catch(error){
            // An invalidated entity for one player must never switch off
            // all players' maps for the remainder of this chapter.
            paperMapBroken=true
            if(now>=paperWarnAt){
                paperWarnAt=now+3.0
                printl("[XD] map will retry "+error)
            }
        }
    }
    for(local i=0;i<4;i++)if(!(i in keep) && paperOwners[i]!=null)HideSheet(i)
    paperSince=held
    if(humans.len()>0 && chartNextPoll<=now && exitState!=4 && lostAt<0.0){
        chartNextPoll=now+0.18
        EntFire("xd_story","RunScriptCode","PaperFrame()",held.len()?0.031:0.065)
    }
}
