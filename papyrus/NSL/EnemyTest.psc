Scriptname NSL:EnemyTest extends Quest

; No Safe Level — прогон врагов: сколько здоровья снимает каждый враг стоящему на месте игроку.
; Список врагов ведёт tools/enemy_test.py, команды идут из консоли (fo4-remote-input):
;     startquest NSL_EnemyTest
;     cqf NSL_EnemyTest Prepare
;     cqf NSL_EnemyTest RunOne <номер> <база врага> <оружие или 0> <патроны или 0> <дистанция> <окно, с>
; FormID — десятичные числа с индексом загрузки. Каждая команда пишет свой лог
; Data\NoSafeLevel\ET_<номер>.log (Prepare — ET_0.log): появился файл — команда закончена.
;
; Запас здоровья +HP_BUFFER; настоящий максимум передаётся в NSL:Main (TestMaxHP), чтобы доли от максимального
; здоровья (гули, яд) считались от него. Враг неуязвим, посторонние актёры вокруг отключаются.
; Здоровье между ударами не лечится: урон удара — разница между событиями, итог — разница за всё окно.
; Только для тестового профиля: сохранение после прогона не нужно.

ActorValue Property Health Auto Const Mandatory
ActorValue Property DamageResist Auto Const Mandatory
ActorValue Property EnergyResist Auto Const Mandatory
ActorValue Property UnarmedDamage Auto Const Mandatory
ActorValue Property PoisonResist Auto Const Mandatory
ActorValue Property PADamageMult Auto Const Mandatory
ActorValue Property Rads Auto Const Mandatory
ActorValue Property RadResistExposure Auto Const Mandatory
FormList Property NSL_ActorTypes Auto Const Mandatory       ; FLST из NoSafeLevel.esp нельзя — свой список

String Property LOG_PATH = ".\\Data\\NoSafeLevel\\" AutoReadOnly
String Property MOD_PLUGIN = "NoSafeLevel.esp" AutoReadOnly
Int Property ID_QUEST = 0x800 AutoReadOnly
Float Property HP_BUFFER = 20000.0 AutoReadOnly
Float Property FULL_HEAL = 100000.0 AutoReadOnly
Float Property RAD_SHIELD = 100000.0 AutoReadOnly
Float Property RAD_GAP = 10000.0 AutoReadOnly
Float Property FIRST_HIT_TIMEOUT = 25.0 AutoReadOnly
Float Property SETTLE_TIMEOUT = 8.0 AutoReadOnly
Float Property CLEAR_RADIUS = 8000.0 AutoReadOnly
Float Property MAX_DRIFT = 120.0 AutoReadOnly        ; крупные враги отбрасывают игрока
Int Property ID_XMARKER = 0x3B AutoReadOnly
Int Property ID_PA_FRAME = 0x03430B AutoReadOnly          ; FurnitureTypePowerArmor

Actor Player
Actor Npc
ObjectReference Place
Float RealMaxHP
String[] Lines
Bool Prepared
Bool RadsAllowed
Float HitRads
Bool Measuring
Int Hits
Float FirstHit
Float LastHit
Float LastHealth
Float LastRads

Function Prepare()
    Player = Game.GetPlayer()
    Lines = new String[0]
    NSL:Main main = Game.GetFormFromFile(ID_QUEST, MOD_PLUGIN) as NSL:Main
    If !main
        Lines.Add("error: NoSafeLevel.esp не загружен")
        Write(0)
        Return
    EndIf
    If !Prepared
        Prepared = true
        RealMaxHP = MaxHealth()
        main.TestMaxHP = RealMaxHP
        Player.ModValue(Health, HP_BUFFER)
        Player.ModValue(RadResistExposure, RAD_SHIELD)
    EndIf
    Player.RestoreValue(Health, FULL_HEAL)
    Player.RestoreValue(Rads, FULL_HEAL)
    If !Place
        Place = Player.PlaceAtMe(Game.GetForm(ID_XMARKER), 1, true)
    EndIf
    Int removed = ClearAround()
    UnregisterForHitEvent(Player)
    RegisterForHitEvent(Player)
    Lines.Add("prepare level=" + Player.GetLevel() + " difficulty=" + Game.GetDifficulty() + " maxHP=" + RealMaxHP \
        + " hp=" + Player.GetValue(Health) + " " + Defence() + " removed=" + removed + " pos=" + Player.GetPositionX() + "," \
        + Player.GetPositionY() + "," + Player.GetPositionZ() + "," + Player.GetAngleZ())
    Write(0)
