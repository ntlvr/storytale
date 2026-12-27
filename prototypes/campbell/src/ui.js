/* Экран — проигрыватель готовых записей. core.js выдаёт префикс до
 * вопроса, следующий ответ удлиняет его. Ни таймер, ни открытие журнала
 * не меняют симуляцию. book.js вызываем только после показа финала. */
(()=>{
const p=fantasy, $=id=>document.getElementById(id);
const skills=Object.fromEntries(Object.keys(p.skills).map(k=>[k,1]));
let seed=1, hero='knight', run, answers, cursor, speed, timer, pendingBook;
const landscape='<svg class="land" aria-hidden="true" viewBox="0 0 800 320" preserveAspectRatio="xMidYMid slice"><use href="#land"/></svg>';
// Дальние ели стоят по линии холмов. Это фиксированная геометрия без бросков.
$('trees').innerHTML=Array.from({length:45},(_,i)=>{
  const x=i*19, y=254-Math.abs(400-x)*.22-((i*37)%47);
  return '<use href="#fir" transform="translate('+x+' '+y+') scale('+(1+i%4*.39)+')"/>';
}).join('');
const paths={
 knight:'M5 5l11-3 11 3v10q0 10-11 15Q5 25 5 15z M16 7v16M11 13h10',
 mage:'M5 14a11 11 0 1 1 22 0q0 6-5 8v6H10v-6q-5-2-5-8zM10 14l3 2m9-2-3 2m-5 9v3m4-3v3',
 wyrm:'M4 29l6-10 10-2 5-4-8-2-4 3-5-1 4-5-4-6 9 4 9-3-3 6 6 6-5 7-7 2-2 5zM18 10h1',
 lord:'M3 8l7 7 6-11 6 11 7-7-4 15H7zM7 27h18M16 15v4',
 fight:'M5 3l4 1 17 19-3 3L5 7zM27 3l-4 1-5 6m-6 6-7 7 3 3 7-7M4 20l7 7m10 0 7-7M20 13l7-6V3',
 road:'M16 29V3M5 6h18l5 4-5 4H5zM26 17H9l-5 4 5 4h17z'
};
const icon=k=>'<svg class="icon" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="'+paths[k]+'"/></svg>';
const name=id=>p.heroes[id]?.name||p.enemies[id]?.[0]||p.friends[id]?.[0]||'—';
const hp=(v,max)=>'<div class="hp"><div style="width:'+100*v/max+'%"></div></div><small>'+v+' / '+max+'</small>';
const tools=()=>{$('tools').innerHTML='<span class="sub">Зерно '+seed+'</span><button id="log">Журнал</button>';$('log').onclick=()=>journal([])};
const hints={creative:'Герои и редкость встреч',plot:'Длина пути и последствия',cast:'Число спутников и их истории',talk:'Шанс на мир и реплики',style:'Голос рассказчика'};
// Настройка не сбрасывается при возврате из книги. Новое зерно предлагаем
// по порядку. Его можно вручную вернуть для повтора.
function setup(){
  $('tools').innerHTML='<span class="kicker">Фэнтези</span>';
  $('main').innerHTML=`<div class="top"><h1>Новая книга</h1><label class="seed">Зерно <input type="number" min="0" max="4294967295" required value="${seed}" id="seed"></label></div>
  <div class="grid"><section class="panel" id="roster"></section>
  <section class="sheet"><h2>Навыки автора</h2>${Object.entries(p.skills).map(([k,v])=>
    `<label><span class="stat">${v}<output id="n${k}">${skills[k]}</output></span>
    <input type="range" min="1" max="100" id="${k}" value="${skills[k]}"><small>${hints[k]}</small></label>`).join('')}
  <button class="primary" id="start">Начать путь　→</button></section></div>`;
  for(const k in skills)$(k).oninput=()=>{
    skills[k]=Number($(k).value);
    $('n'+k).textContent=skills[k];
    if(k==='creative')cast();
  };
  cast();
  $('start').onclick=()=>{
    if(!$('seed').reportValidity())return;
    seed=Number($('seed').value);
    answers=[];cursor=0;speed=1;pendingBook=false;
    $('main').innerHTML=`<div class="bar"><h2>${p.heroes[hero].title}</h2><div id="location" class="kicker"></div></div>
      <div id="road" class="road"></div><section class="stage"><div id="stage" class="scene battle"></div><div id="notes"></div></section>
      <div id="decide"></div><div class="actions"><button data-speed="1" class="on">×1</button><button data-speed="4">×4</button><button data-speed="0">Сразу к концу</button></div>`;
    tools();
    for(const btn of document.querySelectorAll('[data-speed]'))btn.onclick=()=>{
      speed=Number(btn.dataset.speed);
      for(const b of document.querySelectorAll('[data-speed]'))b.classList.toggle('on',btn===b);
      if(cursor<run.log.length){clearTimeout(timer);advance()}
    };
    window.scrollTo(0,0);
    simulate();
  };
}
function cast(){
  if(skills.creative<p.heroes[hero].unlock)hero='knight';
  const h=p.heroes[hero];
  $('roster').innerHTML=`<div class="scene cover">${landscape}<div class="kicker">${h.role}</div><h2>${h.name}</h2>
    <p>${h.hook} ${h.name} хочет ${h.goal}.</p></div>
    <div class="heroes">${Object.entries(p.heroes).map(([id,x])=>{
      const locked=x.unlock>skills.creative;
      return `<button data-hero="${id}" ${locked?'disabled':''} class="${id===hero?'on':''}">${icon(id)}${x.role}<small>${locked?'Креативность '+x.unlock:x.name}</small></button>`;
    }).join('')}</div>
    <div class="info"><div class="bar"><h3>${h.tactic}</h3><b class="accent">♥ ${h.hp}</b></div>
    <div class="moves">${['Умение','Умение','Суператака','Без боя'].map((label,i)=>'<div><small>'+label+'</small>'+(i<3?h.moves[i+1][0]:h.peace)+'</div>').join('')}</div></div>`;
  for(const btn of document.querySelectorAll('[data-hero]'))btn.onclick=()=>{hero=btn.dataset.hero;cast()};
}
// До очередного решения симуляцию запускаем ровно один раз.
function simulate(){
  run=engine.run(p,{seed,skills,hero},answers);
  $('decide').innerHTML='';
  advance();
}
// В один кадр входят оба удара такта и все их последствия. При ускорении
// до конца останавливаемся на каждой неотвеченной развилке.
function advance(){
  const log=run.log;
  if(!speed)cursor=log.length;
  else if(cursor<log.length){
    const a=log[cursor++];
    while(cursor<log.length&&log[cursor].node===a.node&&log[cursor].tick===a.tick)cursor++;
  }
  const waiting=cursor===log.length&&run.pending;
  if(cursor===log.length&&!waiting){
    if(!speed||pendingBook){read();return}
    pendingBook=true;
    timer=setTimeout(read,1150/speed);
  }
  const now=log[cursor-1], node=waiting?waiting.node:Math.max(1,now.node);
  const here=log.slice(0,cursor).filter(e=>e.node===node);
  const frame=here.filter(e=>e.tick===now.tick);
  const foe=here.find(e=>e.action==='enter'), h=p.heroes[hero];
  const type=run.route[node-1];
  $('location').textContent=p.labels[type]+' · '+node+' / '+run.route.length;
  $('road').innerHTML=run.route.map((r,i)=>'<div class="step '+(i+1===node?'current':i<node?'done':'')+'"><b>'+(i+1)+'</b><span>'+p.labels[r]+'</span></div>').join('');
  const caption=id=>{
    const e=frame.find(x=>x.action==='strike'&&x.actor===id);
    return e?'<div class="hit impact">'+tool(e)+' · '+(e.damage?'−'+e.damage:'блок')+'</div>':'';
  };
  const guest=waiting?.guest||here.find(e=>e.action==='join'||e.action==='pass')?.actor;
  const find=here.find(e=>e.action==='find'), event=here.find(e=>e.action==='event');
  const title=guest?name(guest):find?p.gear[find.tool][0]:event?p.events[event.index][0]:p.labels[type];
  const subtitle=guest?p.friends[guest][3]:find?p.findUse[p.gear[find.tool][1]]:event?
    p.events[event.index][2].replaceAll('{h}',h.name):type==='camp'?'Впереди '+name(h.boss):h.hook;
  $('stage').innerHTML=landscape+`<div>${icon(hero)}<h2>${h.name}</h2><small>${h.role}</small>${hp(now.hp,h.hp)}${caption(hero)}</div>
    <div class="rival">${icon(foe?'fight':'road')}<h2>${foe?name(foe.actor):title}</h2><small>${foe?p.traits[p.enemies[foe.actor][4]]:subtitle}</small>
    ${foe?hp(now.enemyHp,foe.max)+caption(foe.actor):''}</div>`;
  const status=frame.filter(e=>!['strike','start','choose','finish'].includes(e.action)).map(describe);
  const party=log.slice(0,cursor).filter(e=>e.action==='join').map(e=>name(e.actor));
  const latest=log.slice(0,cursor).findLast(e=>e.action==='find'||e.action==='lost');
  $('notes').innerHTML=(status.join(' · ')||(waiting?'Решение автора':now.tick?'Такт '+now.tick:'Цель — '+h.goal))+
    '<small>'+[...party,latest?.action==='find'?tool(latest):'',now.wound!==null?p.wounds[now.wound][0]:''].filter(Boolean).join(' · ')+'</small>';
  if(waiting)decide(waiting);
  else if(cursor<log.length)timer=setTimeout(advance,(now.tick?690:1500)/speed);
}
function decide(q){
  const [title,a,aa,b,bb]=p.choices[q.type];
  const extra=q.type==='duel'?' · '+p.heroes[hero].peace+' · '+q.chance+'%':'';
  $('decide').innerHTML=`<h2>${title}</h2><div class="options"><button>${a}${extra}<small>${aa}</small></button><button>${b}<small>${bb}</small></button></div>`;
  $('decide').querySelectorAll('button').forEach((btn,i)=>btn.onclick=()=>{answers.push(i);simulate()});
}
// Перевод кодов журнала только для экрана. Номер удара расшифровывает пакет.
function tool(e){
  if(e.action==='strike')return e.actor===hero?p.heroes[hero].moves[e.tool][0]:p.enemies[e.actor][3];
  return p.gear[e.tool]?.[0]||'—';
}
function describe(e){
  switch(e.action){
    case 'choose':return p.choices[e.type][1+2*e.value];
    case 'start':return p.heroes[hero].goal;
    case 'enter':return e.team?'Враг готов к бою с отрядом':'Встреча';
    case 'join':return e.deep?p.friends[e.actor][3]:name(e.actor)+' в отряде';
    case 'end':return p.results[e.result];
    case 'finish':return e.won?'Цель достигнута':'Трагический конец';
    case 'help':return name(e.actor)+' '+p.friends[e.actor][2];
    case 'return':return name(e.actor)+' приходит на помощь';
    case 'deal':return p.heroes[hero].peace+' · '+(e.ok?'Удалось договориться':'Переговоры сорвались');
    case 'lost':return 'Потеря · '+tool(e);
    case 'use':return tool(e)+' '+p.gear[e.tool][3];
    case 'rest':return (e.short?'Короткий отдых':'Крепкий сон')+' +'+e.heal;
    case 'event':return p.events[e.index][0]+' · '+p.effects[e.effect];
    case 'effect':return e.type==='road'?(e.amount>0?'Часовой башни бьёт сильнее':'Брод помог застать врага врасплох'):p.effects[e.type]+(e.amount?' · '+e.amount:'');
    default:return p.actions[e.action];
  }
}
function read(){
  clearTimeout(timer);
  const book=binding.make(p,run.log);
  $('main').innerHTML=`<div class="book"><article class="panel"><div class="kicker">Фэнтези · Зерно ${seed}</div><h1>${book.title}</h1>
    ${book.chapters.map((c,i)=>`<div class="chapter"><button title="События главы в журнале" data-chapter="${i}">${c.title}</button><p>${c.lines.map(l=>l.text).join(' ')}</p></div>`).join('')}</article>
    <aside class="sheet"><div class="kicker">${run.won?'Цель достигнута':'Трагический конец'}</div><div class="score">${book.score}<span> / 100</span></div>
    ${book.reasons.map(r=>'<p>'+r+'</p>').join('')}<button id="again" class="primary">Ещё раз　→</button><small>Нажми на заголовок главы, чтобы увидеть события в журнале.</small></aside></div>`;
  for(const btn of document.querySelectorAll('[data-chapter]'))btn.onclick=()=>{
    const c=book.chapters[btn.dataset.chapter];journal([c.source,...c.lines.flatMap(l=>l.refs)]);
  };
  $('again').onclick=()=>{seed=(seed+1)>>>0;setup();window.scrollTo(0,0)};
  window.scrollTo(0,0);
}
// Пауза на время чтения. В журнале нет событий, до которых показ ещё не дошёл.
function journal(refs){
  clearTimeout(timer);
  // Рядом с переводом доступна сама запись, включая код приёма,
  // реплику (флаг quote) и причину. Данные вводятся только движком.
  const raw=e=>'<details><summary>Данные</summary><pre>'+JSON.stringify(e,null,2)+'</pre></details>';
  const table=run.log.slice(0,cursor).map(e=>'<tr class="'+(refs.includes(e.id)?'mark':'')+'" id="row'+e.id+'">'+
    [e.id,e.node,e.tick,name(e.actor),describe(e),name(e.target),tool(e),e.damage||'—',e.heal||'—',e.hp,e.enemyHp??'—',
      e.wound===null?'—':p.wounds[e.wound][0],name(e.helper),e.cause?'<a href="#row'+e.cause+'">'+e.cause+'</a>':'—',raw(e)]
      .map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('');
  $('ledger').innerHTML='<table><thead><tr>'+['№','Путь','Такт','Кто','Действие','Кому','Чем','Урон','Лечение','Герой','Враг','Рана','Помог','Причина','Запись'].map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+table+'</tbody></table>';
  $('journal').showModal();
  const jump=id=>$(id)?.scrollIntoView({block:'center'});
  jump('row'+(refs.length?refs[0]:cursor));
  for(const link of $('ledger').querySelectorAll('a'))link.onclick=e=>{e.preventDefault();jump(link.hash.slice(1))};
}
$('close').onclick=()=>$('journal').close();
$('journal').onclose=()=>{
  if(!$('stage'))return;
  if(cursor<run.log.length||pendingBook)timer=setTimeout(advance,350);
};
setup();
})();
