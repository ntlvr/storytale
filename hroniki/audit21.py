"""Журнальная сверка миров на одинаковых зёрнах. Не запускает симуляцию и поиск."""
from collections import Counter, defaultdict
from statistics import mean, median

from packs.fantasy.bestiary import HEROES, SPECIES
from packs.fantasy.craft_data import LABELS, TRADES


def _parent(log, event, role):
    return next((log[n] for n, tag in event.refs.items() if tag == role), None)


def _followups(log, event):
    """Прямой ответ, наём, поручение правителя или завершение поездки за выкупом."""
    for n, role in event.refs.items():
        if role == 'preparation' and log[n].kind == 'rethink':
            yield n
        elif role == 'peril' and event.kind == 'summons' and log[n].kind == 'rethink':
            yield n
        elif role == 'motive' and event.kind in ('attack', 'risk'):
            parent = log[n]
            if parent.kind == 'rethink' and parent.why == 'hire' and parent.b == event.a:
                yield n
            if parent.kind == 'summons':
                petition = _parent(log, parent, 'peril')
                if petition and petition.kind == 'rethink' and petition.why == 'petition':
                    yield petition.id
        elif role == 'arrival' and event.kind in ('trade', 'bribe', 'ransom', 'deny'):
            trip = log[n].delta.get('journey')
            if trip and log[trip].kind == 'depart':
                prep = _parent(log, log[trip], 'preparation')
                if prep and prep.kind == 'rethink':
                    yield prep.id


def _refusals(refused, replies, outcomes, deaths, preparations):
    """Судьба каждого отказа до первого боя или мирной сделки по той же цели."""
    by_method = defaultdict(Counter)
    by_reply = Counter()
    actions = Counter()
    # Если после подготовки снова отказались, конец цепочки уже известен.
    finals = {}
    for risk in reversed(refused):
        answers = replies[risk.id]
        method = (answers[0].delta.get('method') or answers[0].why) if answers else risk.delta.get('method')
        rec = by_method[method or 'unknown']
        rec['refused'] += 1
        rec['replies'] += len(answers)
        rec['unanswered'] += int(not answers)
        ends = []
        for answer in answers:
            by_reply[answer.why] += 1
            for event in preparations[answer.id]:
                actions[event.kind] += 1
                if event.kind in ('trade', 'bribe', 'ransom', 'deny'):
                    ends.append(event)
                elif event.b == risk.b and event.kind == 'attack' and event.id in outcomes:
                    ends.append(event)
                elif event.b == risk.b and event.kind == 'risk' and event.id in finals:
                    ends.append(finals[event.id])
        if ends:
            end = finals[risk.id] = min(ends, key=lambda e: e.id)
            if end.kind == 'attack':
                result = outcomes[end.id]
                rec['won' if result.a == end.a else 'lost'] += 1
                rec['delegated'] += int(risk.a != end.a)
                rec['dead'] += int(risk.a in deaths[result.id])
            else:
                rec['denied' if end.kind == 'deny' else 'deal'] += 1
        else:
            rec['no_result'] += 1
    return dict(by_method), by_reply, actions


