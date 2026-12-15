"""E4 · сравнение книг E4 (Composer v0) и E3 по 8 свойствам PV — одними формулами для обеих систем.

Запуск из корня репо:
  python3 love/StoryTale/tools/e4/compare.py <books.json E4> <папка stories E3> [выход.txt]
E4: books.json из tools/e4/compose.lua (карточки: text, causeCards, act, kind).
E3: *.json из love/E3 (python e3.py --genre 1 --seed N --skills 50): cards (syn, act, action), links (from→to).

Формулы — грубые текстовые/графовые приближения; литературное качество они не меряют (это глазами):
  причинность   — доля карточек (кроме первой) с причиной среди прошлых карточек;
  прогрессия    — доля карточек без «пустого хода» (впустую, ничего не, не нашёл, не знает, отказ…);
  неожиданность — доля карточек со словами обмана/предательства/скрытого (ложь, солгал, предал, яд, засада…);
  связность     — доля имён первой половины книги, вернувшихся во второй;
  эскалация     — 1, если средняя причинная глубина карточек 3-го акта больше, чем 1-го;
  экономность   — доля карточек, от которых зависит более поздняя карточка (последняя — всегда);
  завершённость — E4: доля закрытых главных целей героя и злодея; E3: финал не «открытый»;
  уникальность  — среднее попарное различие книг по биграммам видов карточек (1 − Жаккар), имена стёрты.
"""
import json, glob, re, sys, itertools

NOOP = ['впустую', 'ничего не', 'не нашёл', 'не нашла', 'не знает', 'отказал', 'не уступил', 'не уступила', 'не поверил', 'не поверила']
SURP = ['лож', 'солгал', 'предал', 'обман', 'подлож', 'на сторону', 'не заплатил', 'сонную траву', 'яд', 'засад', 'шантаж',
        'тайно', 'перекуп', 'выдал', 'подлог', 'залог', 'похит', 'изменни', 'уводят']
NAME = re.compile(r'(?<![.!?]\s)(?<!^)\b([А-ЯЁ][а-яё]{2,})')

def metrics(cards, links, closure):
    n = len(cards)
    inc = {i: set() for i in range(1, n + 1)}
    out = {i: set() for i in range(1, n + 1)}
    for a, b in links:
        if 1 <= a < b <= n:
            inc[b].add(a); out[a].add(b)
    depth = {}
    for i in range(1, n + 1):
        depth[i] = max([depth[j] + 1 for j in inc[i]] or [0])
    txt = [c['text'] for c in cards]
    m = {}
    m['причинность'] = sum(1 for i in range(2, n + 1) if inc[i]) / max(1, n - 1)
    # строже: причина среди прошлых карточек, НЕ считая первую (завязку E4 / первый ход E3)
    m['причинн. без 1-й'] = sum(1 for i in range(3, n + 1) if inc[i] - {1}) / max(1, n - 2)
    m['прогрессия'] = sum(1 for t in txt if not any(w in t for w in NOOP)) / max(1, n)
    m['неожиданность'] = sum(1 for t in txt if any(w in t.lower() for w in SURP)) / max(1, n)
    first, second = set(), set()
    for i, t in enumerate(txt, 1):
        (first if i <= n / 2 else second).update(NAME.findall(t))
    m['связность'] = len(first & second) / max(1, len(first))
    a1 = [depth[i] for i in range(1, n + 1) if cards[i - 1]['act'] == 1]
    a3 = [depth[i] for i in range(1, n + 1) if cards[i - 1]['act'] == 3]
    m['эскалация'] = 1.0 if a1 and a3 and sum(a3) / len(a3) > sum(a1) / len(a1) else 0.0
    m['экономность'] = sum(1 for i in range(1, n + 1) if out[i] or i == n) / max(1, n)
    m['завершённость'] = closure
    m['карточек'] = n
    return m

def bigrams(kinds):
    return set(zip(kinds, kinds[1:]))

def uniq(sigs):
    pairs = list(itertools.combinations(sigs, 2))
    if not pairs: return 0
    d = 0
    for a, b in pairs:
        A, B = bigrams(a), bigrams(b)
        d += 1 - len(A & B) / max(1, len(A | B))
    return d / len(pairs)

def load_e4(path):
    books = json.load(open(path, encoding='utf-8'))
    res, sigs = [], []
    for b in books:
        cards = [{'text': c['text'], 'act': c['act']} for c in b['cards']]
        links = [(f, c['n']) for c in b['cards'] for f in c['causeCards']]
        res.append(metrics(cards, links, b['metrics']['closure']))
        sigs.append([c['kind'] for c in b['cards']])
    return res, sigs

def load_e3(folder):
    res, sigs = [], []
    for f in sorted(glob.glob(folder + '/*.json')):
        d = json.load(open(f, encoding='utf-8'))
        cards = [{'text': c.get('syn', ''), 'act': c['act']} for c in d['cards']]
        links = [(l['from'], l['to']) for l in d['links']]
        cls = (d.get('outcome') or {}).get('class', '')
        res.append(metrics(cards, links, 0.0 if 'откры' in cls else 1.0))
        # вид карточки без номеров и мест: «step/1/orc.land.clans.1» → «step», «act/oldman» → «act/oldman»
        sigs.append([re.sub(r'/\d.*$', '', c['action']) for c in d['cards']])
    return res, sigs

def avg(rows, k): return sum(r[k] for r in rows) / max(1, len(rows))

if __name__ == '__main__':
    e4, s4 = load_e4(sys.argv[1])
    e3, s3 = load_e3(sys.argv[2])
    keys = ['причинность', 'причинн. без 1-й', 'прогрессия', 'неожиданность', 'связность', 'эскалация', 'экономность', 'завершённость', 'карточек']
    lines = ['%-14s %6s %6s' % ('свойство', 'E3', 'E4')]
    for k in keys:
        lines.append('%-14s %6.2f %6.2f' % (k, avg(e3, k), avg(e4, k)))
    lines.append('%-14s %6.2f %6.2f' % ('уникальность', uniq(s3), uniq(s4)))
    lines.append('книг: E3 %d, E4 %d' % (len(e3), len(e4)))
    out = '\n'.join(lines)
    print(out)
    if len(sys.argv) > 3:
        open(sys.argv[3], 'w', encoding='utf-8').write(out + '\n')
