"""Собирает граф из журнала и озвучивает его после выбора пути.

Имена помечены внутри предложений. Это позволяет считать именно людей,
а не совпавшие строки в разных падежах, и представить героя при первом
упоминании. В выдачу и файл проверки разметка не попадает.
"""
import re
from dataclasses import replace
from functools import lru_cache

from engine.runtime import YEAR
from modules.endings import Graph
from ...telling.russian import Reader, form
from . import events, magic, beasts
from .history import History


NAME = re.compile(r'@(\d+)([a-z])@')
KIN = {'муж','жена','сын','дочь','отец','мать','брат','сестра','дед','бабушка',
       'внук','внучка','друг','подруга'}
IRREGULAR = {'мать': ('матери','матери','мать','матерью'),
             'отец': ('отца','отцу','отца','отцом'),
             'дочь': ('дочери','дочери','дочь','дочерью'),
             'друг': ('друга','другу','друга','другом'),
             'внук': ('внука','внуку','внука','внуком'),
             'жена': ('жены','жене','жену','женой'),
             'упырь': ('упыря','упырю','упыря','упырём')}


def inflect(word, case):
    if case == 'n':
        return word
    if word in IRREGULAR:
        return IRREGULAR[word]['gdai'.index(case)]
    return form(word, case)


# Хозяйственные проводки, общие предыстории, проверка силы и публика
# не устанавливают причинность. Непонятная запись обрывает путь. Проходим
# насквозь лишь служебное подтверждение уже записанного действия.
BRIDGES = {
    'win': {'contest'}, 'banish42': {'verdict'}, 'pact_due': {'cause'}, 'maim': {'cause'}, 'harm_trigger': {'burden'},
    'threat_carried': {'refusal','incident'}, 'threat_reply': {'demand'},
    'fury': {'incident','cause','trigger','refusal','attack','betrayal','battle'},
    'plea': {'cause'}, 'blood_feud': {'cause'}, 'summons': {'peril','bounty'},
    'letter': {'report'}, 'news': {'report'}, 'harm_choice': {'burden'},
    'grief': {'loss'}, 'bereaved': {'loss'}, 'magic_work': {'source'},
    'magic_shift': {'source'}, 'harm_effect': {'burden'},
}
EXCLUDE = set('training practice funds road arrival departure_risk risk preparation title '
              'history earlier experience notes witness training previous practice '
              'delivery paid blade weapon armor company last rival previous_attempt'.split())
SKIP = set('leg work depart arrive plot_rent legend_told deed_belief practice post_leg '
           'consider returns freight_leg relief_cart winter_food outfit no_trip send soup '
           'migration apprenticeship citizenship move rethink forecast proclaim dispatch '
           'delivery deny serve crowd_income inherit rust epic_pay tax tuition crown_income'.split())


def possessive(role, case):
    female = role in {'жена','дочь','сестра','бабушка','мать','подруга','внучка'}
    forms = ('своей','своей','свою','своей') if female else ('своего','своему','своего','своим')
    return forms['gdai'.index(case)]


