// The relay dispatches individual attackers. Do not replenish kills or
// run a second, timer-driven mob in the short breaks or during a Tank fight.
DirectorOptions <- {
    ProhibitBosses = true
    TankLimit = 2
    MaxSpecials = 0
    CommonLimit = 36
    WanderingZombieDensityModifier = 0.0
    MobSpawnSize = 0
    MobMinSize = 0
    MobMaxSize = 0
    MobMaxPending = 0
    MegaMobSize = 0
    BileMobSize = 0
    MobSpawnMinTime = 3600
    MobSpawnMaxTime = 3600
}
Director.ResetMobTimer()
printl("[XD] bounded collection stage")

