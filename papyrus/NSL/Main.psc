Scriptname NSL:Main extends Quest

; No Safe Level: урон по игроку не должен «проваливаться» с ростом уровня.
;
; Перк NSL_Perk на игроке умножает урон попадания на (1 + AV полосы): полоса — группа атак с близким
; уроном и одним типом (оружие Fallout4.esm по GetIsID, атаки существ по UnarmedDamage, прочее оружие
; по ключевым словам). Этот скрипт раз в POLL_INTERVAL секунд проверяет уровень, DR/ER, «Уровень угрозы»
; и множитель Выживания и, если что-то изменилось, пересчитывает AV всех полос.
;
; Для полосы с типичным уроном P нужный урон до брони Q = max(K(L)·P, c·Пол(L)), броня гасит на
; четверть меньше, «Уровень угрозы» умножает результат на s. Движок сам применяет броню, поэтому
; скрипт решает обратную задачу — во сколько раз умножить урон, чтобы ванильная формула выдала нужное:
;   физический урон: перк действует ДО брони, коэффициент брони считается от уже умноженного урона;
;   энергоурон: коэффициент брони движок считает от базового урона оружия (баг энергоурона), поэтому
;   множитель ложится поверх. Оба случая проверены тестовым плагином (PLAN.md, «Результаты теста»).
; Выживание даёт ×2 до брони (перк HC_DamageMultPerk через HC_IncomingDamageMult) и ×2 после (GMST);
; второе сокращается, первое учитывается как afPre.
; Силовая броня: ванильный перк PowerArmorPerk умножает входящий урон до брони на PADamageMult игрока,
; каждая целая часть ванильной силовой брони снижает его на 0.05 (EnchPA_ReducePADamageMult), полный
; костюм — 0.7. Мод компенсирует этот множитель целиком: в силовой броне урон такой же, как в обычной
; броне с тем же DR. За сломанные части мод не наказывает (в 1.2.0–1.3.0 наказывал): движок сам считает
; попадание в сломанную часть совсем без брони, это удар в 2.5–3 раза сильнее обычного.
; Доля здоровья (BandExtraHP): удар существ и оружия ближнего боя снимает не меньше доли максимального здоровья
; игрока, у сильных врагов больше; броня её не гасит, поэтому враг опасен на любом уровне и в любой броне (до 1.4.0
; так били только гули). Урон по формуле и доля складываются как корень из суммы квадратов: на высоких уровнях решает
; доля, а там, где враг и так бьёт больно (низкие уровни), она почти ничего не добавляет. Цель задаётся в единицах до
; множителя сложности после брони (fDiffMultHPToPC*), поэтому доля делится на него.
; Силовой удар движок умножает до брони (у людей ×1.5, у когтя смерти ×2), это легло бы и на долю здоровья и убивало
; бы сразу; его смягчает отдельная запись перка с постоянным множителем (tools/gen_esp.py, POWER_ATTACK_MULT).
;
; Яд дутня и кровососа (их ванильный яд — 25 и 15 HP за 5 с): каждое попадание добавляет своё отравление на
; POISON_SHARE максимального здоровья за POISON_DURATION секунд, отравления складываются. «Уровень угрозы»
; масштабирует, сопротивление яду гасит по формуле движка (Actor::CheckResistance ->
; CombatFormulas::CalcResistedPercentage, 1.10.163: (fPoisonDamageFactor · урон в секунду / сопр.)^exp,
; в пределах 0.01..0.85, при сопр. 0 — без изменений).
; Урон наносит движок, плавно: своё заклинание (копия crPoisonEffect, 1 HP/с × 5 с, без сопротивления) из
; PoisonSpells, сила — перк (EP 41 Mod Incoming Spell Magnitude, × (1 + NSL_PoisonRate)). Тики таймером
; Papyrus были рывками: таймер 0.1 с в игре срабатывал раз в 0.15–0.4 с. Восемь копий заклинания — чтобы
; отравления складывались (повторное то же заклинание обновило бы прежнее). Урон эффекта по игроку движок
; умножает на fDiffMultHPToPC (Actor::DoDamage из ValueModifierEffect::ModifyActorValue), поэтому сила
; делится на него; флагов сложности эффекта (0x80000/0x100000) у копии нет.
;
; Радиация оружия (гамма-пушка, радиевый карабин) — не урон, а заклинание на оружии (эффект DamageRadiationGammaGun с
; ключевым словом GammaGunKeyword), поэтому полосы её не усиливают. Движок: рад = магнитуда · Coef(магнитуда, защита) ·
; PARadResistMult (проверено замером: 100 при защите 880 и множителе 0.44 -> 9.95), 1000 рад — всё здоровье. В целой
; силовой броне выстрел гамма-пушки снимал 0.4% здоровья. Перк (EP 41 на это ключевое слово, × (1 + NSL_RadBoost))
; доводит выстрел до корня из суммы квадратов смягчённой формулы и RAD_SHARE здоровья; множитель силовой брони
; компенсируется, как и PADamageMult. Он один на всё такое оружие: у карабина (50) радиации меньше, у гамма-пушки с большой
; тарелкой (150) больше. Костюм химзащиты режет её своим перком ×0.02 — это остаётся.
;
; Здоровье врагов. Движок даёт NPC здоровье = раса + запись NPC + fNPCHealthLevelBonus (5) · (уровень − 1)
; (Fallout4.exe 1.10.163, 0x1405BADF0; у игрока своя GMST fPCHealthLevelBonus). Если задан предел
; NSL_HealthLevelCap, враг выше него теряет прибавку за уровни сверх предела: базовое здоровье его
; варианта остаётся, прибавка считается как на уровне предела. Снятое записывается на самого врага
; в NSL_HealthCapApplied, поэтому смена предела или выключение мода возвращают здоровье.

