// ===================== ИДЕЯ = ПРОГОН ДВИЖКА e2 (без графики) =====================
// ЗАЧЕМ: это мост «экономика ↔ битва». Идея книги для Фэнтези и Детектива рождается моментальным прогоном
//   движка «Герой — Злодей — Автор» (engine2/). Из событий прогона нарезаются карточки книги, из него же
//   берутся синопсис и оценка истории. Остальные жанры идут по старому генератору (genIdea в 09-idea-book.js).
//
// ЦИКЛ ДАННЫХ (сверху вниз):
//   кнопка «Новая идея» (ui/05-actions.js → A.idea) → genIdea(g) [ниже, обёртка старой]
//     → e2Pass(g)        ПАСПОРТ ИДЕИ: чистые данные, по ним прогон всегда одинаковый
//     → e2Expect(P)      «обычная история» для этих навыков (с ней сравниваем)
//     → e2Build(I)       прогон по паспорту + выбранным развилкам → карточки, синопсис, I.story, I.fork
//   окно идеи (ui/04-books-skills-modal.js, kind 'battle') показывает I.fork → кнопка → A.efork → e2Pick(I,i)
//     → снова e2Build (движок перепрогоняет историю с новым выбором) … пока развилки не кончатся
//   «Пусть решает герой» → A.eauto → e2Auto(I): остальные развилки по выбору движка
//   finalizeIdea (09-idea-book.js) → идея в папке → «Взять в работу» → книга S.book (тот же объект I)
//   сдача книги: evalBook (09-idea-book.js) прибавляет e2Bonus(B) к критикам/читателям → продажи (10-publishers.js
//   читают ms.lit/ms.read), рукопись хранит паспорт ms.e2p, выборы ms.e2ch и историю ms.story (пересобрать историю по паспорту: рецензии, сквозной герой, отчёты).
//
// ПОЛЯ ИДЕИ, КОТОРЫЕ ДОБАВЛЯЕТ ЭТОТ ФАЙЛ:
//   I.e2p   паспорт (см. e2Pass)            I.e2ch  выборы на развилках по порядку: [индекс варианта, …]
//   I.e2it  базовый тир карточек (из старой формулы genIdea: навыки, вдохновение, опыт жанра, случай)
//   I.e2xb  заготовки бонусных карточек от Креативности (тиры перекатываются при каждом e2Build)
//   I.e2exp {lit,read} «обычная история»     I.story {lit,read,type,P,end} оценка этой истории (engine2/score.js)
//   I.fork  следующая развилка для окна идеи {k,act,auto,opts:[текст]} или null, когда развилок больше нет
//   I.e2    сводка для окна идеи (исход, связность, архетипы, желание героя, число развилок)
//
// ДЛЯ LÖVE: e2Pass/e2RunP/e2Score/e2Expect/e2Bonus/e2Build — чистая логика над данными, без DOM.
//   Глобальные зависимости: S (состояние игры), sk() навык 1..12, cl() зажим, gauss(), wpick(), GEN (жанры).
//
// Движок и «каст» жанров вшивает prototypes/ekonomika/build.py вместо метки ниже:
//   engine2/battle.js, core.js, synopsis.js, score.js + *-pack.json + e2-cast.json → объект {run, FORMAT, syn, score, cast}.
const E2=@@E2@@;
// жанр экономики → ключ пакета движка (engine2/<ключ>-pack.json). Новый жанр на e2 = строка здесь + пакет + каст.
const E2G={'Фэнтези':'fantasy','Детектив':'detective'};
// вид события синопсиса → [подпись карточки, навык по умолчанию]. Навык решает, какой стат автора двигает карточку.
const E2KIND={start:['Завязка','char'],hook:['Крючок','cre'],goal:['Цель героя','char'],hstep:['Шаг героя','plot'],vtrace:['След злодея','cre'],
 strike:['Удар злодея','plot'],twist:['Поворот','cre'],react:['Реакция','dia'],join:['Попутчик','char'],argue:['Спор','dia'],beat:['Сцена','sty'],
 finale:['Финал','plot'],epi:['Эпилог','sty'],coin:['Совпадение','cre']};
