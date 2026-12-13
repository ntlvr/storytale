// =====================================================================================
// СИМУЛЯТОР БАЛАНСА · bot.js — политика бота-игрока
// -------------------------------------------------------------------------------------
// Зачем: «играть» в прототип экономики за игрока определённого стиля (styles.json) и снимать метрики.
// Как выполняется: функция BOT целиком превращается в строку и выполняется ВНУТРИ игры через
//   ev('('+BOT.toString()+')()')  (см. game.js → __ev). Поэтому здесь свободно используются
//   имена игры: S (состояние), A (действия кнопок, src/ui/05-actions.js), PUBS, HOUSE, sk(), demand()…
//   Снаружи (в node) эти имена не существуют — не вызывайте BOT напрямую.
// Принцип: бот жмёт только те же «кнопки», что и игрок (A.*), и иногда ставит то, что игрок ставит
//   ползунком/вкладкой (S.book.dil, S.focus). Никаких прямых правок денег/опыта.
// Порядок за неделю — week(P): работа → учёба → идея → книга → издатели → почта → заказы → быт →
//   навыки → дерево. Потом sim.js прокручивает 7 дней (dayTick, внутри — weekTick).
// С чем связано:
//   ← styles.json — параметры стиля P (описание полей в README.md)
//   → sim.js вызывает week(P) каждую неделю, sample() раз в 13 недель, final() в конце
//   → report.js читает то, что вернули sample()/final()
// Для LÖVE: сами решения (когда бросать работу, куда слать рукопись…) — это «ИИ игрока»;
//   его можно переписать на Lua 1:1, если в Lua-версии будут те же действия A.* и функции-запросы.
// =====================================================================================
function BOT(){
 // W — память бота за забег (не часть сохранения игры): когда бросил работу, сколько идей выкинул и т.п.
 const W={};
 // pickMax(список, оценка) → элемент с наибольшей оценкой (null для пустого)
 const pickMax=(arr,f)=>{let b=null,bv=-Infinity;for(const x of arr){const v=f(x);if(v>bv){bv=v;b=x}}return b};
 const mailOf=k=>S.mail.filter(m=>m.kind===k);       // письма одного вида: offer, perk, column, pord, mentor…
 const wInc26=()=>(S.wInc||[]).reduce((a,b)=>a+b,0);  // доход от письма за последние 26 недель (S.wInc копит weekTick, js/13-tick.js)

 // ---------- ЖАНР НОВОЙ ИДЕИ ----------
 // P.genre: 'start' — всегда стартовый; 'trend' — где сейчас выше спрос demand(g) (js/07-market-log.js),
 // с небольшим штрафом за повтор; 'rotate' — жанр, в котором меньше всего опыта (S.gxp).
 // Открытые жанры даёт genresOpen() (js/06-time-job.js): с 3-й ступени карьеры их больше одного.
 const genre=P=>{const G=genresOpen();
  if(P.genre==='trend')return pickMax(G,g=>demand(g)+(g===S.lastIdeaG?-15:0)+Math.random());
  if(P.genre==='rotate')return pickMax(G,g=>-(S.gxp[g]||0)+Math.random()*.5+(g===S.lastIdeaG?-5:0));
  return G.includes(P.startG)?P.startG:G[0]};

 // ---------- РАБОТА ----------
 // Повышение: просит, как только можно (promoOk, js/06-time-job.js).
 // Бросает работу (A.quit), когда письмо кормит: доход письма за полгода > quitK × зарплата за полгода
 //   и денег хватает на полгода расходов. quitK=0 — не бросает никогда (подёнщик).
 // Без работы: ищет (A.seek) из своего списка P.job, после университета — самую денежную «вузовскую».
 //   Пока ищет и денег нет — подёнщина (A.hire 'odd'), как сделал бы живой игрок.
 function job(P){
  if(promoOk())A.promo();
  if(S.job.on&&S.job.p!=='odd'){S.job.effort=!!P.effort&&!(bkOn('oblomov')||tOn(TN.idler))&&burnSt()<2;
   if(P.quitK>0&&wInc26()>P.quitK*salary()*26&&S.money>weekCost()*26){A.quit();W.quitW=W.quitW??S.w}
   return}
  // уже бросил и письмо всё ещё кормит (больше 12 кр/нед × quitK) — работу не ищет
  const writing=S.wInc&&S.wInc.length>=26&&wInc26()>(P.quitK||1)*12*em()*26;
  if(W.quitW!=null&&writing&&S.money>0)return;
  if(!S.search){const C=P.job.filter(k=>careerOpen(k)).concat(CAREERS.filter(k=>careerOpen(k)&&!PROF[k].taxi));
   const best=pickMax(C.filter(k=>PROF[k].uni),k=>PROF[k].sal[0])||C[0];
   if(best)A.seek({v:best})}
  if(!S.job.on&&S.money<25*em())A.hire({v:'odd'})}

 // ---------- УЧЁБА ----------
 // По списку P.edu (prep → univ → mag → asp, js/05-education.js), всегда в учебный кредит (loan:1),
 // специализация магистратуры = коронный навык. Провалил вступительный — пересдаёт, когда можно.
 function edu(P){if(!P.edu.length||S.edu.cur)return;
  if(!S.edu.exam&&S.edu.done.prep&&S.edu.retry&&S.w>=S.edu.retry){A.eduexam();return}
  for(const id of P.edu){const E=EDU.find(e=>e.id===id);if(eduDone(id))continue;if(!eduOpen(E))return;
   A.edu({v:id,loan:1,k:S.crown});return}}

 // ---------- ИДЕЯ (заглушка битвы / моментальный прогон e2) ----------
 // Когда нет книги в работе и в папке < 2 идей, а вдохновения хватает на ideaCost (js/09-idea-book.js).
 // В «битве» на развилках берёт карточку с лучшим тиром. Идею ниже P.minIdea (редкость 0..8)
 // выкидывает (A.bdrop), если вдохновения хватит на ещё одну попытку.
 function idea(P){if(S.book||S.ideas.length>=2)return;const g=genre(P);if(S.insp<ideaCost(g)+5)return;
  A.idea({v:g});const m=S.modal;if(!m||m.kind!=='battle')return;
  while(!m.F)A.bpick({v:m.I.choices[m.step].opts.reduce((bi,o,i,a)=>o.tier>a[bi].tier?i:bi,0)});
  if(m.F.rar<P.minIdea&&S.insp>ideaCost(g)+20){A.bdrop();W.dropped=(W.dropped||0)+1;return}
  A.bkeep()}

 // ---------- КНИГА В РАБОТЕ ----------
 // Берёт лучшую идею (конъюнктурщик — с поправкой на спрос), ставит усердие P.dil (ползунок, js/09-idea-book.js dilV).
 // Карточки автора в 3 слота (js/01-author-cards.js): сначала те, что уже показали «подходит этому жанру» (S.acKnown), потом наугад.
 // Передышка: вдохновение ниже P.rest[0] → пауза книги (A.pauseb, часы уходят в отдых), выше P.rest[1] → дальше.
 // Когда все карточки дописаны (phase 'rewrite'): перфекционист ставит в очередь переписывания карточки,
 //   где шанс подняться выше шанса упасть (rewriteOddsT); затем «Закончить книгу» и первое название.
 function book(P){
  if(!S.book&&S.ideas.length){const I=pickMax(S.ideas,x=>x.rar+(P.genre==='trend'?demand(x.g)/25:0));A.take({v:I.id});S.book.dil=P.dil;
   const used=new Set();for(let i=0;i<3;i++){const L=S.acards.filter(id=>!used.has(id));if(!L.length)break;
    const id=pickMax(L,id=>{const k=S.acKnown[id];return (k&&k.g&&k.g[S.book.g]===1?2:0)+(k&&k.g&&k.g[S.book.g]===0?-2:0)+Math.random()});
    used.add(id);A.acslot({v:i});if(S.modal&&S.modal.kind==='acpick')A.acput({v:id})}
   S.modal=null}
  const B=S.book;if(!B)return;
  const lo=P.rest?P.rest[0]:8,hi=P.rest?P.rest[1]:35;
  if(!B.paused&&S.insp<lo&&!edWork())A.pauseb();else if(B.paused&&(S.insp>=hi||S.insp>=inspCap()*.9))A.pauseb();
  if(B.phase==='rewrite'){
   if(P.rewrite&&!B.rwDone){B.rwDone=1;B.cards.forEach((c,i)=>{if(rewriteOddsT(c).up>rewriteOddsT(c).down&&c.tier<8)A.rw({v:i})})}
   if(!B.rq.length){A.finish();if(S.modal&&S.modal.kind==='title')A.title({v:0});S.modal=null}}}

 // ---------- ИЗДАТЕЛИ ----------
 // Офферы (письма 'offer', приходят из weekTick): «top» ждёт до 6 недель, если думает издатель уровнем выше;
 //   конъюнктурщик один раз торгуется (A.hag, js/10c-edits.js haggle) — оффер может и пропасть.
 // Правки редактора (ms.stat 'edit', js/10c-edits.js): 'do' — выполнить часами письма, 'push' — продавить
 //   (если есть рычаг edLever), 'stub' — упереться (кроме «твёрдых» правок).
 // Рассылка: в до 3 издательств, куда шанс принятия acceptP > 5% (js/10-publishers.js). Порядок по P.pub:
 //   'top' — уровень издательства важнее шанса, 'fav' — любимый жанр издателя, 'fast' — где шанс выше.
 // Если слать некуда (все отказали / шанс ≤ 2%) — рукопись «застряла» (ms.stuck, метрика отчёта);
 //   графоман тогда издаёт за свой счёт (A.self, 200 кр × инфляция), если денег в 1,5 раза больше.
 function pubs(P){
  for(const m of mailOf('offer')){if(!S.mail.includes(m))continue;const ms=S.mss.find(x=>x.id===m.ms);if(!ms){S.mail=S.mail.filter(x=>x!==m);continue}
   if(P.pub==='top'&&ms.subs.some(s=>PUBS[s.pi].tier>m.o.tier)&&S.w-m.w<6)continue;
   if(P.haggle&&!m.o.haggled){A.hag({v:m.id});if(!S.mail.includes(m))continue}
   if(S.mail.includes(m))A.acc({v:m.id})}   // подпись снимает и другие офферы на ту же рукопись
  for(const ms of S.mss){
   if(ms.stat==='edit'&&ms.ed){for(const d of ms.ed.ds.filter(d=>d.st==='open')){
     if(P.edits==='push'&&edLever(ms.ed.pi))A.edPush({m:ms.id,v:d.id});
     else if(P.edits==='stub'&&!d.firm)A.edStub({m:ms.id,v:d.id});
     else A.edDo({m:ms.id,v:d.id})}}
   if(S.pord&&pordFits(ms)){A.pordgive({v:ms.id});continue}   // заказ издателя (js/10b-pubrel.js)
   if(ms.stat!=='desk'&&ms.stat!=='sent')continue;if(ms.pub||ms.subs.length>=3)continue;
   const C=PUBS.map((p,i)=>({p,i,a:acceptP(p,ms)})).filter(x=>!x.p.own&&!ms.rej.includes(x.i)&&!ms.subs.some(s=>s.pi===x.i)&&x.a>.05);
   const order=P.pub==='top'?(x=>x.p.tier*10+x.a*5):P.pub==='fav'?(x=>(pFav(x.p,ms.g)?5:0)+x.a*5+x.p.tier):(x=>x.a*10-x.p.tier);
   C.sort((a,b)=>order(b)-order(a));
   for(const x of C.slice(0,3-ms.subs.length))A.sub({m:ms.id,v:x.i});
   if(!C.length&&!ms.subs.length){ms.stuck=ms.stuck||S.w;
    if(P.selfPub&&S.money>SELFC()*1.5)A.self({v:ms.id})}}}

 // ---------- ПОЧТА ----------
 // Перки — принимает все (проверяем, какие перки вообще доходят до игрока и как часто).
 // Наставник — угощает. Колонка — только если P.column. Заказ издателя — конъюнктурщик и подёнщик.
 // Инфо-письма просто чистит (иначе почта копится).
 function mailEtc(P){
  for(const m of mailOf('perk'))A.pacc({v:m.id});
  for(const m of mailOf('mentor'))A.mentor({v:m.id});
  for(const m of mailOf('column'))if(P.column)A.col({v:m.id});else S.mail=S.mail.filter(x=>x!==m);
  for(const m of mailOf('pord'))if(!S.pord&&(P.pub==='fav'||P.orders))A.pordacc({v:m.id});else A.pordno({v:m.id});
  S.mail=S.mail.filter(m=>m.kind!=='info')}

 // ---------- ЗАКАЗЫ (только P.orders) ----------
 // Сначала тестовые к заказчикам (CLIENTS, js/11-orders-analysis.js), потом лучший по кр/час заказ с доски.
 // Заказы едят вдохновение (dayTick: usedO×0,2), поэтому ниже 25 вдохновения новые не берёт —
 // иначе идей (а значит, книг) не будет совсем. Фокус часов: книга, если она есть; иначе заказ.
 function orders(P){if(!P.orders)return;
  if(!S.order&&!S.test&&!ordBlock()&&S.insp>=25){
   const cl=CLIENTS.find(C=>C.ok(S)&&ordLv(C.sk)>=C.req&&!(S.cli[C.id]&&(S.cli[C.id].st==='ok'||(S.cli[C.id].st==='fail'&&S.w<S.cli[C.id].cd)))&&S.money>C.fee*em()*3);
   if(cl)A.test({v:cl.id});
   else{const o=pickMax(S.board.filter(o=>ordLv(o.sk)>=(o.req||1)),o=>(o.pay[0]+o.pay[1])/o.h);if(o)A.takeord({v:o.id})}}
  S.focus=S.book&&!S.book.paused?'book':'ord'}

 // ---------- БЫТ: досуг, еда, жильё, чтение, экипировка ----------
 // Досуг P.leis (LEIS, js/06-time-job.js). Еда: бедно при <20 кр, иначе P.food.
 // Жильё: следующее по списку P.houses, если хватает на покупку и год аренды (из ночлежки — на 8 недель).
 // Чтение: своя полка → библиотека → купить самую короткую книгу (если ≤10% денег). Читают все стили.
 // Экипировка раз в квартал: вещь лучше надетой по простой оценке (скорость + 2×тир + вдохн. + 2×часы + издатели),
 //   если стоит ≤ gearK от денег. Мебель, прислуга, лоты, своё дело — боты НЕ трогают (см. README: «не покрыто»).
 function life(P){
  if(LEIS[P.leis])A.leis({v:P.leis});
  const fd=S.money<20*em()?0:S.money<60*em()?Math.min(1,P.food):P.food;if(S.food!==fd&&S.house!==4)A.food({v:fd});
  if(P.salon&&S.money>60*em()&&S.w%4===0)A.salon();
  const cur=P.houses.indexOf(S.house);for(const hi of P.houses.slice(cur+1)){const H=HOUSE[hi];
   const need=(H.buy&&!houseOwned(hi)?H.buy*em():0)+H.rent*em()*(cur<0?8:52);
   if(!houseReqTxt(H)&&S.money>need*1.2){A.house({v:hi});break}}
  if(!S.read){const sh=S.shelfB.find(id=>!(S.readDone[id]>0));
   if(sh)A.readb({v:sh});
   else if(S.libB.length&&loanN()<LOAN_MAX)A.libb({v:S.libB[0]});
   else if(P.read==='buy'||S.money>150*em()){const b=pickMax((S.shopB||[]).map(id=>BOOKS.find(x=>x.id===id)).filter(b=>b&&!S.shelfB.includes(b.id)&&!(S.readDone[b.id]>0)&&bkPrice(b)<S.money*.1),b=>-b.pg);if(b&&S.shelfB.length<shelfCap())A.buyb({v:b.id})}}
  if(S.w%13===0)for(const it of ITEMS){if(it.ev||it.lot||it.p<=0||S.own.includes(it.id)||(it.req&&S.stage<it.req))continue;const e=it.e||{};const sc=(e.sp||0)+(e.ch||0)*2+(e.in||0)+(e.hr||0)*2+(e.pub||0);if(sc<=0)continue;
   const p=it.p*em()*dandyK(it);if(p>S.money*P.gearK)continue;const sl=it.sl;const curI=ITEMS.find(i=>i.id===S.eq[sl]);const ce=curI&&curI.e||{};const cs=(ce.sp||0)+(ce.ch||0)*2+(ce.in||0)+(ce.hr||0)*2+(ce.pub||0);if(sc>cs)A.buy({v:it.id,s:sl})}}

 // ---------- НАВЫКИ ----------
 // Весь свободный опыт S.fxp тратится сразу (A.skb, js/04-skills-bonuses.js skBuy): каждый пункт — в навык
 // с наибольшим «вес / текущее значение» (веса P.skw, коронный ×1,15). Так навыки растут пропорционально весам.
 function skills(P){let g=0;while(g++<200){const ks=SK.filter(k=>!skWhyNot(k));if(!ks.length)break;const k=pickMax(ks,k=>(P.skw[k]||1)*(k===S.crown?1.15:1)/S.sv[k]);A.skb({v:k,n:1})}}

 // ---------- ДЕРЕВО УМЕНИЙ ----------
 // Очки (tPts, js/04e-tree.js) тратятся сразу: первая по P.tree ветка, где есть доступный узел, в ней самый дешёвый.
 // W.tree[id] = неделя покупки (отчёт: какие узлы берут, какие нет никогда).
 function tree(P){let g=0;while(g++<60&&tPts()>0){let got=null;
  for(const br of P.tree){const C=TREE.nodes.filter(n=>n.b===br&&!tWhyNot(n));if(C.length){got=pickMax(C,n=>-n.c+Math.random()*.5);break}}
  if(!got)break;tBuy(got.id);W.tree=W.tree||{};W.tree[got.id]=W.tree[got.id]??S.w}}

 // ---------- НЕДЕЛЯ ----------
 // Счётчики W: пик вдохновения (в показе 0..99 999), недели с перком S «Богема», без работы, в долгу, с книгой,
 // первая неделя, когда известность перевалила за 100 (fameOver).
 function week(P){job(P);edu(P);idea(P);book(P);pubs(P);mailEtc(P);orders(P);life(P);skills(P);tree(P);
  if(S.book&&S.book.dil!==P.dil&&S.book.cards.every(c=>!c.done))S.book.dil=P.dil;
  W.maxInsp=Math.max(W.maxInsp||0,inspShow());if(perkOn('boheme'))W.bohW=(W.bohW||0)+1;if(!S.job.on)W.noJobW=(W.noJobW||0)+1;
  if(S.money<0)W.debtW=(W.debtW||0)+1;if(S.book)W.bookW=(W.bookW||0)+1;if(S.fame>100)W.fameOver=W.fameOver??S.w}

 // ---------- МЕТРИКИ ----------
 // sample() — срез раз в 13 недель (графики). money — номинал, moneyR — в кронах 1930 г. (делим на инфляцию em()).
 // sk — сумма 5 навыков (5..495), skMax/skMin — лучший/худший навык (сверка с калибровкой v73: к 70 годам 90+/75+).
 function sample(){const v=SK.map(k=>S.sv[k]);return {w:S.w,age:+age().toFixed(2),money:Math.round(S.money),moneyR:Math.round(S.money/em()),fame:Math.round(S.fame),fan:Math.round(S.fan||0),
  sk:v.reduce((a,b)=>a+b,0),skMax:Math.max(...v),skMin:Math.min(...v),lvl:alv(),insp:inspShow(),books:S.books.length,mss:S.mss.length,write:Math.round(S.totalEarnedWrite),
  job:S.job.on?S.job.p:'-',house:S.house,stage:S.stage,
  bestLit:Math.max(0,...S.books.map(b=>b.lit)),bestRead:Math.max(0,...S.books.map(b=>b.read))}}
 // final() — итог забега: последний срез + счётчики W + книги, узлы дерева, перки, комбо.
 function final(){const PCX=PC();
  return {...sample(),quitW:W.quitW??null,fameOver:W.fameOver??null,dropped:W.dropped||0,maxInsp:W.maxInsp||0,bohW:W.bohW||0,noJobW:W.noJobW||0,debtW:W.debtW||0,bookW:W.bookW||0,
   burnouts:PCX.burnouts||0,readN:readN(),stories:S.stories||0,ordN:S.ordN||0,edu:Object.keys(S.edu.done).filter(k=>S.edu.done[k]),
   tree:W.tree||{},perks:(S.perks||[]).map(p=>({id:p.id,t:p.t,on:!!p.on,n:p.n})),combos:Object.keys(S.combos||{}),acards:S.acards.length,
   stuck:S.mss.filter(m=>m.stuck).length,own:S.own.slice(),
   books:S.books.map(b=>({g:b.g,age:+(20+(b.sale?b.sale.relW:b.done)/52).toFixed(1),lit:b.lit,read:b.read,r:b.r,tier:b.pub.tier,adv:Math.round(b.pub.adv||0),
    copies:b.sale?b.sale.total:0,roy:Math.round(b.sale?b.sale.paidRoy:0),combos:(b.combos||[]).length,prize:b.prize?1:0})),
   mssLeft:S.mss.map(m=>({r:m.r,lit:m.lit,read:m.read,stat:m.stat}))}}
 return {week,sample,final,W}}
module.exports={BOT};