def audit(w):
    """Только данные приведённого журнала. Число книг добавляет вызывающий код."""
    log = w.log
    totals, wins, wishes, unusual = Counter(), Counter(), Counter(), Counter()
    chances, beasts, activities = defaultdict(list), defaultdict(Counter), defaultdict(Counter)
    refusals, risks, refused = Counter(), Counter(), []
    replies, preparations = defaultdict(list), defaultdict(list)
    outcomes, deaths = {}, defaultdict(set)
    details = defaultdict(Counter)
    for e in log:
        if not e:
            continue
        kind, why, d = e.kind, e.why, e.delta
        if kind in ('dead_rise', 'bind_body', 'leave_legion', 'defy_order', 'bind_freed',
                    'bind_struggle', 'bind_counter', 'bind_price', 'wolf_answer', 'redirect'):
            totals[kind] += 1
            if kind in ('bind_struggle', 'bind_price', 'wolf_answer', 'redirect'):
                details[kind][why] += 1
            elif kind == 'bind_counter' and d.get('held'):
                totals['held'] += 1
        elif kind == 'harm_choice' and why in ('beast', 'restrained'):
            totals[why] += 1
        elif kind == 'wish':
            totals['wishes'] += 1
            if why == 'glory':
                # На старых этапах запись не фиксировала профессию в момент выбора.
                trade = d.get('trade')
                if not trade:
                    totals['inferred_trade'] += 1
                    trade = TRADES[w.p[e.a].job]
                wishes[trade] += 1
                totals['glory'] += 1
                if trade not in HEROES:
                    totals['unusual'] += 1
                    if d.get('inspiration'):
                        totals['inspired'] += 1
                        unusual[log[d['inspiration']].kind] += 1
        elif kind == 'risk':
            action = 'hunt_people' if why == 'hunt' and e.b and not w.p[e.b].beast else why
            risks[action] += 1
            if d.get('accept') is False:
                refusals[action] += 1
                refused.append(e)
        elif kind == 'rethink':
            risk = _parent(log, e, 'risk')
            if risk and risk.kind == 'risk' and risk.a == e.a:
                replies[risk.id].append(e)
        elif kind == 'attack':
            totals['fights'] += 1
            if why == 'ambush':
                beasts[d['species']]['ambush'] += 1
                activities[d['activity']]['ambush'] += 1
        elif kind == 'win':
            attack = _parent(log, e, 'contest')
            if not attack or attack.kind != 'attack':
                continue
            outcomes[attack.id] = e
            beast = w.p[attack.b].beast
            key = attack.why
            if beast:
                key = 'hunt' if key == 'hunt' else 'beast_other'
            elif key == 'hunt':
                key = 'hunt_people'
            if key in CHANCES:
                chances[key].append(d['probability'])
                wins[key] += int(e.a == attack.a)
            if d.get('wild'):
                detail=d['wild']
                role='party' if detail['team'] else 'skilled' if detail['qualified'] or detail['training'] else 'alone'
                segment=('victim_' if key=='ambush' else 'hunter_')+role
                chances[segment].append(1-d['probability'] if key=='ambush' else d['probability'])
                wins[segment]+=int((e.a==attack.a)!=(key=='ambush'))
            if key == 'hunt' and d.get('wild'):
                wild = d['wild']
                totals['wild'] += 1
                totals['qualified'] += int(wild['qualified'])
                totals['team'] += int(bool(wild['team']))
                totals['trained'] += int(bool(wild['training']))
        elif kind == 'kill':
            totals['kills'] += 1
            blow = _parent(log, e, 'blow')
            if blow and blow.kind == 'win':
                deaths[blow.id].add(e.b)
            species = w.p[e.a].beast
            if not species or w.p[e.b].beast:
                continue
            attack = _parent(log, blow, 'contest') if blow and blow.kind == 'win' else None
            species_row = beasts[species]
            species_row['killed'] += 1
            if attack and attack.why == 'ambush' and e.b == attack.b:
                species_row['ambushed'] += 1
                activities[attack.delta['activity']]['killed'] += 1
            elif blow and blow.kind == 'peril' and blow.b == e.b:
                species_row['peril'] += 1
                activities[blow.why]['killed'] += 1
            else:
                species_row['hunters' if attack and attack.why == 'hunt' and attack.a == e.b
                            else 'others'] += 1
                continue
            totals['civilians'] += 1
        if refused and kind in ('risk', 'attack', 'depart', 'summons', 'deny', 'ransom', 'bribe', 'trade'):
            for n in set(_followups(log, e)):
                preparations[n].append(e)
    methods, answers, actions = _refusals(refused, replies, outcomes, deaths, preparations)
    return dict(seed=w.seed, stage=w.stage, checksum=w.checksum, fights=totals['fights'],
                kills=totals['kills'], totals=totals, chances=dict(chances), wins=wins,
                beasts=dict(beasts), activities=dict(activities), glory=wishes, inspiration=unusual,
                risks=risks, refusals=refusals, methods=methods, answers=answers, actions=actions,
                details=dict(details))


CHANCES = dict(hunt='Охота на чудовище', beast_other='Другие нападения на чудовище',
               ambush='Засада, нападает чудовище', hunt_people='Охота на человека',
               duel='Поединок', relic='Захват реликвии', revolt='Мятеж', rule='Борьба за власть',
               claim='Притязание на престол')