// плохой исход прогона опускает тир всех карточек идеи (в тирах, складывается со связностью, см. dens в e2Build)
const E2END_BAD={'не дописано':-1.2,'не тот':-.5,'без доказательств':-.5,'злодей победил досрочно':-.3};
// первая фраза события, обрезанная до ~54 символов по слову — имя карточки
function e2short(t){t=String(t).replace(/\s+/g,' ').trim();const s=t.split(/(?<=[.!?])\s/)[0].replace(/[.!?]$/,'');if(s.length<=54)return s;const w=s.slice(0,54).split(' ');w.pop();return w.join(' ')+'…'}
// взвешенный выбор: R — генератор 0..1, wf(item) → вес. Все веса 0 → равновероятно.
function e2wp(R,items,wf){const ws=items.map(wf),t=ws.reduce((a,b)=>a+b,0);if(!t)return items[Math.floor(R()*items.length)];let x=R()*t;for(let i=0;i<items.length;i++){x-=ws[i];if(x<=0)return items[i]}return items[items.length-1]}

// ---------- ПАСПОРТ ИДЕИ ----------
// Вход: g — жанр экономики ('Фэнтези'/'Детектив'). Выход: P — чистый объект (можно сохранить в JSON):
//   g, gk     жанр экономики и ключ пакета движка
//   seed      зерно генератора движка (1..2e9): тот же seed + те же выборы = тот же прогон, такт в такт
//   hero, vil ключи героя и злодея из каста жанра (e2-cast.json → cast.H / cast.V)
//   ha, va    архетипы героя и злодея (E2.cast.arch: веса поступков, напр. сила/хитрость)
//   vg        цель злодея (villGoals), des — желание героя (desireHook), подобранное под «крючок» истории
//   sk        навыки автора НА МОМЕНТ ИДЕИ, 1..10, уже с поправкой на вдохновение
// Вызывается: genIdea (новая идея) и e2Expect (случайные паспорта для «обычной истории»).
function e2Pass(g){const gk=E2G[g],X=E2.cast[gk],R=Math.random,pk=a=>a[Math.floor(R()*a.length)];
 // вдохновение 0..100 сдвигает навыки на ×0,85…×1,15 (выше 100 — потолок ×1,15); движок видит навыки 1..10
 const iq=.85+.3*Math.min(1,Math.max(0,S.insp)/100),s2=k=>+cl(sk(k)*iq,1,10).toFixed(2);
 const hero=pk(Object.keys(X.cast.H)),vil=pk(Object.keys(X.cast.V)),ha=pk(X.heroArch[hero]),va=pk(X.villArch[vil]);
 // цель злодея: вес из villGoals[…].arch под его архетип (0,3, если у цели весов нет)
 const VG=X.villGoals[vil],vg=e2wp(R,Object.keys(VG),k=>VG[k].arch?VG[k].arch[va]||0:.3);
 // «крючок»: злодей что-то отнимает у героя (take) или нападает на мир (raid). У Детектива всегда raid.
 const hook=gk!=='detective'&&VG[vg].take&&R()<.5?'take':'raid';
 // желание героя: из подходящих крючку, веса — склонности архетипа героя (E2.cast.goalW), по умолчанию 1
 const des=e2wp(R,Object.keys(X.desireHook).filter(k=>X.desireHook[k]===hook),k=>((E2.cast.goalW||{})[ha]||{})[k]??1);
 return {g,gk,seed:1+Math.floor(R()*2e9),hero,vil,ha,va,vg,des,sk:{plot:s2('plot'),cre:s2('cre'),char:s2('char'),dia:s2('dia'),sty:s2('sty')}}}

