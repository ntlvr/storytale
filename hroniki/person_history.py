"""Архив одного мира. В летопись попадают все записи с явной ролью либо affected."""
import argparse
import base64
import gzip
import json
from pathlib import Path
from biography import Book
from guild_reader import coins
from russian import form
from tales import TALES

FOCUS={
    'bind_body':'Возвращение из могилы','magic_shift':'Покойник сменил занятие',
    'magic_forge':'Ковка с помощью магии','magic_rescue':'Магия при спасении из-под завала',
    'unbound':'Конец посмертной службы','magic_work':'Применение магии',
    'epic_win':'Подвиг удался','epic_fail':'Подвиг сорвался','egg_hatch':'Рождение дракончика',
    'dark_lord':'Армия мёртвых','sealed_inside':'Врата закрыты изнутри','hold_pass':'Оборона переправы',
    'hell_break':'Прорыв дьявола','blood_demand':'Жертва дракону','soul_return':'Освобождение души',
    'hero_promotion':'Путь героя','hero_quirk':'Странность изменила решение',
    'legend_stolen':'Украденная слава','legend_reclaimed':'Возвращённое имя',
    'dead_plough':'Мертвецы за плугом','sow_spell':'Магия урожая','soup':'Помощь голодающим',
    'dark':'Боится спать в одиночку','night_guard':'Спутник для ночёвки','stay_home':'Отказ от похода',
    'birthright':'Мнимый наследник','confess':'Честное признание','testify':'Правдивый свидетель',
    'tin_crown':'Джинн и жестяная корона','turnip':'Репа вместо скипетра','curse_pass':'Проклятие убийцы',
    'spellbound':'Любовное зелье','rival':'Соперничество','parent_veto':'Родительский запрет',
    'defy':'Свадьба вопреки запрету','calculated':'Брак по расчёту','runaway':'Побег со свадьбы',
    'unwed_heir':'Внебрачный ребёнок','recognized':'Наследство вне брака',
    'alias':'Чужое имя','blackmail':'Шантаж','silence':'Плата за молчание','expose':'Разоблачение',
    'verdict':'Суд вместо боя','sacred':'Священный единорог','order_stop':'Орден Белого Рога',
    'plague_ward':'Защита от чумы'
}

KEY=set("""born wish marry natural inherit crown serve land vow join peril attack aid win wound
study capture rob spare fame bounty summons kill blood_feud disgrace maim take pass make trade
descent buried release ransom conquer feather search_party hex dig_out pulled_out reckoning
leave vault_open divide_gold treat bargain rebirth ruin lien sacrifice bond_promise shelter
obsession prize turn breach exile discharge broken_word heirloom family_call kept_word
bribe share free sale protect lapsed_word cure veil pursuit drop thaw legacy sell_charm
survive repel renounce borrow echo_map settle guardian_wakes foal sell_estate bequest
bequest_vow lost relic_found foster unlock succession awaken summon pact refuse_pact
collect_sight restore refuse_wish grove cleanse map_found move letter news last_coin cheat dispel find apprentice_heir""".split())


def participants(e):
    return sorted(set([e.a,e.b,e.c,*e.affected])-{0})


def sentence(line):
    return line[0].upper()+line[1:]+'.'


