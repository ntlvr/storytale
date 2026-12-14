function shuffle(list,random){
 const out=list.slice()
 for(let i=out.length-1;i>0;i--){
  const j=Math.floor(random()*(i+1)), t=out[i];out[i]=out[j];out[j]=t
 }
 return out
}
function bookDeck(S,genre,seed,r){
 let x=seed
 const random=()=>((x=x*16807%2147483647)/2147483647)
 const g=genre===1?'Фэнтези':'Детектив',G=GEN[g]
 S.gxp={[g]:S.xp};S.job={on:!!S.arch,p:'arch'};S.uid=0
 const {I,finalizeIdea,gauss,wpick}=baseIdea(S,g,random)
 var offerPool=I.choices;
 function option(f,i){
  const c=offerPool[f.act].opts[i]
  return {skill:c.skill,tier:c.tier,name:['Завязка','Поворот','Развязка'][f.act]+' · '+['I','II','III'][f.act],source:'Выбор · '+(f.act+1)}
 }
 function finish(count,hero,project) {
  var base=I.cards.filter(Boolean).concat(I.choices[0].opts,I.choices[1].opts,I.choices[2].opts);
  var it=base.reduce(function(sum,c){return sum+c.tier;},0)/base.length;
  var dens=0;
  var cards=[];
  for(var a=0;a<count;a++){
   // Replay at the point the act was revealed. A later choice must never reroll it.
   var view=project(a+1), result=view.r;
   dens=(result.density-.7)*3+(E2END_BAD[result.end]||0);
   var f=r.forks[a], selected=f.opts[f.chosen];
   var choice=r.log.find(function(e){return e.t===f.t && e.who==='герой' && e.id===selected.id;});
   if(!choice) throw Error('Missing choice');
   var first=option(f,f.chosen);
   first.choice=a+1; first.act=a+1; first.event=choice.i; first.txt=choice.text;
   cards.push(first);
   var slot=0;
   for(var t=a*5;t<a*5+5;t++){
    if(t===f.t) continue;
    var events=r.log.filter(function(e){return e.t===t;});
    var e=events.find(function(e){return e.who==='герой';})||events[0];
    if(t===14 && events.length)e=events[events.length-1];
    var c=I.cards[a*5+slot++];
    c.act=a+1; c.source=e?'Акт '+(a+1):'Связка';
    c.event=e?e.i:-1;
    var fragment=e && view.items.find(function(v){return v.e && v.e.i===e.i;});
    var type=e && e.coin?'coin':t===14?'finale':fragment?fragment.kind:e && e.id==='hook'?'hook':e && e.who==='герой'?'hstep':e && e.who==='злодей'?'strike':'beat';
    var role=E2KIND[type]||['Сцена','plot'];
    var mod=dens+(e?(result.chain.indexOf(e.i)>=0 ? .4:-.4):-.5);
    if(fragment && fragment.rare)mod+=1;
    if(type==='coin')mod-=1;
    if(type==='twist')mod+=.4;
    c.skill=e && random()<.7?role[1]:wpick(G.w);
    c.tier=cl(Math.round(it+gauss()*.8+mod),0,8);
    c.txt=events.map(function(z){return z.text;}).filter(Boolean).join(' · ')||c.name;
    c.name=e?role[0]:'Связка';
    cards.push(c);
   }
  }
  if(count<3)return {cards:cards};
  I.extra.forEach(function(c){c.tier=cl(Math.round(it+gauss()*.8+dens),0,8);c.source=c.src;c.act=3;});
  I.hero=hero; I.cards=cards;
  return finalizeIdea(I);
 }
 return {option,finish}
}
// A compact tab-delimited snapshot. No player text is fed to the engine.
function story(genre, seed, cre, plot, char, insp, ...choices) {
 const g=['fantasy','detective'][genre-1], S={cre,plot,char,insp}
 const profile=choices[0]===99?choices.splice(0,6):[99,10,10,0,0,0]
 Object.assign(S,{dia:profile[1],sty:profile[2],xp:profile[3],note:profile[4],arch:profile[5]})
 if(!g)throw Error('Missing genre')
 function run(path,fast) {
  S.seed=seed
  let x=seed
  return e2Run(g,()=>((x=x*48271%2147483647)/2147483647),path,S,fast)
 }
 // Only offer branches that can reach all three decision points. Never inspect
 // victory, rewards or quality to decide which stories qualify.
 function viable(path) {
  const a=path.length, f=run(path,true).forks[a]
  if(!f || f.act!==a)return []
  return f.opts.map((o,i)=>i).filter(i=>a===2||viable(path.concat(i)).length>=2)
 }
 let options=[]
 if(choices.length<3) {
  for(let n=0;n<48;n++){
   options=viable(choices)
   if(options.length>=(choices.length?2:3)) break
   if(choices.length || n===47) throw Error('No playable E2 path')
   seed=seed*16807%2147483647
  }
 }
 const E=run(choices,false), r=E.r, fill=E2.syn.filler(r), done=choices.length===3
 function clean(s){return String(s||'').replace(/[\r\n\t]+/g,' ').trim()}
 function sentence(e){return clean(E2.syn.sentence(e,r,fill)||e.text)}
 function branchData(cards) {
  cards.slice(0,15).forEach(function(c,index){
   var event=r.log[c.event];
   if(!event)return;
   var offered=c.choice?viable(choices.slice(0,c.choice-1)):[];
   line('J',index+1,event.id,offered.indexOf(choices[c.choice-1])+1);
   if(c.choice){
    var fork=r.forks[c.choice-1];
    offered.forEach(function(i){
     if(i===fork.chosen)return;
     var o=fork.opts[i], info=deck.option(fork,i);
     line('A',index+1,o.id,info.skill,info.tier,clean(summary(o,fork)));
    });
   }else if(event.otherMoves && event.otherMoves.length){
    var move=event.otherMoves[0];
    var desc=clean(move.text).replace(/\{[^}]*\}/g,'…');
    if(desc && desc!==event.text)line('A',index+1,move.id,'-','-',desc);
   }
  });
 }
 function project(length) {
  return length===choices.length?E:run(choices.slice(0,length),false);
 }
 function summary(o,f){
  let s=clean(o.text)
  if(!s||s.includes('по-своему')||s.includes('{')||f.opts.filter(x=>x.text===o.text).length>1){
   const q=sentence({t:f.t,who:'герой',id:o.id,tmpl:o.tmpl,i:r.log.findIndex(e=>e.t===f.t),ok:true,text:s})
   s=q.split(/[.!?] /)[0]
  }
  return s.replace(/\{[^}]*\}/g,'…')
 }
 const intro=E.items.filter(x=>x.kind==='start'||x.kind==='hook'||x.kind==='goal').map(x=>x.text).join(' ')
 const lines=[]
 function line(...a){lines.push(a.join('\t'))}
 line('I',genre,seed,cre,plot,char,insp,choices.join('')||'-',E.X.cast.H[E.hero].full,clean(intro),done?r.end:'-')

 line('B',...profile)
 const deck=bookDeck(S,genre,seed,r)
 const items=E.items.slice()
 for(let a=0;a<choices.length;a++){
  const f=r.forks[a], i=choices[a], o=f.opts[i]
  const e=r.log.find(x=>x.t===f.t&&x.id===o.id&&x.who==='герой')
  if(!e||!f.picked||f.act!==a) throw Error('Invalid E2 branch')
  const text=sentence(e)
  line('P',i,o.id,e.i,e.ok?1:0,summary(o,f),text)
  const pick=deck.option(f,i)
  line('D',pick.name,pick.skill,pick.tier)
  if(done&&!items.some(x=>x.e&&x.e.i===e.i)&&text){
   const pos=items.findIndex(x=>x.kind==='epi'||(x.e&&x.e.i>e.i))
   items.splice(pos<0?items.length:pos,0,{act:a,e,text:text[0].toUpperCase()+text.slice(1)+(/[.!?…]$/.test(text)?'':'.')})
  }
 }
 if(!done){
  const f=r.forks[choices.length]
  for(const i of options){
   const o=f.opts[i],c=deck.option(f,i)
   line('O',i,'book'+(f.act+1)+'_'+i,c.name,summary(o,f),o.id,c.skill,c.tier)
  }
 }else{
  var book=deck.finish(choices.length,E.X.cast.H[E.hero].full,project)
  evidence(r,book,items,line,clean,sentence,summary,a=>viable(choices.slice(0,a)))
  line('F',book.title,book.rar,RAR[book.rar][0])
  for(const c of book.cards)line('K',clean(c.name),c.skill,c.tier,c.source,c.act,c.choice||0,c.event==null?-1:c.event,clean(c.txt||'').replace(/\{[^}]*\}/g,'…'))
  for(let a=0;a<3;a++)line('S',a,clean(items.filter(x=>x.act===a).map(x=>x.text).join(' ')))
 }
 const cutoff=done?15:[1,5,10][choices.length]
 line('V',1);
 if(!done){
    var partialCards=deck.finish(choices.length,'',project).cards;
    partialCards.forEach(function(c){
      line('K',clean(c.name),c.skill,c.tier,c.source,c.act,c.choice||0,c.event==null?-1:c.event,clean(c.txt||'').replace(/\{[^}]*\}/g,'…'));
    });
 }
 branchData(done?book.cards:partialCards);
 // Y (14.12.2026): строка синопсиса для каждой основной карточки — № карточки и предложение E2.syn о её событии.
 //   Читает room/sim/ideas.lua (c.syn), показывает вылет карточек акта в room/story_stage.lua. Связки (без события) — без Y.
 //   Синхронно вписано руками в room/e2.txt (TypeScript для пересборки на ПК нет).
 ;(done?book.cards:partialCards).slice(0,15).forEach(function(c,index){var e=r.log[c.event];if(!e)return;var s=sentence(e);if(s)line('Y',index+1,s.charAt(0).toUpperCase()+s.slice(1));});
 // W/R (14.12.2026, PV: «конкретный причинно-следственный граф, который пишется на ходу»).
 //   Зачем: экран «Структура произведения» (room/story_stage.lua) показывает, ИЗ-ЗА ЧЕГО появилась каждая карточка.
 //   Карточка = такт. Акт a (0..2) — такты a*5..a*5+4: карта выбора — такт развилки r.forks[a].t, остальные четыре —
 //   оставшиеся такты по порядку (ровно как раскладывает deck.finish выше). Все события E2 такта принадлежат его карточке;
 //   события после 14-го такта (финальный бой, победа злодея) — последней карточке.
 //   W №карточки такт кто ok случай цепь — как появилась карточка: кто сделал её событие (герой/злодей/автор/мир/бой;
 //     '-' у связки), удалось ли (1/0), «по счастливой случайности» (e.coin), лежит ли на причинной цепи к финалу (r.chain,
 //     только у готовой идеи). Читает room/sim/ideas.lua (c.takt, c.who, c.ok, c.coin, c.chain).
 //   R №куда №откуда факты — причинная нитка: у события карточки «куда» в src стоит событие карточки «откуда».
 //     src E2 ставит сам при создании события (needSrc — кто дал нужный факт, прошлый шаг злодея, улики для разгадки,
 //     потерянный факт…); у боя и победы злодея добавлены события, давшие факты цели (так же считает r.chain).
 //     Факты — что именно передано: общие у need/expected/drop следствия и give причины, иначе give причины.
 //     Читает room/sim/ideas.lua (v.links), рисует story_stage.lua (нитки и подписи).
 ;(function(cards){
  var acts=Math.min(3,Math.floor(cards.length/5)),limit=acts*5,byT={},takt={},edges={},order=[];
  var FACT={PHYS:'физическая улика',OBJ:'предмет',WIT:'показания',DOC:'документ',TIME:'время',MOT:'мотив'};
  function fname(f){var p=String(f).split(':');if(p[0]==='улика'&&FACT[p[1]])return FACT[p[1]];if(/^злодей[_:]/.test(String(f)))return 'шаг плана злодея';if(p[0]==='помеха')return 'преграда: '+fname(p.slice(1).join(':'));return clean(String(f).replace(/_/g,' ').replace(/:/g,': '));}
  for(var a=0;a<acts;a++){var f=r.forks[a],slot=0;byT[f.t]=a*5+1;for(var t=a*5;t<a*5+5;t++){if(t!==f.t)byT[t]=a*5+2+slot++;}}
  for(var t in byT)takt[byT[t]]=+t;
  var chain=done?r.chain:[];
  function cardOf(e){return byT[Math.min(e.t,limit-1)];}
  for(var k=1;k<=limit;k++){var c=cards[k-1],e=c&&r.log[c.event];line('W',k,takt[k],e?e.who:'-',e&&e.ok===false?0:1,e&&e.coin?1:0,e&&chain.indexOf(e.i)>=0?1:0);}
  r.log.forEach(function(e){
   if(!done&&e.t>=limit)return;
   var to=cardOf(e);if(!to)return;
   var goal=e.who==='бой'||e.id==='vwin',par=(e.src||[]).filter(function(i){return i<e.i;});
   if(goal)r.log.forEach(function(p){if(p.i<e.i&&p.give&&p.give.some(function(g){return r.goalFacts.indexOf(g)>=0;}))par.push(p.i);});
   var want=(e.need||[]).concat(e.expected||[],e.drop||[],goal?r.goalFacts:[]);
   par.forEach(function(i){
    var p=r.log[i];if(!p)return;
    var from=cardOf(p);if(!from||from===to)return;   // номера карточек не хронологичны (карта выбора первая в акте), сравниваем только «та же карточка»
    var gave=p.give||[],facts=gave.filter(function(g){return want.indexOf(g)>=0;});
    if(!facts.length)facts=gave.slice(0,2);
    var key=from+'>'+to;
    if(!edges[key]){edges[key]={from:from,to:to,f:[]};order.push(key);}
    facts.forEach(function(g){var n=fname(g);if(n&&edges[key].f.indexOf(n)<0)edges[key].f.push(n);});
   });
  });
  order.forEach(function(key){var d=edges[key];line('R',d.to,d.from,d.f.slice(0,3).join(', ')||'-');});
 })((done?book.cards:partialCards).slice(0,15));
 line('L',JSON.stringify({hero:r.hero,villain:r.villain,ha:E.ha,va:E.va,desire:r.desire,goal:r.vGoal,
  events:r.log.filter(x=>done||x.t<cutoff),chain:done?r.chain:[],end:done?r.end:null}))
 return lines.join('\n')
}
