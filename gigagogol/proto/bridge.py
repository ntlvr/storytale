"""Мост между страницей прототипа и движком. Живёт в Pyodide внутри worker.js, сам ничего не придумывает: только зовёт engine.Shelf.

ЦИКЛ: index.html -> worker.js -> call(строка JSON) -> Shelf.next_question() / Shelf.write() -> строка JSON -> index.html.
Память полки (shelf.past) каждый раз уходит странице, та хранит её в localStorage и отдаёт обратно в start().
"""
import json

import engine

PACK = engine.Pack('/g/pack')
SHELF = None                                             # создаёт start()
WHO = ('герой', 'враг', 'помощник')                      # к чьим именам показываем сноску, кроме вещи; см. page()
AHEAD = {}                                               # вопросы, посчитанные заранее: {ответы и навыки: (вопрос, жребий после него)}, см. guess()


HURRY = 0.5                                              # сколько секунд полка ищет ответы на вопрос, если он не готов заранее: игрок ждёт не больше секунды, см. ask()


def start(seed, memory, style, plot):
    """Новая полка или полка из сохранения. memory = Shelf.past прошлого раза."""
    global SHELF
    SHELF = engine.Shelf(PACK, seed, style=style, plot=plot, memory=memory)
    return {'heroes': len(PACK.objects['герой'])}


def talents(skills):
    """Навыки с ползунков страницы -> полка. skills = {'spark': Креативность, 'people': Персонажи, 'talk': Диалоги}, все 0..100. Имена «персонажи» и
    «диалоги» знает только пакет (pack.txt «навыки»). Диалоги с 65 ставят вперёд победу разговором (events.txt стержень_победа_словом)."""
    SHELF.spark, SHELF.skills = skills.get('spark', 50), {'персонажи': skills.get('people', 50), 'диалоги': skills.get('talk', 50)}


def plot_for(plot, sad):
    """Галочка «Без хороших концовок» (sad): полка берёт только концы рода «цена». У новичка (6 карточек) таких нет, поэтому книга
    вырастает до самого короткого объёма, где они есть: границы из [объём …], рода из «доля_родов» в pack.txt. -> навык Сюжет для движка."""
    SHELF.only = 'цена' if sad else None
    able = [r.partition(':')[0].strip() for r in PACK.conf['доля_родов'].split('|')[1:] if 'цена' in r.split()]
    return max(plot, min(int(dict(PACK.volumes)[v]['от']) for v in able)) if sad else plot


def guess(*args):
    """Считает вопрос заранее, пока игрок читает прошлый: worker.js зовёт для каждого варианта ответа. args = те же, что у ask().
    За один вызов — не больше одной новой сборки (engine.Pause), чтобы нажатие игрока её не ждало. -> True, если вопрос готов; False — позвать ещё раз:
    собранное раньше полка помнит, и счёт дойдёт на шаг дальше. Жребий полки возвращаем на место, а то, что вышло, лежит в AHEAD до ask():
    игрок получит ровно тот же вопрос, что и без подсказки, только сразу."""
    key = json.dumps(args, ensure_ascii=False)
    if key in AHEAD:
        return True
    was, SHELF.pause = SHELF.rnd.getstate(), 1
    try:
        AHEAD[key] = question(*args), SHELF.rnd.getstate()
        return True
    except engine.Pause:
        return False
    finally:
        SHELF.pause = None
        SHELF.rnd.setstate(was)


def ask(*args):
    """Следующий вопрос: готовый из AHEAD или посчитанный сейчас. Прочие заготовки были для других ответов, их выбрасываем. -> см. question()"""
    ahead = AHEAD.pop(json.dumps(args, ensure_ascii=False), None)
    AHEAD.clear()
    if ahead:
        SHELF.rnd.setstate(ahead[1])
        return ahead[0]
    SHELF.hurry = HURRY                                  # часы только здесь: заготовке guess() спешить некуда
    try:
        return question(*args)
    finally:
        SHELF.hurry = None


def warm(turn, plot, sad=False, skills={}):
    """Готовит карточки одной черты героя, пока игрок читает: turn = номер черты в пакете. Дальше их помнит PACK.pools (engine.available()),
    и любой вопрос с этой чертой сразу в разы короче. Зовёт worker.js в самом конце очереди заготовок. -> сколько черт всего."""
    talents(skills)
    traits = list(PACK.objects['мечта'].items())
    ident, own = traits[turn]
    engine.available(PACK, {'герой': own['чья'].split()[0], 'мечта': ident}, plot_for(plot, sad), SHELF.skills)
    return len(traits)