def describe(r,e,known,arc_lines):
    if e.kind=='harvest_balance':
        return f'После жатвы в краю «{r.w.d.PLACES[e.loc]}» осталось в запасе {e.delta["reserve"]} долей зерна.'
    if e.id in arc_lines:
        return arc_lines[e.id]
    k,d=e.kind,e.delta
    name=lambda i,c='n':form(r.names[i],c) if i else 'кто-то'
    a,b=name(e.a),name(e.b)
    def verb(m,i=e.a):
        return m+'а' if i and r.w.p[i].female else m
    if k=='epic_pay':
        return f'{a} {verb("потратил")} на подготовку {coins(d["cost"])}.'
    if k=='egg_feed':
        return f'{a} {verb("ухаживал")} за яйцом дракона. Идёт {d["month"]}-й месяц.'
    if k=='depart' and e.why!='underground':
        return f'{a} {verb("начал")} путь в край «{r.w.d.PLACES[d["dest"]]}».'
    if k=='arrive':
        return f'{a} {verb("прибыл")} в край «{r.w.d.PLACES[e.loc]}».'
    if k=='leg':
        return f'{a} {verb("преодолел")} участок пути. Дней в пути — {d["days"]}.'
    if k=='post_leg':
        return f'Гонец преодолел участок пути с вестью о событии № {d["fact"]}.'
    if k=='freight_leg':
        return f'Обоз преодолел участок пути. Заказ № {d["order"]}.'
    if k=='delivery':
        return f'Заказ № {d["order"]} доставлен.'
    if k=='dispatch':
        return f'Отправлен обоз в край «{r.w.d.PLACES[d["dest"]]}».'
    if k=='send':
        return f'Отправлена весть о событии № {d["fact"]}.'
    if k=='relay':
        if not e.a:
            return f'Дальше пошёл слух о событии № {d["fact"]}.'
        return f'{a} {verb("передал")} известие о событии № {d["fact"]}.'
    if k=='doubt':
        return f'{a} не {verb("поверил")} известию о событии № {d["fact"]}.'
    if k=='undelivered_news':
        return f'Весть о событии № {d["fact"]} не дошла до адресата.'
    if k=='undelivered':
        return f'Заказ № {d["order"]} остался без доставки.'
    if k=='miss':
        return f'Путешествие {name(e.a,"g")} окончилось неудачей.'
    if k=='no_trip':
        return f'{a} не {verb("начал")} поездку'+(' из-за нехватки припасов.' if d.get('reason')=='supplies' else '.')
    if k in ('map_found','echo_map'):
        return f'{a} {verb("узнал")}, где искать реликвию «{d["artifact"]}».'
    if k=='search_party':
        return f'{a} {verb("решил")} искать {name(e.b,"a")} под завалом.'
    if k=='trail_end':
        return f'{a} никого не обнаружил'+('а' if r.w.p[e.a].female else '')+' под завалом.'
    if k=='empty_vault':
        return f'{a} {verb("обнаружил")} пустую сокровищницу. {b} уже {verb("забрал",e.b)} клад.'
    if k=='lock_open':
        return f'{a} {verb("открыл")} замок.'
    if k=='pulled_out':
        if not e.b:
            group=', '.join(name(i) for i in e.affected)
            status='Выбрались' if len(e.affected)>1 else 'Выбралась' if r.w.p[e.a].female else 'Выбрался'
            return f'{status} из-под завала без посторонней помощи — {group}.'
        rescued=', '.join(name(i,'a') for i in e.affected or [e.b])
        return f'{a} {verb("вытащил")} из-под завала {rescued}.'
    if k=='vault_open':
        return f'{a} {verb("открыл")} сокровищницу. Внутри — «{d["artifact"]}» и {coins(d["amount"])}.'
    if k=='divide_gold':
        return f'{a} {verb("отдал")} {name(e.b,"d")} {coins(d["paid"])} из сокровищницы.'
    if k=='heirloom':
        return (f'{b} {verb("унаследовал",e.b)} реликвию «{d["artifact"]}».' if e.b else
                f'Реликвия «{d["artifact"]}» осталась без хозяина.')
    if k=='decline':
        return (f'{a} не {verb("смог")} нанять {name(e.b,"a")} за {coins(d["fee"])}.' if d.get('blocked')
                else f'{b} не {verb("принял",e.b)} приглашение {name(e.a,"g")} в отряд.')
    if k=='last_coin':
        return f'{a} {verb("отдал")} на зерно последние сбережения — {coins(d["paid"])}.'
    if k=='cheat':
        return f'{a} {verb("отказал")} {name(e.b,"d")} в обещанной доле добычи.'
    if k=='shelter':
        return f'Благодаря помощи {name(e.b,"g")} {a} {verb("выжил")}.'
    if k=='leave' and e.why=='death':
        return f'Отряд {name(e.b,"g")} потерял {name(e.a,"a")}.'
    if k=='practice':
        return f'{a} совершенствует навык «{r.w.d.LABELS[d["trade"]]}». Уровень — {d["rank"]}.'
    if k=='leave':
        return f'{b} распускает отряд. {a} покидает его.' if e.why=='end' else f'{a} покидает отряд {name(e.b,"g")}.'
    if k=='granary':
        return f'{a} {verb("потратил")} на зерно {coins(d["cost"])}.'
    if k=='tuition':
        return f'{a} {verb("заплатил")} за обучение {coins(d["cost"])}. Мастерство — {d["rank"]}.'
    if k=='donate':
        return f'{b} {verb("дал",e.b)} на зерно {coins(d["paid"])}.'
    if k=='obsession':
        return f'Для {name(e.a,"g")} мечта стала важнее всего.'
    if k=='delay':
        return f'{a} откладывает следующий шаг'+(' из-за нехватки денег.' if d.get('reason')=='money' else '.')
    if k=='lapsed_word':
        return f'Обещание {name(e.a,"g")} утратило силу.'
    if k=='news' and not d.get('accepted',True):
        return f'{a} не {verb("поверил")} вести о смерти {name(e.c,"g")}.'
    if k=='news' and d.get('true') and d['true']!=e.b:
        return f'По ложному слуху, {b} {verb("убил",e.b)} {name(e.c,"a")}. Весть дошла до {name(e.a,"g")}.'
    try:
        return r.event(e.id,e.a,known)
    except (KeyError,ValueError,TypeError,AttributeError) as err:
        raise ValueError((e.id,k,e.why,e.delta)) from err