// ---------- ПРОГОН ПО ПАСПОРТУ ----------
// Вход: P — паспорт, choices — выборы на развилках по порядку (может быть короче числа развилок: остальные
//   движок решает сам). Выход: {r — прогон engine2/core.js run(), X — каст жанра, items — события синопсиса}.
// format 'book' = 15 тактов (5 на акт) и до 3 развилок, как в бою битвы (e2ui/adapter.js ставит тот же формат).
// В движок идут только Сюжет/Креативность/Персонажи: они решают, КАКАЯ история выйдет. Диалоги и Стиль
//   влияют только на оценку (e2Score), как в битве.
// v83: luck — генератор исходов (engine2/core.js o.luck); по умолчанию e2Luck(P,0) — сама история игрока,
//   так она — один из прогонов «облака судьбы» (e2Cloud). noSyn — без синопсиса (облако: 200 прогонов, текст не нужен).
const e2Luck=(P,k)=>(P.seed*31+k*7919)%2147483647;
function e2RunP(P,choices,flip,luck,noSyn){const X=E2.cast[P.gk];E2.syn.setCast(X.cast); // синопсис пишет имена из каста жанра
 // судьба злодея в финале (убить/посадить/пощадить/сдаётся): веса по архетипу героя; RR — генератор движка,
 // поэтому выбор детерминирован паспортом
 const fateOf=(motive,RR)=>{const W=X.fate.w[P.ha]||{kill:1,spare:1,jail:1,yield:1},vy=X.fate.vYield[P.va]||1;
  const ks=['kill','jail'].concat(motive?['spare','yield']:[]);const k=e2wp(RR,ks,k=>(W[k]||1)*(k==='yield'?vy:1));return {k,t:X.fate.t[k][Math.floor(RR()*X.fate.t[k].length)]}};
 const r=E2.run({genre:P.gk,seed:P.seed,villain:P.vil,hero:P.hero,vgoal:P.vg,desire:P.des,format:'book',skill:{plot:P.sk.plot,cre:P.sk.cre,chars:P.sk.char},
  heroW:E2.cast.arch[P.ha].w,villW:E2.cast.arch[P.va].w,heroA:0,ph:0,pv:0,fateOf,choices:choices||[],flip,luck:luck==null?e2Luck(P,0):luck}); // flip — номер события, чей исход перевернуть (e2Fate)
 return {r,X,items:noSyn?null:E2.syn.synopsisItems(r)}}

// ---------- ОЦЕНКА ИСТОРИИ ----------
// Та же формула, что у экрана итога битвы: engine2/score.js score(). Выход {lit, read 0..100, type, P (6 частей), end}.
// Перевод ключей навыков: экономика cre/plot/char/dia/sty → движок creativity/plot/chars/dialog/style.
const e2Score=(P,E)=>E2.score.score(E.r,E.items,{plot:P.sk.plot,chars:P.sk.char,dialog:P.sk.dia,style:P.sk.sty,creativity:P.sk.cre});
// «Обычная история» автора с такими навыками: среднее lit/read по 10 СЛУЧАЙНЫМ паспортам того же жанра
//   с теми же навыками и выбором движка на развилках. Зачем: оценка истории почти вся растёт из навыков
//   (их и так считают карточки книги), а бонус должен отражать только то, что принёс ЭТОТ бой —
//   удачный каст, развилки, исход. Цена ~10 мс (прогон ≈1 мс). Вызывается один раз в genIdea.
function e2Expect(P){let l=0,r=0;const n=10;for(let i=0;i<n;i++){const Q=Object.assign(e2Pass(P.g),{sk:P.sk});const sc=e2Score(Q,e2RunP(Q,[]));l+=sc.lit;r+=sc.read}return {lit:Math.round(l/n),read:Math.round(r/n)}}
// Бонус истории к оценке книги: 2×(эта история − обычная), отдельно критики и читатели, зажат в ±15.
//   Разброс на 120 идеях (v74): медиана 0, половина идей в ±2…4, хвосты до ±15.
// Вход: B — идея или книга (нужны B.story и B.e2exp). Выход {lit, read} или null (жанр не на e2 / старая идея).
// Вызывается: evalBook (09-idea-book.js, прибавляет к lit/read до зажима), окно идеи (показ).
function e2Bonus(B){if(!B||!B.story||!B.e2exp)return null;return {lit:cl(Math.round(2*(B.story.lit-B.e2exp.lit)),-15,15),read:cl(Math.round(2*(B.story.read-B.e2exp.read)),-15,15)}}

