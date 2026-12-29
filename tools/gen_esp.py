"""
Генератор `NoSafeLevel.esp` (ESL, единственный мастер — Fallout4.esm) по data/bands.json.

    QUST  NSL_Quest          — Start Game Enabled, скрипт NSL:Main: считает множители полос
    GLOB  NSL_ThreatLevel    — «Уровень угрозы» 1..10 (MCM, sourceType GlobalValue)
    GLOB  NSL_Enabled        — 0 = мод выключен (все множители 1), для калибровки и перед удалением
    GLOB  NSL_Debug          — 1 = писать попадания по игроку в Data\\NoSafeLevel\\NoSafeLevel.log
    GLOB  NSL_HealthLevelCap — после какого уровня убрать врагам прибавку здоровья за уровень, 0..100
                               (MCM), 0 = выключено
    AVIF  NSL_HealthCapApplied — на враге: сколько здоровья снято (чтобы вернуть при смене настройки)
    FLST  NSL_ActorTypes     — ключевые слова ActorType*, по которым NSL:Main ищет врагов вокруг
    PERK  NSL_Perk           — по записи на полосу: EP 36 «Multiply 1 + Actor Value Mult» на своё AV;
                               у смешанных полос ещё EP 94 с EPIsDamageType(dtEnergy); запасные
                               записи срабатывают только на оружие не из Fallout4.esm
    AVIF  NSL_B*             — по AV на запись перка (Variable, по умолчанию 0 = без изменений)

Что работает в условиях — проверено тестом (PLAN.md, «Результаты теста»): GetIsID и HasKeyword на
вкладке оружия атакующего; GetActorValue и IsWeaponInList на вкладке атакующего. IsWeaponInList
не использовать: вешает игру в бою (PLAN.md, «Зависание в бою»).

    python tools/bands.py && python tools/gen_esp.py
"""

import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bands import STRENGTH_SPLIT  # noqa: E402
from esp_writer import (PROP_ARRAY_FLOAT, PROP_ARRAY_INT, PROP_ARRAY_OBJECT, PROP_ARRAY_STRING,  # noqa: E402
                        PROP_OBJECT, TES4_LIGHT, Record, Script, build_plugin, vmad, zstring)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_NAME = 'NoSafeLevel.esp'
SCRIPT_MAIN = 'NSL:Main'

# --- Fallout4.esm ---------------------------------------------------------------
PLAYER_BASE = 0x7
AV_HEALTH = 0x2D4
AV_DAMAGE_RESIST = 0x2E3
AV_ENERGY_RESIST = 0x2EB
AV_UNARMED_DAMAGE = 0x2DF
AV_STRENGTH = 0x2C2
RACE_SUPER_MUTANT = 0x01A009
AV_POISON_RESIST = 0x2E4
RACE_BLOATFLY = 0x029463                        # их яд скрипт усиливает (NSL:Main, «Яд»)
RACE_BLOODBUG = 0x02456D
KW_DAMAGE_TYPE_POISON = 0x04B25B
AV_RAD_RESIST = 0x2EA                           # RadResistExposure
AV_PA_RAD_MULT = 0x203A3A                       # PARadResistMult: 1 − 0.14 за каждую целую часть силовой брони
# Только у эффекта DamageRadiationGammaGun: гамма-пушка, радиевый карабин, легендарное «облучённое» оружие. Радиация воды,
# бурь, мест и еды — другие эффекты, их запись перка не касается.
KW_GAMMA_GUN = 0x2466E5
EQUP_EITHER_HAND = 0x013F44
HATCHLING_PERK = 0x16962E                       # crMirelurkSpawnDamage50, переопределяется
# DATA ванильного crPoisonEffect (0x1FE6A2): ValueMod Health, Hostile|Detrimental|FX Persist|No Death Dispel,
# сопротивление PoisonResist, ядовитый hit shader. Своя копия — без сопротивления (его считает скрипт),
# с No Hit Event и доставкой Target Actor (Spell.Cast из скрипта).
CR_POISON_DATA = bytes.fromhex(
    '05100010000000000000000000000000e402000000000000000000000000000023f1060000000000000000000000000000000000'
    '00000000000000000000000000000000d40200000000000000000000010000000100000000000000000000000000000000000000'
    '00000000000000000000803f000000000000000000000000000000000000000000000000010000000000000000000000')
