"""
Прогон врагов в игре: каждый враг по очереди бьёт стоящего игрока, лог — урон каждого удара и урон в секунду.
Игра запущена на профиле «NSL Test» (make_test_profile.py, fo4-remote-input\\tools\\launch.py), квест
NSL_EnemyTest из NoSafeLevel_Test.esp. Повторный запуск продолжает: сделанные строки не повторяются.

    python tools/enemy_test.py start | go                  перенести игрока на площадку и подготовить (go — сначала
                                                           загрузить сохранение заново)
    python tools/enemy_test.py run ИМЯ [--group G] [--only СТРОКА] [--limit СЕК]
                                                           прогнать список -> data/runs/ИМЯ.json
    python tools/enemy_test.py rads                        включить радиацию (для --group rad), после start
    python tools/enemy_test.py show ИМЯ [ИМЯ2]             таблица (два имени — было и стало)
"""

import argparse
import json
import os
import re
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'fo4-remote-input', 'tools'))
import ri  # noqa: E402

LOGS = [r'D:\Games\Fallout 4 Dev\Data\NoSafeLevel', r'D:\Games\MO2 Fallout 4 Dev\overwrite\NoSafeLevel',
        r'D:\Games\MO2 Fallout 4 Dev\mods\No Safe Level (dev)\NoSafeLevel']
RUNS = os.path.join(ROOT, 'data', 'runs')
INDEX = {'Fallout4.esm': 0, 'DLCRobot.esm': 1, 'DLCworkshop01.esm': 2, 'DLCCoast.esm': 3, 'DLCworkshop02.esm': 4,
         'DLCworkshop03.esm': 5, 'DLCNukaWorld.esm': 6}
CELL = 'coc StarlightDriveInExt'                  # парковка кинотеатра «Звёздный свет»: ровно, просторно, есть навмеш
WINDOW = 12.0
HP_BUFFER = 20000.0                              # NSL:EnemyTest.HP_BUFFER
MELEE, RANGED = 450.0, 900.0

# --- список врагов -----------------------------------------------------------------------------
# Существа: из каждой расы слабейший, средний и сильнейший вариант (data/enemies.json); имена — для таблицы.
RACES = {
    'BloatflyRace': 'Дутень', 'BloodbugRace': 'Кровосос', 'DLC03_AnglerRace': 'Удильщик',
    'DLC03_FogCrawlerRace': 'Туманный ползун', 'DLC03_GulperRace': 'Хлебала', 'DLC03_GulperSmallRace': 'Хлебала мелкая',
    'DLC03_HermitCrabRace': 'Краб-отшельник', 'DLC03_MutatedWolfRace': 'Волк', 'DLC04_BloodwormRace': 'Кровочервь',
    'DLC04_BrahmiluffRace': 'Брамилафф', 'DLC04_CaveCricketRace': 'Пещерный сверчок', 'DLC04_RadAntRace': 'Рад-муравей',
    'DLC04_RadRatRace': 'Рад-крыса', 'DLC04_SwarmRace': 'Рой муравьёв', 'DeathclawRace': 'Коготь смерти',
    'FEVHoundRace': 'Гончая мутантов', 'FeralGhoulGlowingRace': 'Светящийся', 'FeralGhoulRace': 'Дикий гуль',
    'MirelurkHunterRace': 'Болотник-охотник', 'MirelurkKingRace': 'Король болотников',
    'MirelurkQueenRace': 'Королева болотников', 'MirelurkRace': 'Болотник', 'MoleratRace': 'Кротокрыс',
    'RadRoachRace': 'Радтаракан', 'RadScorpionRace': 'Радскорпион', 'RadStagRace': 'Радолень',
    'RaiderDogRace': 'Собака рейдеров', 'StingwingRace': 'Жалокрыл', 'SupermutantBehemothRace': 'Бегемот',
    'ViciousDogRace': 'Дикая собака', 'YaoGuaiRace': 'Яо-гай', 'AssaultronRace': 'Штурмотрон',
    'DLC01HandyCreateABotRace': 'Мистер Храбрец (автоматроны)', 'DLC01RoboBrainRace': 'Робомозг',
    'DLC04_AnimatronicAlienRace': 'Аниматронный пришелец', 'EyeBotRace': 'Робоглаз', 'HandyRace': 'Мистер Помощник',
    'ProtectronRace': 'Протектрон', 'SentryBotRace': 'Охранный бот', 'TurretBubbleRace': 'Турель',
    'TurretTripodRace': 'Турель на треноге',
}
RANGED_RACES = {'BloatflyRace', 'DLC01HandyCreateABotRace', 'DLC01RoboBrainRace', 'DLC04_AnimatronicAlienRace',
                'EyeBotRace', 'HandyRace', 'ProtectronRace', 'SentryBotRace', 'TurretBubbleRace', 'TurretTripodRace'}