EndFunction

; Прогон без силовой брони: выйти из неё и убрать каркас, иначе в него сядет первый же рейдер. Вызывать до Prepare.
Function LeavePowerArmor()
    Player = Game.GetPlayer()
    Lines = new String[0]
    Player.SwitchToPowerArmor(None)
    Int i = 0
    While Player.IsInPowerArmor() && i < 40
        Utility.Wait(0.5)
        i += 1
    EndWhile
    Utility.Wait(3.0)
    ObjectReference[] frames = Player.FindAllReferencesWithKeyword(Game.GetForm(ID_PA_FRAME), CLEAR_RADIUS)
    i = 0
    While i < frames.Length
        frames[i].Disable()
        i += 1
    EndWhile
    Lines.Add("left frames=" + frames.Length + " " + Defence())
    Write(0)
EndFunction

; Замер радиации: на время прогона врагов она отключена (единица радиации снимает 0.1% максимума, а он с запасом
; здоровья в 15 раз больше настоящего). Для врагов с радиацией включить её обратно и считать по полю rads.
Function AllowRads()
    Lines = new String[0]
    If !RadsAllowed
        RadsAllowed = true
        Player.ModValue(RadResistExposure, -RAD_SHIELD)
    EndIf
    Lines.Add("rads on " + Defence())
    Write(0)
EndFunction

; Куда девается радиация: добавить afRads и aiSeconds секунд писать Rads и здоровье раз в 0.5 с.
Function WatchRads(Float afRads, Int aiSeconds)
    Lines = new String[0]
    Lines.Add("solar=" + (Player.HasPerk(Game.GetForm(0x1D2485) as Perk) as Int) + " ghoulish=" \
        + (Player.HasPerk(Game.GetForm(0x065E23) as Perk) as Int) + " " + Defence())
    Player.DamageValue(Rads, afRads)
    Int i = 0
    While i < aiSeconds * 2
        Lines.Add("t=" + (i * 0.5) + " rads=" + Player.GetValue(Rads) + " hp=" + Player.GetValue(Health))
        Utility.Wait(0.5)
        i += 1
    EndWhile
    Write(0)
EndFunction

String Function Defence()
    Return "RadR=" + Player.GetValue(RadResistExposure) + " DR=" + Player.GetValue(DamageResist) + " ER=" + Player.GetValue(EnergyResist) + " PoisonR=" \
        + Player.GetValue(PoisonResist) + " inPA=" + (Player.IsInPowerArmor() as Int) + " PAmult=" \
        + Player.GetValue(PADamageMult)
EndFunction

Float Function MaxHealth()
    Float pct = Player.GetValuePercentage(Health)
    If pct > 0.001
        Return Player.GetValue(Health) / pct
    EndIf
    Return Player.GetBaseValue(Health)
EndFunction

; Спутники и случайные прохожие не должны вмешиваться.
Int Function ClearAround()
    Int removed = 0
    Int k = 0
    While k < NSL_ActorTypes.GetSize()
        ObjectReference[] found = Player.FindAllReferencesWithKeyword(NSL_ActorTypes.GetAt(k), CLEAR_RADIUS)
        Int i = 0
        While i < found.Length
            Actor other = found[i] as Actor
            If other && other != Player && other != Npc && !other.IsDisabled()
                other.Disable()
                removed += 1
            EndIf
            i += 1
        EndWhile
        k += 1
    EndWhile
    Return removed
EndFunction

