// Highlight the object whose interaction can advance the mission. There
// is no route index, camera check, host position or tutorial setting here.
// A dropped folder takes priority even if another survivor restored power.
focusNow <- ""
focusWarned <- false
introAt <- -1.0
objectiveLive <- ""
objectiveAgain <- 0.0
objectiveShown <- {}
// A single slot is shared by the instructor-independent legend, the
// evacuation clock and the failure cut. Only stop the slot we own.
mapHelpEnd <- -1.0
mapHelpStart <- -1.0
function DismissMapHelp(){
    mapHelpStart=-1.0
    if(mapHelpEnd<0.0)return
    EntFire("xd_map_help","StopOverlays")
    mapHelpEnd=-1.0
}
function MapReminder(seconds=5.0){
    if(clockEnd>0.0 || lostAt>=0.0 || exitState==2 || exitState==4 || mapHelpStart>0.0)return
    if(mapHelpEnd<0.0)EntFire("xd_map_help","StartOverlays")
    local stop=Time()+seconds
    if(stop>mapHelpEnd)mapHelpEnd=stop
}
function MapHelpTick(now){
    if(mapHelpStart>0.0 && now>=mapHelpStart){
        mapHelpStart=-1.0
        MapReminder(12.0)
        Say(mapWelcome)
    }
    if(mapHelpEnd>0.0 && now>=mapHelpEnd)DismissMapHelp()
}
function HideObjective(){
    introAt=-1.0
    if(objectiveLive=="")return
    EntFire("xd_objective_"+objectiveLive,"EndHint")
    objectiveLive=""
}
function ScheduleObjective(key){
    HideObjective()
    if(key=="" || key in objectiveShown)return
    foreach(id in objectiveKeys)if(key==id){
        // Let the opening fade and weapon draw finish. An early use cancels
        // this pending caption as part of the normal focus transition.
        introAt=Time()+(key=="alarm"?0.0:(progress==0?2.5:0.25))
        return
    }
}
function ObjectiveTick(now,humans){
    // This hint is shared by the team. Clear it over a solo reader's
    // chart, or when all current players have opened their maps.
    local allReading=humans.len()>0 && paperSlots.len()>0
    if(allReading)foreach(h in humans){
        local reading=false
        foreach(reader in paperSlots)if(reader==h){reading=true;break}
        if(!reading){allReading=false;break}
    }
    if(allReading){
        if(objectiveLive!="")HideObjective()
        return
    }
    if(introAt<0.0 || now<introAt || focusNow=="")return
    introAt=-1.0
    if(focusNow in objectiveShown)return
    objectiveShown[focusNow]<-true
    objectiveAgain=now+14.0
    objectiveLive=focusNow
    MapReminder()
    EntFire("xd_objective_"+focusNow,"ShowHint")
    printl("[XD] objective "+chapter+" "+focusNow)
}
function FocusTask(){
    if(chapter==15 && exitState==3)return "truck"
    if(!printed || lostAt>=0.0 || exitState>=3)return ""
    if(chapter==4)return !streetSpent && streetOn?"alarm":""
    if(chapter==15)return radioReady?"":"radio"
    if(index>=jobs.len())return ""
    if(chapter==9){
        if(manuscriptSafe)return ""
        if(manuscriptDrop!=null)return "drop"
        if(jobs[index].act=="timer")return "paper"
        if(jobs[index].act=="escape")return "case"
    }
    if(jobs[index].act=="parcel")return "parcel"
    if(chapter==1 && progress>0)return "pump"
    if(chapter==14)return keptToy || !cabinFloorCue?"":"toy"
    if(chapter==11 && aidLost!=null)return "aid"
    if(chapter==5 || chapter==11)return jobs[index].act
    return "switch"
}
function LightTarget(key,on){
    if(!(key in focusSet))return
    foreach(spec in focusSet[key]){
        local name=spec[0]
        // Separate non-solid contours never follow a survivor's back.
        EntFire(name,on?"StartGlowing":"StopGlowing")
        try{
            local model=Item(name)
            if(model==null || !model.IsValid())continue
            if(on){
                if(key=="aid" && aidLost!=null)model.SetOrigin(aidLost)
                if(key=="drop" && manuscriptDrop!=null){
                    model.SetOrigin(manuscriptDrop)
                    model.SetForwardVector(manuscriptUp*(-1.0))
                }
                NetProps.SetPropInt(model,"m_Glow.m_glowColorOverride",focusInk)
                NetProps.SetPropInt(model,"m_Glow.m_nGlowRangeMin",spec[1])
                NetProps.SetPropInt(model,"m_Glow.m_nGlowRange",spec[2])
            }
            NetProps.SetPropInt(model,"m_Glow.m_iGlowType",on?3:0)
        }catch(error){
            if(!focusWarned)printl("[XD] objective outline unavailable "+name+" "+error)
            focusWarned=true
        }
    }
}
function UpdateFocus(){
    local active=FocusTask()
    if(active==focusNow)return
    if(focusNow=="drop")EntFire("xd_cue_loose","EndHint")
    LightTarget(focusNow,false)
    focusNow=active
    LightTarget(active,true)
    ScheduleObjective(active)
    printl("[XD] focus "+chapter+" "+(active==""?"off":active))
}