def question(picks, plot, sad=False, skills={}):
    """picks = [[категория, id, выпало ли само], …] уже сделанных выборов -> следующий вопрос и варианты; первый вопрос всегда герой, и показываем всех.
    phrase = фраза-синопсис с пропуском: [[категория, слова перед куском, кусок или null], …] (engine.premise()); piece = чем вариант заполнит пропуск."""
    turn = len(SHELF.past)                               # формулировки фразы свои у каждой книги; в write() книга уже на полке, там минус один
    talents(skills)                                      # от Креативности зависит, что предлагают
    chosen, SHELF.plot, auto = {p[0]: p[1] for p in picks}, plot_for(plot, sad), None               # от Сюжета зависят и длина книги, и вопросы: у новичка помощника нет
    if not picks:
        cat, ids = PACK.first, SHELF.options(PACK.first, {}, len(PACK.objects[PACK.first]))   # все герои сразу
    else:
        cat, ids, auto = SHELF.ask(picks)              # черту, про которую не спросили, движок вписывает сам (PV: фраза живая с первого ответа)
        chosen = PACK.settle({**chosen, **dict([auto] if auto else [])})
    piece = lambda i: next((p for c, _, p in engine.premise(PACK, [*chosen.items(), (cat, i)], turn=turn) if c == cat), None) or PACK.label(cat, i)
    return {'cat': cat, 'auto': auto, 'phrase': engine.premise(PACK, list(chosen.items()), cat, turn), 'options': [
        {'id': i, 'piece': piece(i), 'label': PACK.label(cat, i), 'name': PACK.objects[cat][i].get('имя', '').split('|')[0], 'face': PACK.objects[cat][i].get('основа', '').split(' ')[-1]}
        for i in ids]}


def write(picks, style, plot, adult=True, sad=False, skills={}):
    """adult = галочка «без цензуры», sad = «без хороших концовок» (plot_for). Собирает книгу по выборам игрока -> название, кто внутри, строки, новая память полки."""
    AHEAD.clear()
    talents(skills)
    SHELF.style, SHELF.plot, SHELF.adult = style, plot_for(plot, sad), adult
    cards, lines = SHELF.write([tuple(p) for p in picks])
    if cards is None:
        return {'error': 'Из таких выборов книга не собралась. Выбери что-нибудь другое.'}
    ids = engine.ids_of(PACK, cards)
    get = lambda c: PACK.objects[c][ids[c]]
    hero = get('герой')
    return {'title': f"{hero['ярлык'].capitalize()} {hero['имя'].split('|')[0]}: {get('беда')['ярлык']}",
            'hero': hero.get('характер', ''), 'face': hero.get('основа', '').split(' ')[-1],
            'enemy': get('враг')['полное'].split('|')[0], 'friend': get('помощник')['полное'].split('|')[0] if 'помощник' in ids else '',
            'phrase': engine.synopsis(PACK, [tuple(p[:2]) for p in picks], ids, len(SHELF.past) - 1), 'key': ids['мечта'], **page(cards, lines), 'swap': others()}


def thing(ident):
    """Вещь для страницы: [id, название, сноска]. Сноску из редкости и свойств собирает engine.note()."""
    return [ident, PACK.objects['вещь'][ident]['полное'].split('|')[0], engine.note(PACK, 'вещь', ident)]


def page(cards, lines):
    """То, что меняется и при замене вещи: строки, пометки для сносок и память полки. Зовут write() и swap(), читает index.html marked().
    marks = на каждую строку [[с какой буквы, по какую], …] для вещи и [[с, по, категория], …] для персонажа (WHO);
    thing = сама вещь или None; who = {категория: [имя, сноска]} для тех, кого можно нажать.
    Персонажей помечаем до конца книги (PV 2026-12-23), но погибшего или превращённого уже нет: сноска о привычках звучала бы нелепо.
    С какого шага, говорит поле «сноски_до: категория шаг, …» у [конец …] пакета. Вещь помечаем везде."""
    ids = engine.ids_of(PACK, cards)
    who = {c: [PACK.objects[c][ids[c]]['имя'].split('|')[0], engine.note(PACK, c, ids[c])] for c in WHO if c in ids and 'сноска' in PACK.objects[c][ids[c]]}
    gone = PACK.objects['конец'].get(ids.get('конец'), {}).get('сноски_до', '')
    gone = {c: int(step) for c, step in (g.split() for g in gone.split(',') if g.strip())}
    marks = [[[a, b] if c == 'вещь' else [a, b, c] for a, b, c, _ in row if c == 'вещь' or c in who and cards[k]['step'] < gone.get(c, 99)]
             for k, row in enumerate(engine.annotate(PACK, cards, lines))]
    return {'lines': lines, 'marks': marks, 'thing': thing(ids['вещь']) if 'вещь' in ids else None, 'who': who, 'memory': SHELF.past}


def others():
    """На что можно заменить вещь в только что написанной книге: до трёх [id, название, сноска] (Shelf.others())."""
    got = SHELF.others()
    return [thing(i) for i in got[2]] if got else []


def swap(ident):
    """Игрок заменил вещь в последней книге. -> те же поля, что меняются в write(); предлагаем и прежнюю вещь, чтобы можно было вернуть."""
    AHEAD.clear()                                        # память полки изменилась
    before = engine.ids_of(PACK, SHELF.last['cards'])['вещь']
    cards, lines = SHELF.swap(ident)
    if not cards:
        return {'error': 'Эта вещь сюда не подходит.'}
    return {**page(cards, lines), 'swap': [thing(before), *[t for t in others() if t[0] != before][:2]]}


def call(message):
    """Единственный вход для worker.js: {"do": имя, "args": […]} -> JSON с ответом."""
    m = json.loads(message)
    return json.dumps({'start': start, 'ask': ask, 'guess': guess, 'warm': warm, 'write': write, 'swap': swap}[m['do']](*m['args']), ensure_ascii=False)
