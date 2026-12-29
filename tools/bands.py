"""
Полосы урона No Safe Level: группы атак с близким уроном, одним типом урона и одним типом атаки.
Перк получает по записи на полосу, скрипт считает для каждой свой множитель (PLAN.md, «Реализация»).

Четыре вида полос:
  weapon   — оружие Fallout4.esm, условие GetIsID (цепочка через OR) на вкладке оружия атакующего;
  creature — безоружные атаки существ Fallout4.esm: GetIsID оружия расы + диапазон UnarmedDamage атакующего.
             Калибровка показала, что урон такой атаки = урон оружия + UnarmedDamage (светящийся таракан:
             2 + 2), а UnarmedDamage у вариантов одного существа разный (гули 0..90, болотники 25..150),
             поэтому одной полосы на оружие мало; близкие варианты объединены (AV_MERGE);
  unarmed  — атаки существ DLC и модов: их оружия в Fallout4.esm нет, поэтому только диапазон UnarmedDamage;
  fallback — оружие DLC и модов (нет в NSL_KnownWeapons), категории по ключевым словам Fallout4.esm.

Без изменений (ваниль) остаются: взрывчатка и всё, чей урон идёт через взрыв снаряда (множитель
перка лёг бы и на взрыв, а взрывы движок усиливает сверхлинейно), огнемёты роботов и ловушек
(урон 1 у оружия, настоящий — от заклинания), служебные и тестовые «оружия».

    python tools/bands.py        -> data/bands.json + сводка
"""

import json
import math
import os
import re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPLOSIVE_KW = {'WeaponTypeExplosive', 'WeaponTypeGrenade', 'WeaponTypeMine', 'WeaponTypeThrown',
                'WeaponTypeMissileLauncher', 'WeaponTypeFatman', 'WeaponTypeMolotov'}
MELEE_KW = {'WeaponTypeMelee1H', 'WeaponTypeMelee2H', 'WeaponTypeHandToHand', 'WeaponTypeUnarmed'}
FLAMER_KW = {'WeaponTypeFlamer', 'WeaponTypeCryolater'}
SKIP_EDID = re.compile(r'(?i)^(test|aaa_|dummy|tutorial|vrworkshop)|dummy|_fake$|flamethrower|trap|suiciderbomb')
# Дальние атаки существ, которые не помечены WeaponTypeUnarmed, но по сути — атака существа.
CREATURE_RANGED = {'WeapBloatfly', 'WeapMirelurkQueenLeft', 'WeapMirelurkQueenRight', 'WeapMirelurkKing'}
# Урон попадания, измеренный в игре, когда он не совпадает с записью оружия. Дутень: у WeapBloatfly урон 1,
# но выстрел дутня 75-го уровня бьёт на ~27, 9-го — на ~17 (2026-10-06: множитель полосы выставлялся из
# консоли, ×1/×4/×13 дают 30/27/26; откуда урон и его рост с уровнем, не найдено). При уроне 1 множитель
# полосы тянул выстрел к «полу» с ошибкой в разы — дутень убивал с одного выстрела.
# Робоглаз: в записи 10, по замеру (4.2% здоровья вместо расчётных 16%) — около 4; взято 5 с запасом.
MEASURED_HIT = {'WeapBloatfly': 27.0, 'WeapEyebot': 5.0}
# Доля здоровья: к удару добавляется доля максимального здоровья игрока, броня её не гасит. Сначала так били только
# гули (2026-10-12, 0.20 у слабейшего варианта .. 0.50 у сильнейшего) — и только они были опасны. Прогон всех врагов
# (tools/enemy_test.py, 2026-12-29, ур. 117, силовая броня) показал, что остальные лежат на «полу»: ~5% здоровья за
# удар что у рейдера с кувалдой, что у бегемота. Теперь доля есть у всех, кто бьёт вблизи.
# Числа подобраны по этому прогону: удар и темп атак -> за сколько враг убивает стоящего игрока. Кто и так убивал за
# 2–4 с (королева и охотники болотников, бегемот с гидрантом, клинки штурмотрона), долю не получает.
# Существа: линейно по урону атаки D между опорными точками.
NATURAL_SHARE = [(0.0, 0.11), (5.0, 0.15), (15.0, 0.20), (50.0, 0.32), (105.0, 0.44), (200.0, 0.44)]
# Существа DLC и модов: их различает только UnarmedDamage, а он у мелочи из Nuka-World завышен (рад-крыса до 200,
# рой до 250, у когтя смерти — 175), поэтому доля сильных ниже. Средние тоже ниже, чем у существ Fallout4.esm: у
# удильщика, хлебалы и пещерного сверчка есть ещё урон самого оружия (30–40), полоса его не видит, и бьют они в
# 1.5–2 раза больнее расчёта (замер: 47–55% вместо 27–34%).
GENERIC_SHARE = [(0.0, 0.11), (5.0, 0.13), (15.0, 0.17), (33.0, 0.185), (60.0, 0.215), (80.0, 0.23), (110.0, 0.20),
                 (145.0, 0.20), (300.0, 0.10)]