Perk Property NSL_Perk Auto Const Mandatory
ActorValue Property Health Auto Const Mandatory
ActorValue Property DamageResist Auto Const Mandatory
ActorValue Property EnergyResist Auto Const Mandatory
ActorValue Property UnarmedDamage Auto Const Mandatory
ActorValue Property HC_IncomingDamageMult Auto Const Mandatory
ActorValue Property PADamageMult Auto Const Mandatory
GlobalVariable Property HC_Rule_ScaleDamage Auto Const Mandatory
GlobalVariable Property NSL_ThreatLevel Auto Const Mandatory
GlobalVariable Property NSL_Enabled Auto Const Mandatory
GlobalVariable Property NSL_Debug Auto Const Mandatory
GlobalVariable Property NSL_HealthLevelCap Auto Const Mandatory
ActorValue Property NSL_HealthCapApplied Auto Const Mandatory
FormList Property NSL_ActorTypes Auto Const Mandatory
ActorValue Property PoisonResist Auto Const Mandatory
Race Property BloatflyRace Auto Const Mandatory
Race Property BloodbugRace Auto Const Mandatory
ActorValue Property NSL_PoisonRate Auto Const Mandatory
ActorValue Property RadResistExposure Auto Const Mandatory
ActorValue Property PARadResistMult Auto Const Mandatory
ActorValue Property NSL_RadBoost Auto Const Mandatory
Spell[] Property PoisonSpells Auto Const Mandatory
MagicEffect[] Property PoisonEffects Auto Const Mandatory

; Таблица полос (генерируется tools/gen_esp.py из data/bands.json).
ActorValue[] Property BandAV Auto Const Mandatory
Int[] Property BandKind Auto Const Mandatory
Float[] Property BandPhys Auto Const Mandatory
Float[] Property BandEnergy Auto Const Mandatory
Float[] Property BandFloorCoef Auto Const Mandatory
Float[] Property BandKWeight Auto Const Mandatory    ; 0 — атака существа: её урон и так растёт с уровнем, K не нужен
Float[] Property BandExtraHP Auto Const Mandatory    ; доля макс. здоровья игрока сверх урона полосы
String[] Property BandName Auto Const Mandatory
Float[] Property KLevel Auto Const Mandatory
Float[] Property KValue Auto Const Mandatory

