"""Карточки выводятся только по законченным записям дела."""
from engine.ru import form


def cards(w, case, names, unit):
    crime = w.log[case.crime]
    hero = case.goal.owner
    culprit = crime.a
    victim = crime.b
    facts = [w.log[j] for j in case.facts]
    # Если показания ложные, пятым действующим лицом остаётся потерпевший.
    named = {hero, culprit, victim}
    for event in facts:
        if event.kind.startswith("case.s") and event.a:
            named.add(event.a)
        if event.kind == "case.statement":
            named.add(event.c)

    def who(i, pad="n"):
        if i == victim and len(named) > 4:
            return {"g":"заявителя", "d":"заявителю", "n":"заявитель"}[pad]
        return form(names[i], pad)

    def v(i, verb):
        return verb + ("а" if w.p[i].female else "")

    def money(amount):
        return f"{amount} {unit}"

    total = money(crime.delta["amount"])
    result = []
    for e in facts:
        a, b, c, d = e.a, e.b, e.c, e.delta
        if e.kind == "case.open":
            title = getattr(w.p[a], "title", "").capitalize()
            actor = f"{title} {who(a)}".strip()
            line = f"У {who(victim,'g')} украли {total} {actor} {v(a,'решил')} вернуть деньги."
        elif e.kind == "case.silence":
            line = f"{who(a)} {v(a,'промолчал')}, чтобы выгородить близкого человека." if e.why == "loyalty" else (
                   f"{who(a)} {v(a,'видел')} кражу, но ничего не {v(a,'сказал')}.")
        elif e.kind == "case.statement":
            line = f"{who(a)} {v(a,'указал')} на {who(c,'a')}."
        elif e.kind == "case.found":
            line = f"{who(a)} {v(a,'заплатил')} за экспертизу {money(d['fee'])}"
            line += f" Улика «{d['trace']}» указала на {who(b,'a')}."
        elif e.kind == "case.miss":
            line = f"{who(a)} {v(a,'потратил')} на экспертизу {money(d['fee'])} Следов не нашли."
        elif e.kind == "case.verdict":
            line = (f"{who(a)} {v(a,'обвинил')} {who(b,'a')} в краже." if b else
                    {"doubt": "Одних показаний для обвинения не хватило.",
                     "absent": "Собрать участников дела вместе не удалось.",
                     "unknown": "Дело закрыли без обвинения."}[e.why])
        elif e.kind == "case.return":
            if d["amount"]:
                line = f"С {who(a,'g')} взыскали {money(d['amount'])}"
            else:
                line = f"У {who(a,'g')} не оказалось денег для возмещения ущерба."
            if e.why == "wrong":
                line += f" На самом деле деньги {v(culprit,'украл')} {who(culprit)}."
            elif d["amount"]:
                line += f" {who(a)} теперь считает {who(hero,'a')} врагом."
        elif e.kind == "case.cost":
            line = f"Деньги {v(culprit,'украл')} {who(culprit)}. Ущерб так и не возместили."
        else:
            raise ValueError(e.kind)
        result.append((e.id, line))
    return result