assert len(CR_POISON_DATA) == 152
MGEF_NO_HIT_EVENT = 0x10
DELIVERY_TARGET_ACTOR = 3
CAST_FIRE_AND_FORGET = 1
SPIT_MANUAL_COST, SPIT_IGNORE_RESISTANCE, SPIT_NO_ABSORB = 0x1, 0x100000, 0x200000
AV_HC_INCOMING = 0x84A
AV_PA_DAMAGE_MULT = 0x1C87D2                    # PADamageMult: ванильный PowerArmorPerk множит на него урон
GLOB_HC_SCALE_DAMAGE = 0x84C
DT_ENERGY = 0x60A81
# Ключевые слова рас, покрывающие всех актёров игры и DLC, кроме двух рас Far Harbor (их ключевое слово
# скрипт добавляет в список сам, если DLCCoast.esm установлен).
ACTOR_TYPE_KEYWORDS = {
    'ActorTypeNPC': 0x013794, 'ActorTypeCreature': 0x013795, 'ActorTypeAnimal': 0x013798,
    'ActorTypeRobot': 0x02CB73, 'ActorTypeTurret': 0x0B2BF3, 'ActorTypeSuperMutant': 0x06D7B6,
    'ActorTypeSuperMutantBehemoth': 0x14F6A5, 'ActorTypeSynth': 0x10C3CE,
}
KEYWORDS = {
    'WeaponTypeUnarmed': 0x05240E, 'WeaponTypeExplosive': 0x04C922, 'WeaponTypeGrenade': 0x10C415,
    'WeaponTypeMine': 0x10C414, 'WeaponTypeThrown': 0x04A0A6, 'WeaponTypeMelee1H': 0x04A0A4,
    'WeaponTypeMelee2H': 0x04A0A5, 'WeaponTypeHandToHand': 0x226453, 'WeaponTypeHeavyGun': 0x04A0A3,
    'WeaponTypeBallistic': 0x092A86, 'WeaponTypeAutomatic': 0x04A0A2, 'WeaponTypeShotgun': 0x226454,
    'WeaponTypeLaser': 0x092A84, 'WeaponTypePlasma': 0x092A85, 'WeaponTypeAlienBlaster': 0x16968B,
    'WeaponTypeGammaGun': 0x225762, 'WeaponTypeMissileLauncher': 0x22575B, 'WeaponTypeFatman': 0x22575C,
    'WeaponTypeMolotov': 0x21A29F,
}

# --- точки, функции, условия (wbDefinitionsFO4.pas; вкладки EP 36: 0 владелец, 1 атакующий, 2 оружие) --
EP_INCOMING_WEAPON = 36
EP_TYPED_INCOMING = 94
EP_INCOMING_SPELL_MAGNITUDE = 41                # вкладки: 0 владелец, 1 заклинание (как PowerArmorRadResistPerk)
TABS = {EP_INCOMING_WEAPON: 3, EP_TYPED_INCOMING: 4, EP_INCOMING_SPELL_MAGNITUDE: 2}
FN_MUL_1_PLUS_AV_MULT = 14
EPFT_AVIF = 8
CF_GET_AV, CF_GET_IS_ID, CF_IS_WEAPON_IN_LIST = 14, 72, 398
CF_HAS_KEYWORD, CF_EP_IS_DAMAGE_TYPE = 560, 736
CF_EP_MAGIC_SPELL_HAS_KEYWORD = 693
CF_GET_GLOBAL_VALUE = 74
# Читает флаги данных атаки, замков не берёт (дизасм 1.10.163: Actor::IsPowerAttacking -> AIProcess::GetAttackData),
# поэтому на вкладке атакующего безопасно (ср. «Зависание в бою» в PLAN.md).
CF_IS_POWER_ATTACKING = 673
CF_IS_MELEE_ATTACKING = 795
CF_GET_IS_RACE = 69                             # сравнивает указатель расы, замков не берёт (дизасм)
FN_MULTIPLY_VALUE = 3
EPFT_FLOAT = 1
# Силовой удар движок умножает до брони: люди, супермутанты, синты ×1.5, коготь смерти, собаки рейдеров, враги в
# силовой броне ×2 (RACE ATKD). После брони это ×1.74 и ×2.58 — вместе с долей здоровья смерть с одного удара.
# С этим множителем остаётся ×1.07 и ×1.58. У гулей, болотников, яо-гаев силовые удары без множителя — их не трогаем.
POWER_ATTACK_MULT = 0.7
OP_EQ, OP_NE, OP_GE, OP_LT = 0, 1, 3, 4
FLAG_OR = 0x01