Int Property KIND_PHYS = 0 AutoReadOnly
Int Property KIND_ENERGY = 1 AutoReadOnly
Int Property KIND_MIXED = 2 AutoReadOnly            ; EP 36 смешанной полосы: считается по физической части
Int Property KIND_MIXED_ENERGY = 3 AutoReadOnly     ; EP 94 смешанной полосы: поправка энергетической части
Float Property ALPHA = 0.15 AutoReadOnly            ; fPhysicalDamageFactor
Float Property BETA = 0.365 AutoReadOnly            ; fPhysicalArmorDmgReductionExp
Float Property MAX_COEF = 0.99 AutoReadOnly
Float Property ARMOR_EFFECT = 0.75 AutoReadOnly     ; броня гасит на четверть меньше
Float Property FLOOR_DIVISOR = 16.0 AutoReadOnly    ; Пол = HP_эталон / 16: без брони на Выживании 4 попадания
Float Property Q_MAX = 20.0 AutoReadOnly            ; потолок Q/P: ошибка в типичном уроне полосы не станет убийством
Float Property HP_REF_BASE = 105.0 AutoReadOnly     ; HP при ВЫН 5: 80 + 5·5 + (L − 1)·(2.5 + 5/2)
Float Property HP_REF_PER_LEVEL = 5.0 AutoReadOnly
Float Property POLL_INTERVAL = 3.0 AutoReadOnly
Float Property APPLY_STEP = 0.005 AutoReadOnly      ; 0.5% — меньше в бою не заметить
Float Property POISON_SHARE = 0.5 AutoReadOnly      ; одно отравление дутня/кровососа — доля макс. здоровья (было 0.75)
Float Property POISON_DURATION = 5.0 AutoReadOnly   ; как у ванильного яда; = длительность в EFIT NSL_PoisonSpell*
Float Property POISON_BASE_MAGNITUDE = 1.0 AutoReadOnly   ; магнитуда в EFIT NSL_PoisonSpell*, HP/с
Float Property POISON_DEDUP = 0.4 AutoReadOnly      ; одно попадание бывает двумя событиями OnHit (лог 2026-10-13)
Float Property POISON_DAMAGE_FACTOR = 0.15 AutoReadOnly   ; fPoisonDamageFactor
Float Property POISON_EXP = 0.365 AutoReadOnly            ; fPoisonArmorDmgReductionExp
Float Property POISON_MIN_COEF = 0.01 AutoReadOnly        ; fPoisonMinDamageReduction
Float Property POISON_MAX_COEF = 0.85 AutoReadOnly        ; fPoisonMaxDamageReduction
Float Property RAD_TYPICAL = 100.0 AutoReadOnly     ; магнитуда dtRadiationEnchGammaGunSmall
Float Property RAD_SHARE = 0.09 AutoReadOnly        ; доля здоровья, которую выстрел гамма-пушки отнимает радиацией
Float Property RAD_FULL = 1000.0 AutoReadOnly       ; рад, отнимающих всё здоровье
Float Property RAD_MIN_PA_MULT = 0.05 AutoReadOnly  ; 0 — полная защита от модов, её не пробиваем
Int Property TIMER_POLL = 0 AutoReadOnly
Int Property TIMER_POISON_LOG = 1 AutoReadOnly         ; только отладка: здоровье раз в секунду, пока идёт яд
Float Property SCAN_RADIUS = 10000.0 AutoReadOnly   ; ~ загруженная область снаружи (uGridsToLoad 5)
String Property FAR_HARBOR = "DLCCoast.esm" AutoReadOnly
Int Property FAR_HARBOR_CREATURES = 0x057760 AutoReadOnly   ; DLC03AchievementCreaturesKeyword: у рас краба-
                                                            ; отшельника и туманного ползуна нет ActorType*
String Property LOG_PATH = ".\\Data\\NoSafeLevel\\" AutoReadOnly
String Property LOG_FILE = "NoSafeLevel.log" AutoReadOnly
Int Property MAX_LOG_LINES = 400 AutoReadOnly

; Только для прогона врагов (NSL:EnemyTest): тест даёт игроку большой запас здоровья, а доли от максимального
; здоровья должны считаться от настоящего. 0 — не задано.
Float Property TestMaxHP = 0.0 Auto Hidden

Actor Player
Bool Calculated
Int LastLevel
Float LastDR
Float LastER
Float LastThreat
Float LastEnabled
Float LastPre
Float LastPA
Bool LastInPA
Float LastMaxHP
Float LastPost
Float LastRadMult
Float[] BandMult                                     ; множители полос, уже записанные в AV
Actor LastPoisonAttacker
Float LastPoisonTime
Int NextPoisonSlot
Bool DebugPoisonLogging
Float DebugPoisonStartHP
Float DebugPoisonStartTime
Bool DebugOn
Float LastHealth
String[] LogLines
Float HealthLevelBonus
Bool Scanning
Actor[] Skipped
String LastScanInfo

Event OnQuestInit()
    Setup()
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
    Setup()
EndEvent

