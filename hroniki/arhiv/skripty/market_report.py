"""Отчёт по фактическим сделкам. Цены несостоявшихся торгов не усредняются.
Год появления и судьбу клинка сверяем по уникальному номеру экземпляра."""
from collections import Counter, defaultdict
from statistics import median
from travel import date

LABELS={'work':'Оплаченная работа','contract':'Плата за боевой поход без доли добычи',
        'prize':'Выплаченная награда казны за чудовище','bribe':'Плата за побег','buy':'Зерно при нехватке еды',
        'land':'Участок земли','ransom':'Выкуп','outfit':'Улучшение снаряжения',
        'horn':'Рог единорога','ash':'Пепел феникса','blade':'Легендарный меч'}


def measures(w):
    prices=defaultdict(list)
    for e in w.log[1:]:
        d=e.delta
        if e.kind=='join' and d.get('share') and d['fee']:
            prices['contract'].append(d['fee'])
        elif e.kind=='prize':
            if d['reward']:
                prices['prize'].append(d['reward'])
        elif e.kind=='sale':
            prices[d['material']].append(d['price'])
        elif e.kind in LABELS:
            prices[e.kind].append(next(d[key] for key in ('price','spent','paid','gain') if key in d))
    summary={k:dict(n=len(v),low=min(v),median=median(v),high=max(v)) for k,v in prices.items()}
    blades=[l for l in w.goods.values() if l.kind=='blade']
    contracts=[e for e in w.log[1:] if e.kind=='join' and e.delta.get('share') and 'quote' in e.delta]
    return dict(contracts=[(e.why,e.delta['days'],e.delta['fee'],e.delta['quote'],
                            e.delta['bond'] if e.delta['volunteer'] else '') for e in contracts],
                prices=summary,forged=len(blades),preserved=sum(not s.used for s in blades),
                top20=median(row['top20'] for row in w.balances),
                smallest_ratio=min(row['ratio'] for row in w.balances),
                comparisons=len(w.balances),below=sum(row['ratio']<=1 for row in w.balances),
                levies=sum(row['tax'] for row in w.balances),
                royal_sales=sum(e.kind=='sale' and e.delta['royal']>0 for e in w.log[1:]),
                years=[w.log[s.source].t//4+1 for s in blades],
                blades_at_large=len(w.vault),cached=w.hits['cache'],found=w.hits['find'],
                typical_wallet=median(row[1] for row in w.wealth),
                high_wallet=median(row[2] for row in w.wealth),steel=w.hits['smelt'])


def report(w,reader,market):
    yield f"Зерно {w.seed}. Все суммы в монетах за {w.d.YEARS} лет."
    yield f'Хлеб и один дорожный рацион — {w.d.LOAF} мон. за штуку. Запас зерна для деревни — {w.d.GRAIN_LOT} мон.'
    yield 'Фактические сделки. Количество, минимум, медиана, максимум'
    for key,label in LABELS.items():
        row=market['prices'].get(key)
        yield f"{label} — "+(' / '.join(str(row[k]) for k in ('n','low','median','high')) if row else 'сделок нет')
    yield ''
    paid=sum(e.kind=='join' and e.delta.get('fee',0)>0 for e in w.log[1:])
    volunteers=sum(bool(e.delta.get('volunteer')) for e in w.log[1:] if e.kind=='join')
    blocked=sum(bool(e.delta.get('blocked')) for e in w.log[1:] if e.kind=='decline')
    yield f'Оплаченных договоров — {paid}. Добровольцев — {volunteers}. Предложений сверх бюджета — {blocked}.'
    yield f"Медиана годовых медиан наличности взрослых перед ярмаркой — {market['typical_wallet']}."
    yield f"Та же оценка по 90-му процентилю — {market['high_wallet']}."
    yield 'Работа здесь означает отдельный заказ. Годовая выручка и свободные сбережения отличаются.'
    yield f"Верхние 20% жителей без правителей — {market['top20']:.1%} личных денег (медиана по годам)."
    yield f"Минимальное отношение средств правителя к деньгам его подданных — {market['smallest_ratio']:.2f}."
    yield f"Налогов собрано — {market['levies']}. Покупок мечей за счёт казны — {market['royal_sales']}."
    yield f"Выплавок редкого металла — {market['steel']}. Клинков выковано — {market['forged']}, осталось — {market['preserved']}."
    for item in w.goods.values():
        if item.kind!='blade':
            continue
        made=w.log[item.source]
        yield ''
        yield f"Клинок №{item.id}. Ковка №{made.id}, год {made.t//4+1}, мастер {reader.names[made.a]}."
        yield f"Материал №{item.parent}, плавка №{made.delta['metal']}."
        for e in w.log[made.id+1:]:
            d=e.delta
            if d.get('lot')==item.id and e.kind=='delivery':
                yield f"  {date(e.day)}. Меч доставлен. Получатель — {reader.names[e.a]}, дней в пути — {d['days']}."
            if d.get('lot')!=item.id or e.kind not in ('sale','bequest','cache','find'):
                continue
            yield f"  {date(e.day)}, №{e.id}. {reader.event(e.id,0,set())}"
            if e.kind!='sale':
                continue
            if d['freight']:
                yield f"    Из выручки на перевозку ушло монет — {d['freight']}."
            if d['costs']:
                c=d['costs']
                yield (f"    Материал {c['raw']} + сталь {c['steel']} + труд {c['labour']} "
                       f"+ редкость {c['rarity']} = {d['ask']}.")
            yield (f"    Заявок {d['bidders']}, вторая ставка {d['second'] or 'отсутствует'}, "
                   f"потолок покупателя {d['limit']}, заплачено {d['price']}.")
            yield f"    Личных денег до сделки {d['before']}, после {d['after']}. Из казны {d['royal']}. Источники уплаченных монет"
            sources=Counter()
            for j,amount in d['funds'].items():
                sources[w.log[j].kind if j else 'background']+=amount
            labels=dict(commission='казна',background='старт и доходы хозяйства',inherit='наследство',work='работа',
                        sale='торговля',ransom='выкуп',borrow='заём',rob='грабёж',settle='возврат долга',
                        bribe='плата за побег',refund='возвращённые деньги',smelt='сталь',
                        outfit='обычные заказы',trade='продажа артефакта')
            labels['pass']='доход от артефакта'
            yield '    '+', '.join(f"{labels.get(k,k)} — {v}" for k,v in sources.items())
        changes=[n for n,edge,user,side,p in w.duel_effects()
                 if w.log[edge].delta.get('lot')==item.id]
        if changes:
            yield '  Меч изменил исход боёв — '+', '.join('№'+str(n) for n in changes)+'.'
        owner=(f"{reader.names[item.owner]} (житель №{item.owner})" if item.owner else
               f"хранится без владельца в месте «{w.d.PLACES[w.vault[item.id]]}»")
        yield f"  В конце века — {owner}."