# Виды записей для скрипта (NSL:Main, BandKind).
KIND_PHYS, KIND_ENERGY, KIND_MIXED, KIND_MIXED_ENERGY = 0, 1, 2, 3

# K(L) — PLAN.md, «Формула одного попадания по игроку».
K_LEVELS = [4.0, 15.0, 30.0, 50.0, 80.0]
K_VALUES = [0.89, 1.08, 1.20, 1.38, 1.76]

# --- свои FormID (ESL: 0x800..0xFFF) --------------------------------------------
BASE = 0x01000000
FID_QUEST = BASE | 0x800
FID_THREAT = BASE | 0x801
FID_ENABLED = BASE | 0x802
FID_DEBUG = BASE | 0x803
FID_PERK = BASE | 0x804
FID_KNOWN = BASE | 0x805                             # был FLST NSL_KnownWeapons (до 1.0.1), не занимать
FID_HEALTH_CAP = BASE | 0x806
FID_HEALTH_APPLIED = BASE | 0x807
FID_ACTOR_TYPES = BASE | 0x808
FID_AV_FIRST = 0x810
# Яд дутня и кровососа (после полос: их AVIF идут с 0x810 подряд).
FID_POISON_KEYWORD = BASE | 0x900
FID_POISON_RATE = BASE | 0x901                       # AV: сила яда, HP/с минус 1 (EP 41, «Multiply 1 + AV Mult»)
FID_RETIRED = (0x902, 0x903)                         # были GLOB-переключатели MCM в 1.3.0, не занимать
FID_POISON_MGEF_FIRST = 0x910
FID_POISON_SPEL_FIRST = 0x920
FID_RAD_BOOST = BASE | 0x930                         # AV: во сколько раз усилена радиация оружия, минус 1 (EP 41)
POISON_SLOTS = 8                                     # одновременных отравлений: копии, чтобы складывались
NEXT_OBJECT_ID = 0x931


def ctda(func, comp, param1=0, op=OP_EQ, flags=0):
    """CTDA 32 байта: (оператор<<5 | флаги), сравнение, функция, параметр; run on = subject."""
    return struct.pack('<B3sfHHIIHHIi', (op << 5) | flags, b'\x00' * 3, float(comp), func, 0, param1,
                       0, 0, 0, 0, -1)


def or_chain(func, params, comp=1.0):
    """(func(p1) == comp) OR (func(p2) == comp) OR ... — флаг OR у всех, кроме последнего."""
    return [ctda(func, comp, p, OP_EQ, FLAG_OR if i < len(params) - 1 else 0) for i, p in enumerate(params)]


def not_player():
    return ctda(CF_GET_IS_ID, 0.0, PLAYER_BASE)


def strength_conditions(who):
    """Чей удар холодным оружием движок усиливает: bands.STRENGTH_MULT."""
    if who == 'strong':
        return [ctda(CF_GET_AV, STRENGTH_SPLIT, AV_STRENGTH, OP_GE, FLAG_OR),
                ctda(CF_GET_IS_RACE, 1.0, RACE_SUPER_MUTANT)]
    if who == 'weak':
        return [ctda(CF_GET_AV, STRENGTH_SPLIT, AV_STRENGTH, OP_LT), ctda(CF_GET_IS_RACE, 0.0, RACE_SUPER_MUTANT)]
    return []


