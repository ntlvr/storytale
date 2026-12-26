"""Проверяем не только согласие, но и его исполнение. В каждом случае
сохраняем путь от конкретной беды до первого подтверждённого результата.
Одно нападение или одна услуга не дают десятки побед за проходы мимо логова.
"""
from collections import Counter,defaultdict
from engine.runtime import YEAR
from packs.fantasy.people27 import link


def consequences(w,k,row,data):
    outcomes=defaultdict(list)
    for t in ('safe_road','keep_peace','pardon_captive','thaw'):
        for e in k[t]:
            n=link(e,'cause' if t=='thaw' else 'accord')
            if n and w.log[n].kind=='accord':
                assert w.log[n].day<=e.day<w.log[n].delta['until']
                outcomes[n].append(e)
    # Считаем разные исходные решения. Для долгой связи нужен поступок
    # с проверяемой прямой ссылкой, исключаем фоновые выплаты и возраст.
    old={}
    def used(n,e,path):
        if not n or n in old or e.day-w.log[n].day<20*YEAR:return
        root=n
        while root and w.log[root].kind=='old_obligation':
            root=link(w.log[root],'service')
        if root and w.log[root].kind in ('profession','graduation','apprenticeship','land','plot_inherit'):return
        old[n]=[w.log[n].kind,e.kind,(e.day-w.log[n].day)//YEAR,path]
    for e in k['risk']:
        if e.delta.get('changed_by_past'):
            n=e.delta['obligation']
            used(n,e,[n,e.id])
    for e in k['return_service']+k['judgement']:
        n=link(e,'obligation')
        if e.kind=='return_service' or e.why=='spare' and n and (
                max(v for key,v in e.delta['scores'].items() if key!='spare')>e.delta['scores']['spare']-6):
            used(n,e,[n,e.id])
    for e in k['aid']:
        n=e.delta.get('obligation')
        if n:used(n,e,[n,e.id])
    for e in k['remembered_choice']:
        if not e.delta.get('changed_by_past'):
            continue
        n=link(e,'obligation')
        used(n,e,[n,e.id])
    solved={}
    contacts=[]
    for e in k['accord']:
        offer=w.log[link(e,'offer')]
        wish=link(e,'wish')
        danger=link(e,'threat')
        assert offer.a==e.a and offer.b==e.b and w.log[wish].why==e.delta['need']
        result=min(outcomes[e.id],key=lambda z:z.id,default=None)
        contacts.append([e.id,e.b,e.delta['species'],wish,e.delta['need'],e.delta['gift'],
                         e.a,e.why,offer.id,danger,result.id if result else 0])
        if not danger or not result:
            continue
        assert w.log[danger].a==e.b and w.log[danger].kind=='peril'
        method='accord' if e.why=='gift' else e.why
        lesson=link(offer,'lesson')
        path=[danger,wish,offer.id,e.id,result.id]
        solved[danger]=dict(method=method,person=e.a,monster=e.b,species=e.delta['species'],
            need=e.delta['need'],gift=e.delta['gift'],trade=e.delta['trade'],incident=w.log[danger].why,
            outcome=result.kind,chain=sorted(path))
        if lesson:
            used(lesson,offer,[lesson,offer.id,e.id,result.id])
    last={}
    for e in sorted(k['peril']+k['kill'],key=lambda t:t.id):
        if e.kind=='peril':
            last[e.a]=e
            continue
        threat=last.get(e.b)
        if not threat or threat.id in solved or w.p[e.a].beast:
            continue
        blow=w.log[link(e,'blow')]
        if not blow or blow.kind not in ('win','reflect'):
            continue
        plan=w.log[link(blow,'approach')]
        trick=plan and plan.delta.get('effect') or blow.kind=='reflect'
        path=[threat.id]+([plan.id] if plan and plan.id>threat.id else [])+[blow.id,e.id]
        solved[threat.id]=dict(method='trick' if trick else 'force',person=e.a,monster=e.b,
            species=w.p[e.b].beast,incident=threat.why,need='',trade='',gift=plan.why if plan else blow.kind,
            outcome='kill',chain=path)
    data.update(solved=solved,contacts=contacts,old=old,
                wishes=[[e.id,e.a,e.delta['species'],e.why] for e in k['creature_wish']])
    for label in ('force','craft','accord','trick'):
        row[label]=sum(r['method']==label for r in solved.values())
    row.update(long_effects=len(old),attempts=len(k['beast_offer']),accepted=len(contacts),
               exposed=len(k['see_through']),favors=len(k['return_service']),
               obligation=sum(bool(e.delta.get('helped_by_debt')) for e in k['risk']),
               inherited=len(k['old_obligation']),passes=len(k['safe_road']),released=len(k['pardon_captive']))


def results(after):
    from evidence import totals
    t=totals(after)
    history=Counter(r[0] for x in after for r in x['details']['old'].values())
    return [f"- Подтверждены исходы. Сила {t['force']}, договор или дар {t['accord']}, "
            f"хитрость {t['trick']}, ремесло {t['craft']}.",
            f"- Предложений {t['attempts']}, согласий {t['accepted']}, разоблачений {t['exposed']}. "
            f"Свободных проходов {t['passes']}, освобождённых пленников {t['released']}.",
            f"- Через 20 лет и позже использованы {t['long_effects']} разных решений. Источники {dict(history)}.",
            f"- Долг изменил выбор риска {t['obligation']} раз. Унаследовано обязательств {t['inherited']}, "
            f"покупок еды в счёт долга {t['favors']}.",'']
