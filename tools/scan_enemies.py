"""
Скан врагов Fallout4.esm + DLC: какие NPC_ бывают в списках появления (LVLN), их раса, атака (оружие расы),
UnarmedDamage и уровень. По нему строится список прогона в игре (gen_enemy_test.py) и полосы урона.

    python tools/scan_enemies.py            -> data/enemies.json, сводка по расам в консоль
"""

import json
import os
import struct
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from esm import Plugin  # noqa: E402

GAME = os.environ.get('FO4_PATH', r'D:\Games\Fallout 4')
OFFICIAL = ['Fallout4.esm', 'DLCRobot.esm', 'DLCworkshop01.esm', 'DLCCoast.esm',
            'DLCworkshop02.esm', 'DLCworkshop03.esm', 'DLCNukaWorld.esm']
AV_UNARMED = ('Fallout4.esm', 0x2DF)
T_TRAITS, T_STATS = 0x1, 0x2            # флаги шаблона ACBS: что берётся из шаблона


def main():
    npcs, lvln, race, weap = {}, {}, {}, {}
    for name in OFFICIAL:
        path = os.path.join(GAME, 'Data', name)
        if not os.path.exists(path):
            continue
        p = Plugin(path)
        for r in p.records(b'WEAP'):
            d = r.first(b'DNAM')
            weap[p.resolve(r.form_id)] = {'edid': r.editor_id(), 'base': struct.unpack_from('<H', d, 67)[0]}
        for r in p.records(b'RACE'):
            u = r.first(b'UNWP')
            race[p.resolve(r.form_id)] = {'edid': r.editor_id(),
                                          'weapon': p.resolve(struct.unpack('<I', u)[0]) if u else None}
        for r in p.records(b'LVLN'):
            entries = []
            for tag, v in r.subrecords():
                if tag == b'LVLO':
                    entries.append((struct.unpack_from('<H', v, 0)[0], p.resolve(struct.unpack_from('<I', v, 4)[0])))
            lvln[p.resolve(r.form_id)] = (r.editor_id(), entries)
        for r in p.records(b'NPC_'):
            f = {'edid': r.editor_id(), 'race': None, 'av': None, 'template': None, 'tflags': 0, 'level': 0,
                 'pcmult': False, 'tplt_actors': {}}
            for tag, v in r.subrecords():
                if tag == b'ACBS':
                    flags, _xp, level, _cmin, _cmax, _disp, tflags = struct.unpack_from('<IhHHHHH', v, 0)
                    f['tflags'], f['level'], f['pcmult'] = tflags, level, bool(flags & 0x80)
                elif tag == b'RNAM':
                    f['race'] = p.resolve(struct.unpack('<I', v)[0])
                elif tag == b'TPLT':
                    f['template'] = p.resolve(struct.unpack('<I', v)[0])
                elif tag == b'TPTA':
                    ids = struct.unpack('<%dI' % (len(v) // 4), v)
                    f['tplt_actors'] = {i: p.resolve(x) for i, x in enumerate(ids) if x}
                elif tag == b'PRPS':
                    for i in range(0, len(v), 8):
                        fid, val = struct.unpack_from('<If', v, i)
                        if p.resolve(fid) == AV_UNARMED:
                            f['av'] = round(val, 1)
            npcs[p.resolve(r.form_id)] = f

    def concrete(key, bit, field, seen=()):
        """Значение поля с учётом шаблона: bit — номер категории шаблона (0 traits, 1 stats)."""
        if key in lvln:                                   # шаблон — список: берём первую запись
            ents = lvln[key][1]
            return concrete(ents[0][1], bit, field, seen + (key,)) if ents and key not in seen else None
        n = npcs.get(key)
        if n is None or key in seen:
            return None
        if n['tflags'] & (1 << bit):
            src = n['tplt_actors'].get(bit) or n['template']
            if src:
                v = concrete(src, bit, field, seen + (key,))
                if v is not None:
                    return v
        return n[field]

    in_lists = defaultdict(set)
    for edid, entries in lvln.values():
        for lvl, key in entries:
            if key in npcs:
                in_lists[key].add((edid, lvl))

    out = []
    for key, lists in in_lists.items():
        n = npcs[key]
        rc = concrete(key, 0, 'race')
        w = race.get(rc, {}).get('weapon') if rc else None
        out.append({'file': key[0], 'id': key[1], 'edid': n['edid'], 'race': race.get(rc, {}).get('edid'),
                    'weapon': weap.get(w, {}).get('edid'), 'base': weap.get(w, {}).get('base'),
                    'av': concrete(key, 1, 'av') or 0.0, 'level': concrete(key, 1, 'level'),
                    'pcmult': concrete(key, 1, 'pcmult'),
                    'lists': sorted('%s@%d' % x for x in lists)[:8]})
    out.sort(key=lambda e: (e['race'] or '', e['base'] or 0, e['av'], e['edid'] or ''))
    with open(os.path.join(ROOT, 'data', 'enemies.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    by = defaultdict(list)
    for e in out:
        by[(e['race'], e['weapon'], e['base'])].append(e)
    for (rc, w, base), es in sorted(by.items(), key=lambda x: str(x[0])):
        avs = defaultdict(list)
        for e in es:
            avs[e['av']].append(e)
        print('%-32s %-26s база %-5s %3d NPC' % (rc, w, base, len(es)))
        for av, group in sorted(avs.items()):
            print('     AV %-6g ур. %s  %s' % (av, sorted({g['level'] if not g['pcmult'] else -1 for g in group})[:8],
                                              ', '.join('%s:%06X' % (g['edid'], g['id']) for g in group[:3])))


if __name__ == '__main__':
    main()