def glob(fid, edid, value):
    r = Record(b'GLOB', fid, edid)
    r.add(b'FLTV', struct.pack('<f', value))
    return r


def avif(fid, edid, desc):
    r = Record(b'AVIF', fid, edid)
    r.add(b'DESC', zstring(desc))
    r.add(b'NAM0', struct.pack('<f', 0.0))
    r.add(b'AVFL', struct.pack('<I', 0x2000))      # как у HC_IncomingDamageMult
    r.add(b'NAM1', struct.pack('<I', 8))           # Variable
    return r


def add_entry(perk, entry_id, ep, av_fid, tabs):
    """tabs — {вкладка: [CTDA, ...]}."""
    perk.add(b'PRKE', struct.pack('<BBB', 2, 0, 50))
    perk.add(b'DATA', struct.pack('<BBB', ep, FN_MUL_1_PLUS_AV_MULT, TABS[ep]))
    for tab in sorted(tabs):
        if not tabs[tab]:
            continue
        perk.add(b'PRKC', struct.pack('<B', tab))
        for c in tabs[tab]:
            perk.add(b'CTDA', c)
    perk.add(b'EPFT', struct.pack('<B', EPFT_AVIF))
    perk.add(b'EPFB', struct.pack('<H', entry_id))
    perk.add(b'EPFD', struct.pack('<If', av_fid, 1.0))
    perk.add(b'PRKF', b'')


def add_constant_entry(perk, entry_id, ep, value, tabs):
    """Запись «Multiply Value» с постоянным множителем."""
    perk.add(b'PRKE', struct.pack('<BBB', 2, 0, 50))
    perk.add(b'DATA', struct.pack('<BBB', ep, FN_MULTIPLY_VALUE, TABS[ep]))
    for tab in sorted(tabs):
        perk.add(b'PRKC', struct.pack('<B', tab))
        for c in tabs[tab]:
            perk.add(b'CTDA', c)
    perk.add(b'EPFT', struct.pack('<B', EPFT_FLOAT))
    perk.add(b'EPFB', struct.pack('<H', entry_id))
    perk.add(b'EPFD', struct.pack('<f', value))
    perk.add(b'PRKF', b'')


def poison_records():
    """Ключевое слово, 8 эффектов-копий crPoisonEffect и 8 заклинаний: каждое отравление — свой слот, иначе
    повторное заклинание того же врага обновило бы прежнее вместо того, чтобы сложиться."""
    kw = Record(b'KYWD', FID_POISON_KEYWORD, 'NSL_PoisonKeyword')
    kw.add(b'CNAM', struct.pack('<I', 0x00FFFFFF))
    kw.add(b'TNAM', struct.pack('<I', 0))
    mgefs, spells = [], []
    for i in range(POISON_SLOTS):
        data = bytearray(CR_POISON_DATA)
        flags = struct.unpack_from('<I', data, 0)[0] | MGEF_NO_HIT_EVENT
        struct.pack_into('<I', data, 0, flags)
        struct.pack_into('<I', data, 16, 0)                          # сопротивление — нет
        struct.pack_into('<I', data, 84, DELIVERY_TARGET_ACTOR)
        m = Record(b'MGEF', BASE | (FID_POISON_MGEF_FIRST + i), 'NSL_PoisonEffect%d' % (i + 1))
        m.add(b'FULL', zstring('Poison'))
        m.add(b'KSIZ', struct.pack('<I', 2))
        m.add(b'KWDA', struct.pack('<II', KW_DAMAGE_TYPE_POISON, FID_POISON_KEYWORD))
        m.add(b'DATA', bytes(data))
        m.add(b'SNDD', b'')
        m.add(b'DNAM', zstring(''))
        mgefs.append(m)
        s = Record(b'SPEL', BASE | (FID_POISON_SPEL_FIRST + i), 'NSL_PoisonSpell%d' % (i + 1))
        s.add(b'OBND', b'\x00' * 12)
        s.add(b'FULL', zstring('Poison'))
        s.add(b'KSIZ', struct.pack('<I', 1))
        s.add(b'KWDA', struct.pack('<I', FID_POISON_KEYWORD))
        s.add(b'ETYP', struct.pack('<I', EQUP_EITHER_HAND))
        s.add(b'DESC', zstring(''))
        s.add(b'SPIT', struct.pack('<IIIfIIffI', 0, SPIT_MANUAL_COST | SPIT_IGNORE_RESISTANCE | SPIT_NO_ABSORB, 0,
                                   0.0, CAST_FIRE_AND_FORGET, DELIVERY_TARGET_ACTOR, 0.0, 0.0, 0))
        s.add(b'EFID', struct.pack('<I', m.form_id))
        s.add(b'EFIT', struct.pack('<fII', 1.0, 0, 5))                # 1 HP/с × 5 с; силу задаёт перк
        spells.append(s)
    return kw, mgefs, spells


