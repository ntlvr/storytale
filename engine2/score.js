// ===================== ОЦЕНКА ИСТОРИИ ПО ПРОГОНУ e2 =====================
// ЗАЧЕМ: одна формула «насколько хороша история» для всех, кто видит прогон движка:
//   • битва — e2ui/adapter.js подменяет storyParts() старой базы (bitva/js/core/03-score.js) на parts() отсюда,
//     и экран итога боя показывает те же 6 составляющих и критиков/читателей;
//   • экономика — prototypes/ekonomika/src/js/09b-idea-e2.js зовёт score() для идеи (I.story),
//     сравнивает с «обычной» историей автора и даёт бонус к оценке книги (e2Bonus → evalBook);
//   • потом LÖVE: файл — чистые функции над данными прогона, без DOM и глобалов, переносится в Lua один в один.
//
// ВХОДЫ (одни и те же у всех функций):
//   r     — результат engine2/core.js run(): end (исход строкой), log (события), chain (индексы событий в цепочке
//           «потому что» к финалу), density (= chain/log, связность 0..1), battles (бои из engine2/battle.js
//           encounter: kind, heroLeft/foeLeft — доля здоровья после боя, swings — смены лидера, crits, close),
//           tickHp (здоровье героя по тактам), coins (совпадения), inv (только Детектив: слой расследования), genre.
//   items — engine2/synopsis.js synopsisItems(r): события, попавшие в синопсис ({kind, e — событие лога, rare, act}).
//   s     — навыки автора 1..10: {plot (Сюжет), chars (Персонажи), dialog (Диалоги), style (Стиль), creativity (Креативность)}.
//
// ВЫХОД score(): {type, P, end, lit, read}. P — 6 составляющих 0..100 (COMPS6), lit/read — критики и читатели 0..100.
// Сборки: build.py (битва → window.E2.score) и prototypes/ekonomika/build.py (экономика → E2.score) вшивают файл
//   как CommonJS-модуль рядом с core.js/synopsis.js.

// шесть составляющих оценки (порядок = порядок строк на экране итога битвы)
const COMPS6=[{id:'intr',name:'Интрига'},{id:'tens',name:'Напряжение'},{id:'arcs',name:'Арки персонажей'},
  {id:'live',name:'Живость сцен'},{id:'prose',name:'Проза'},{id:'orig',name:'Оригинальность'}];
// Веса составляющих у критиков (lit) и читателей (read): критики любят прозу, арки и оригинальность,
//   читатели — напряжение, живость и интригу. КОПИЯ из bitva/js/core/03-score.js: старая база битвы считает
//   итог по своей копии — меняешь здесь, поменяй и там (или подключи эту).
const SCORE_W={lit:{intr:1,tens:0.6,arcs:1.4,live:0.6,prose:1.6,orig:1.3},read:{intr:1.3,tens:1.6,arcs:0.9,live:1.4,prose:0.5,orig:0.5}};
// Акценты жанра: множители к весам (1,6 у интриги Детектива = загадка решает больше всего). Тоже копия из 03-score.js.
const GENRE_W={
  fantasy:{intr:1,tens:1.1,arcs:1.1,live:1.1,prose:1,orig:1.2},
  detective:{intr:1.6,tens:1.1,arcs:0.8,live:0.9,prose:1,orig:1.3},
  adventure:{intr:1,tens:1.3,arcs:0.9,live:1.5,prose:0.8,orig:1},
  romance:{intr:0.8,tens:0.8,arcs:1.6,live:1.4,prose:1.1,orig:0.9},
  horror:{intr:1,tens:1.6,arcs:0.8,live:1.1,prose:1.1,orig:1},
  drama:{intr:0.9,tens:0.8,arcs:1.5,live:0.8,prose:1.4,orig:1}};
// Мягкий потолок составляющей: до 80 как есть (ниже 0 не бывает), выше 80 — экспонента к 100
//   (сырые 120 → ~94). Чем ближе к 100, тем труднее добрать.
const soft=x=>x<=80?Math.max(0,x):80+20*(1-Math.exp(-(x-80)/40));
// Растяжка итога: середина чуть строже (×0,92), всё, что выше 70, получает +50% от излишка —
//   шедевры отрываются от «просто хороших» (сырые 90 → 92,8).
const stretch=x=>x*0.92+Math.max(0,x-70)*0.5;
const cl=(x,a,b)=>Math.max(a,Math.min(b,x));