# Свои точки. Гули — те же удары на ур. 117, что в 1.3.0: там доля 0.20..0.50 прибавлялась к урону, здесь корень из
# суммы квадратов (NSL:Main.Combine), поэтому числа другие.
GHOUL_SHARE = [(15.0, 0.25), (105.0, 0.60)]
WEAPON_SHARE = {
    'UnarmedFeralGhoul': GHOUL_SHARE, 'UnarmedGlowingOne': GHOUL_SHARE,
    'UnarmedMirelurkQueen': [(0.0, 0.0)], 'UnarmedAssaultron': [(0.0, 0.0)], 'UnarmedLibertyPrime': [(0.0, 0.0)],
    'UnarmedMirelurkHunter': [(0.0, 0.20)],              # главный урон — плевки
    'UnarmedBloodbug': [(0.0, 0.10), (15.0, 0.15), (60.0, 0.23)],    # перк ×1.5 поверх записи и яд после укуса
}
# Оружие ближнего боя (люди, супермутанты, роботы, синты): по урону в записи оружия.
MELEE_SHARE = [(4.0, 0.10), (8.0, 0.18), (14.0, 0.23), (25.0, 0.27), (40.0, 0.25), (50.0, 0.0)]
# Удар холодным оружием движок умножает на (1 + 0.1·Strength) и на перк варианта crDamage*, модификации — ещё до ×1.8.
# Strength 3–8 — только у рейдеров со 2-го варианта, а у слабейших рейдеров, стрелков, трапперов, синтов она 0;
# супермутантам силу заменяет перк crDamage20/125. Замер: рейдер с силой 8 — ×1.71, слабейший (сила 0 и
# crDamage075) — ×0.7. Одна полоса на всех давала слабейшему втрое меньше задуманного, поэтому полос две:
# «сильный» (Strength от STRENGTH_SPLIT или раса супермутантов) и остальные.
STRENGTH_SPLIT = 2.5
STRENGTH_MULT = {'strong': 1.75, 'weak': 1.2}
# Пилы роботов Automatron: у «Храбрецов» сила 10 и перк до ×2, у протектронов силы нет.
ROBOT_STRENGTH_MULT = {'strong': 2.2, 'weak': 1.0}
# Стрелковое — только то, которым враг почти не опасен: редкие одиночные выстрелы и слабые экземпляры (у синтов и
# робоглаза урон оружия в игре в 2–5 раз ниже записи). Остальное стреляет достаточно больно.
RANGED_SHARE = {
    'PipeRevolver': 0.15, 'PipeBoltAction': 0.18, 'HuntingRifle': 0.14, 'SubmachineGun': 0.03,
    'WeapEyebot': 0.14, 'WeapEyebotMM': 0.14, 'WeapBloatfly': 0.12,
    'InstituteLaserGun': 0.07, 'SentryBotLeftMinigun': 0.05, 'SentryBotRightMinigun': 0.05,
    'Protectron01LeftArmLaserGun': 0.08, 'Protectron01RightArmLaserGun': 0.08, 'Protectron01LeftArmLaserGunBlue': 0.08,
    'Protectron02RightArmLaserGun': 0.08, 'Protectron02HeadLaser': 0.08,
    # Кованые: без доли 2% здоровья за попадание пламени, 3 попадания в секунду — огонь не чувствовался (2026-12-30).
    'Flamer': 0.055,
}
# Силовые удары с множителем в данных расы (RACE ATKD: ×1.5–2), у остальных существ они без множителя.
POWER_ATTACK_WEAPONS = {'UnarmedDeathclaw', 'UnarmedDogmeat', 'UnarmedMutantHound', 'UnarmedGorilla', 'UnarmedHuman',
                        'UnarmedSuperMutant', 'UnarmedPowerArmor', 'SynthMelee'}