def hatchling_perk_override():
    """Переопределение ванильного crMirelurkSpawnDamage50 (EP 35 Mod Weapon Attack Damage, Multiply Value 5.0) —
    перк детёнышей болотника и прочих NPC кладки, сделанных на RadRoachRace. Их укус — UnarmedRadRoach, по нему
    они попадают в полосу таракана, и её множитель, рассчитанный на урон 2, ложился на ×5 (в силовой броне
    ~половина здоровья за укус). Теперь ×5 действует, только если цель не игрок или мод выключен:
    по игроку детёныш бьёт как таракан. Вкладка 2 у EP 35 — цель (ваниль ставит там GetIsID(Player))."""
    r = Record(b'PERK', HATCHLING_PERK, 'crMirelurkSpawnDamage50')
    r.add(b'DESC', zstring(''))
    r.add(b'DATA', bytes([0, 0, 1, 0, 0]))
    r.add(b'PRKE', struct.pack('<BBB', 2, 0, 0))
    r.add(b'DATA', struct.pack('<BBB', 35, FN_MULTIPLY_VALUE, 3))
    r.add(b'PRKC', struct.pack('<B', 2))
    r.add(b'CTDA', ctda(CF_GET_IS_ID, 0.0, PLAYER_BASE, OP_EQ, FLAG_OR))
    r.add(b'CTDA', ctda(CF_GET_GLOBAL_VALUE, 0.0, FID_ENABLED))
    r.add(b'EPFT', struct.pack('<B', 1))
    r.add(b'EPFB', struct.pack('<H', 0))
    r.add(b'EPFD', struct.pack('<f', 5.0))
    r.add(b'PRKF', b'')
    return r


def fallback_conditions(groups):
    out = []
    for group in groups:
        positive = [k for k in group if not k.startswith('!')]
        negative = [k[1:] for k in group if k.startswith('!')]
        out += or_chain(CF_HAS_KEYWORD, [KEYWORDS[k] for k in positive])
        out += [ctda(CF_HAS_KEYWORD, 0.0, KEYWORDS[k]) for k in negative]
    return out