def variants(entries):
    """Слабейший, средний и сильнейший вариант расы: без легендарных, засадных и сюжетных дублей."""
    plain = [e for e in entries if not re.search(r'Legendary|Ambush|PackFights|pink|Clown|Mechanist|Trash', e['edid'])]
    seen, out = set(), []
    for e in sorted(plain, key=lambda e: ((e['base'] or 0) + e['av'], e['level'] or 0, INDEX[e['file']])):
        key = (e['av'], e['level']) if (e['base'] is None or e['av'] == 0) else e['av']
        if key not in seen:
            seen.add(key)
            out.append(e)
    if len(out) <= 3:
        return out
    return [out[0], out[len(out) // 2], out[-1]]


def creature_list():
    with open(os.path.join(ROOT, 'data', 'enemies.json'), encoding='utf-8') as f:
        enemies = json.load(f)
    out = []
    for race, title in RACES.items():
        chosen = variants([e for e in enemies if e['race'] == race])
        for e in chosen:
            ranged = race in RANGED_RACES
            out.append({'mid': e is chosen[len(chosen) // 2], 'key': e['edid'], 'title': title, 'group': 'ranged' if ranged else 'melee',
                        'base': INDEX[e['file']] << 24 | e['id'], 'weapon': 0, 'ammo': 0,
                        'dist': RANGED if ranged else MELEE, 'av': e['av'], 'unarmed_base': e['base'], 'race': race})
    return out


def load_list():
    out = creature_list()
    path = os.path.join(ROOT, 'data', 'human_tests.json')        # люди, супермутанты, синты: tools/human_tests.py
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            out += json.load(f)
    return out


# --- игра --------------------------------------------------------------------------------------
def log_path(run):
    for folder in LOGS:
        path = os.path.join(folder, 'ET_%d.log' % run)
        if os.path.exists(path):
            return path
    return None


def forget(run):
    while log_path(run):
        os.remove(log_path(run))


def command(client, run, line, timeout):
    """Консольная команда квеста; ждёт её лог и возвращает строки (None — не дождались)."""
    forget(run)
    client.send('cmd ' + line)
    end = time.time() + timeout
    while time.time() < end:
        path = log_path(run)
        if path:
            time.sleep(0.15)
            with open(path, encoding='utf-8', errors='replace') as f:
                return f.read().splitlines()
        time.sleep(0.2)
    return None


def field(line, name):
    m = re.search(r'\b%s=(-?[\d.]+)' % name, line)
    return float(m.group(1)) if m else None


def parse(lines):
    head = next((ln for ln in lines if ln.startswith('run ')), '')
    end = next((ln for ln in lines if ln.startswith('end ')), None)
    if end is None:
        return {'error': '; '.join(lines)[:300]}
    hits = [{'t': field(ln, 't'), 'own': field(ln, 'own'), 'dmg': field(ln, 'dmg'), 'power': field(ln, 'power'),
             'rad': field(ln, 'rad'), 'src': re.search(r'src=(.*?) proj=', ln).group(1)} for ln in lines if ln.startswith('hit ')]
    out = {'head': head, 'hits': hits}
    for name in ('hits', 'first', 'span', 'window', 'lost', 'after', 'rads', 'gap', 'maxHP', 'RadR', 'DR', 'ER', 'PoisonR', 'inPA',
                 'PAmult'):
        out['n_hits' if name == 'hits' else name] = field(end, name)
    return out


def walk(client, angle, seconds):
    client.send('cmd player.setangle z %d' % angle)
    time.sleep(0.3)
    client.send('down %d' % ri.vk_code('w'))
    time.sleep(seconds)
    client.send('up %d' % ri.vk_code('w'))
    time.sleep(0.5)


def reload_save(client):
    """Исходное состояние игрока: самое новое сохранение профиля консолью."""
    folder = r'D:\Games\MO2 Fallout 4 Dev\profiles\NSL Test\saves'
    name = max((n for n in os.listdir(folder) if n.endswith('.fos')),
               key=lambda n: os.path.getmtime(os.path.join(folder, n)))[:-4]
    if client.send('menu MessageBoxMenu') != 'ok open':
        client.send('cmd load "%s"' % name)
    end = time.time() + 90
    while time.time() < end and client.send('menu LoadingMenu') != 'ok open':
        time.sleep(0.7)
        if client.send('menu MessageBoxMenu') == 'ok open':          # «нужны материалы, которых уже нет» — OK
            client.send('key %d' % ri.vk_code('e'))
    while time.time() < end and (client.send('menu LoadingMenu') == 'ok open'
                                 or client.send('menu HUDMenu') != 'ok open'):
        time.sleep(1)
    time.sleep(3)


def go(client, reload=True):
    if reload:
        reload_save(client)
    print(client.send('cmd ' + CELL))
    time.sleep(4)
    while client.send('menu LoadingMenu') == 'ok open':
        time.sleep(1)
    time.sleep(2)
    # день, ясно; силовая броня не изнашивается (иначе за десяток врагов DR падает вдвое и замеры не сравнить)
    for line in ('set gamehour to 12', 'set timescale to 0', 'fw 2b52a',
                 'setgs fPowerArmorPCArmorDamageMultiplier 0'):
        client.send('cmd ' + line)
    for angle, seconds in ((160, 4), (130, 4), (220, 2.5)):                    # от точки входа на середину парковки
        walk(client, angle, seconds)
    prepare(client)


def prepare(client):
    client.send('cmd startquest NSL_EnemyTest')
    time.sleep(1)
    print(command(client, 0, 'cqf NSL_EnemyTest Prepare', 40))


def undress(client):
    """Выйти из силовой брони (каркас убирается) — для прогона без неё."""
    print(command(client, 0, 'cqf NSL_EnemyTest LeavePowerArmor', 60))
    prepare(client)


def rads(client):
    """Включить радиацию для группы rad (EnemyTest.AllowRads)."""
    print(command(client, 0, 'cqf NSL_EnemyTest AllowRads', 40))


def run(client, args):
    os.makedirs(RUNS, exist_ok=True)
    path = os.path.join(RUNS, args.name + '.json')
    done = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            done = json.load(f)
    todo = [e for e in load_list() if (not args.group or e['group'] == args.group)
            and (not args.only or args.only.lower() in (e['key'] + e['title']).lower())
            and (not args.mid or e.get('mid', True))
            and (args.redo or 'lost' not in done.get(e['key'], {}))]
    started = time.time()
    for i, e in enumerate(todo):
        if time.time() - started > args.limit:
            print('осталось %d' % (len(todo) - i))
            return
        lines = command(client, 1, 'cqf NSL_EnemyTest RunOne 1 %d %d %d %g %g'
                        % (e['base'], e['weapon'], e['ammo'], e['dist'], args.window), 25 + args.window + 30)
        result = parse(lines) if lines else {'error': 'нет лога'}
        result['entry'] = e
        done[e['key']] = result
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(done, f, ensure_ascii=False, indent=1)
        print(row(result))
        if any(not h['own'] for h in result.get('hits', ())):
            prepare(client)                              # вмешался посторонний: убрать всех вокруг
        if not lines:
            sys.exit('игра не ответила')
    print('готово: %d' % len(done))


# --- таблица -----------------------------------------------------------------------------------
def summary(r):
    """(% здоровья за удар, % здоровья в секунду, ударов в минуту) — по настоящему максимуму здоровья."""
    if not r.get('n_hits'):
        return None
    window = max(r['window'], 1.0)
    if r['entry']['group'] == 'rad':
        own = [sum(split_rads(r, h)) for h in r['hits'] if h['own']]
        own = [x for x in own if x > 0.05]
        return statistics.median(own) if own else 0.0, sum(own) / window, 60 * r['n_hits'] / window
    own = [h['dmg'] for h in r['hits'] if h['own'] and h['dmg'] > 0.5]
    hit = statistics.median(own) if own else 0.0
    return 100 * hit / r['maxHP'], 100 * r['lost'] / r['maxHP'] / window, 60 * r['n_hits'] / window


def split_rads(r, h):
    """Удар с радиацией: (% здоровья уроном, % здоровья радиацией). 1000 рад — весь максимум; в тесте он с запасом
    (HP_BUFFER), поэтому радиация снимает с запаса в 15 раз больше настоящего — эта часть вычитается."""
    rad = max(h.get('rad') or 0.0, 0.0)
    pool = 0.0 if r.get('gap') else r['maxHP'] + HP_BUFFER          # gap — здоровье ниже потолка, вычитать нечего
    direct = h['dmg'] - rad / 1000.0 * pool
    return 100 * max(direct, 0.0) / r['maxHP'], rad / 10.0


def row(r):
    e = r['entry']
    s = summary(r)
    name = '%-28s %-34s' % (e['title'][:28], e['key'][:34])
    if s is None:
        return '%s —  %s' % (name, r.get('error', 'не попал ни разу'))
    ttk = 100 / s[1] if s[1] > 0.05 else float('inf')
    if e['group'] == 'rad':
        parts = [split_rads(r, h) for h in r['hits'] if h['own']]
        name += ' [урон %.1f + радиация %.1f]' % tuple(
            statistics.median([p[i] for p in parts if p[i] > 0.05] or [0.0]) for i in (0, 1))
    return '%s удар %5.1f%%  в сек %5.1f%%  смерть за %5.1f с  ударов %2d за %4.1f с  после %.0f рад %.0f' % (
        name, s[0], s[1], ttk, r['n_hits'], r['window'], r['after'], r['rads'])


def show(names):
    data = []
    for n in names:
        with open(os.path.join(RUNS, n + '.json'), encoding='utf-8') as f:
            data.append(json.load(f))
    if len(data) == 1:
        for r in data[0].values():
            print(row(r))
        return
    for key, old in data[0].items():
        new = data[1].get(key)
        a, b = summary(old), summary(new) if new else None
        print('%-28s %-34s удар %s -> %s   смерть за %s -> %s с' % (
            old['entry']['title'][:28], key[:34], *('%5.1f%%' % x[0] if x else '  —  ' for x in (a, b)),
            *('%5.1f' % (100 / x[1]) if x and x[1] > 0.05 else '  —  ' for x in (a, b))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['go', 'start', 'prepare', 'undress', 'rads', 'run', 'show', 'list'])
    ap.add_argument('name', nargs='?')
    ap.add_argument('name2', nargs='?')
    ap.add_argument('--group')
    ap.add_argument('--only')
    ap.add_argument('--redo', action='store_true')
    ap.add_argument('--mid', action='store_true', help='по одному, среднему, варианту каждой расы')
    ap.add_argument('--window', type=float, default=WINDOW)
    ap.add_argument('--limit', type=float, default=1e9)
    args = ap.parse_args()
    if args.what == 'show':
        return show([n for n in (args.name, args.name2) if n])
    if args.what == 'list':
        for e in load_list():
            print('%-10s %-28s %-36s %08X av %s' % (e['group'], e['title'], e['key'], e['base'], e.get('av')))
        return
    client = ri.Client()
    {'go': go, 'start': lambda c: go(c, False), 'prepare': prepare, 'undress': undress, 'rads': rads}.get(args.what, lambda c: run(c, args))(client)
    client.close()


if __name__ == '__main__':
    main()
