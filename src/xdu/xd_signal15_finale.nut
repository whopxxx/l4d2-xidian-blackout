// Use a single open-ended custom stage. A standard finale would proceed to
// the (unlimited Tank) escape phase while couriers were still at the courts.
DirectorOptions <- {
    A_CustomFinale_StageCount = 1
    A_CustomFinale1 = 3
    A_CustomFinaleValue1 = "xd_signal15_field"
    ProhibitBosses = true
    EscapeSpawnTanks = false
    TankLimit = 2
    MaxSpecials = 0
    CommonLimit = 36
    HordeEscapeCommonLimit = 20
    MobSpawnSize = 0
    MobMaxPending = 0
}
function OnBeginCustomFinaleStage(n,t){
    printl("[XD] director stage "+n+" type "+t)
}
function GetCustomScriptedStageProgress(def){
    local sc=Entities.FindByName(null,"xd_story")
    if(sc==null || !sc.ValidateScriptScope())return 0.0
    local ev=sc.GetScriptScope()
    if(("fuelCount" in ev) && ("fuelNeed" in ev))return ev.fuelCount.tofloat()/ev.fuelNeed
    return 0.0
}
printl("[XD] track controller loaded")