Function Setup()
    Player = Game.GetPlayer()
    RegisterForRemoteEvent(Player, "OnPlayerLoadGame")
    If !Player.HasPerk(NSL_Perk)
        Player.AddPerk(NSL_Perk)
    EndIf
    HealthLevelBonus = Game.GetGameSettingFloat("fNPCHealthLevelBonus")
    If Game.IsPluginInstalled(FAR_HARBOR)
        Keyword creatures = Game.GetFormFromFile(FAR_HARBOR_CREATURES, FAR_HARBOR) as Keyword
        If creatures && !NSL_ActorTypes.HasForm(creatures)
            NSL_ActorTypes.AddForm(creatures)
        EndIf
    EndIf
    Scanning = false
    Calculated = false
    LastRadMult = -1.0
    DebugOn = false
    ; Попадания по игроку нужны всегда (яд), не только для отладки. Событие одноразовое — OnHit
    ; подписывается заново; подписка из сохранения снимается, чтобы не было двух (яд сработал бы дважды).
    UnregisterForHitEvent(Player)
    RegisterForHitEvent(Player)
    Check()
    StartTimer(POLL_INTERVAL, TIMER_POLL)
EndFunction

Event OnTimer(int aiTimerID)
    If aiTimerID == TIMER_POISON_LOG
        LogPoison()
        Return
    EndIf
    Check()
    CapEnemyHealth()
    StartTimer(POLL_INTERVAL, TIMER_POLL)
EndEvent

Function Check()
    Int level = Player.GetLevel()
    Float dr = Player.GetValue(DamageResist)
    Float er = Player.GetValue(EnergyResist)
    Float threat = NSL_ThreatLevel.GetValue()
    Float enabled = NSL_Enabled.GetValue()
    Float pre = SurvivalPreMult()
    Float pa = Player.GetValue(PADamageMult)
    Bool inPA = Player.IsInPowerArmor()
    Float maxHP = MaxHealth()
    Float post = DifficultyPostMult()
    If !Calculated || level != LastLevel || Math.abs(dr - LastDR) > 0.5 || Math.abs(er - LastER) > 0.5 \
            || threat != LastThreat || enabled != LastEnabled || pre != LastPre || pa != LastPA || inPA != LastInPA \
            || Math.abs(maxHP - LastMaxHP) > 1.0 || post != LastPost
        Recalc(level, dr, er, threat, enabled, pre, pa, maxHP, post)
        Calculated = true
        LastMaxHP = maxHP
        LastPost = post
        LastLevel = level
        LastDR = dr
        LastER = er
        LastThreat = threat
        LastEnabled = enabled
        LastPre = pre
        LastPA = pa
        LastInPA = inPA
        If DebugOn
            LogState()
        EndIf
    EndIf
    CheckRadiation()
    UpdateDebug()
EndFunction

; Радиация оружия: множитель зависит только от защиты от неё, силовой брони и «Уровня угрозы».
Function CheckRadiation()
    Float mult = 1.0
    Float pa = Player.GetValue(PARadResistMult)
    If NSL_Enabled.GetValue() >= 0.5 && pa > 0.0
        Float resist = Player.GetValue(RadResistExposure)
        Float wanted = ThreatScale() * Combine(RAD_TYPICAL * SoftCoef(RAD_TYPICAL, resist), RAD_SHARE * RAD_FULL)
        mult = wanted / (RAD_TYPICAL * Coef(RAD_TYPICAL, resist) * Math.Max(pa, RAD_MIN_PA_MULT))
    EndIf
    If Math.abs(mult - LastRadMult) > APPLY_STEP * mult
        Player.SetValue(NSL_RadBoost, mult - 1.0)
        LastRadMult = mult
        If DebugOn
            Log("radiation RadR=" + Player.GetValue(RadResistExposure) + " PARadMult=" + pa + " boost=" + mult)
        EndIf
    EndIf
EndFunction

; Множитель Выживания до брони: ванильный перк HC_DamageMultPerk умножает урон на HC_IncomingDamageMult,
; когда HC_Rule_ScaleDamage = 1.
Float Function SurvivalPreMult()
    If HC_Rule_ScaleDamage.GetValue() >= 0.5
        Return Player.GetValue(HC_IncomingDamageMult)
    EndIf
    Return 1.0
EndFunction

; Множитель сложности для урона по игроку после брони (на Выживании — fDiffMultHPToPCSV = 2).
Float Function DifficultyPostMult()
    Int d = Game.GetDifficulty()
    String setting = "fDiffMultHPToPCSV"
    If d == 0
        setting = "fDiffMultHPToPCVE"
    ElseIf d == 1
        setting = "fDiffMultHPToPCE"
    ElseIf d == 2
        setting = "fDiffMultHPToPCN"
    ElseIf d == 3
        setting = "fDiffMultHPToPCH"
    ElseIf d == 4
        setting = "fDiffMultHPToPCVH"
    EndIf
    Float v = Game.GetGameSettingFloat(setting)
    If v <= 0.0
        Return 1.0
    EndIf
    Return v