# Варианты существа с близким уроном — одна полоса: отношение крайних не больше этого.
AV_MERGE = 1.35
SAME_CREATURE = {'UnarmedStingwingNoPoison': 'UnarmedStingwing'}      # то же существо, другое оружие
# «Безоружные» атаки людей: их урон с уровнем не растёт, им K нужен, как оружию.
HUMAN_UNARMED = {'UnarmedHuman', 'UnarmedSuperMutant', 'UnarmedPowerArmor', 'BoxingGlove', 'Knuckles',
                 'PowerFist', 'DeathclawGauntlet', 'SynthMelee'}
MELEE_ANIM_MAX = 6                      # DNAM Animation Type: 0..6 — кулаки, клинки, дубины, двуручное; 9 — стрелковое


def is_creature(w):
    """Атака существа: урон задан видом существа и растёт с уровнем варианта, K к ней не применяется."""
    if w['edid'] in CREATURE_RANGED:
        return True
    return 'WeaponTypeUnarmed' in w['keywords'] and w['edid'] not in HUMAN_UNARMED
# Огнемёты роботов без ключевого слова огнемёта не усиливаются: урон в записи не настоящий. У «Мистера Помощника» там 1, а в
# игре на ур. 117 около 19 (6.4 HP при ER 1065): с единицей множитель выходил ×350 и робот сжигал за секунду, с 19 на средних
# уровнях пламя снимало бы 14% за попадание (проба 2026-12-30). Механизм не найден, как у дутня.
ROBOT_FLAMER = re.compile(r'(?i)flamer')
MIN_HIT, MAX_HIT = 3.0, 400.0

# Доля «пола» на одно попадание (PLAN.md, c_тип).
FLOOR_COEF = {'1': 1.0, 'M': 1.0, 'A': 0.3, 'F': 0.1}
ATTACK_NAMES = {'1': 'single', 'M': 'melee', 'A': 'auto', 'S': 'shotgun', 'F': 'flamer'}

# Границы полос по урону одного попадания (геометрически, шаг ~1.4).
WEAPON_EDGES = [0.5, 1.5, 3, 4.2, 5.9, 8.2, 11.5, 16, 22.5, 31.5, 44, 62, 86, 121, 169, 237, 400]
UNARMED_EDGES = [0.5, 3, 7, 13, 20, 28, 38, 52, 70, 90, 115, 145, 190, 300, 10000]
# Существа DLC, у которых весь урон в оружии (робомозг 25, брамилафф 75), UnarmedDamage у них 0. Замер при 40:
# брамилафф 63% здоровья за удар.
UNARMED_ZERO_HIT = 50.0

CREATURE_AV_MAX = 10000.0