def archive(w,r,digest):
    key=KEY|TALES
    if w.stage>=10:
        from heroes import HEROES,hero_profile
        from legends import LEGENDS,legend_profile
        from epics import EPICS
        from harvest import HARVEST
        key|=HEROES|HARVEST|(EPICS-{'egg_feed','epic_pay'})|(LEGENDS-{'legend_told','legend_origin','legend_fade'})
    if w.stage>=11:
        from arcane_words import EVENTS
        key|=EVENTS-{'magic_work'}
    focus_labels=FOCUS.copy()
    if w.stage>=12:
        from past_words import EVENTS,FOCUS as memories
        key|=EVENTS
        focus_labels.update(memories)
    if w.stage>=13:
        from packs.fantasy.wonders import EVENTS, FOCUS as wonders
        key.update(EVENTS)
        focus_labels.update(wonders)
    lines={}
    for arc in w.arcs:
        book=Book(r,arc).render()
        for n,t in book.cards:
            if n in (arc.vow,arc.end,arc.after):
                lines[n]=t
    known=set(w.p)
    people={}
    for i,x in w.p.items():
        people[i]=dict(id=i,name=r.names[i],role=r.role(i,0),born=x.born,death=x.death,
                       folk=w.d.PEOPLES[x.career.folk][0] if not x.beast else 'существо',
                       all=[],bio=[])
        if w.stage>=9 and not x.beast:
            people[i]['traits']=list(filter(None,[
                dict(alone='Боится спать в одиночку',truth='Никогда не лжёт',heir='Считает себя наследником престола').get(x.taboo),
                'Орден Белого Рога' if x.order else 'Почитает единорога' if x.faith=='horn' else 'Ценит рог как товар']))
        if w.stage>=10:
            people[i].setdefault('traits',[]).extend(hero_profile(x)+legend_profile(x))
        if w.stage>=13 and i in getattr(w,'morphs',{}) and w.morphs[i].changed:
            from packs.fantasy.forms import SHAPES
            people[i]['traits'].append(('Стала ' if x.female else 'Стал ')+SHAPES[w.morphs[i].kind].title)
    log=[None]
    last_line={}
    for e in w.log[1:]:
        line=describe(r,e,known,lines)
        log.append([line,vars(e)])
        for i in participants(e):
            p=people[i]
            p['all'].append(e.id)
            # Известия о поступках героя не повторяют сам поступок в биографии.
            if e.kind in ('news','letter') and i!=e.a:
                continue
            if e.kind=='leave' and e.why=='death':
                continue
            initial_work=e.kind=='magic_work' and any(z['kind']=='dead' and not z['old'] for z in e.delta['team'])
            important=initial_work or e.kind in key or e.kind=='practice' and e.delta.get('rank') in (50,75,100)
            if important and line!=last_line.get(i):
                p['bio'].append(e.id)
                last_line[i]=line
    for p in people.values():
        # Даже у жителя без клятв доступна последняя известная запись.
        if not p['bio'] and p['all']:
            p['bio'].append(p['all'][-1])
    focus={k:v for k,v in focus_labels.items() if w.hits[k]} if w.stage>=9 else {}
    return dict(stage=w.stage,seed=w.seed,sha256=digest,people=people,log=log,places=w.d.PLACES,focus=focus)


def write_archive(path,data):
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf8')
    packed=base64.b64encode(gzip.compress(raw,compresslevel=4,mtime=0)).decode('ascii')
    path.write_text('window.lifeVolume="'+packed+'";\n',encoding='ascii')


def load_archive(path):
    packed=path.read_text(encoding='ascii').split('"')[1]
    return json.loads(gzip.decompress(base64.b64decode(packed)))


def extract(data,i,mode):
    p=data['people'][str(i)]
    yield f'{p["name"]} · {p["role"]} · ID {i} · круг {data["stage"]} · зерно {data["seed"]}'
    for n in p[mode]:
        line,e=data['log'][n]
        day=e['day']
        yield f'{1+day//360:03}.{1+(day%360)//30:02}.{1+day%30:02}  № {n}  {line}'


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('id',type=int)
    cli.add_argument('--stage',type=int,default=13)
    cli.add_argument('--seed',type=int,default=1)
    cli.add_argument('--mode',choices=['bio','all'],default='bio')
    args=cli.parse_args()
    data=load_archive(Path(__file__).parent/'chronicles_fates'/f'round-{args.stage}'/f'{args.seed}-life.js')
    if str(args.id) not in data['people']:
        cli.error('В этом мире нет такого ID')
    print('\n'.join(extract(data,args.id,args.mode)))