ACTIVITIES = dict(herbs='Сбор трав', timber='Лесные работы', flock='Выпас скота',
                  herd='Уход за лошадьми', ore='Добыча руды', fish='Рыбная ловля',
                  bridge='Переход через мост', bite='Укус вне боя')
TERMS = dict(CHANCES, work='Заработок', betray='Предательство', aid='Помощь в бою', avenge='Месть', bridge='Мост', cleanse='Очищение',
             convoy='Сопровождение', egg='Яйцо', escape='Побег', evacuate='Эвакуация',
             explore='Разведка руин', frost='Стужа', join='Вступление в отряд', raid='Набег',
             recover='Возврат утраченного', rob='Ограбление', save='Спасение', seal='Печать',
             souls='Души', tribute='Дань', underworld='Царство мёртвых', undying='Бессмертие',
             arm='Улучшить оружие', bribe='Подкуп', decline='Отказ вступить в отряд',
             hire='Нанять охотника', petition='Обратиться к правителю', ransom='Выкуп',
             recruit='Позвать помощника', retreat='Отступить', shame='Отказ со стыдом',
             stand_aside='Не вмешиваться', train='Тренировка', trade='Торговля',
             attack='Нападение', risk='Новая оценка', deny='Отказ в сделке', depart='Поездка',
             summons='Вызов охотника', unknown='Нет ответа', legion='Войско', service='Работа',
             guard='Сторожить', learn='Учёба', rich='Богатство', serve='Служба', relic='Реликвия',
             bargain='Деньги', sacrifice='Жертва', legend_told='Легенда', win='Победа',
             hero_promotion='Повышение')


def _pct(n, d):
    return f'{n / d:.1%}' if d else '—'


def _description(values):
    return f'{sum(values)} / {mean(values):.2f} / {median(values):g}' if values else '—'


def _chance(rows, keys):
    samples = [p for row in rows for key in keys for p in row['chances'].get(key, ())]
    if not samples:
        return '—'
    wins = sum(row['wins'].get(key, 0) for row in rows for key in keys)
    return f'{median(samples):.1%} / {mean(samples):.1%} / {wins/len(samples):.1%} / {len(samples)}'


def _table(lines, labels, body):
    lines.extend(['| ' + ' | '.join(labels) + ' |', '|---|' + '---:|' * (len(labels)-1)])
    lines.extend('| ' + ' | '.join(map(str, cells)) + ' |' for cells in body)
    lines.append('')


def _sum(rows, field, key):
    return sum(r[field].get(key, 0) for r in rows)


def _counts(rows, field, key, names):
    return ' / '.join(str(sum(r[field].get(key, {}).get(k, 0) for r in rows)) for k in names)