# Запасные категории: (имя, вид урона, тип атаки, типичный урон за попадание,
#   [группы условий: список ключевых слов через OR, «!» — ключевого слова нет]).
FALLBACKS = [
    ('melee', 'phys', 'M', 20.0, [['WeaponTypeMelee1H', 'WeaponTypeMelee2H', 'WeaponTypeHandToHand']]),
    ('heavy', 'phys', 'A', 15.0, [['WeaponTypeHeavyGun'], ['!WeaponTypeMelee1H'], ['!WeaponTypeMelee2H']]),
    ('energy', 'energy', '1', 25.0, [['WeaponTypeLaser', 'WeaponTypePlasma', 'WeaponTypeAlienBlaster',
                                       'WeaponTypeGammaGun'], ['!WeaponTypeHeavyGun'], ['!WeaponTypeMelee1H'],
                                      ['!WeaponTypeMelee2H']]),
    ('shotgun', 'phys', 'S', 6.0, [['WeaponTypeShotgun'], ['!WeaponTypeHeavyGun']]),
    ('auto', 'phys', 'A', 18.0, [['WeaponTypeBallistic'], ['WeaponTypeAutomatic'], ['!WeaponTypeShotgun'],
                                 ['!WeaponTypeHeavyGun']]),
    ('ballistic', 'phys', '1', 35.0, [['WeaponTypeBallistic'], ['!WeaponTypeAutomatic'], ['!WeaponTypeShotgun'],
                                      ['!WeaponTypeHeavyGun']]),
    # Пилы и клешни роботов Automatron: у оружия нет ни одного ключевого слова типа, ближний бой узнаём по
    # состоянию атакующего (IsMeleeAttacking).
    ('melee_plain', 'phys', 'M', 20.0, [['!WeaponTypeMelee1H'], ['!WeaponTypeMelee2H'], ['!WeaponTypeHandToHand'],
                                        ['!WeaponTypeBallistic'], ['!WeaponTypeLaser'], ['!WeaponTypePlasma']]),
]
FALLBACK_PELLETS = 8
FALLBACK_SHARE = {'energy': 0.11}       # лазеры роботов Automatron
# Для запасных категорий: оружия нет в NSL_KnownWeapons и это не взрывчатка и не атака существа.
FALLBACK_EXCLUDE = sorted(EXPLOSIVE_KW | {'WeaponTypeUnarmed'})


def load_weapons():
    with open(os.path.join(ROOT, 'data', 'weapons.json'), encoding='utf-8') as f:
        return json.load(f)


def load_creatures():
    """{(файл, id оружия расы): [значения UnarmedDamage у NPC этой расы]} — из scan_weapons.py."""
    with open(os.path.join(ROOT, 'data', 'creatures.json'), encoding='utf-8') as f:
        raw = json.load(f)
    out = {}
    for key, values in raw.items():
        name, fid = key.split('|')
        out[(name, int(fid))] = values
    return out


def gmean(values):
    values = [v for v in values if v > 0]
    if not values:
        return 0.0
    return math.exp(sum(math.log(v) for v in values) / len(values))


def share(points, value):
    """Доля здоровья по ломаной points; за краями — крайние значения."""
    if value <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if value <= x1:
            return y0 + (y1 - y0) * (value - x0) / (x1 - x0)
    return points[-1][1]


def creature_share(edid, damage):
    return round(share(WEAPON_SHARE.get(edid, NATURAL_SHARE), damage), 4)


def bin_index(edges, value):
    for i in range(len(edges) - 1):
        if edges[i] <= value < edges[i + 1]:
            return i
    return None


def classify(w):
    """(причина пропуска или None, вид урона, тип атаки, урон физ., урон энерг. за попадание)."""
    kw = set(w['keywords'])
    energy = w['types'].get('dtEnergy', 0.0)
    other = sum(v for t, v in w['types'].items() if t != 'dtEnergy')
    phys = MEASURED_HIT.get(w['edid'], w['base']) + other
    n = max(1, w['num_proj'])
    if kw & EXPLOSIVE_KW:
        return 'explosive', None, None, 0, 0
    if w['expl'] > 0:
        return 'projectile explosion', None, None, 0, 0
    if SKIP_EDID.search(w['edid'] or ''):
        return 'service/test', None, None, 0, 0
    if ROBOT_FLAMER.search(w['edid'] or '') and not kw & FLAMER_KW:
        return 'robot flamer', None, None, 0, 0
    hit = (phys + energy) / n
    # Атаки существ бывают слабыми по-настоящему (таракан — 2), им нижний порог не нужен.
    creature = 'WeaponTypeUnarmed' in kw or w['edid'] in CREATURE_RANGED
    min_hit = 0.5 if creature else MIN_HIT
    if hit < min_hit or hit > MAX_HIT:
        return 'damage %.1f' % hit, None, None, 0, 0
    dtype = 'phys' if energy <= 0 else ('energy' if phys <= 0 else 'mixed')
    if is_creature(w):
        attack = '1'
    elif kw & MELEE_KW or w['anim_type'] <= MELEE_ANIM_MAX:
        attack = 'M'
    elif kw & FLAMER_KW:
        attack = 'F'
    elif n > 1:
        attack = 'S'
    elif w['auto']:
        attack = 'A'
    else:
        attack = '1'
    return None, dtype, attack, phys / n, energy / n