EndFunction

; Максимальное здоровье игрока (текущее / доля; у мёртвого — базовое).
Float Function MaxHealth()
    If TestMaxHP > 0.0
        Return TestMaxHP
    EndIf
    Float pct = Player.GetValuePercentage(Health)
    If pct > 0.001
        Return Player.GetValue(Health) / pct
    EndIf
    Return Player.GetBaseValue(Health)
EndFunction

Float Function ThreatScale()
    Return Math.pow(2.0, (NSL_ThreatLevel.GetValue() - 5.0) / 4.0)
EndFunction

; afPA — PADamageMult (движок умножает на него урон до брони),
; afMaxHP — максимальное здоровье игрока, afPost — множитель сложности после брони.
Function Recalc(Int aiLevel, Float afDR, Float afER, Float afThreat, Float afEnabled, Float afPre, Float afPA, \
        Float afMaxHP, Float afPost)
    Int n = BandAV.Length
    Int i = 0
    If !Calculated || BandMult == None || BandMult.Length != n
        BandMult = new Float[0]
        While i < n
            BandMult.Add(-1.0)                       ; неизвестно — записать в любом случае
            i += 1
        EndWhile
        i = 0
    EndIf
    If afEnabled < 0.5
        While i < n
            Apply(i, 1.0)
            i += 1
        EndWhile
        Return
    EndIf
    Float k = KFor(aiLevel)
    Float floorDamage = (HP_REF_BASE + HP_REF_PER_LEVEL * (aiLevel - 1)) / FLOOR_DIVISOR
    Float s = Math.pow(2.0, (afThreat - 5.0) / 4.0)
    If afPA <= 0.0
        afPA = 1.0
    EndIf
    Float extraScale = afMaxHP * s / afPost
    Float ph
    Float en
    Float total
    Float q
    Float y
    Float kBand
    Int kind
    While i < n
        ph = BandPhys[i]
        en = BandEnergy[i]
        total = ph + en
        y = 1.0
        If total > 0.0
            kBand = 1.0 + BandKWeight[i] * (k - 1.0)
            q = Math.Min(Math.Max(kBand * total, BandFloorCoef[i] * floorDamage) / total, Q_MAX)
            kind = BandKind[i]
            If kind == KIND_PHYS || kind == KIND_MIXED
                y = SolvePhys(ph, q, s, afPre, afDR, afPA, BandExtraHP[i] * extraScale)
            ElseIf kind == KIND_ENERGY
                y = SolveEnergy(en, q, s, afPre, afER, afPA, BandExtraHP[i] * extraScale)
            Else                                     ; доля здоровья уже в физической части этой же полосы
                y = SolveEnergy(en, q, s, afPre, afER, afPA, 0.0) \
                    / SolvePhys(ph, q, s, afPre, afDR, afPA, BandExtraHP[i] * extraScale)
            EndIf
        EndIf
        Apply(i, y)
        i += 1
    EndWhile
EndFunction

; Множитель полосы -> AV. Полос больше сотни, поэтому заметно не изменившиеся не переписываются.
Function Apply(Int aiBand, Float afMult)
    If Math.abs(BandMult[aiBand] - afMult) > APPLY_STEP * afMult
        Player.SetValue(BandAV[aiBand], afMult - 1.0)
        BandMult[aiBand] = afMult
    EndIf
EndFunction

; K(L): кусочно-линейно по таблице, за её пределами — по крайним отрезкам.
Float Function KFor(Int aiLevel)
    Float level = aiLevel as Float
    Int last = KLevel.Length - 1
    If level <= KLevel[0]
        Return KValue[0]
    EndIf
    Int i = 1
    While i < last && level > KLevel[i]
        i += 1
    EndWhile
    Float t = (level - KLevel[i - 1]) / (KLevel[i] - KLevel[i - 1])
    Return KValue[i - 1] + t * (KValue[i] - KValue[i - 1])
EndFunction

; Доля урона, проходящая через броню (ванильная формула; при сопротивлении 0 — вся).
Float Function Coef(Float afDamage, Float afResist)
    If afResist <= 0.0
        Return 1.0
    EndIf
    Float m = Math.pow(ALPHA * afDamage / afResist, BETA)
    If m > MAX_COEF
        Return MAX_COEF
    EndIf
    Return m