def build(data):
    perk = Record(b'PERK', FID_PERK, 'NSL_Perk')
    perk.add(b'FULL', zstring('No Safe Level'))
    perk.add(b'DESC', zstring(''))
    perk.add(b'DATA', bytes([0, 0, 1, 0, 1]))       # не играбельный, скрытый
    avifs, table = [], []
    next_av = FID_AV_FIRST

    def new_av(edid, desc):
        nonlocal next_av
        fid = BASE | next_av
        next_av += 1
        avifs.append(avif(fid, edid, desc))
        return fid

    for i, b in enumerate(data['bands']):
        edid = 'NSL_B%02d_%s' % (i, b['name'].replace('.', '_'))
        av = new_av(edid, 'No Safe Level: damage band %s' % b['name'])
        attacker = [not_player()]
        if b['kind'] == 'weapon':
            weapon = or_chain(CF_GET_IS_ID, b['weapons'])
        elif b['kind'] == 'creature':
            attacker += [ctda(CF_GET_AV, b['lo'], AV_UNARMED_DAMAGE, OP_GE),
                         ctda(CF_GET_AV, b['hi'], AV_UNARMED_DAMAGE, OP_LT)]
            weapon = or_chain(CF_GET_IS_ID, b['weapons'])
        elif b['kind'] == 'unarmed':
            attacker += [ctda(CF_GET_AV, b['lo'], AV_UNARMED_DAMAGE, OP_GE),
                         ctda(CF_GET_AV, b['hi'], AV_UNARMED_DAMAGE, OP_LT)]
            weapon = [ctda(CF_HAS_KEYWORD, 1.0, KEYWORDS['WeaponTypeUnarmed'])]
            weapon += [ctda(CF_GET_IS_ID, 0.0, w) for w in data['unarmed_known']]
        else:
            # «Не оружие Fallout4.esm» — цепочкой GetIsID(w) == 0 на вкладке оружия, а не IsWeaponInList на
            # вкладке атакующего: тот берёт замок экипировки атакующего под глобальным замком перков, а ИИ боя
            # (Actor::CalculateDamagePerSecond) берёт их в обратном порядке — взаимная блокировка, игра висит.
            if b['melee_attack']:
                attacker.append(ctda(CF_IS_MELEE_ATTACKING, 1.0))
            weapon = fallback_conditions(b['keywords'])
            weapon += [ctda(CF_HAS_KEYWORD, 0.0, KEYWORDS[k]) for k in data['fallback_exclude']]
            weapon += [ctda(CF_GET_IS_ID, 0.0, w) for w in data['known']]
        attacker += strength_conditions(b.get('strength'))
        kind = {'phys': KIND_PHYS, 'energy': KIND_ENERGY, 'mixed': KIND_MIXED}[b['dtype']]
        entry_id = len(table)
        add_entry(perk, entry_id, EP_INCOMING_WEAPON, av, {1: attacker, 2: weapon})
        table.append((av, kind, b))
        if b['dtype'] == 'mixed':
            av_en = new_av(edid + '_En', 'No Safe Level: energy part of %s' % b['name'])
            add_entry(perk, len(table), EP_TYPED_INCOMING, av_en,
                      {1: attacker, 2: weapon, 3: [ctda(CF_EP_IS_DAMAGE_TYPE, 1.0, DT_ENERGY)]})
            table.append((av_en, KIND_MIXED_ENERGY, b))

    weapon = or_chain(CF_HAS_KEYWORD, [KEYWORDS[k] for k in ('WeaponTypeMelee1H', 'WeaponTypeMelee2H',
                                                            'WeaponTypeHandToHand')])
    weapon[-1] = ctda(CF_HAS_KEYWORD, 1.0, KEYWORDS['WeaponTypeHandToHand'], OP_EQ, FLAG_OR)
    weapon += or_chain(CF_GET_IS_ID, data['power_attack_weapons'])
    add_constant_entry(perk, len(table), EP_INCOMING_WEAPON, POWER_ATTACK_MULT, {
        1: [not_player(), ctda(CF_IS_POWER_ATTACKING, 1.0), ctda(CF_GET_GLOBAL_VALUE, 1.0, FID_ENABLED)], 2: weapon})

    # Яд: сила своих эффектов яда = 1 HP/с × (1 + NSL_PoisonRate), значение выставляет скрипт перед Cast.
    kw, mgefs, spells = poison_records()
    add_entry(perk, len(table) + 1, EP_INCOMING_SPELL_MAGNITUDE, FID_POISON_RATE,
              {1: [ctda(CF_EP_MAGIC_SPELL_HAS_KEYWORD, 1.0, FID_POISON_KEYWORD)]})
    # Радиация оружия: зачарование с эффектом DamageRadiationGammaGun, перк на урон оружия его не видит.
    add_entry(perk, len(table) + 2, EP_INCOMING_SPELL_MAGNITUDE, FID_RAD_BOOST,
              {1: [ctda(CF_EP_MAGIC_SPELL_HAS_KEYWORD, 1.0, KW_GAMMA_GUN)]})

    quest = Record(b'QUST', FID_QUEST, 'NSL_Quest')
    s = Script(SCRIPT_MAIN)
    for name, fid in [('NSL_Perk', FID_PERK), ('Health', AV_HEALTH), ('DamageResist', AV_DAMAGE_RESIST),
                      ('EnergyResist', AV_ENERGY_RESIST), ('UnarmedDamage', AV_UNARMED_DAMAGE),
                      ('HC_IncomingDamageMult', AV_HC_INCOMING), ('PADamageMult', AV_PA_DAMAGE_MULT),
                      ('HC_Rule_ScaleDamage', GLOB_HC_SCALE_DAMAGE),
                      ('NSL_ThreatLevel', FID_THREAT), ('NSL_Enabled', FID_ENABLED), ('NSL_Debug', FID_DEBUG),
                      ('NSL_HealthLevelCap', FID_HEALTH_CAP), ('NSL_HealthCapApplied', FID_HEALTH_APPLIED),
                      ('NSL_ActorTypes', FID_ACTOR_TYPES), ('PoisonResist', AV_POISON_RESIST),
                      ('BloatflyRace', RACE_BLOATFLY), ('BloodbugRace', RACE_BLOODBUG),
                      ('NSL_PoisonRate', FID_POISON_RATE), ('RadResistExposure', AV_RAD_RESIST),
                      ('PARadResistMult', AV_PA_RAD_MULT), ('NSL_RadBoost', FID_RAD_BOOST)]:
        s.prop(name, PROP_OBJECT, fid)
    s.prop('PoisonSpells', PROP_ARRAY_OBJECT, [r.form_id for r in spells])
    s.prop('PoisonEffects', PROP_ARRAY_OBJECT, [r.form_id for r in mgefs])
    s.prop('BandAV', PROP_ARRAY_OBJECT, [t[0] for t in table])
    s.prop('BandKind', PROP_ARRAY_INT, [t[1] for t in table])
    s.prop('BandPhys', PROP_ARRAY_FLOAT, [t[2]['phys'] for t in table])
    s.prop('BandEnergy', PROP_ARRAY_FLOAT, [t[2]['energy'] for t in table])
    s.prop('BandFloorCoef', PROP_ARRAY_FLOAT, [t[2]['floor_coef'] for t in table])
    s.prop('BandKWeight', PROP_ARRAY_FLOAT, [t[2]['k_weight'] for t in table])
    s.prop('BandExtraHP', PROP_ARRAY_FLOAT, [t[2].get('extra_hp', 0.0) for t in table])
    s.prop('BandName', PROP_ARRAY_STRING, [t[2]['name'] + ('_en' if t[1] == KIND_MIXED_ENERGY else '')
                                           for t in table])
    s.prop('KLevel', PROP_ARRAY_FLOAT, K_LEVELS)
    s.prop('KValue', PROP_ARRAY_FLOAT, K_VALUES)
    quest.add(b'VMAD', vmad([s]))
    quest.add(b'FULL', zstring('No Safe Level'))
    quest.add(b'DNAM', struct.pack('<HBBII', 0x0111, 0, 0x5E, 0, 0))   # Start Game Enabled | Run Once
    quest.add(b'NEXT', b'')
    quest.add(b'ANAM', struct.pack('<I', 0))

    globs = [glob(FID_THREAT, 'NSL_ThreatLevel', 5.0), glob(FID_ENABLED, 'NSL_Enabled', 1.0),
             glob(FID_DEBUG, 'NSL_Debug', 0.0), glob(FID_HEALTH_CAP, 'NSL_HealthLevelCap', 50.0)]
    avifs.append(avif(FID_HEALTH_APPLIED, 'NSL_HealthCapApplied',
                      'No Safe Level: health removed from this enemy by the level cap'))
    avifs.append(avif(FID_POISON_RATE, 'NSL_PoisonRate',
                      'No Safe Level: bloatfly/bloodbug poison strength (HP per second minus 1)'))
    avifs.append(avif(FID_RAD_BOOST, 'NSL_RadBoost', 'No Safe Level: weapon radiation multiplier minus 1'))
    actor_types = Record(b'FLST', FID_ACTOR_TYPES, 'NSL_ActorTypes')
    for fid in ACTOR_TYPE_KEYWORDS.values():
        actor_types.add(b'LNAM', struct.pack('<I', fid))
    groups = [(b'GLOB', globs), (b'KYWD', [kw]), (b'AVIF', avifs), (b'FLST', [actor_types]), (b'MGEF', mgefs),
              (b'SPEL', spells), (b'PERK', [perk, hatchling_perk_override()]), (b'QUST', [quest])]
    return groups, next_av, table


