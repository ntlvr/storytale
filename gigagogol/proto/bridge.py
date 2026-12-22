"""Мост между страницей прототипа и движком. Живёт в Pyodide внутри worker.js, сам ничего не придумывает: только зовёт engine.Shelf.

ЦИКЛ: index.html -> worker.js -> call(строка JSON) -> Shelf.next_question() / Shelf.write() -> строка JSON -> index.html.
Память полки (shelf.past) каждый раз уходит странице, та хранит её в localStorage и отдаёт обратно в start().
"""
import json

import engine

PACK = engine.Pack('/g/pack')
SHELF = None                                             # создаёт start()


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


def ask(picks, plot, sad=False, skills={}):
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
    """То, что меняется и при замене вещи: строки, пометки для сносок и память полки.
    marks = на каждую строку [[с какой буквы, по какую], …], где названа вещь; thing = сама вещь или None. Сноски к героям появятся,
    когда у них будет поле «сноска»: пока подсвечиваем только вещи."""
    ident = engine.ids_of(PACK, cards).get('вещь')
    marks = [[[a, b] for a, b, c, _ in row if c == 'вещь'] for row in engine.annotate(PACK, cards, lines)] if ident else []
    return {'lines': lines, 'marks': marks, 'thing': thing(ident) if ident else None, 'memory': SHELF.past}


def others():
    """На что можно заменить вещь в только что написанной книге: до трёх [id, название, сноска] (Shelf.others())."""
    got = SHELF.others()
    return [thing(i) for i in got[2]] if got else []


def swap(ident):
    """Игрок заменил вещь в последней книге. -> те же поля, что меняются в write(); предлагаем и прежнюю вещь, чтобы можно было вернуть."""
    before = engine.ids_of(PACK, SHELF.last['cards'])['вещь']
    cards, lines = SHELF.swap(ident)
    if not cards:
        return {'error': 'Эта вещь сюда не подходит.'}
    return {**page(cards, lines), 'swap': [thing(before), *[t for t in others() if t[0] != before][:2]]}


def call(message):
    """Единственный вход для worker.js: {"do": имя, "args": […]} -> JSON с ответом."""
    m = json.loads(message)
    return json.dumps({'start': start, 'ask': ask, 'write': write, 'swap': swap}[m['do']](*m['args']), ensure_ascii=False)