// Исход для оценки — как в бою битвы (e2ui/fight.js finishE2): 'cut' рукопись заглохла, 'win' любая победа,
//   'lose' всё остальное (поражение, злодей успел первым, ничья, «не тот», «без доказательств»).
function outOf(r){ return r.end==='не дописано'?'cut':/^победа/.test(r.end)?'win':'lose'; }
// Тип истории по финальному бою — повторяет classify() из bitva/js/core/02-companions.js, но берёт здоровье
//   из боя движка (battles[].heroLeft/foeLeft), а не из экрана боя. Победа: чем меньше осталось у героя, тем эпичнее
//   (≤12% эпик, ≤35% сага, ≤60% крепкая, дальше картонная). Поражение: чем ближе был злодей к гибели, тем трагичнее.
// Битва передаёт свой тип через o.type (её бой на экране может кончиться иначе по здоровью) — тогда это не зовётся.
function classify(r){
  const out=outOf(r); if(out==='cut') return 'cut';
  const fin=(r.battles||[]).filter(b=>b.kind==='boss').pop(), hp=fin?fin.heroLeft:r.heroHp, vp=fin?fin.foeLeft:1;
  if(out==='win') return hp<=0.12?'epic':hp<=0.35?'saga':hp<=0.6?'solid':'cardboard';
  return vp<=0.12?'tragedy':vp<=0.35?'drama':'rout';
}
// Метки событий истории, влияющие на оценку. Это подмножество списка pe из e2ui/adapter.js simFantasy
//   (битва передаёт свой полный список через o.ev, экономика получает его отсюда):
//   compmem — герой действует, помня попутчика (шаблон шага с {C…}) → +6 к аркам;
//   fresh   — есть фирменный ход героя (rare) или жертва при Креативности 7+ → +8 к оригинальности;
//   trodden — иначе, при Креативности ≤3: избитый сюжет → −8 к оригинальности.
function marks(r,items,skill){
  const pe=[], it=items||[];
  if(it.some(x=>x.kind==='hstep'&&x.e&&x.e.tmpl&&/\{C/.test(x.e.tmpl))) pe.push('compmem');
  if(it.some(x=>x.rare)||((skill.creativity||0)>=7&&it.some(x=>x.e&&(x.e.tags||[]).includes('sacrifice')))) pe.push('fresh');
  else if((skill.creativity||0)<=3) pe.push('trodden');
  return pe;
}
// Шесть составляющих. Выход {type, P}. o — необязательные данные от битвы:
//   type — тип истории из боя на экране (иначе classify(r)); live — «живость» боя 0..100 от вмешательств автора
//   (75 = без вмешательств, сдвигает Прозу на ±0,12 за пункт); repeat — сколько раз автор повторил сюжет
//   (−8 оригинальности за раз); ev — метки событий (иначе marks()).
// Навык даёт основу каждой составляющей (примерно +6…+7,5 за пункт), остальное — события самой истории.
// Вызывают: score() ниже; e2ui/adapter.js (storyParts битвы).
function parts(r,items,s,o){
  o=o||{}; const it=items||[], B=r.battles||[], fin=B.filter(b=>b.kind==='boss').pop(), ev=o.ev||marks(r,it,s);
  const stall=r.end==='не дописано', n=k=>it.filter(x=>x.kind===k).length;
  // dn — связность 50%→0 … 85%→1; tw — повороты (до 2), st — удары злодея (до 3), rare — фирменные ходы (до 3)
  const dn=cl((r.density-0.5)/0.35,0,1), tw=Math.min(2,n('twist')), st=Math.min(3,n('strike')), rare=Math.min(3,it.filter(x=>x.rare).length);
  // minHero — самое низкое здоровье героя за книгу; crits — криты во всех боях
  const minHero=Math.min(...(r.tickHp||[1]).filter(x=>x!=null)), crits=B.reduce((a,b)=>a+(b.crits||0),0);
  // compDied — погиб попутчик; bond — была передышка у костра (rest); elder — в завязке погиб старший;
  // sacr — в синопсисе есть жертва
  const L=r.log, compDied=L.some(e=>e.compDied||(e.give||[]).includes('попутчик_погиб')), bond=L.some(e=>e.id==='rest');
  const elder=((L[0]&&L[0].give)||[]).includes('старший_погиб'), sacr=it.some(x=>x.e&&(x.e.tags||[]).includes('sacrifice'));
  const type=o.type||classify(r), win=/победа/.test(r.end), live=o.live==null?75:o.live;
  const P={
    // Интрига: Сюжет + связность (до +25) + повороты (+5) + удары злодея (+3); со второго совпадения −8 за каждое;
    //   заглохшая рукопись −30
    intr:5+6.5*s.plot+25*dn+5*tw+3*st-8*Math.max(0,(r.coins||0)-1)-(stall?30:0),
    // Напряжение: Сюжет + число боёв (+2, до 4) + качели финала (+4 за смену лидера, до 3) + герой был на краю
    //   (<30% здоровья +10, <50% +5) + финал на последнем издыхании +8 + удары злодея/поражение (+3, до 4); заглохла −20
    tens:14+6*s.plot+2*Math.min(4,B.length-1)+4*Math.min(3,fin&&fin.swings||0)+(minHero<0.3?10:minHero<0.5?5:0)+(fin&&fin.close?8:0)+3*Math.min(4,st+(win?0:1))-(stall?20:0),
    // Арки персонажей: Персонажи + передышка +8 + гибель попутчика +10 + гибель старшего +6 + жертва +8 +
    //   память о попутчике +6; дописанная книга +8, заглохшая −20
    arcs:5+6*s.chars+(bond?8:0)+(compDied?10:0)+(elder?6:0)+(sacr?8:0)+(ev.includes('compmem')?6:0)+(stall?-20:8),
    // Живость сцен: Диалоги + бои (+4, до 5) + криты (+1,5, до 8) + фирменные ходы (+3)
    live:16+5*s.dialog+4*Math.min(5,B.length)+1.5*Math.min(8,crits)+3*rare,
    // Проза: почти целиком Стиль (+9,6 за пункт); живость боя слегка сдвигает
    prose:2+9.6*s.style+(live-75)*0.12,
    // Оригинальность: Креативность + фирменные ходы (+5) + свежесть ±8 − повторы сюжета
    orig:5+7.5*s.creativity+5*rare+(ev.includes('fresh')?8:0)-(ev.includes('trodden')?8:0)-8*(o.repeat||0)};
  // Детектив: честная загадка (улики показаны до имени), крот со следами заранее, ложный след, «не тот»
  if(r.inv){ const sh=id=>it.some(x=>x.e&&x.e.id===id), I=r.inv, clueShown=it.some(x=>x.e&&x.e.cat&&x.e.id!=='click');
    if(sh('click')) P.intr+=clueShown?8:3;                                               // озарение: честное (улики были) +8, иначе +3
    if(I.mole&&sh('molerev')){ P.intr+=it.some(x=>x.e&&x.e.id==='moletrace')?6:2; P.arcs+=6; } // крот раскрыт (со следом заранее — честнее)
    if(I.mm) P.orig+=6;                                                                  // кукловод за злодеем
    if(sh('plant')) P.intr+=sh('doubt')?5:3;                                             // подброшенная улика (и сомнение в ней)
    if(I.accused){ P.intr+=4; P.arcs+=5; }                                               // обвинили не того
    if(sh('bribe')||sh('threat')) P.tens+=4;                                             // подкуп или угроза
    if(sh('grill')) P.live+=4;                                                           // допрос
    if(r.end==='без доказательств') P.tens+=3; }
  for(const k in P) P[k]=Math.round(soft(P[k]));
  return {type,P};
}
// Взвешенное среднее составляющих для критиков или читателей с акцентами жанра (неизвестный жанр = Фэнтези).
function weigh(P,kind,genre){ const W=SCORE_W[kind], G=GENRE_W[genre]||GENRE_W.fantasy; let a=0,b=0; for(const k in W){ const w=W[k]*G[k]; a+=w*P[k]; b+=w; } return a/b; }
// Итог истории: {type, P, end, lit, read}; lit/read = stretch(weigh(...)), округлено и зажато в 0..100 —
//   так же, как storyScore()/score() битвы (03-score.js). Навык 2 → ~30, 5 → ~50, 8 → ~72, 10 → ~84 (v74, разброс ±3).
// Вызывает экономика: 09b-idea-e2.js e2Score.
function score(r,items,s,o){
  const {type,P}=parts(r,items,s,o), g=r.genre||'fantasy';
  return {type,P,end:r.end,lit:Math.round(cl(stretch(weigh(P,'lit',g)),0,100)),read:Math.round(cl(stretch(weigh(P,'read',g)),0,100))};
}
module.exports={COMPS6,SCORE_W,GENRE_W,soft,stretch,classify,marks,parts,weigh,score};