class Context:
    def __init__(self, w, start=None):
        self.w, self.log = w, w.log
        self.h = History(w, start)
        self.names = Reader(w).names
        self.expulsions = {j: i for i in self.h.by_kind['move'] if self.log[i].why=='exile'
                           for j,r in self.log[i].refs.items() if r=='exile'}
        self.alias = {e.c:e.b for e in (self.log[i] for i in self.h.by_kind['second_life'])}
        # Не держим в кэше ссылок на предыдущие миры при пакетном прогоне.
        self.close = lru_cache(None)(self._close)

    def _close(self, i, a, b):
        if not isinstance(a, int) or not isinstance(b, int) or not a or not b:
            return False
        return self.h.relation(b, a, i-1) in KIN

    def n(self, i, case='n'):
        return f'@{self.alias.get(i,i)}{case}@' if i else 'кто-то'

    def v(self, i, male, female):
        return female if i and self.w.p[i].female else male

    def fact(self, e):
        if e.kind == 'win':
            # Победитель и проигравший сами по себе не новый поворот,
            # если другой факт уже называет раненого или погибшего.
            return
        if e.kind == 'banish42' and e.id not in self.expulsions:
            return
        f = magic.read(e, self) or beasts.read(e, self)
        if f is None and not (e.kind=='maim' and (e.delta.get('deal') or e.delta.get('origin_type')=='graft')):
            f = events.read(e, self)
        if not f:
            return
        # Вторая жизнь имеет новый id. При сравнении исходов это тот же
        # человек. Для срезов дат остаются исходные номера событий.
        who = lambda i: self.alias.get(i, i)
        return replace(f, actor=who(f.actor), target=who(f.target), ward=who(f.ward),
                       gains=tuple((who(x),key) for x,key in f.gains),
                       losses=tuple((who(x),key) for x,key in f.losses))

    def graph(self):
        facts, links, through = {}, {}, {}
        for e in self.log[1:]:
            if e.kind in SKIP:
                continue
            f = self.fact(e)
            if not f and e.kind not in BRIDGES:
                continue
            parents = set()
            for j, role in e.refs.items():
                if not 0 < j < e.id or role in EXCLUDE:
                    continue
                if e.kind == 'seek_property' and role == 'custody':
                    continue
                if e.kind == 'attack' and role in ('strength','affliction','injury','form'):
                    continue
                if e.kind == 'win' and role != 'contest':
                    continue
                if e.kind == 'maim' and role != 'cause':
                    continue
                if e.kind == 'unbound' and role != 'cause':
                    continue
                if e.kind in ('harm_choice','harm_effect') and role == 'consequence':
                    continue
                if e.kind == 'item_change' and role == 'custody' and e.why != 'plant':
                    # У продавца должен быть товар. Его прежняя покупка
                    # ничего не объясняет в решении нового покупателя.
                    continue
                if not f and role not in BRIDGES[e.kind]:
                    continue
                if e.kind in ('peril','reflect') and role in ('trigger','peril') and not (
                        j in facts and facts[j].action):
                    continue
                if j in facts:
                    parents.add(j)
                elif j in through:
                    parents.update(through[j])
            if not f:
                through[e.id] = parents
                continue
            # Если не названа запись рождения состояния, допустима ссылка
            # на запись *конкретного действующего* плена или раны. Общая
            # местность и знакомство никогда не добавляют рёбер.
            if e.kind == 'free':
                source = self.h.source(('person',e.a), 'prisoner', e.id-1)
                if source and self.h.get(('person',e.a),'prisoner',e.id-1):
                    parents.add(source)
            parents.update(f.requires)
            facts[e.id], links[e.id] = f, parents
        return Graph(facts, links, self.close)

    def tell(self, graph, arc):
        hero = graph.facts[arc.choice].actor
        known, rules, cards = set(), set(), []
        # Если смерть разорвала брак, представляем мужа или жену по
        # состоянию перед гибелью, не по последнему году.
        introduced = {}
        for j in arc.ids:
            f = graph.facts[j]
            def show(m):
                i, case = int(m[1]), m[2]
                beast = self.h.get(('person',i),'beast',j-1)
                if beast and beast in self.w.d.BEASTS:
                    known.add(i)
                    return inflect(self.w.d.BEASTS[beast][0], case)
                word = inflect(self.names[i], case)
                if i not in known and i == hero and known:
                    for other in sorted(introduced):
                        if j == introduced[other]:
                            continue
                        rel = self.h.relation(i, other, introduced[other]-1)
                        if not rel and self.log[j].kind=='ask_raise' and self.log[j].c==other:
                            if self.log[j].why=='friend':
                                rel = self.v(i,'друг','подруга')
                            else:
                                rel = self.v(i,'родственник','родственница')
                        if rel in KIN | {'родственник','родственница'} and other in self.names and self.h.get(('person',other),'alive',introduced[other]-1):
                            word = inflect(rel,case)+' '+inflect(self.names[other],'g')+' '+word
                            break
                if i not in known and i != hero and hero in known:
                    relation = self.h.relation(i, hero, j-1)
                    if relation in KIN or relation == 'враг':
                        poss = self.v(hero,'его','её')
                        if f.actor == hero and case != 'n':
                            poss = possessive(relation,case)
                        word = poss+' '+inflect(relation,case)+' '+word
                introduced.setdefault(i,j)
                known.add(i)
                return word
            line = NAME.sub(show, f.text)
            if cards and f.text.startswith(self.n(f.actor)) and f.actor in self.w.p:
                prev = graph.facts[arc.ids[len(cards)-1]]
                if prev.actor == f.actor and prev.text.startswith(self.n(f.actor)):
                    # Местоимение допустимо лишь при однозначном подлежащем.
                    word = self.names[f.actor]
                    if line.startswith(word+' ') and not any(
                            self.w.p[int(m[1])].female==self.w.p[f.actor].female
                            and int(m[1])!=f.actor for m in NAME.finditer(prev.text)):
                        line = self.v(f.actor,'он','она')+line[len(word):]
            # Если в журнале прошло несколько лет, читателю это важно.
            # Не превращаем округлённые годы в точное обещание срока.
            if cards:
                elapsed = self.log[j].day - self.log[arc.ids[len(cards)-1]].day
                if elapsed >= 2*YEAR and not line.startswith(('Через ','Спустя ')):
                    line = 'Годы спустя ' + (line if line.split()[0] in self.names.values()
                                            else line[:1].lower()+line[1:])
            line = line[0].upper() + line[1:]
            if f.rule and f.rule not in rules:
                rules.add(f.rule)
                line = f.rule.rstrip('.') + '. ' + line
            cards.append(line)
        return cards, known
