/* Голос фэнтези. book.make передаёт журнал, свёртки и функцию выбора
 * неиспользованного варианта. Словарь хранит готовые падежи вместо попытки
 * угадать окончание. h — имя, n — враг, g — родительный, a — винительный,
 * w — творительный последнего удара, f — имя спасителя.
 * Для другого жанра заменяются обе части пакета, движок не меняется. */
(()=>{
const p=typeof module==='undefined'?fantasy:require('./details');
const cap=s=>s[0].toUpperCase()+s.slice(1);
p.lines={
  easy:['{h} без труда сразил {a} {w}.','{n} мало чем помешал путнику.','{h} легко одолел {a}.','{n} почти не задержал путника.','{h} расправился с врагом играючи.','Сил на эту победу ушло совсем немного.'],
  normal:['{h} сразил {a} {w}.','{n} держался до последнего и всё же пал.','Всё решилось, когда {h} ударил {w}.','{h} одолел {a}, хотя тот изрядно потрепал его.','{h} добил {a} {w}.','За победу пришлось попотеть.'],
  close:['Последним усилием {h} сразил {a}.','{h} победил, но сам едва уцелел.','{n} пал, а у победителя едва хватало сил дышать.','До гибели оставался шаг, когда {h} добил врага {w}.','Ещё чуть-чуть, и эта победа стоила бы ему жизни.','{h} еле выжил, но всё-таки одолел {a}.'],
  saved:['Вернувшись к жизни, {h} сразил {a}.','Без помощи спутника {h} погиб бы в этой схватке.','{h} вернулся с того света и добил врага {w}.','{n} уже нанёс смертельный удар, но победа досталась путнику.','{h} выжил только благодаря спутнику и победил.','Враг пал от удара {w}, а могло быть наоборот.'],
  peace:['{n} принял предложение и посторонился.','На том и договорились, обошлось без драки.','{n} пропустил путника без боя.','Слова подействовали, и дорога была свободна.','{h} прошёл дальше, так и не вступив в бой.','{n} согласился на мир.'],
  fled:['{h} спасся бегством.','Уцелеть удалось только благодаря бегству.','{h} бросился наутёк.','{h} отступил, пока ещё были силы бежать.','В этот раз пришлось бежать.','{h} оставил поле боя врагу.'],
  dead:['{n} нанёс смертельный удар.','{h} погиб в этой схватке.','{h} не пережил последнего удара.','Последнее слово осталось за врагом, и {h} пал.','{n} оборвал его жизнь.','Здесь {h} встретил свою смерть.']
};
// Рецензия не участвует в расчёте. Показываем две причины и одну самую
// заметную связь или повтор, даже когда автор пишет нарочно безграмотно.
p.review=x=>[
  !x.boss?'Путь оборвался до встречи с главным врагом.':
    !x.win?'Герой погиб у самой цели.':x.final>.77?'В финале пришлось отдать почти все силы.':'После финальной схватки у героя остались силы.',
  x.peak<.55?'За героя почти не пришлось волноваться.':
    x.swing>.34?'После передышки опасность чувствуется острее.':'Бои шли в похожем темпе, напряжению некуда было расти.',
  x.repeated?'Знакомые противники повторялись.':x.echo?'Мирная сделка принесла помощь в финале.':
    x.rescue?'Спутник спас герою жизнь.':x.loss?'В бою герой лишился находки.':x.pain?'Старая рана напомнила о себе в бою.':'На пути встречались разные противники.'
];
// У каждой фразы есть роль и номера её свидетельств. Эти номера использует
// журнал на экране и независимая проверка в check.js. Числа в текст не выводим.
p.compose=(log,battles,variant)=>{
  const first=log[0], last=log.at(-1), h=p.heroes[first.actor], name=h.name;
  const low=first.skills.style<=p.tuning.rough, high=first.skills.style>=p.tuning.vivid;
  const chapters=[], seen=new Map(), shown=new Set();
  const one=action=>log.find(e=>e.action===action);
  const line=(kind,text,...events)=>({kind,text,refs:events.map(e=>e.id)});
  const roman=['I','II','III','IV','V','VI','VII','VIII','IX','X'];
  function add(topic,title,source,...lines){
    const number=roman[chapters.length];
    chapters.push({topic,title:'Глава '+number+', в которой '+title,source:source.id,lines});
  }
  const role=h.role.toLowerCase();
  add('Цель',name+' отправляется в путь',first,
    line('goal',(low?'НУ КАРОЧ, жил был '+role+' '+name+', он хотел ':h.role+' '+name+' хотел ')+h.goal+'.',first),
    ...high?[line('lead',h.lead,first)]:[],
    line('boss',h.hook,first));
  const road=one('choose'), join=log.filter(e=>e.action==='join'), pass=one('pass');
  const routeLine=line('road',road.value?
    (high?'Вода за спиной смыла следы, зато одежда промокла насквозь.':name+' перешёл реку вброд, чтобы скрыть следы.'):
    (high?'С башни весь замок был как на ладони, даже потайная дверь.':name+' поднялся на башню и заметил потайной вход в замок.'),road);
  const meet=pass?[line('pass',p.friends[pass.actor][0]+' просит взять себя в дорогу, но '+name+' решает идти один.',pass)]:
    join.map((e,i)=>{
      const [who,,,motive]=p.friends[e.actor];
      const intro=i?'К ним присоединяется ':'С ним в путь отправляется ';
      return line('join',e.deep?motive+(i?' и тоже вызвал':' и вызвал')+(['doc','guard','bard'].includes(e.actor)?'ась':'ся')+' идти вместе.':intro+who+'.',e);
    });
  // Если путь оборвался во втором бою, не склеиваем знакомство и дорогу.
  // Иначе после сжатия останется всего пять глав.
  const short=last.node<=6;
  if(short)add('Дорога',name+(road.value?' переходит реку':' поднимается на башню'),road,routeLine);
  add('Выбор',name+(pass?' отказывается от компании':' находит компанию'),pass||join[0],...short?[]:[routeLine],...meet);
  // Держим порядок точек. Короткую победу без потерь присоединяем к соседней
  // сцене. Факт находки всегда появляется до первой фразы об использовании.
  let compact=null;
  for(const e of log){
    if(e.action==='find'){
      add('Находка',name+' замечает кое-что полезное',e,...compact?[compact]:[],
        line('find',p.finds[e.tool],e));
      compact=null;
    }
    if(e.action==='event'){
      const [,title,body]=p.events[e.index];
      add(p.events[e.index][0],name+' '+title,e,line('event',body.replaceAll('{h}',name),e));
    }
    if(e.action==='rest'){
      add('Привал',name+' делает привал',e,...compact?[compact]:[],
        line('rest',e.short?'После брода пришлось сушить одежду, на сон осталось совсем мало времени.':
          high?'До замка оставалось совсем немного, и '+name+' позволил себе выспаться.':name+' выспался перед последним боем.',e,road));
      compact=null;
    }
    if(e.action!=='end')continue;
    const b=battles.find(x=>x.end===e), {result,enemy,rows}=b;
    const [n,g,a]=p.enemies[enemy];
    const prior=seen.get(enemy)||0;
    seen.set(enemy,prior+1);
    const lookup=action=>rows.find(x=>x.action===action);
    const deal=lookup('deal'), back=lookup('return'), help=lookup('help'), use=lookup('use');
    const ache=rows.find(x=>x.type==='ache'), shortcut=rows.find(x=>x.type==='shortcut');
    const save=rows.find(x=>x.special==='save');
    const final=e.id===last.id-1;
    const values={n,g,a,h:name,w:b.finisher?.actor===first.actor?h.moves[b.finisher.tool][1]:'',
      f:save?p.friends[save.actor][0]:''};
    const index=variant(result);
    let text=cap(p.lines[result][index].replace(/\{(.)\}/g,(_,key)=>values[key]));
    if(high){
      // Для рассказчика точка опоры — реальный участник или последний приём.
      // Меняем один из шести вариантов. Мешок остаётся без повторов.
      const voice={easy:'Для победы над таким врагом и стараться особо не пришлось.',
        normal:name+' ударил '+values.w+', и на этом спор о том, кто сильнее, закончился.',
        saved:'Смерть уже тянулась за добычей, а '+name+' взял да и победил.',
        peace:'Судите сами, стоило ли браться за оружие, если хватило нескольких слов.',
        close:'Победил '+name+', хотя по нему этого сразу и не скажешь.',
        fled:'Бежал, да ещё как, лишь бы спастись.',
        dead:'Вот и всё, здесь '+name+' погиб.'};
      if(index===0)text=voice[result];
    }
    if(low)text=({easy:'Изи ваще, ',normal:'Вопщем, ',dead:'И тут капец, ',peace:'Ну кароч, ',close:'Еле еле, ',saved:'Вот ето да, ',fled:'И значет, '})[result]+text;
    const outcome=line('result',text,e,...b.finisher?[b.finisher]:[],...save?[save]:[]);
    outcome.variant=index;
    let title={easy:name+' легко побеждает '+a,normal:name+' встречает '+a,
      close:name+' едва не погибает в бою против '+g,peace:n+' уступает дорогу',
      saved:name+' выживает в бою против '+g,fled:name+' спасается бегством от '+g,
      dead:n+' наносит последний удар'}[result];
    if(prior)title=(prior===1?'снова появляется ':'уже в который раз встречается ')+n;
    // В короткой свёртке нужен сам противник, даже если выбранная строка
    // исхода упоминает лишь победу. Повторы считаем по уже прочитанным боям.
    if(result==='easy'&&!short&&!final&&!deal&&!b.wound&&!b.loss&&!ache&&!lookup('choose')){
      compact=line('brief',(prior>1?'И опять '+n+' — лёгкая победа.':prior?
        'Ещё один лёгкий бой против '+g+'.':name+' без труда одолел '+a+' и пошёл дальше.'),e);
      continue;
    }
    const before=[], after=[];
    if(deal){
      const offer=deal.quote?'«'+h.quote.replace(/\.$/,'')+'»':h.offer;
      before.push(line('deal',deal.ok?offer+(deal.quote&&h.quote.endsWith('?')?'':'.'):offer+' — в ответ последовал удар.',deal));
    }
    if(save)before.push(line('save',values.f+(result==='dead'?' сумел вернуть путника к жизни, но ненадолго.':' вернул путника к жизни.'),save,log[save.cause-1]));
    if(back)before.push(line('return',cap(p.enemies[back.actor][0])+', с которым '+name+' договорился в пути, вернулся и ударил первым.',back,log[back.cause-1]));
    // Напоминаем о сделанном выборе, когда за отказ от переговоров
    // действительно начислен усиленный первый удар.
    const challenge=lookup('choose');
    if(challenge?.value===1)before.push(line('challenge',name+' не стал торговаться и ударил первым.',challenge,lookup('strike')));
    if(b.wound)after.push(line('wound',['В боку осталась рана.','Плечо распухло от ушиба.','После боя остался глубокий порез.'][b.wound.kind],b.wound));
    if(ache&&!shown.has('ache')){
      before.push(line('ache',cap(p.wounds[ache.wound][1])+', и удар вышел слабее.',ache,log[ache.cause-1]));
    }
    if(b.loss){
      const origin=log[b.loss.cause-1], item=p.gear[b.loss.tool];
      before.push(line('lost',origin.action==='use'?item[0]+' '+item[3]+', но на этом волшебство кончилось.':
        'В суматохе пропала находка — «'+item[0]+'».',b.loss,origin));
    }
    if(help&&!save&&!shown.has(help.actor)){
      const [who,,action,,quote]=p.friends[help.actor];
      before.push(line('help',help.quote?
        '«'+quote.replace(/\.$/,'')+'» — '+who+' '+action+'.':who+' '+action+'.',help,log[help.cause-1]));
    }
    if(use&&!b.loss&&!shown.has('use')){
      const gear=p.gear[use.tool];
      before.push(line('use',gear[0]+' '+gear[3]+'.',use,log[use.cause-1]));
    }
    if(shortcut)before.push(line('shortcut','Потайная дверь, замеченная с башни, позволила ударить из засады.',shortcut,road));
    // Сохраняем место для развязки, важную рану называем до будущей боли.
    // В обычной сцене помещаются исход и две детали. Смерть всегда последняя.
    const ending=final?[line('finish',last.won?h.win:h.fail,last)]:[];
    const tail=final?[]:after;
    // При нескольких деталях спасение важнее неудавшихся переговоров.
    if(save)before.unshift(before.splice(before.findIndex(x=>x.kind==='save'),1)[0]);
    const selected=before.slice(0,2-ending.length-tail.length);
    for(const d of selected)shown.add(d.kind==='help'?log[d.refs[0]-1].actor:d.kind);
    add(p.results[result],title,e,...selected,outcome,...tail,...ending);
  }
  // Крайний случай — смерть в самой первой схватке. В обычной книге
  // вызов и первый удар входят в свёртку, здесь раскрываем их отдельно.
  if(chapters.length<6){
    const end=chapters.pop(), b=battles[0], blow=b.rows.find(x=>x.action==='strike');
    add('Встреча',name+' встречает '+p.enemies[b.enemy][2],b.start,
      line('encounter',cap(p.enemies[b.enemy][0])+' преградил дорогу.',b.start));
    add('Первый удар',name+' начинает бой',blow,
      line('opening',name+' ударил '+h.moves[blow.tool][1]+'.',blow));
    end.title=end.title.replace(/^Глава [IVX]+/,'Глава '+roman[chapters.length]);
    chapters.push(end);
  }
  return chapters;
};
if(typeof module!=='undefined')module.exports=p;
})();
