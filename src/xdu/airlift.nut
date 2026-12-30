// The server interpolates the non-solid helicopter at game tick rate.
// No teleporting the survivors or moving the objective truck. Cargo,
// lights and the search beam inherit a single continuous transform.
airStart <- -1.0
airLeg <- 0
function AirPoint(i,axis,t){
    local a=airTrack[i],b=airTrack[i+1]
    local left=i>0?airTrack[i-1]:a
    local right=i+2<airTrack.len()?airTrack[i+2]:b
    local dt=b[0]-a[0],u=(t-a[0])/dt
    local v=(b[axis]-left[axis])*(dt/(b[0]-left[0]))
    local w=(right[axis]-a[axis])*(dt/(right[0]-a[0]))
    // Hermite interpolation uses the same velocity on both sides of
    // each key. The tilt and blade direction therefore bank together.
    local u2=u*u,u3=u2*u
    return a[axis]*(2*u3-3*u2+1)+b[axis]*(3*u2-2*u3)+v*(u3-2*u2+u)+w*(u3-u2)
}
function AirLift(){
    if(exitState!=4)return
    local pilot=Item("xd_pilot")
    if(pilot==null || !pilot.IsValid())return
    if(airStart<0.0)airStart=Time()
    local t=Time()-airStart
    while(airLeg+1<airTrack.len() && t>=airTrack[airLeg+1][0])airLeg++
    if(airLeg+1>=airTrack.len())return
    local a=AirPoint(airLeg,2,t)
    pilot.SetLocalOrigin(AirPoint(airLeg,1,t))
    pilot.SetLocalAngles(QAngle(a.x,a.y,a.z))
    EntFire("xd_story","RunScriptCode","AirLift()",0.031)
}
