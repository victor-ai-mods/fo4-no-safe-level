"""
Люди, супермутанты и синты для прогона врагов (enemy_test.py): варианты со своим снаряжением и один сильный
рейдер с заданным оружием — каждым видом ближнего боя и основным стрелковым.

    python tools/human_tests.py        -> data/human_tests.json
"""

import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from esm import Plugin  # noqa: E402

GAME = os.environ.get('FO4_PATH', r'D:\Games\Fallout 4')
FILES = ['Fallout4.esm', 'DLCRobot.esm', None, 'DLCCoast.esm', None, None, 'DLCNukaWorld.esm']
RAIDER = 0x00149CA1                      # EncRaider..Melee, ур. 39

# (подпись, группа, FormID): снаряжение своё, из списков игры.
OWN_GEAR = [
    ('Рейдер, ближний бой (слабый)', 'human_melee', 0x00047162), ('Рейдер, ближний бой (сильный)', 'human_melee', 0x00149CA1),
    ('Нюка-рейдер, ближний бой', 'human_melee', 0x0602E7F0), ('Последователь (Disciples)', 'human_melee', 0x0602E7ED),
    ('Траппер', 'human_melee', 0x03002DBD), ('Супермутант, ближний бой (слабый)', 'human_melee', 0x000EDCD6),
    ('Супермутант, ближний бой (сильный)', 'human_melee', 0x0014239A), ('Стрелок, ближний бой', 'human_melee', 0x0023D8CD),
    ('Рейдер (слабый)', 'human_gun', 0x000758AF), ('Рейдер (сильный)', 'human_gun', 0x00149C9F),
    ('Оператор (Operators)', 'human_gun', 0x0602E80C), ('Стая (Pack)', 'human_gun', 0x0602E80D),
    ('Стрелок', 'human_gun', 0x0007050A), ('Супермутант, винтовка', 'human_gun', 0x00142397),
    ('Супермутант, автомат', 'human_gun', 0x00142398), ('Супермутант, миниган', 'human_gun', 0x0014239B),
    ('Синт (слабый)', 'human_gun', 0x00063EA0), ('Синт (сильный)', 'human_gun', 0x001A03F9),
    ('Охотник Института', 'human_gun', 0x0020AEE8), ('Триггермен', 'human_gun', 0x000D3FD1),
    ('Супермутант-камикадзе', 'human_melee', 0x0010C64D), ('Детёныш болотника', 'human_melee', 0x0016962D),
    ('Солдат Братства', 'human_gun', 0x0021DDB7),
]
# Огонь и радиация (замер — enemy_test.py rads, поле rads): своё снаряжение.
OWN_GEAR += [('Кованый с огнемётом', 'fire', 0x0013104B), ('Кованый, главарь', 'fire', 0x00215CD2)]
OWN_GEAR += [('Мистер Помощник с огнемётом', 'fire', 0x06032903), ('Мистер Помощник', 'fire', 0x00157C5F),
             ('Мистер Храбрец', 'fire', 0x00146CE1), ('Протектрон-пожарный', 'fire', 0x001E61E0)]
OWN_GEAR += [('Дети Атома %d' % n, 'rad', fid) for n, fid in ((1, 0x001BBCBB), (2, 0x001BBCBE), (3, 0x001BBCBF),
                                                              (4, 0x001BBCC0), (5, 0x00213F53))]
OWN_GEAR += [('Дети Атома, Far Harbor', 'rad', 0x0304FF6E)]
FIRE, RAD = ['Flamer', 'Cryolator'], ['GammaGun', 'DLC03_RadiumRifle']
MELEE = ['Switchblade', 'Knife', 'LeadPipe', 'Baton', 'TireIron', 'PipeWrench', 'Machete', 'Board', 'BaseballBat',
         'PoolCue', 'ChineseOfficerSword', 'Ripper', 'Shishkebab', 'Sledgehammer', 'SuperSledge', 'PowerFist',
         'DLC03_MeatHook', 'DLC03_PoleHook', 'DLC04_DisciplesBlade']
GUNS = ['PipeGun', 'PipeRevolver', 'PipeBoltAction', '10mm', 'HuntingRifle', 'CombatRifle', 'AssaultRifle',
        'CombatShotgun', 'DoubleBarrelShotgun', 'SubmachineGun', '44', 'LaserGun', 'InstituteLaserGun', 'PlasmaGun',
        'Minigun', 'GatlingLaser', 'RailwayRifle', 'DLC03_LeverGun',
        'DLC04_HandMadeGun']


def main():
    weapons = {}
    for index, name in enumerate(FILES):
        if name is None:
            continue
        p = Plugin(os.path.join(GAME, 'Data', name))
        for r in p.records(b'WEAP'):
            ammo = struct.unpack_from('<I', r.first(b'DNAM'), 0)[0]
            owner = p.resolve(ammo) if ammo else None
            weapons[r.editor_id()] = (index << 24 | r.local_id, FILES.index(owner[0]) << 24 | owner[1] if owner else 0)
    out = []

    def add(key, title, group, base, weapon=0, ammo=0):
        out.append({'key': key, 'title': title, 'group': group, 'base': base, 'weapon': weapon, 'ammo': ammo,
                    'dist': 450.0 if 'melee' in group else 300.0 if group == 'fire' else 900.0, 'av': 0.0, 'race': None,
                    'mid': group != 'weapon_melee' or key in ('w_Machete', 'w_Ripper', 'w_Sledgehammer', 'w_PowerFist')})

    for title, group, base in OWN_GEAR:
        add('own_%08X' % base, title, group, base)
    for group, names in (('weapon_melee', MELEE), ('weapon_gun', GUNS), ('fire', FIRE), ('rad', RAD)):
        for edid in names:
            if edid not in weapons:
                print('нет оружия', edid)
                continue
            add('w_' + edid, 'Рейдер: ' + edid, group, RAIDER, *weapons[edid])
    path = os.path.join(ROOT, 'data', 'human_tests.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('%s: %d' % (path, len(out)))


if __name__ == '__main__':
    main()