EndFunction

Float Function SoftCoef(Float afDamage, Float afResist)
    Return 1.0 - ARMOR_EFFECT * (1.0 - Coef(afDamage, afResist))
EndFunction

; x · Coef(x) = afTarget -> x.
Float Function InvertArmor(Float afTarget, Float afResist)
    If afResist <= 0.0
        Return afTarget
    EndIf
    Float x = Math.pow(afTarget * Math.pow(afResist / ALPHA, BETA), 1.0 / (1.0 + BETA))
    If Coef(x, afResist) >= MAX_COEF
        x = afTarget / MAX_COEF
    EndIf
    Return x
EndFunction

; Урон по формуле и доля здоровья вместе (см. шапку): преобладает больший.
Float Function Combine(Float afFormula, Float afShare)
    If afShare <= 0.0
        Return afFormula
    EndIf
    Return Math.sqrt(afFormula * afFormula + afShare * afShare)
EndFunction

; Физический урон: множитель действует до брони. afPA — множитель силовой брони, движок применяет его
; до брони вместе с нашим, цель он не меняет. afExtra — доля здоровья, урон после брони.
Float Function SolvePhys(Float afDamage, Float afScale, Float afThreat, Float afPre, Float afResist, Float afPA, \
        Float afExtra)
    Float paper = afScale * afDamage * afPre
    Float target = Combine(afThreat * paper * SoftCoef(paper, afResist), afExtra)
    Return InvertArmor(target, afResist) / (afDamage * afPre * afPA)
EndFunction

; Энергоурон: коэффициент брони движок берёт от базового урона, множители ложатся поверх.
Float Function SolveEnergy(Float afDamage, Float afScale, Float afThreat, Float afPre, Float afResist, Float afPA, \
        Float afExtra)
    Float paper = afScale * afDamage * afPre
    Float target = Combine(afThreat * paper * SoftCoef(paper, afResist), afExtra)
    Return target / (afDamage * afPre * afPA * Coef(afDamage, afResist))
EndFunction

; --- яд дутня и кровососа ---------------------------------------------------------------------

; Попадание дутня или кровососа (оружием, не эффектом): новое отравление поверх уже идущих.
; От одного врага — не чаще раза в POISON_DEDUP секунд: так атаковать дутень и кровосос не успевают, а вторым
; событием одного и того же попадания отравление не удваивается.
Function AddPoison(Actor akAttacker)
    Float now = Utility.GetCurrentRealTime()
    If akAttacker == LastPoisonAttacker && now - LastPoisonTime < POISON_DEDUP
        If DebugOn
            Log("poison dup t=" + now + " " + akAttacker.GetActorBase())
            Flush()
        EndIf
        Return
    EndIf
    LastPoisonAttacker = akAttacker
    LastPoisonTime = now
    Float rate = POISON_SHARE * MaxHealth() * ThreatScale() / POISON_DURATION
    Float resist = Player.GetValue(PoisonResist)
    Float coef = PoisonCoef(rate, resist)
    Float post = DifficultyPostMult()
    Float magnitude = rate * coef / post                 ; движок умножит урон эффекта на fDiffMultHPToPC
    Player.SetValue(NSL_PoisonRate, magnitude / POISON_BASE_MAGNITUDE - 1.0)
    Int slot = FreePoisonSlot()
    PoisonSpells[slot].Cast(akAttacker, Player)
    If DebugOn
        Float hp = Player.GetValue(Health)
        Log("poison t=" + now + " " + akAttacker.GetActorBase() + " slot=" + slot + " total=" \
            + (rate * coef * POISON_DURATION) + " perSec=" + magnitude + " post=" + post + " resist=" + resist \
            + " coef=" + coef + " hp=" + hp + "/" + MaxHealth())
        Flush()
        If !DebugPoisonLogging
            DebugPoisonLogging = true
            DebugPoisonStartHP = hp
            DebugPoisonStartTime = now
            StartTimer(1.0, TIMER_POISON_LOG)
        EndIf
    EndIf
EndFunction

