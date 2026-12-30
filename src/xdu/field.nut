// Collection has its own finite waves. The Director owns the escape
// transition, never a second population stream on top of these budgets.
// Round 1 is two waves and one Tank. After that, alternate a pair and
// a single after three waves until the last real pour.
fieldSizes <- [28,32,34]
fieldRound <- 0
fieldWave <- 0
fieldSent <- 0
fieldNext <- 0.0
fieldRest <- false
fieldQuiet <- 0.0
fieldDeadline <- 0.0
fieldFirstTank <- -1
fieldTarget <- 0

function FieldQuota(wave){
    local size=fieldSizes[wave]
    try{
        local mode=Convars.GetStr("z_difficulty").tolower()
        if(mode=="easy")return size-6
        if(mode=="hard" || mode=="impossible")return size+4
    }catch(e){}
    return size
}

function FieldTank(team,avoid=-1){
    local best=-1,weight=-100000.0
    foreach(k,at in tankPlaces){
        if(k==avoid)continue
        local d=20000.0,sheltered=true
        foreach(h in team){
            local x=(h.GetOrigin()-at).Length()
            if(x<d)d=x
            if(sheltered && ClearSight(h,at+Vector(0,0,59)))sheltered=false
        }
        if(d<960)continue
        // A covered approach is good. A long jog from the opposite
        // corner of campus would leave the attack inaudible for too long.
        local score=(sheltered ? 850.0 : 0.0)-fabs(d-1900)+RandomFloat(0.0,640.0)
        if(avoid>=0 && (at-tankPlaces[avoid]).Length()>2200)score+=600.0
        if(score>weight){weight=score;best=k}
    }
    if(best<0)return -1
    EntFire("xd_fuel_tank"+best,"SpawnZombie")
    printl("[XD] field tank "+(fieldRound+1)+" #"+(avoid<0?1:2)+" lane "+best)
    return best
}

function FieldLane(team){
    // Prefer cover and alternate NAV cells. A team spread across the
    // open pitch may see all lanes. Keep any exposed entry well back.
    local start=RandomInt(0,coves.len()-1),far=null,remote=null,reach=3400.0,checks=0
    for(local j=0;j<coves.len();j++){
        local p=coves[(start+j)%coves.len()]
        if(p.x<fuelLimits[0] || p.x>fuelLimits[2] || p.y<fuelLimits[1] || p.y>fuelLimits[3] ||
           p.z<0 || p.z>225 || Shelter(p) || (lastLane!=null && (lastLane-p).Length()<100))continue
        local d=20000.0
        foreach(h in team){
            local gap=(p-h.GetOrigin()).Length()
            if(gap<d)d=gap
        }
        if(d<630)continue
        // The far corner of the courts has no nearby covered lane.
        if(d>2100){
            if(d<reach){remote=p;reach=d}
            continue
        }
        local covered=true
        foreach(h in team)if(!Hidden(h,p)){covered=false;break}
        if(covered)return p
        if(far==null && d>=1320)far=p
        if(++checks>=18 && far!=null)break
    }
    return far!=null ? far : remote
}

function FieldAttacker(team){
    local name="xd_spawn"+(sequence%4)
    // A clown pulls the group together. A charging special, if legal,
    // replaces one ordinary slot. A live Charger never stalls the wave.
    if(fieldSent==2)name="xd_field_male_clown"
    if(fieldSent==10 && fieldWave==1 && team.len()>1){
        local other=null,active=false
        while((other=Entities.FindByClassname(other,"player"))!=null)
            if(!other.IsSurvivor() && !other.IsDead() && other.GetZombieType()==6){active=true;break}
        if(!active)name="xd_field_charger"
    }
    local lane=FieldLane(team)
    if(lane==null)return false
    local spawn=Entities.FindByName(null,name)
    if(spawn==null)return false
    spawn.SetOrigin(lane)
    EntFire(name,"SpawnZombie")
    sequence++
    lastLane=lane
    fieldSent++
    return true
}

function FieldFight(now,team){
    if(exitState!=2 || !radioReady || team.len()==0)return
    // Sample the last four seconds of the gap. Enemies dispatched from
    // cover may only just have reached the pumps when the nominal gap ends.
    if(now<fieldNext-(fieldRest?4.0:0.0))return
    if(!fieldRest)fieldNext=now+0.75
    // Dispatch the second half of a pair *before* waiting out a live
    // Tank. Neither a mercy pause nor the kill of #1 can start a third.
    if(fieldFirstTank>=0){
        if(FieldTank(team,fieldFirstTank)<0)return
        fieldFirstTank=-1
        fieldRound++
        fieldWave=-1
        fieldNext=now+5.0
        return
    }
    if(TankAlive())return
    if(fieldWave<0){
        fieldWave=0
        fieldNext=now+10.0
        return
    }
    foreach(h in team)if(h.IsIncapacitated() || h.IsDominatedBySpecialInfected()){
        if(fieldNext<now+2.0)fieldNext=now+2.0
        if(fieldRest)fieldQuiet=now+4.0
        return
    }
    local near=0,active=0,z=null
    while((z=Entities.FindByClassname(z,"infected"))!=null){
        if(z.GetHealth()<=0)continue
        local distance=20000.0
        foreach(h in team){
            local d=(z.GetOrigin()-h.GetOrigin()).Length()
            if(d<distance)distance=d
        }
        if(distance<1150)near++
        if(distance<2500)active++
        if(near>=(fieldSent==0?9:25) || active>=32)break
    }
    if(fieldRest){
        // Wait for a short lull after the rush, even after a quick pour.
        // Stragglers behind the bleachers cannot hold up the clock forever.
        if(near>=4 || active>=9)fieldQuiet=now+4.0
        if(now<fieldNext || (now<fieldQuiet && now<fieldDeadline))return
        fieldNext=now+0.75
        fieldRest=false
    }
    if(near>=(fieldSent==0?9:25) || active>=32)return
    if(fieldWave==(fieldRound==0?2:3)){
        local lane=FieldTank(team)
        if(lane<0)return
        if(fieldRound%2==1){
            fieldFirstTank=lane
            fieldNext=now+2.0
        }else{
            fieldRound++
            fieldWave=-1
            fieldNext=now+5.0
        }
        return
    }
    // A difficulty vote takes effect at the next wave. Shrinking the
    // current quota below the number already sent would prevent completion.
    if(fieldSent==0)fieldTarget=FieldQuota(fieldWave)
    // Two independent emitters per burst. Send just one attacker if
    // only one slot remains under the local cap.
    for(local i=0;i<2 && active+i<32;i++){
        if(!FieldAttacker(team))return
        if(fieldSent==1)printl("[XD] field wave "+(fieldRound+1)+"/"+(fieldWave+1)+" size "+fieldTarget)
        if(fieldSent==fieldTarget){
            fieldSent=0
            fieldWave++
            fieldNext=now+9.0
            fieldDeadline=now+19.0
            fieldQuiet=now
            fieldRest=true
            return
        }
    }
}
