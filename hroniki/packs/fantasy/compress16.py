"""Render only supported actions. The first scene doubles as the introduction."""
import re
from collections import Counter
from time import perf_counter

from engine.drama import evidence,rank,ROLES
from .incidents import Journal, TOKEN, LINKS, who
from .russian import form, years
from .edition import trade
from . import bargains16, crossings16, payoff16, service16

FINDERS={'consequences':payoff16, 'crossings':crossings16, 'service':service16, 'bargains':bargains16}
CAUSES=LINKS|set('spirit injury army body pact curse binding release strike need vacant affliction service rescue vow opponent seal'.split())
# The simulation has many more categories. A purchase, occupation, illness
# or epilogue by itself does not count as conflict or sacrifice.
OPPOSITION=set('attack win kill form_still form_take capture perish curse_pass turn peril '
               'village_plea keep_bound reject_aid bound dead_rise recoil order_stop '
               'law_strike deny fiend soul_taken sealed_inside epic_fail ash_trial '
               'rest_granted refuse_aid clash gate_open leave_legion spare sacrifice '
               'skeleton_mercy betrayal restless'.split())
PRICE=set('win kill wound maim spare capture form_change organ_price curse_pass '
          'reject_aid recoil law_strike village_plea rest_granted keep_bound dead_rise '
          'bind_body sacrifice sealed_inside soul_taken epic_fail pact collect_sight relic_will'.split())
MAGIC=set('relic_mark relic_awake relic_will legend_rescue form_change form_take form_still '
          'organ_graft curse_pass hex soul_return soul_taken dead_rise gate_open awaken '
          'bind_body pact magic_work magic_forge spellbound sealed_inside'.split())
DECISIONS=set('vow attack sacrifice pact organ_graft ask_rest leave_legion oath '
              'serve epic_oath release shelter ransom challenge join organ_sale'.split())
# Role or relationship already supplied by the scene, in the required case.
DESCRIPTOR=re.compile(r'\b(доч[ьи]|от(?:ец|ца|цу)|сын[ау]?|мат[ьи]|муж[ау]?|жен[ауые]|брат[ау]?|'
                      r'сестр[аеуы]|родич[ау]?|вдов[аыеу]|вдовец|предводител[ьяю]|правительниц[аеуы]|'
                      r'правител[ьяю]|некромант(?:к[аеуы]|[ау])?|поко[йи]н(?:ая|ый)|'
                      r'лекар[ьяю]|слеп(?:ая|ой)|однорук(?:ая|ий)|дух(?:а|у)?|душ[уаые]) $',re.I)


def journal(w):
    j=Journal(w)
    # The detectors also inspect other relations (e.g. the charge of a
    # particular item). A navigable edge is not automatically causal.
    for e in w.log[1:]:
        for n,tag in e.refs.items():
            if tag not in LINKS and 0<n<e.id:
                j.after[n].append(e)
    for group in j.after.values():
        group.sort(key=lambda e:e.id)
    return j


def assess(j,d,graph):
    cards=d['cards']
    visible=[e for e,_ in cards]
    h=d['hero']
    if not h or j.w.p[h].beast:
        return 'hero'
    if any(not d[k] for k in ROLES):
        return 'role'
    if not any(e.kind in MAGIC for e in visible):
        return 'no_magic'
    if d['cost'].kind not in PRICE:
        return 'no_price'
    opposition={e.id for e in visible if e.kind in OPPOSITION}
    if not opposition or not any(e.kind in DECISIONS or e.id==d['choice'].id for e in visible):
        return 'no_resistance'
    if d['obstacle'].kind in ('organ_sale','organ_brew','organ_heal','practice','work','natural'):
        return 'errand'
    if d['epilogue'].kind in ('natural','hero_promotion','marry','crown','after_math'):
        return 'unrelated_biography'
    actions={e.id for e in visible if (e.a==h or (e.kind=='sacrifice' and e.b==h)) and
             (e.kind in DECISIONS or e==d['choice'])}
    # Include direct resistance and actual choices, not hidden mechanical steps.
    if not actions and not any(h in (e.a,e.b,e.c) for e in (d['choice'],d['goal'])):
        return 'no_agency'
    final=d['epilogue']
    direct={src for src,b,_ in graph['edges'] if b==final.id}
    if not direct:
        return 'loose_ending'
    # Evidence that the earlier act/price comes back at the resolution.
    payoff={'injury','spirit','opposition','sacrifice','burden','support','binding','army'}
    returned=any((tag in payoff or tag.startswith('verified/')) and
                 a<d['ending'].id<=b for a,b,tag in graph['edges'])
    return {'actions':len(actions),'opposition':len(opposition),'return':int(returned)}