// ---------- ИДЕЯ ИЗ ПРОГОНА ----------
// Вход: I — идея с I.e2p, I.e2ch, I.e2it, I.e2xb. Делает прогон по паспорту и выборам и ПЕРЕЗАПИСЫВАЕТ в I:
//   cards (карточки книги), extra (бонусные), syn (абзацы синопсиса по актам), hero/vil (полные имена),
//   story (оценка истории), fork (следующая развилка или null), e2 (сводка для окна).
// Вызывается: genIdea (первый раз, без выборов), e2Pick и e2Auto (после каждого выбора).
// Тиры карточек при каждом вызове перекатываются (gauss) — игрок видит их только в готовой идее.
function e2Build(I){const P=I.e2p,E=e2RunP(P,I.e2ch),r=E.r,chain=new Set(r.chain),G=GEN[I.g],it=I.e2it;
 // dens — сдвиг тира всех карточек: связность прогона (доля событий в цепочке «потому что» к финалу;
 //   0,7 = ноль, каждые +10% = +0,3 тира) плюс штраф за плохой исход (E2END_BAD)
 const dens=(r.density-.7)*3+(E2END_BAD[r.end]||0);
 // карточка: тир = база идеи + шум ±0,8 + сдвиг mod, в пределах 0..8 (Мусорная…Шедевральная, RAR)
 const mk=(name,skill,mod,src,txt)=>{const t=cl(Math.round(it+gauss()*.8+mod),0,8);
  return {name,skill,tier:t,tier0:t,prog:0,pts:{cre:0,plot:0,char:0,dia:0,sty:0},done:false,src,rw:null,txt}};
 // одна карточка на событие синопсиса: событие в цепочке к финалу +0,4 тира, вне её −0,4;
 //   фирменный ход героя (rare) +1, совпадение (coin, «бог из машины») −1, поворот +0,4.
 //   Навык карточки: 70% — навык вида события (E2KIND), 30% — случайный по весам жанра (GEN[g].w).
 const cards=E.items.map((x,i)=>{const e=x.e,kk=e&&e.coin?'coin':x.kind,[lab,s0]=E2KIND[kk]||['Сцена','plot'];
  let mod=dens;if(e)mod+=chain.has(e.i)?.4:-.4;if(x.rare)mod+=1;if(kk==='coin')mod-=1;if(kk==='twist')mod+=.4;
  const skill=Math.random()<.7?s0:wpick(G.w);const c=mk(lab+': '+e2short(x.text),skill,mod,'акт '+['I','II','III'][x.act||0],x.text);
  // для блок-схемы (e2Steps → ui/04d-story.js): ft — такт события, fa — акт 0..2
  c.ft=e?e.t:null;c.fa=x.act||0;c.fe=e?e.i:null;return c}); // fe — номер события в логе (для развилок судьбы)
 // книга не короче 14 сцен: недостающее — сцены-связки (пейзаж, передышка), на полтира слабее основных
 const beats=G.beats.slice().sort(()=>Math.random()-.5);let bi=0;
 while(cards.length<14){const at=1+Math.floor(Math.random()*(cards.length-1));const c=mk('Связка: '+beats[(bi++)%beats.length],wpick(G.w),dens-.5,'связка');c.fb=1;cards.splice(at,0,c)} // fb — связка: в схеме встаёт в акт соседа слева
 // Креативность по-прежнему даёт бонусные карточки (перк героя, приём автора…), их тир тоже от прогона
 const extra=(I.e2xb||[]).map(c=>Object.assign({},c,{tier:cl(Math.round(it+gauss()*.8+dens),0,8)})).map(c=>(c.tier0=c.tier,c));
 // синопсис движка: абзацы через пустую строку, по одному на акт; всегда ровно 3+ элемента (окно идеи берёт syn[0..2])
 const syn=String(E2.syn.synopsis(r)).split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean);while(syn.length<3)syn.push('');
 const H=E.X.cast.H[P.hero],V=E.X.cast.V[P.vil],sc=e2Score(P,E);
 // следующая развилка = первая, на которую игрок ещё не ответил (индекс = число сделанных выборов).
 //   Текст варианта: шаблон действия (tmpl) с подставленными именами (E2.syn.filler), как на колесе в битве
 //   (e2ui/fight.js E2preview); если шаблон не заполнился — короткий текст из лога. auto — выбор самого героя.
 const fk=r.forks[I.e2ch.length],F=fk&&E2.syn.filler(r);
 // развилки судьбы (v83: на каждом перепрогоне — экран «История пишется» показывает кубик уже до выбора игрока;
 //   ~10–15 прогонов по 1 мс)
 e2Fate(I,E);
 I.fork=fk?{k:fk.k,t:fk.t,act:fk.act==null?0:fk.act,auto:fk.chosen,opts:fk.opts.map(o=>{let l=o.tmpl?F(o.tmpl):o.text;if(/\{/.test(l))l=o.text;return l.charAt(0).toUpperCase()+l.slice(1)})}:null;
 I.e2cloud=e2Cloud(I,E);I.e2steps=e2Steps(I,E); // v83: шаги для экрана «История пишется» (ui/04d-story.js)
 // choices:[] — у e2-идеи нет старых «выборов карточек»; окно идеи узнаёт развилки по I.fork
 return Object.assign(I,{hero:H.full,vil:V.full,syn,cards,choices:[],extra,story:{lit:sc.lit,read:sc.read,type:sc.type,P:sc.P,end:r.end},
  e2:{end:r.end,dens:Math.round(r.density*100),coins:r.coins||0,acts:r.targetT,ha:E2.cast.arch[P.ha].n,va:E2.cast.arch[P.va].n,
   want:(E.X.cast.D[r.desire]||{}).name||r.desire,forks:r.forks.length}})}