def floor_coef(attack, pellets):
    return 1.0 / pellets if attack == 'S' else FLOOR_COEF[attack]


def build():
    weapons = load_weapons()
    creatures = load_creatures()
    groups = defaultdict(list)
    creature_groups = defaultdict(list)
    race_avs = {w['edid']: creatures[('Fallout4.esm', w['id'])] for w in weapons
                if w['file'] == 'Fallout4.esm' and ('Fallout4.esm', w['id']) in creatures}
    skipped = defaultdict(list)
    known = []
    for w in weapons:
        if w['file'] != 'Fallout4.esm':
            continue
        known.append(w['id'])
        race_weapon = SAME_CREATURE.get(w['edid'], w['edid'])
        if race_weapon in race_avs and w['edid'] not in CREATURE_RANGED and w['edid'] not in HUMAN_UNARMED:
            creature_groups[race_weapon].append(w)
            continue
        why, dtype, attack, ph, en = classify(w)
        if why:
            skipped[why].append(w['edid'])
            continue
        pellets = max(1, w['num_proj']) if attack == 'S' else 1
        b = bin_index(WEAPON_EDGES, ph + en)
        extra = share(MELEE_SHARE, ph + en) if attack == 'M' else RANGED_SHARE.get(w['edid'], 0.0)
        strong = attack == 'M' and bool(MELEE_KW - {'WeaponTypeHandToHand', 'WeaponTypeUnarmed'} & set(w['keywords'])
                                        and not set(w['keywords']) & {'WeaponTypeHandToHand', 'WeaponTypeUnarmed'})
        # Ближний бой: доля полосы — средняя; у стрелкового доли назначены поимённо, поэтому входят в ключ.
        groups[(dtype, attack, pellets, is_creature(w), b, strong, 0.0 if attack == 'M' else extra)].append(
            (w, ph, en, extra))

    bands = []
    by_strength = []
    for key, members in sorted(groups.items()):
        if not key[5]:
            variants = [(None, 1.0)]
        elif any(m[3] for m in members):
            variants = list(STRENGTH_MULT.items())
        else:                                       # гидрант бегемота, клинки штурмотрона: владелец один, делить нечего
            variants = [(None, STRENGTH_MULT['strong'])]
        by_strength += [(key, members, who, mult) for who, mult in variants]
    for (dtype, attack, pellets, creature, _bin, _strong, _share), members, who, mult in by_strength:
        ph = gmean([m[1] for m in members]) * mult
        en = gmean([m[2] for m in members])
        name = '%s%s_%s%s_%g' % ('creature_' if creature else '', dtype, ATTACK_NAMES[attack],
                                 pellets if attack == 'S' else '', round(ph + en, 1))
        if who:
            name += '_' + who
        if any(x['name'] == name for x in bands):
            name += '_s'                                          # та же группа, но со своей долей здоровья
        bands.append({'kind': 'weapon', 'name': name, 'dtype': dtype, 'phys': round(ph, 2), 'energy': round(en, 2),
                      'floor_coef': round(floor_coef(attack, pellets), 4), 'k_weight': 0.0 if creature else 1.0,
                      'extra_hp': round(sum(m[3] for m in members) / len(members), 4),
                      'strength': who, 'weapons': sorted(m[0]['id'] for m in members),
                      'edids': sorted(m[0]['edid'] for m in members)})

    for race_weapon, members in sorted(creature_groups.items()):
        # Сплошные диапазоны UnarmedDamage: границы посередине между встречающимися значениями,
        # чтобы вариант с непредусмотренным значением (моды) попал в ближайшую полосу, а не выпал.
        base = next(m['base'] for m in members if m['edid'] == race_weapon)
        clusters = []
        for av in sorted(set(race_avs[race_weapon])):
            if base + av <= 0:
                continue                                          # заготовки без урона
            if clusters and base + av <= AV_MERGE * (base + clusters[-1][0]):
                clusters[-1].append(av)
            else:
                clusters.append([av])
        for i, avs in enumerate(clusters):
            lo = 0.0 if i == 0 else (clusters[i - 1][-1] + avs[0]) / 2
            hi = CREATURE_AV_MAX if i == len(clusters) - 1 else (avs[-1] + clusters[i + 1][0]) / 2
            hit = gmean([base + av for av in avs])
            bands.append({'kind': 'creature', 'name': '%s_%g' % (race_weapon.replace('Unarmed', ''), round(hit)),
                          'dtype': 'phys', 'phys': round(hit, 2), 'energy': 0.0, 'floor_coef': 1.0, 'k_weight': 0.0,
                          'extra_hp': creature_share(race_weapon, hit), 'lo': lo, 'hi': hi, 'avs': avs,
                          'weapons': sorted(m['id'] for m in members), 'edids': sorted(m['edid'] for m in members)})

    for lo, hi in [(-1.0, UNARMED_EDGES[0])] + list(zip(UNARMED_EDGES, UNARMED_EDGES[1:])):
        if lo < 0:
            rep = UNARMED_ZERO_HIT
        else:
            rep = math.sqrt(lo * hi) if hi < 1000 else lo * 1.2     # последняя полоса открыта сверху
        bands.append({'kind': 'unarmed', 'name': 'unarmed_%g_%g' % (max(lo, 0), hi), 'dtype': 'phys',
                      'phys': round(rep, 2), 'energy': 0.0, 'floor_coef': 1.0, 'k_weight': 0.0,
                      'extra_hp': round(share(GENERIC_SHARE, rep), 4), 'lo': lo, 'hi': hi})

    # Оружие «без оружия» из Fallout4.esm: у него свои полосы (или оно пропущено как служебное), из полос unarmed
    # его исключаем. UnarmedDefault — общее на случай, если у расы своего нет, остаётся в unarmed.
    unarmed_known = sorted(w['id'] for w in weapons
                           if w['file'] == 'Fallout4.esm' and 'WeaponTypeUnarmed' in w['keywords']
                           and w['edid'] != 'UnarmedDefault')

    by_name = {'melee': STRENGTH_MULT, 'melee_plain': ROBOT_STRENGTH_MULT}
    fallbacks = [(f, who, mult) for f in FALLBACKS for who, mult in by_name.get(f[0], {None: 1.0}).items()]
    for (name, dtype, attack, hit, groups_kw), who, mult in fallbacks:
        pellets = FALLBACK_PELLETS if attack == 'S' else 1
        extra = share(MELEE_SHARE, hit) if attack == 'M' else FALLBACK_SHARE.get(name, 0.0)
        hit *= mult
        bands.append({'kind': 'fallback', 'name': 'fallback_' + name + ('_' + who if who else ''), 'dtype': dtype,
                      'phys': hit if dtype == 'phys' else 0.0, 'energy': hit if dtype == 'energy' else 0.0,
                      'floor_coef': round(floor_coef(attack, pellets), 4), 'k_weight': 1.0,
                      'extra_hp': round(extra, 4), 'melee_attack': name == 'melee_plain', 'strength': who,
                      'keywords': groups_kw})

    return {'bands': bands, 'known': sorted(known), 'unarmed_known': unarmed_known,
            'fallback_exclude': FALLBACK_EXCLUDE,
            'power_attack_weapons': sorted(w['id'] for w in weapons if w['file'] == 'Fallout4.esm'
                                           and w['edid'] in POWER_ATTACK_WEAPONS),
            'skipped': {k: sorted(v) for k, v in skipped.items()}}


def main():
    data = build()
    with open(os.path.join(ROOT, 'data', 'bands.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    kinds = defaultdict(int)
    for b in data['bands']:
        kinds[b['kind']] += 1
    print('полос: %d (%s), известного оружия: %d' % (len(data['bands']), dict(kinds), len(data['known'])))
    for b in data['bands']:
        if b['kind'] in ('weapon', 'creature'):
            print('  %-26s физ %6.1f энерг %6.1f пол x%-6s доля %.2f %2d: %s' % (
                b['name'], b['phys'], b['energy'], b['floor_coef'], b.get('extra_hp', 0.0), len(b['weapons']),
                ', '.join(b['edids'][:6])))
    for why, names in data['skipped'].items():
        print('  пропущено (%s): %d — %s' % (why, len(names), ', '.join(names[:8])))


if __name__ == '__main__':
    main()