def summary(rows):
    """Отчёт по всем переданным этапам и зёрнам, совместим с JSON-перезагрузкой."""
    if not rows:
        return '# Сравнение миров\n\nНет данных.\n'
    groups = defaultdict(list)
    for r in sorted(rows, key=lambda r: (r['stage'], r['seed'])):
        groups[r['stage']].append(r)
    lines = ['# Сравнение миров', '']
    headers = []
    for stage, batch in groups.items():
        seeds = [r['seed'] for r in batch]
        if len(set(seeds)) != len(seeds):
            raise ValueError(f'Повтор зерна на этапе {stage}')
        shown = f'{min(seeds)}–{max(seeds)}' if len(seeds)>1 and max(seeds)-min(seeds)+1 == len(seeds) else ', '.join(map(str, seeds))
        headers.append(f'Этап {stage}')
        lines.append(f'- Этап {stage} · миров {len(seeds)} · зёрна {shown}')

    def compare(label, keys, fn):
        _table(lines, [label, *headers], ([title, *(fn(batch, key) for batch in groups.values())]
                                         for key, title in keys.items()))

    def names(field, glossary=None):
        return {k: (glossary or TERMS).get(k, k) for k in sorted({k for r in rows for k in r[field]})}

    lines.extend(['', '## Бои, убийства и книги', '',
                  'В ячейках даны сумма, среднее и медиана на мир. Один бой соответствует одной записи attack. '
                  'Убийства включают гибель чудовищ. Книги подсчитаны отдельно от журнала.', ''])
    compare('Показатель', dict(fights='Бои', kills='Убийства', books='Фэнтези без общих героев и событий',
                               long='Из них по 8–12 карточек',romance='Любовные книги'),
            lambda batch, key: _description([r[key] for r in batch]) if all(key in r for r in batch) else '—')
    baseline = {r['seed']: r['books'] for r in next(iter(groups.values())) if 'books' in r}
    for stage, batch in list(groups.items())[1:]:
        change = [r['books']-baseline[r['seed']] for r in batch if 'books' in r and r['seed'] in baseline]
        if change:
            lines.extend([f'Этап {stage} относительно {next(iter(groups))} на {len(change)} общих зёрнах. '
                          f'Изменение числа книг фэнтези {sum(change):+d}, в среднем {mean(change):+.2f} на мир. '
                          f'Меньше книг в {sum(d < 0 for d in change)} мирах, столько же в {change.count(0)}, '
                          f'больше в {sum(d > 0 for d in change)}.', ''])

    lines.extend(['## Шанс нападающего', '',
                  'Медиана и среднее вероятности из win, фактическая доля побед и число боёв. '
                  'Каждый завершённый бой имеет одинаковый вес. В засаде измеряется шанс чудовища. '
                  'Прочерк означает, что наблюдений нет.', ''])
    compare('Вид боя', {'beast': 'Все нападения людей на чудовищ', **CHANCES},
            lambda batch, key: _chance(batch, ('hunt', 'beast_other') if key == 'beast' else (key,)))
    lines.extend(['Вероятность победы человека против диких чудовищ с записью wild. В засадах считаем шанс жертвы. В каждой строке медиана, среднее, доля побед, число схваток.', ''])
    compare('Люди',dict(hunter_alone='Нападали без подготовки и спутников',hunter_skilled='Нападали подготовленными в одиночку',
                         hunter_party='Нападали отрядом',victim_alone='Попали в засаду без подготовки в одиночку',
                         victim_skilled='Попали в засаду подготовленными',victim_party='Отбивались отрядом'),
            lambda batch,key:_chance(batch,(key,)))
    lines.extend(['Подготовка участников охоты на чудовищ по данным wild. Признаки могут сочетаться.', ''])
    compare('Охоты', dict(wild='Есть данные', qualified='Подготовленный охотник', team='С помощниками',
                          trained='С тренировкой'), lambda batch, key: _sum(batch, 'totals', key))

    lines.extend(['## Решения об опасности', '', 'Отказы / оценки риска / доля отказов. '
                  'Если оценок нет, журнал этого этапа не даёт оснований судить о доле отказов.', ''])
    def risk_cell(batch, key):
        n = _sum(batch, 'refusals', key) if key else sum(sum(r['refusals'].values()) for r in batch)
        d = _sum(batch, 'risks', key) if key else sum(sum(r['risks'].values()) for r in batch)
        return f'{n} / {d} / {_pct(n, d)}'

    compare('Дело', {'': 'Всего', **names('risks')}, risk_cell)
    compare('Отказы на мир', {'refusals': 'Сумма / среднее / медиана'},
            lambda batch, key: _description([sum(r[key].values()) for r in batch]))
    if any(r['methods'] for r in rows):
        lines.extend(['Каждая оценка перед дорогой или боем считается отдельно. Учитывается первый связанный '
                      'бой против той же цели или результат сделки. Один бой может завершить несколько отказов '
                      'после последовательных попыток подготовки. Через наём или поручение правителя '
                      'учитывается победа исполнителя. Последний столбец относится к самому отказавшемуся.', ''])
        columns = ('refused', 'replies', 'won', 'lost', 'deal', 'denied', 'no_result', 'delegated', 'dead')
        body = []
        for stage, batch in groups.items():
            for method, title in names('methods').items():
                counts = Counter()
                for r in batch:
                    counts.update(r['methods'].get(method, {}))
                if counts:
                    body.append([f'{stage} · {title}', *(counts[k] for k in columns)])
        _table(lines, ['Способ', 'Отказы', 'Ответы', 'Победы', 'Поражения', 'Сделка', 'Отклонена',
                       'Без боя или сделки', 'Из боёв поручено', 'Погиб'], body)
        if any(r['actions'] for r in rows):
            compare('Действия после подготовки', names('actions'), lambda batch, key: _sum(batch, 'actions', key))

    lines.extend(['## Жертвы чудовищ', '',
                  'Мирными считаются цели засады и прямые жертвы опасности вне боя. '
                  'Охотники, мстители, спасатели и помощники сюда не входят. Учтены только убийства людей.', ''])
    def civilians(batch, species):
        if species == 'all':
            return _description([r['totals'].get('civilians', 0) for r in batch])
        counts = [r['beasts'].get(species, {}) for r in batch]
        return _description([x.get('ambushed', 0) + x.get('peril', 0) for x in counts])

    other=dict(devil='дьявол',dryad='дриада',ember='феникс',ogre='огр',spirit='джинн')
    species = {k: SPECIES.get(k, {}).get('title', other.get(k,k)) for k in sorted(set(SPECIES) | set(names('beasts')))}
    compare('Мирные · сумма / среднее / медиана', {'all': 'Все виды', **species}, civilians)
    lines.extend(['Засады считаются отдельно от их исхода. Погибшие в засадах и вне боя '
                  'вместе составляют число мирных жертв в предыдущей таблице.', ''])
    body = []
    for k, title in species.items():
        for stage, batch in groups.items():
            counts = Counter()
            for r in batch:
                counts.update(r['beasts'].get(k, {}))
            if counts:
                body.append([f'{title} · {stage}', *(counts[key] for key in
                             ('ambush', 'ambushed', 'peril', 'hunters', 'others', 'killed'))])
    if body:
        _table(lines, ['Вид · этап', 'Засады', 'Погибли в засаде', 'Вне боя', 'На охоте',
                       'Прочие', 'Всего погибло'], body)
    if any(r['activities'] for r in rows):
        compare('Занятие · засады / погибшие', names('activities', ACTIVITIES),
                lambda batch, key: _counts(batch, 'activities', key, ('ambush', 'killed')))

    lines.extend(['## Мечты о славе', '',
                  'Учитываются события wish. Если ремесло не записано, оно восстановлено по профессии '
                  'в конце наблюдения. К боевым ремёслам отнесены охота, воинское дело и чародейство.', ''])
    compare('Показатель', dict(wishes='Все мечты', glory='О славе', inferred_trade='Ремесло восстановлено',
                               unusual='О славе вне боевых ремёсел', inspired='Из них с известным поводом'),
            lambda batch, key: _sum(batch, 'totals', key))
    if any(r['glory'] for r in rows):
        compare('Ремесло мечтающего о славе', names('glory', LABELS), lambda batch, key: _sum(batch, 'glory', key))
    if any(r['inspiration'] for r in rows):
        compare('Повод вне боевых ремёсел', names('inspiration'), lambda batch, key: _sum(batch, 'inspiration', key))

    lines.extend(['## Войско мёртвых и сопротивление', '',
                  'В доле уходов знаменатель — поднятые в войско (dead_rise). '
                  'Поднятые для работы в это число не входят.', ''])
    def departures(batch, key):
        left, raised = (_sum(batch, 'totals', name) for name in ('leave_legion', 'dead_rise'))
        return f'{left} / {raised} / {_pct(left, raised)}'

    compare('Ушли / подняты / доля', {'legion': 'Войско'}, departures)
    compare('Сумма / среднее / медиана на мир',
            dict(leave_legion='Уходы', bind_body='Подняты для работы', defy_order='Ослушались приказа',
                 bind_struggle='Попытки сопротивления', bind_counter='Ответы хозяина', held='Удержал',
                 bind_price='Заплатили за освобождение', bind_freed='Освободились после смерти хозяина',
                 beast='Действия оборотня', wolf_answer='Ответили оборотню', restrained='Сдержали оборотня',
                 redirect='Сменили цель'),
            lambda batch, key: _description([r['totals'].get(key, 0) for r in batch]))
    for kind, title in [('bind_struggle', 'Сопротивление'), ('bind_price', 'Цена'),
                        ('wolf_answer', 'Ответ оборотню'), ('redirect', 'Новая цель')]:
        keys = sorted({k for r in rows for k in r['details'].get(kind, {})})
        if keys:
            compare(title, {k: TERMS.get(k, k) for k in keys},
                    lambda batch, key: _counts(batch, 'details', kind, [key]))
    return '\n'.join(lines)
