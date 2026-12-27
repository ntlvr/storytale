/* Ядро без DOM, часов и текста. ui.js и check.js передают пакет p, паспорт
 * {seed,hero,skills} и уже принятые решения (0 или 1). run возвращает новый
 * журнал до следующего вопроса либо до конца. Пересчёт короткого префикса
 * дешевле хранения снимков и даёт один путь исполнения для браузера и тестов.
 * В Lua достаточно целых по модулю 2^32 и сдвигов без знака. */
const engine=(()=>{
  // Mulberry32. Разные потоки для дороги, боя, речи и книги. Дополнительная
  // реплика не должна сдвинуть следующий бросок урона.
  function random(seed,stream=0){
    let state=(seed+Math.imul(stream,0x9e3779b9))>>>0;
    return ()=>{
      let x=state=(state+0x6D2B79F5)>>>0;
      x=Math.imul(x^(x>>>15),x|1);
      x^=x+Math.imul(x^(x>>>7),x|61);
      return ((x^(x>>>14))>>>0)/4294967296;
    };
  }
  const pick=(array,rng)=>array[Math.floor(rng()*array.length)];
  const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
  function run(p,{seed,hero,skills:s},answers=[]){
    const h=p.heroes[hero], t=p.tuning;
    if(!Number.isInteger(seed)||seed<0||seed>4294967295||!h||
       Object.keys(p.skills).some(k=>!Number.isInteger(s[k])||s[k]<1||s[k]>100)||
       h.unlock>s.creative) throw Error('input');
    const route=['fork','meet','fight','find','duel','event','camp','boss'];
    if(s.plot>=t.longer[0])route.splice(6,0,'fight');
    if(s.plot>=t.longer[1])route.splice(4,0,'event');
    const road=random(seed,1), speech=random(seed,2), social=random(seed,3);
    const log=[], party=[], events=p.events.map((_,i)=>i);
    let hp=h.hp, enemyHp=null, node=0, tick=0, answered=0, pending=null;
    let path, item, wound, truce, buff, rescued=false, fled=false, won=false;
    // Каждая запись — состояние ПОСЛЕ действия. hp всегда здоровье героя,
    // after — здоровье цели, если она участвует в бою. Причина указывает назад,
    // для отложенных эффектов прямо на решение, получение вещи или старую рану.
    function emit(action,extra={}){
      const e={id:log.length+1,node,tick,actor:hero,action,target:null,tool:null,
        damage:0,heal:0,wound:wound?.kind??null,helper:null,cause:log.length||null,...extra,
        hp,enemyHp};
      e.after=e.target===hero?hp:e.target&&p.enemies[e.target]?enemyHp:null;
      log.push(e);
      return e;
    }
    // Остановиться до выбора. Экран видит кандидата и шанс мира до нажатия.
    function ask(type,data={}){
      const value=answers[answered];
      if(value===undefined){pending={type,node,...data};return null}
      if(value!==0&&value!==1)throw Error('answer');
      answered++;
      return emit('choose',{type,value,...data});
    }
    // Отдельный бросок редкости и равномерный выбор внутри ступени.
    function draw(groups,prefix){
      const roll=road(), k=s.creative/100;
      const tier=roll<t.strange*k*k?2:roll<t.strange*k*k+t.rare*k?1:0;
      return prefix+tier+'_'+Math.floor(road()*groups[tier].length);
    }
    function recover(n){
      const old=hp;
      hp=Math.min(h.hp,hp+n);
      return hp-old;
    }
    function lose(cause){
      if(!item)return;
      emit('lost',{tool:item.tool,cause,origin:item.id});
      item=null;
    }
    // Один бой. 61..88 здоровья на ~7 урона, финал длиннее. Обмен за
    // такт, каждый удар отдельно. До 20 тактов, затем решающий удар героя.
    function fight(id,kind){
      const boss=kind==='boss', first=node===3, rng=random(seed,10+node);
      const [,,,,mode,life,power]=p.enemies[id];
      const roll=n=>Math.floor(rng()*n);
      const max=(boss?89:68)+roll(13)+life+t.teamHP*party.length;
      enemyHp=max;
      // Четверть обычных противников слабее, четверть сильнее. Босс получает 0..2.
      const strength=boss?roll(3):pick([-1,0,0,1],rng);
      const enter=emit('enter',{actor:id,target:hero,max,strength,team:party.length});
      let open=0, threat=0, shield=0, bonus=0, ambush=false;
      if(kind==='duel'){
        const chance=Math.round(100*t.peaceBase+s.talk*t.peace);
        const choice=ask('duel',{enemy:id,chance});
        if(!choice)return;
        if(choice.value===0){
          const ok=road()*100<chance;
          const deal=emit('deal',{target:id,ok,quote:speech()<s.talk*t.speech/100,cause:choice.id});
          if(ok){
            truce=deal;
            emit('end',{target:id,result:'peace',cause:deal.id});
            return;
          }
          ambush=true;
        }else open=6;
      }
      // Башня добавляет опасность в начале, зато даёт удар из засады в финале.
      // Брод экономит здоровье в начале и сокращает отдых перед финалом.
      if(first){
        threat=path.value===0?1:-1;
        emit('effect',{type:'road',amount:threat,cause:path.id});
      }
      if(boss&&path.value===0){
        open+=14;
        emit('effect',{type:'shortcut',amount:14,cause:path.id});
      }
      if(boss&&truce&&road()<s.plot*t.echo/100){
        // Тот же участник переговоров, даже если дальше встречался такой же тип.
        enemyHp-=16;
        emit('return',{actor:truce.target,helper:truce.target,target:id,damage:16,cause:truce.id});
      }
      if(buff){
        if(buff.effect==='armor')shield=buff.amount;
        else bonus=buff.effect==='power'?buff.amount:-buff.amount;
        emit('effect',{type:buff.effect,amount:buff.amount,cause:buff.id});
        buff=null;
      }
      const old=wound;
      let saved=null, lastHit=null, risen=false, drain=0;
      const used=new Set();
      // Помощь и речь фиксируются в момент действия. Спасение отличается от
      // обычной помощи: оно возможно только при смертельном входящем уроне.
      function help(member,special,amount){
        used.add(member.actor);
        return emit('help',{actor:member.actor,target:hero,helper:member.actor,cause:member.id,
          heal:['heal','save','chant'].includes(special)?amount:0,
          special,amount,quote:speech()<s.talk*t.speech/100});
      }
      function use(effect,amount){
        return emit('use',{tool:item.tool,cause:item.id,effect,amount,target:hero,heal:effect==='heal'?amount:0});
      }
      for(tick=1;tick<=20&&hp&&enemyHp;){
        // У первой способности период 3, у второй 4, суперудар на 9 и 18.
        let slot=tick%9===0?3:tick%4===0?2:tick%3===0?1:0;
        if(mode==='silence'&&slot===2)slot=0;
        const [, ,extra,guard=0,leech=0,pierce=0,rage=0]=h.moves[slot];
        let hit=4+roll(5)+extra+(hp<h.hp*.4?rage:0)+(tick===1?open:0);
        if(tick<=4)hit+=bonus;
        if(old&&tick===2){
          hit-=3;
          emit('effect',{type:'ache',amount:3,cause:old.id});
        }
        if(mode==='guard'&&!pierce&&tick%3===1)hit-=3;
        if(mode==='curse'&&tick>5)hit-=2;
        // Разные точки вмешательства. Два спутника не вытесняют друг друга.
        let cover=0;
        for(const m of party){
          if(used.has(m.actor))continue;
          const role=p.friends[m.actor][1];
          if(role==='heal'&&hp<h.hp*.78)help(m,role,recover(10));
          if(role==='cover'&&tick===2){cover=8;help(m,role,8)}
          if(role==='steal'&&tick===3){hit+=8;help(m,role,8)}
          if(role==='aim'&&tick===4){hit+=10;help(m,role,10)}
          if(role==='chant'&&tick===5){hit+=6;help(m,role,recover(5))}
        }
        // Вещи срабатывают по условию. Лечение одноразовое, остальное
        // перезаряжается в начале боя. Потеря исключает дальнейшее применение.
        const [,effect,n]=item?p.gear[item.tool]:[];
        if(effect==='heal'&&hp<h.hp*.62){
          const e=use(effect,recover(n));
          lose(e.id);
        }
        if(effect==='power'&&tick%4===0){hit+=n;use(effect,n)}
        if(effect==='thorn'&&tick===2){hit+=n;use(effect,n)}
        const attack=()=>{
          const damage=Math.min(enemyHp,tick===20?enemyHp:Math.max(1,hit));
          enemyHp-=damage;
          lastHit=emit('strike',{target:id,tool:slot,damage,heal:recover(leech),decisive:tick===20});
          if(!enemyHp&&mode==='rise'&&!risen&&tick<20){
            risen=true;
            enemyHp=12;
            emit('effect',{actor:id,type:'rise',target:id,heal:12});
          }
        };
        if(!ambush||tick!==1)attack();
        if(!enemyHp)break;
        // Вилка входящей силы меняет опасность между встречами. Доплата за
        // каждого спутника округляется стохастически без накопления ошибки.
        // У рядового врага базовая сила 3, 4 по циклу, у финального 6.
        let hurt=(boss?6:tick%2===0?4:3)+roll(5)-2+power+threat+strength+
          Math.floor(party.length*t.teamPower+rng());
        if(mode==='ring')hurt+=tick%5-2;
        if(mode==='copy')hurt=Math.max(1,Math.round(hit*.72));
        if(mode==='swarm'&&enemyHp<max/3)hurt+=4;
        if(mode==='burst'&&tick%4===0)hurt+=4;
        if(mode==='rush')hurt+=tick<4?3:-1;
        if(mode==='poison')hurt+=Math.floor(tick/4);
        if(mode==='charge')hurt+=tick%3===0?7:-3;
        if(mode==='slow')hurt=tick%2===0?hurt*2+1:0;
        if(mode==='mirror'&&slot>0)hurt+=2;
        if(mode==='rob'&&tick===4&&item)lose(enter.id);
        if(mode==='regen'&&tick%3===0)drain=4;
        if(mode==='drain'&&tick%2===0)drain=3;
        hurt=Math.max(0,hurt-cover-(ambush&&tick===1?0:guard)-(tick<=4?shield:0));
        if(effect==='block'&&item&&tick%2===1&&hurt){
          use(effect,Math.min(n,hurt));hurt=Math.max(0,hurt-n);
        }
        if(effect==='dodge'&&item&&tick%(3+n)===0&&hurt){
          use(effect,hurt);hurt=0;
        }
        // Один шанс на спасение за путь. Бегство возможно лишь до финала,
        // если следующий удар почти наверняка станет последним.
        const savior=party.find(m=>p.friends[m.actor][1]==='save');
        const rescue=hurt>=hp&&!rescued&&savior;
        const damage=Math.min(hp,hurt);
        hp-=damage;
        const heal=Math.min(max-enemyHp,drain);
        enemyHp+=heal;drain=0;
        const reply=emit('strike',{actor:id,target:hero,tool:'attack',damage,heal});
        if(rescue){
          rescued=true;
          saved=help(savior,'save',recover(25));
        }
        if(!hp)break;
        if(!wound&&damage>=5&&hp<h.hp*.67&&rng()<.38){
          const kind=roll(p.wounds.length);
          wound=emit('hurt',{target:hero,wound:kind,kind,cause:reply.id});
        }
        if(ambush&&tick===1)attack();
        if(!boss&&enemyHp&&!fled&&hp<=12&&rng()<.62){
          fled=true;
          lose(reply.id);
          emit('end',{target:id,result:'fled',cause:reply.id});
          return;
        }
        if(!enemyHp)break;
        tick++;
      }
      const min=Math.min(...log.slice(enter.id-1).map(e=>e.hp));
      const result=!hp?'dead':saved?'saved':min<=h.hp*.22?'close':
        min>h.hp*.35&&enter.hp-min<=h.hp*.22?'easy':'normal';
      emit('end',{target:id,result,helper:hp&&saved?saved.helper:null,
        cause:hp?lastHit.id:log.length});
      won=boss&&hp>0;
    }
    emit('start',{target:h.boss,seed,skills:{...s}});
    for(const type of route){
      node++;tick=0;enemyHp=null;
      if(type==='fork')path=ask(type);
      if(type==='meet'){
        const pool=Object.keys(p.friends), guest=pick(pool,social);
        const invite=ask(type,{guest});
        if(!invite)break;
        if(invite.value)emit('pass',{actor:guest,cause:invite.id});
        else{
          const extra=social()<t.recruit*(s.cast/100)**2;
          for(const actor of extra?[guest,pick(pool.filter(x=>x!==guest),social)]:[guest]){
            party.push(emit('join',{actor,cause:invite.id,deep:s.cast>=t.depth}));
          }
        }
      }
      if(type==='find')item=emit('find',{tool:draw(p.items,'i')});
      if(type==='event'){
        const index=pick(events,road);
        events.splice(events.indexOf(index),1);
        const [,,,effect,amount]=p.events[index];
        const damage=effect==='hurt'?Math.min(amount,hp-1):0;
        hp-=damage;
        const e=emit('event',{index,effect,amount,target:hero,damage,heal:effect==='heal'?recover(amount):0});
        if(!damage&&effect!=='heal')buff=e;
      }
      if(type==='camp')emit('rest',{target:hero,cause:path.id,short:!!path.value,heal:recover(path.value?26:41)});
      if(type==='fight'||type==='duel'||type==='boss')fight(type==='boss'?h.boss:draw(p.foes,'f'),type);
      if(pending||!hp)break;
    }
    if(!pending)emit('finish',{won,target:h.boss});
    return {log,route,pending,won};
  }
  return {run,random,pick,clamp};
})();
if(typeof module!=='undefined') module.exports=engine;
