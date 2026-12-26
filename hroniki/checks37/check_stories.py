"""Сверка выписок с полными журналами после python verify37.py --logs."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import gzip
import html
import json
import re

HERE = Path(__file__).resolve().parent


def check():
    page = (HERE / 'stories.html').read_text(encoding='utf8')
    text = (HERE / 'stories.md').read_text(encoding='utf8')
    cards = re.findall(r'^\d+\. (.+)$', text, re.M)
    assert page.count('<li>') == len(cards)
    assert all(f'<li>{html.escape(card)}</li>' in page for card in cards)
    links = re.findall(r'^> Мир (\d+) · (.+)$', text, re.M)
    assert len(links) == page.count('<article ') == 10
    expected = defaultdict(set)
    for seed, groups in links:
        rows = groups.split(' · ')
        assert 8 <= len(rows) <= 12
        for i, row in enumerate(rows, 1):
            marker, numbers = row.split(') ')
            assert int(marker) == i
            expected[seed].update(map(int, numbers.split(', ')))
    with (HERE / 'deals.csv').open(encoding='utf8') as f:
        deals = defaultdict(list)
        for row in csv.DictReader(f):
            if row['wish'] == 'ransom' and int(row['gift']):
                deals[row['seed']].append(row)
    payments = Counter()
    total = 0
    for seed in sorted(set(expected) | set(deals)):
        wanted = expected[seed]
        seen = set()
        attempts = defaultdict(set)
        path = HERE.parent / '__pycache__' / 'proof37' / (seed + '.gz')
        with gzip.open(path, 'rb') as f:
            people = json.loads(next(f))
            for number, raw in enumerate(f, 1):
                if number not in wanted and b'"ransom"' not in raw and b'"deny"' not in raw:
                    continue
                n, day, kind, a, b, c, why, refs, data, loc = json.loads(raw)
                assert n == number
                if n in wanted:
                    proof = f'№ {n} · день {day} · место {loc}\n{kind} / {why}'
                    cast = ', '.join(people[str(i)][0]+'#'+str(i) if str(i) in people else str(i)
                                     for i in (a,b,c) if i)
                    proof = html.escape(proof+' · '+cast)
                    start = page.index(proof)
                    record = page[start:page.index('</pre>', start)]
                    for detail in (refs, data):
                        if detail:
                            assert html.escape(json.dumps(detail, ensure_ascii=False)) in record, (seed, n)
                    seen.add(n)
                if kind not in ('ransom', 'deny'):
                    continue
                for deal in deals[seed]:
                    if (n <= int(deal['decision']) or day > int(deal['day']) + 360
                            or (b,c) != (int(deal['target']),int(deal['ward']))):
                        continue
                    own = a == int(deal['who'])
                    if kind == 'ransom':
                        attempts[deal['decision']].add('self' if own else 'other')
                    elif own and data.get('request') == 'ransom':
                        attempts[deal['decision']].add('denied')
        assert seen == wanted, (seed, wanted - seen)
        total += len(seen)
        for deal in deals[seed]:
            results = attempts[deal['decision']]
            payments[next((k for k in ('self','denied','other') if k in results),'none')] += 1
    print(len(links), 'историй,', len(cards), 'карточек,', total, 'записей')
    print('Выкуп в течение года', dict(payments))


if __name__ == '__main__':
    check()