Function RunOne(Int aiRun, Int aiBase, Int aiWeapon, Int aiAmmo, Float afDistance, Float afWindow)
    Lines = new String[0]
    Hits = 0
    Player.RestoreValue(Health, FULL_HEAL)
    Player.RestoreValue(Rads, FULL_HEAL)
    ; Убирать посторонних в каждом замере слишком долго (сотня вызовов): это делает Prepare, а чужие удары
    ; видны в логе (own=0) — тогда enemy_test.py вызывает Prepare снова.
    FirstHit = 0.0
    LastHit = 0.0
    If Place && Player.GetDistance(Place) > MAX_DRIFT
        Player.MoveTo(Place)
        Utility.Wait(1.0)
    EndIf
    Form base = Game.GetForm(aiBase)
    If !base
        Lines.Add("error: нет формы " + aiBase)
        Write(aiRun)
        Return
    EndIf
    Float angle = Player.GetAngleZ()
    Npc = Player.PlaceAtMe(base, 1, false, true) as Actor
    If !Npc
        Lines.Add("error: враг не создан " + base)
        Write(aiRun)
        Return
    EndIf
    Npc.MoveTo(Player, afDistance * Math.sin(angle), afDistance * Math.cos(angle), 60.0, false)
    Npc.Enable()
    Npc.SetGhost(true)
    Int waited = 0
    While !Npc.Is3DLoaded() && waited < 40
        Utility.Wait(0.1)
        waited += 1
    EndWhile
    Weapon given = Game.GetForm(aiWeapon) as Weapon
    If given
        Npc.RemoveAllItems()
        If aiAmmo != 0
            Npc.AddItem(Game.GetForm(aiAmmo), 1000, true)
        EndIf
        Npc.AddItem(given, 1, true)
        Npc.EquipItem(given, true, true)
    EndIf
    ; Радиация опускает потолок здоровья. С запасом под потолком она не трогает само здоровье: урон — в dmg, радиация — в rad.
    Float gap = 0.0
    If RadsAllowed
        gap = RAD_GAP
        Player.DamageValue(Health, gap)
    EndIf
    LastHealth = Player.GetValue(Health)
    LastRads = Player.GetValue(Rads)
    HitRads = LastRads
    Float startHealth = LastHealth
    Float start = Utility.GetCurrentRealTime()
    Measuring = true
    Npc.StartCombat(Player, true)
    Float now = start
    While (Hits == 0 && now - start < FIRST_HIT_TIMEOUT) || (Hits > 0 && now - FirstHit < afWindow)
        Utility.Wait(0.25)
        now = Utility.GetCurrentRealTime()
        If Hits == 0 && !Npc.IsInCombat()
            Npc.StartCombat(Player, true)
        EndIf
    EndWhile
    Measuring = false
    Float endHealth = Player.GetValue(Health)
    Float endRads = Player.GetValue(Rads)
    String head = "run base=" + aiBase + " " + Npc.GetActorBase() + " lvl=" + Npc.GetLevel() + " unarmed=" \
        + Npc.GetValue(UnarmedDamage) + " race=" + Npc.GetRace() + " weapon=" + Npc.GetEquippedWeapon(0) + " dist=" \
        + Npc.GetDistance(Player)
    Npc.StopCombat()
    Npc.Disable()
    Npc.Delete()
    Npc = None
    ; Яд и огонь догорают после того, как враг убран.
    Float settle = Utility.GetCurrentRealTime()
    Float previous = endHealth
    Float current = endHealth
    Bool settling = true
    While settling && Utility.GetCurrentRealTime() - settle < SETTLE_TIMEOUT
        Utility.Wait(1.0)
        current = Player.GetValue(Health)
        settling = previous - current > 0.5              ; вне боя здоровье растёт само — это не ждём
        previous = current
    EndWhile
    Lines.Insert(head, 0)
    Lines.Add("end hits=" + Hits + " first=" + (FirstHit - start) + " span=" + (LastHit - FirstHit) + " window=" \
        + (now - FirstHit) + " lost=" + (startHealth - endHealth) + " after=" + (endHealth - current) + " rads=" \
        + (endRads - LastRads) + " gap=" + gap + " maxHP=" + RealMaxHP + " " + Defence())
    Write(aiRun)
EndFunction

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, \
        bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string asMaterialName)
    RegisterForHitEvent(Player)
    If !Measuring
        Return
    EndIf
    Float current = Player.GetValue(Health)
    Float radsNow = Player.GetValue(Rads)
    Float now = Utility.GetCurrentRealTime()
    If akAggressor == Npc
        If Hits == 0
            FirstHit = now
        EndIf
        LastHit = now
        Hits += 1
    EndIf
    Lines.Add("hit t=" + now + " own=" + ((akAggressor == Npc) as Int) + " dmg=" + (LastHealth - current) + " src=" \
        + akSource + " proj=" + akProjectile + " power=" + (abPowerAttack as Int) + " bash=" + (abBashAttack as Int) \
        + " rad=" + (radsNow - HitRads))
    LastHealth = current
    HitRads = radsNow
EndEvent

Function Write(Int aiRun)
    GardenOfEden3.WriteLinesToFile("ET_" + aiRun + ".log", LOG_PATH, Lines, true)
EndFunction