def check(path, n_entries, n_avifs, next_av_end):
    from esm import Plugin
    plugin = Plugin(path)
    assert plugin.masters == ['Fallout4.esm'], 'мастера: %r' % (plugin.masters,)
    sigs = (b'GLOB', b'KYWD', b'AVIF', b'FLST', b'MGEF', b'SPEL', b'PERK', b'QUST')
    counts = {sig.decode(): sum(1 for _ in plugin.records(sig)) for sig in sigs}
    assert counts == {'GLOB': 4, 'KYWD': 1, 'AVIF': n_avifs, 'FLST': 1, 'MGEF': POISON_SLOTS,
                      'SPEL': POISON_SLOTS, 'PERK': 2, 'QUST': 1}, counts
    ids = [r.local_id for sig in sigs for r in plugin.records(sig) if r.form_id >> 24 == 1]   # свои, без переопределений
    assert max(ids) < NEXT_OBJECT_ID, 'FormID за NEXT_OBJECT_ID'
    assert next_av_end <= FID_POISON_KEYWORD & 0xFFF, 'AVIF полос налезли на FormID яда'
    assert FID_KNOWN & 0xFFFFFF not in ids, 'FormID 0x805 занят снова (был FLST до 1.0.1)'
    assert not set(FID_RETIRED) & set(ids), 'FormID 0x902/0x903 заняты снова (были GLOB в 1.3.0)'
    assert len(ids) == len(set(ids)), 'повторяющиеся FormID'
    perk = next(r for r in plugin.records(b'PERK') if r.form_id == FID_PERK)
    n = sum(1 for tag, _ in perk.subrecords() if tag == b'PRKE')
    assert n == n_entries, 'записей в перке: %d' % n
    funcs = {struct.unpack_from('<H', data, 8)[0] for tag, data in perk.subrecords() if tag == b'CTDA'}
    assert CF_IS_WEAPON_IN_LIST not in funcs, 'IsWeaponInList в условиях перка — взаимная блокировка в бою'
    print('  проверка: мастер один, записи %s, записей в перке %d' % (counts, n))


def main():
    with open(os.path.join(ROOT, 'data', 'bands.json'), encoding='utf-8') as f:
        data = json.load(f)
    groups, next_av, table = build(data)
    assert next_av <= 0xFFF, 'FormID вышли за диапазон ESL'
    out_path = os.path.join(ROOT, 'build', PLUGIN_NAME)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    blob = build_plugin(['Fallout4.esm'], groups, NEXT_OBJECT_ID, flags=TES4_LIGHT)
    with open(out_path, 'wb') as f:
        f.write(blob)
    print('%s: %d байт, записей перка %d' % (out_path, len(blob), len(table)))
    # + силовой удар, яд, радиация; + NSL_HealthCapApplied, NSL_PoisonRate, NSL_RadBoost
    check(out_path, len(table) + 3, len(table) + 3, next_av)


if __name__ == '__main__':
    main()