; Слот заклинания без идущего отравления, по кругу; если заняты все — самый старый (обновится).
Int Function FreePoisonSlot()
    Int n = PoisonSpells.Length
    Int k = 0
    While k < n
        Int slot = (NextPoisonSlot + k) % n
        If !Player.HasMagicEffect(PoisonEffects[slot])
            NextPoisonSlot = (slot + 1) % n
            Return slot
        EndIf
        k += 1
    EndWhile
    Int oldest = NextPoisonSlot
    NextPoisonSlot = (oldest + 1) % n
    Return oldest
EndFunction

Int Function ActivePoisons()
    Int active = 0
    Int i = 0
    While i < PoisonEffects.Length
        If Player.HasMagicEffect(PoisonEffects[i])
            active += 1
        EndIf
        i += 1
    EndWhile
    Return active
EndFunction

; Доля урона эффекта, проходящая через сопротивление яду (afRate — урон в секунду, как магнитуда эффекта).
Float Function PoisonCoef(Float afRate, Float afResist)
    If afResist <= 0.0 || afRate <= 0.0
        Return 1.0
    EndIf
    Float m = Math.pow(POISON_DAMAGE_FACTOR * afRate / afResist, POISON_EXP)
    Return Math.Min(Math.Max(m, POISON_MIN_COEF), POISON_MAX_COEF)
EndFunction

; Отладка: раз в секунду, пока идёт яд, — сколько здоровья ушло с начала отравления (стоять под ядом без других
; попаданий, тогда это урон яда).
Function LogPoison()
    Int active = ActivePoisons()
    Float hp = Player.GetValue(Health)
    Float t = Utility.GetCurrentRealTime() - DebugPoisonStartTime
    If active > 0 && DebugOn
        Log("poison tick t=" + t + " active=" + active + " hp=" + hp + "/" + MaxHealth() + " lost=" \
            + (DebugPoisonStartHP - hp))
        Flush()
        StartTimer(1.0, TIMER_POISON_LOG)
    Else
        DebugPoisonLogging = false
        Log("poison over t=" + t + " lost=" + (DebugPoisonStartHP - hp) + " hp=" + hp + "/" + MaxHealth())
        Flush()
    EndIf
EndFunction

; --- здоровье врагов --------------------------------------------------------------------------

Function CapEnemyHealth()
    If Scanning
        Return
    EndIf
    Scanning = true
    Int cap = NSL_HealthLevelCap.GetValueInt()
    If NSL_Enabled.GetValue() < 0.5
        cap = 0
    EndIf
    ; По одному ключевому слову: FindAllReferencesWithKeyword со списком FormList находит 0 (проверено в игре),
    ; хотя в документации список разрешён. Актёр с двумя ключевыми словами попадёт дважды — второй раз
    ; CapActor ничего не сделает.
    Int total = 0
    Int k = 0
    Int types = NSL_ActorTypes.GetSize()
    While k < types
        ObjectReference[] found = Player.FindAllReferencesWithKeyword(NSL_ActorTypes.GetAt(k), SCAN_RADIUS)
        total += found.Length
        Int i = 0
        While i < found.Length
            Actor npc = found[i] as Actor
            If npc && npc != Player
                CapActor(npc, cap)
            EndIf
            i += 1
        EndWhile
        k += 1
    EndWhile
    If DebugOn
        LogScan(cap, total, types)
    EndIf
    Scanning = false
EndFunction

; Прибавка здоровья за уровень так, как её считает движок: (int)((L − 1) · fNPCHealthLevelBonus).
Float Function LevelBonus(Int aiLevel)
    Return Math.Floor((aiLevel - 1) * HealthLevelBonus) as Float
EndFunction