// ---------- РАЗВИЛКИ СУДЬБЫ (v81) ----------
// PV: «там же в движке тоже развилки — нашёл или не нашёл улику», их надо видеть на дереве решений.
// В движке (engine2/core.js) кубик решает: попытку героя (удалась/сорвалась), допрос в Детективе, стычку/погоню
//   и финальный бой (выигран/проигран). Для каждого такого события делаем отдельный прогон с тем же паспортом и
//   выборами, но с перевёрнутым исходом (опция flip движка) — и берём, что вышло бы: текст перевёрнутого события
//   и следующее событие после него. Прогон ≈1 мс, событий судьбы 6–15 на историю.
// Вход: I — идея, E — итоговый прогон (e2RunP). Пишет:
//   I.e2fate = {номер события: {ok — реальный исход, alt — текст другого исхода, next — что было бы дальше}}
//   I.e2fail = [{i, t, text}] — сорвавшиеся попытки реального прогона: синопсис их не пишет, а на дереве они нужны.
// Показывает: экран «История пишется» (ui/04d-story.js) через e2Steps.
const e2IsFate=e=>e&&typeof e.ok==='boolean'&&((e.who==='герой'&&('tmpl' in e||e.id==='grill'))||(e.who==='бой'&&(e.id==='skirmish'||e.id==='finale')));
function e2Fate(I,E){const r=E.r,FM=E2.syn.filler(r),fate={},fail=[];
 // текст события: из синопсиса прогона, иначе — шаблон исхода (tmpl: удача или провал) с подставленными именами
 const txt=(R,items,i,Fx)=>{const y=items.find(z=>z.e&&z.e.i===i);if(y)return y.text;const e=R.log[i];
  let t=e.tmpl?Fx(e.tmpl):'';if(!t||/\{/.test(t))t=e.text||'';return t.charAt(0).toUpperCase()+t.slice(1)};
 for(const e of r.log){if(!e2IsFate(e))continue;
  const C=e2RunP(I.e2p,I.e2ch,e.i),ce=C.r.log[e.i];if(!ce||ce.ok===e.ok)continue; // переворот не прошёл (событие сдвинулось)
  const nx=C.items.find(z=>z.e&&z.e.i>e.i);
  fate[e.i]={ok:e.ok,b:e.who==='бой',alt:txt(C.r,C.items,e.i,E2.syn.filler(C.r)),next:nx?nx.text:''};
  if(!e.ok&&!E.items.some(z=>z.e&&z.e.i===e.i))fail.push({i:e.i,t:e.t,text:txt(r,E.items,e.i,FM)})}
 I.e2fate=fate;I.e2fail=fail}

// ---------- ШАГИ ИСТОРИИ (v83, экран «История пишется») ----------
// PV: «в колесе было наглядно — видно, что автор сейчас написал, синопсис в динамике; хочу так же через дерево».
// Превращает прогон в ленту шагов по порядку истории — каждый шаг = узел дерева и (если есть) строка синопсиса:
//   {k:'sc'}  сцена: строка синопсиса text, kind (вид события, E2KIND), t — такт, i — номер события в логе,
//             fate — исход кубика (I.e2fate[i]: ok, alt «если бы…», next), merge — это та же сцена, что выбранная
//             дорога предыдущей развилки (узел не дублируется, строка вешается на узел развилки);
//   {k:'fx'}  сорвавшаяся попытка (синопсис её не пишет → на листе пометка «за кадром»), fate — что было бы при удаче;
//   {k:'fork'} развилка игрока n: opts (подписи дорог), pick (номер выбранной; null — ещё не выбрана, экран ждёт),
//             by ('игрок'/'герой'), alts («было бы» у непринятых, e2Note), auto (выбор самого героя).
// Развилки после первой невыбранной не включаются: дальше история ещё не решена.
// Вход: I (e2path, e2ch, fork, e2fate, e2fail), E — прогон e2RunP. Выход: массив шагов. Зовёт e2Build.
// В LÖVE: та же лента, экран проигрывает её по шагу (ui/04d-story.js).
const e2Norm=t=>String(t).toLowerCase().replace(/^[^:]{2,14}: /,'').replace(/[^а-яёa-z0-9 ]/g,' ').replace(/^\s*(тогда|однако|но|и|поэтому|из-за этого)\s+/,'').trim();
// дорога и сцена — одно событие? первые 3 значимых слова дороги встречаются в тексте сцены (грубо, но хватает)
const e2Same=(o,t)=>{const w=e2Norm(o).split(/\s+/).slice(0,3).join(' ');return w.length>4&&e2Norm(t).includes(w)};
function e2Steps(I,E){const r=E.r,FT=I.e2fate||{},out=[],P=I.e2path||[],ch=I.e2ch||[];
 const nF=Math.min(r.forks.length,ch.length+1);
 const forks=r.forks.slice(0,nF).map((f,k)=>{const p=P[k],cur=k===ch.length;
  return {k:'fork',n:k,t:f.t,act:f.act==null?0:f.act,opts:p?p.opts:(cur&&I.fork?I.fork.opts:[]),pick:p?p.pick:null,by:p?p.by:null,alts:p?p.alts:null,auto:cur&&I.fork?I.fork.auto:(p?null:f.chosen)}});
 const fails=(I.e2fail||[]).slice().sort((a,b)=>a.i-b.i);let fi=0,xi=0;
 const actT=t=>Math.min(2,Math.floor((t||0)/5)); // формат book: 5 тактов на акт
 const fx=f=>({k:'fx',i:f.i,t:f.t,act:actT(f.t),kind:'hstep',text:f.text,fate:FT[f.i]||null});
 for(const x of E.items){const e=x.e;
  if(e){while(xi<fails.length&&fails[xi].i<e.i)out.push(fx(fails[xi++]));
   while(fi<forks.length&&e.t>=forks[fi].t)out.push(forks[fi++])}
  const st={k:'sc',i:e?e.i:null,t:e?e.t:null,act:x.act||0,kind:e&&e.coin?'coin':x.kind,text:x.text,fate:e?FT[e.i]||null:null};
  const pv=out[out.length-1];if(pv&&pv.k==='fork'&&pv.pick!=null&&e2Same(pv.opts[pv.pick],x.text))st.merge=true;
  out.push(st)}
 while(xi<fails.length)out.push(fx(fails[xi++]));while(fi<forks.length)out.push(forks[fi++]);
 return out}

// ---------- ОБЛАКО СУДЬБЫ (v83) ----------
// PV: дерево из 1-шаговых «было бы» вокруг одной линии выглядит «нарисованным заранее и наёбывающим»; хочет
//   НАСТОЯЩИЙ граф симуляции. Делаем: E2_CLOUD_N прогонов по тому же паспорту и тем же выборам игрока, меняется только
//   генератор исходов (luck): завязка одна, а дальше кубики падают по-разному и история реально ветвится.
// На каждом такте прогоны с одинаковым состоянием склеиваются в узел. Состояние (грубо, чтобы были слияния):
//   g — сколько целей героя уже добыто (из r.goalFacts), w — герой ранен, a — злодей настороже. Узел помнит, сколько
//   прогонов через него прошло (n) и чем чаще всего был занят этот такт (top: [текст события, сколько раз]).
//   Рёбра такт→такт со счётчиком — толщина на экране. Последний ряд — исходы (победа / поражение / …) с частотой.
// Редкие узлы (<1% прогонов) не показываем, кроме тех, где прошла история игрока (path).
// Вход: I (паспорт e2p, выборы e2ch), E — прогон игрока (luck e2Luck(P,0) — он же прогон №0 облака).
// Выход: {N, T, rows:[[узел]], edges:[[from,to,n]] (edges[t] ведут из t-1 в t), ends:[{end,n}], path:[key по тактам], end}.
//   Узел: {key, x (колонка: g + 0,34·w + 0,17·a), n, g, w, a, top}. Цена ≈ 0,8 мс × N. Показывает ui/04d-story.js.
const E2_CLOUD_N=200;
function e2Cloud(I,E){const P=I.e2p,N=E2_CLOUD_N,ch=I.e2ch||[],rows=[],edges=[],ends={};let path=null,pEnd=null;
 for(let k=0;k<N;k++){const r=k===0?E.r:e2RunP(P,ch,undefined,e2Luck(P,k),true).r,G=r.goalFacts,have=new Set(),keys=[];let ei=0;
  for(let t=0;t<=r.maxT;t++){let ev=null;
   while(ei<r.log.length&&r.log[ei].t<=t){const e=r.log[ei++];(e.give||[]).forEach(f=>have.add(f));(e.drop||[]).forEach(f=>have.delete(f));
    if(e.t===t&&(!ev||e.who==='герой'||e.who==='бой'))ev=e}
   const g=G.filter(f=>have.has(f)).length,w=have.has('герой_ранен')?1:0,a=have.has('злодей_насторожен')?1:0,key=g+(w?'w':'')+(a?'a':'');
   const R=rows[t]=rows[t]||{};const nd=R[key]=R[key]||{key,x:g+0.34*w+0.17*a,n:0,g,w,a,ev:{}};nd.n++;
   if(ev){const l=(ev.who==='злодей'?'злодей ':ev.who==='бой'?'':'')+ev.text+(ev.ok===false?' — сорвалось':'');nd.ev[l]=(nd.ev[l]||0)+1}
   if(t){const E1=edges[t]=edges[t]||{},ek=keys[t-1]+'>'+key;E1[ek]=(E1[ek]||0)+1}keys.push(key)}
  ends[r.end]=(ends[r.end]||0)+1;if(k===0){path=keys;pEnd=r.end}}
 const min=Math.max(2,Math.round(N*0.01)),T=rows.length;
 const keep=(t,k)=>path[t]===k||(rows[t][k]&&rows[t][k].n>=min);
 return {N,T,path,end:pEnd,
  rows:rows.map((R,t)=>Object.values(R).filter(n=>keep(t,n.key)).map(n=>({key:n.key,x:n.x,n:n.n,g:n.g,w:n.w,a:n.a,
   top:Object.entries(n.ev).sort((a,b)=>b[1]-a[1]).slice(0,3)}))),
  edges:edges.map((E1,t)=>E1?Object.entries(E1).map(([k,n])=>{const [a,b]=k.split('>');return [a,b,n]}).filter(([a,b])=>keep(t-1,a)&&keep(t,b)):[]),
  ends:Object.entries(ends).sort((a,b)=>b[1]-a[1]).map(([end,n])=>({end,n}))}}

// ---------- ОБЁРТКА genIdea ----------
// Старый генератор (09-idea-book.js) остаётся для всех жанров; для жанров на e2 его результат используется
//   только как «уровень» идеи (I.e2it) и заготовки бонусных карточек (I.e2xb), остальное заменяет прогон.
// Вызывают: кнопка «Новая идея» (A.idea → окно с развилками) и предметы «Золотая рыбка» и «Автомобиль»
//   (data/03-items.js). Предметы смотрят только на I.choices (у e2-идеи он пуст) и сразу кладут идею в папку:
//   развилки там не показываются, история идёт по выбору самого героя (движок решает по умолчанию).
const genIdeaOld=genIdea;
genIdea=function(g){const I=genIdeaOld(g);if(!E2G[g])return I;
 // уровень идеи — средний тир карточек старой формулы (навыки, вдохновение, опыт жанра, случай)
 const base=I.cards.filter(Boolean).concat(...I.choices.map(c=>c.opts));I.e2it=base.reduce((a,c)=>a+c.tier,0)/Math.max(1,base.length);
 I.e2xb=I.extra||[];I.e2p=e2Pass(g);I.e2ch=[];I.e2exp=e2Expect(I.e2p);
 return e2Build(I)};
// Путь по развилкам для показа игроку (v76, PV не узнал развилки в окне): I.e2path = [{act, text, auto, by}],
//   by: 'игрок' — выбрал сам, 'герой' — «Пусть решает герой». Пишется до перепрогона, пока I.fork ещё текущая.
//   Показывают: окно развилки (уже пройденные шаги) и итог идеи (ui/04-books-skills-modal.js).
// t — такт развилки (по нему схема ставит ромб между карточками), opts/pick — все дороги и выбранная (непринятые
//   рисуются бледными ветками-тупиками)
// v79 (PV: «в глубину на 1 для не пройденных путей, чтобы было видно, что игрок упустил»): alts[j] — что было бы
//   сразу после непринятой дороги j: отдельный прогон по тому же паспорту с выбором j на этой развилке
//   (e2Alt ниже), берётся первое событие синопсиса не раньше такта развилки — это и есть исход той дороги.
//   У выбранной дороги alts[pick]=null (её продолжение и так видно в дереве). Цена: 1–2 прогона ≈ 1–2 мс на развилку.
//   Показывает: экран «История пишется» (ui/04d-story.js, через e2Steps) — засохшая веточка «было бы» под каждым ✕.
function e2Note(I,i,by){const f=I.fork;if(!f)return;
 (I.e2path=I.e2path||[]).push({act:f.act,t:f.t,text:f.opts[i],opts:f.opts.slice(),pick:i,auto:i===f.auto,by,alts:f.opts.map((_,j)=>j===i?null:e2Alt(I,j,f.t))})}
// Исход непринятой дороги. Вход: I — идея (паспорт I.e2p, сделанные выборы I.e2ch — ДО текущей развилки),
//   j — номер дороги на текущей развилке, t — её такт. Выход: текст события синопсиса или null.
//   Прогон детерминирован паспортом, поэтому «было бы» — честное: игрок, выбрав j, получил бы ровно это.
function e2Alt(I,j,t){const E=e2RunP(I.e2p,I.e2ch.concat([j]));const x=E.items.find(x=>x.e&&x.e.t>=t);return x?x.text:null}
// Выбор на развилке в окне идеи (A.efork): дописать выбор и перепрогнать историю с тем же паспортом.
function e2Pick(I,i){e2Note(I,i,'игрок');I.e2ch.push(i);return e2Build(I)}
// «Пусть решает герой» (A.eauto) и автоматические идеи: на всех оставшихся развилках — выбор движка (fork.auto).
function e2Auto(I){while(I.fork){e2Note(I,I.fork.auto,'герой');I.e2ch.push(I.fork.auto);e2Build(I)}return I}
