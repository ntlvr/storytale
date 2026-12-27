"""Отдельный подсчёт частот. Запускается до отбора, без контрольных миров."""
import json
from pathlib import Path

from modules.endings import Rates
from ...base.courage import world
from .reader import Context

TABLE = Path(__file__).with_name('rates.json')
SEEDS = range(45000001, 45000013)


def build(load=None):
    rates = Rates()
    for seed in SEEDS:
        if load is None:
            w = world(seed, 100)
            w.run()
        else:
            w = load(seed)
            assert w.seed == seed
        rates.add(Context(w).graph().observe())
        print(seed, sum(rates.choices.values()), flush=True)
    # Ключи в файле не содержат номеров лиц и событий. Сохраняем и
    # знаменатели, в том числе действия без видимого результата.
    data = dict(seeds=list(SEEDS), situations=rates.situations,
                choices=[[*k,v] for k,v in sorted(rates.choices.items())],
                effects=[[*k,v] for k,v in sorted(rates.effects.items())])
    TABLE.write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n',
                     encoding='utf8', newline='\n')


def read():
    data = json.loads(TABLE.read_text(encoding='utf8'))
    assert data['seeds'] == list(SEEDS)
    rates = Rates()
    rates.situations.update(data['situations'])
    for m, a, n in data['choices']:
        rates.choices[m,a] = n
    for m, a, result, n in data['effects']:
        rates.effects[m,a,tuple(map(tuple,result))] = n
    return rates


if __name__ == '__main__':
    build()