def inflect(j,text,seen):
    pos=0
    line=''
    links=[]
    for m in TOKEN.finditer(text):
        line+=text[pos:m.start()]
        i,case=int(m[1]),m[2]
        if not i or i not in j.w.p:
            return None
        if j.w.p[i].beast:
            line+=form(j.roles[i],case)
        else:
            if i not in seen and not DESCRIPTOR.search(line):
                line+=trade(j,i,case)+' '
            word=form(j.names[i],case)
            links.append([len(line),len(line)+len(word),i])
            line+=word
            seen.add(i)
        pos=m.end()
    line+=text[pos:]
    line=line.strip()
    line=line[:1].upper()+line[1:]
    if not line.endswith(('.','!','?','…')):
        line+='.'
    return line,links


UNITS='ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать'.split()
TENS='ноль десять двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто'.split()


def interval(match):
    n=int(match[1])
    word=UNITS[n] if n<20 else TENS[n//10]+(' '+UNITS[n%10] if n%10 else '')
    return word+' '+match[2]


def compose(j,d,graph):
    h=d['hero']
    seen=set()
    result=[]
    for n,(e,raw) in enumerate(sorted(d['cards'],key=lambda x:x[0].id)):
        raw=raw.strip()
        if result:
            gap=(e.day-j.log[result[-1]['id']].day)//360
            # Keep dates for verification, but put elapsed time in the prose.
            if gap>=3 and raw.startswith(who(h)+' ') and not any(
                    x in raw.lower() for x in ('спустя','через','год','лет','позже')):
                raw=f'{years(gap)} спустя '+raw
        raw=re.sub(r'\b(\d{1,2}) (года|год|лет)\b',interval,raw)
        rendered=inflect(j,raw,seen)
        if not rendered:
            return 'missing_name'
        text,mentions=rendered
        if any(prev['text']==text for prev in result):
            return 'repeated'
        card=dict(id=e.id,year=e.day//360+1,text=text,mentions=mentions)
        if not n:
            card['frame']='opening'
        if e.id==d['epilogue'].id:
            card['frame']='epilogue'
        result.append(card)
    if h not in seen or len(seen)>4 or len({j.names[z] for z in seen})!=len(seen):
        return 'cast'
    if sum(any(i==h for a,b,i in c['mentions']) for c in result)<2:
        return 'weak_lead'
    # Same payoff by the same mechanism, even with different victims.
    resolution=d['epilogue'].kind
    if resolution in ('kill','spare'):
        resolution+='/'+('victor' if d['epilogue'].a==h else 'defeated')
    return dict(graph,hero=h,hero_name=j.names[h],theme=d['theme'],motif=d['motif'],resolution=resolution,
                people=sorted(seen),intro=result[0]['text'],opening_card=True,cards=result)


def search(w,enabled=None,weights=None):
    if getattr(w,'stage',0)>=19:
        raise ValueError('compress16 рассчитан на этапы до 19. Для этапа 19 используйте round20.collect, для 21 и 22 — round21.collect.')
    start=perf_counter()
    enabled=set(FINDERS if enabled is None else enabled)
    if enabled-set(FINDERS):
        raise ValueError(enabled-set(FINDERS))
    j=journal(w)
    reasons=Counter()
    rows=[]
    for key,detector in FINDERS.items():
        if key not in enabled:
            continue
        for d in detector.detect(j):
            graph=evidence(w.log,d,CAUSES,modifiers={'injury'})
            measurement=assess(j,d,graph) if isinstance(graph,dict) else graph
            row=compose(j,d,graph) if isinstance(measurement,dict) else measurement
            if isinstance(row,str):
                reasons[key+'/'+row]+=1
            else:
                row.update(finder=key,measurements=measurement)
                rows.append(row)
    rows=rank(rows,weights)
    return rows,dict(total=perf_counter()-start,eligible=len(rows),rejected=reasons,
                     motifs=len({r['motif'] for r in rows}),counts=Counter(r['finder'] for r in rows))