Function CapActor(Actor akActor, Int aiCap)
    Int level = akActor.GetLevel()
    Float wanted = 0.0
    If aiCap > 0 && level > aiCap
        wanted = LevelBonus(level) - LevelBonus(aiCap)
    EndIf
    Float applied = akActor.GetValue(NSL_HealthCapApplied)
    If wanted == applied || akActor.IsDead()
        Return
    EndIf
    ; Отключённые и ещё не загруженные (засады, ожидающие спавна) — здоровье у них ещё не рассчитано
    ; (в игре: база 50 при текущем 385), ModValue не держится. Их обработает обход после появления.
    If akActor.IsDisabled() || !akActor.Is3DLoaded()
        Return
    EndIf
    ; Новых — только врагов; у уже обработанных здоровье пересчитывается всегда (смена предела, выключение).
    If applied == 0.0 && (akActor.IsPlayerTeammate() || !akActor.IsHostileToActor(Player))
        If DebugOn && Skipped.Find(akActor) < 0 && Skipped.Length < 100
            Skipped.Add(akActor)
            Log("hpcap skip " + akActor + " " + akActor.GetActorBase() + " lvl=" + level + " hostile=" \
                + akActor.IsHostileToActor(Player) + " teammate=" + akActor.IsPlayerTeammate())
            Flush()
        EndIf
        Return
    EndIf
    Float change = wanted - applied                  ; > 0 — снять здоровье, < 0 — вернуть
    Float before = akActor.GetValue(Health)
    If change > 0.0 && change > before - 1.0
        change = before - 1.0                        ; тяжело раненого не убивать, остаток — в следующий раз
        If change <= 0.0
            Return
        EndIf
    EndIf
    akActor.ModValue(Health, -change)
    akActor.SetValue(NSL_HealthCapApplied, applied + change)
    If DebugOn
        Log("hpcap " + akActor.GetActorBase() + " lvl=" + level + " cap=" + aiCap + " base=" \
            + akActor.GetBaseValue(Health) + " hp " + before + " -> " + akActor.GetValue(Health) + " (" \
            + akActor.GetValuePercentage(Health) + ") removed=" + (applied + change))
        Flush()
    EndIf
EndFunction

; --- отладка: set NSL_Debug to 1 ------------------------------------------------------------

; Настройки обхода — когда они меняются (число найденных — на тот момент, оно само по себе не повод писать).
Function LogScan(Int aiCap, Int aiFound, Int aiTypes)
    String info = "hpcap scan cap=" + aiCap + " bonus=" + HealthLevelBonus + " types=" + aiTypes
    If info != LastScanInfo
        LastScanInfo = info
        Log(info + " found=" + aiFound)
        Flush()
    EndIf
EndFunction

Function UpdateDebug()
    Bool wanted = NSL_Debug.GetValue() >= 0.5
    If wanted && !DebugOn
        DebugOn = true
        LogLines = new String[0]
        Skipped = new Actor[0]
        LastScanInfo = ""
        LastHealth = Player.GetValue(Health)
        Log("debug on")
        LogState()
    ElseIf !wanted && DebugOn
        DebugOn = false
        Log("debug off")
        Flush()
    EndIf
EndFunction

Function LogState()
    Log("state level=" + LastLevel + " DR=" + LastDR + " ER=" + LastER + " threat=" + LastThreat \
        + " enabled=" + LastEnabled + " pre=" + LastPre + " PA=" + LastInPA + " PADamageMult=" + LastPA \
        + " K=" + KFor(LastLevel) + " maxHP=" + LastMaxHP + " post=" + LastPost)
    Int i = 0
    String line = "bands"
    While i < BandAV.Length
        line += " " + i + ":" + (1.0 + Player.GetValue(BandAV[i]))
        If i % 12 == 11
            Log(line)
            line = "bands"
        EndIf
        i += 1
    EndWhile
    Log(line)
    Flush()
EndFunction

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, \
        bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string asMaterialName)
    RegisterForHitEvent(Player)                      ; сразу: событие одноразовое, следующее попадание не потерять
    Actor attacker = akAggressor as Actor
    If attacker && (akSource as Weapon) && NSL_Enabled.GetValue() >= 0.5
        Race r = attacker.GetRace()
        If r == BloatflyRace || r == BloodbugRace
            AddPoison(attacker)
        EndIf
    EndIf
    If !DebugOn
        Return
    EndIf
    Float current = Player.GetValue(Health)
    String who = "none"
    If attacker
        who = attacker.GetActorBase() + " lvl=" + attacker.GetLevel() + " unarmed=" + attacker.GetValue(UnarmedDamage)
    EndIf
    Log("hit t=" + Utility.GetCurrentRealTime() + " " + who + " src=" + akSource + " proj=" + akProjectile + " dmg=" + (LastHealth - current) \
        + " DR=" + Player.GetValue(DamageResist) + " ER=" + Player.GetValue(EnergyResist) \
        + " power=" + abPowerAttack + " bash=" + abBashAttack + " blocked=" + abHitBlocked + " hp=" + current + "/" \
        + MaxHealth() + " poisons=" + ActivePoisons())
    LastHealth = current
    Flush()
EndEvent

Function Log(String asLine)
    LogLines.Add(asLine)
    If LogLines.Length > MAX_LOG_LINES
        LogLines.Remove(0)
    EndIf
EndFunction

Function Flush()
    GardenOfEden3.WriteLinesToFile(LOG_FILE, LOG_PATH, LogLines, true)
EndFunction
