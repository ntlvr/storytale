// ===================== АУКЦИОН, БУКИНИСТ, РЕДКИЕ НАХОДКИ, ЛЕЙТГЕЙМ (v53) =====================
// Предметы с lot:'auc'|'buk'|'rare' (data/03-items.js) в обычной продаже не бывают.
// Аукцион (с «Профессионала»): раз в сезон 1–2 лота, непроданное уходит к коллекционерам на 2 года (S.aucGone: id → неделя).
// Букинист (с «Изданного автора»): раз в сезон жанровая машинка (+5% словарь синонимов).
// Редкие находки: события кладут предложение в S.rare ({id,until,p}) или дарят вещь сразу.
// Лейтгейм: проекты LATE, покупаются раз (S.late); их fx читает pfx, wk — каждую неделю.
const lotDef=id=>ITEMS.find(i=>i.id===id)||CAB.find(c=>c.id===id);
const cabOn=id=>(S.cab||[]).includes(id);
const lateOn=id=>(S.late||[]).includes(id);
const lateDef=id=>LATE.find(l=>l.id===id);
const hasThing=id=>S.own.includes(id)||cabOn(id)||(S.store||[]).includes(id);
const lotPrice=(id,p)=>(p!=null?p:lotDef(id).p)*em();
function lotAdd(id,wk,why,price){const it=lotDef(id);if(!it||hasThing(id)||(S.rare||[]).some(r=>r.id===id))return;
 (S.rare=S.rare||[]).push({id,until:S.w+wk,p:price!=null?price:it.p});
 mail({kind:'info',act:1,text:`${why} «${it.n}»${(price!=null?price:it.p)>0?' за '+kr(lotPrice(id,price)):', даром'}. «Магазин → Редкие находки», ${wk} нед.`})}
function giveThing(id){const it=lotDef(id);if(ITEMS.includes(it)){if(!S.own.includes(id))S.own.push(id)}else if(!cabOn(id)&&!(S.store||[]).includes(id)){if(cabFits(it))S.cab.push(id);else(S.store=S.store||[]).push(id)}}
function gift(id,why){if(hasThing(id))return;giveThing(id);log(`${why} Новое: «${esc(lotDef(id).n)}».`,1)}
function auctionRoll(){let gone=S.aucGone;if(!gone||Array.isArray(gone))gone=S.aucGone={};if(S.auc)for(const id of S.auc.lots)if(!hasThing(id))gone[id]=S.w;
 const pool=[...ITEMS,...CAB].filter(i=>i.lot==='auc'&&!hasThing(i.id)&&!(S.w-(gone[i.id]??-999)<104)&&(!i.req||S.stage>=i.req));
 S.auc={w:S.w,lots:pool.sort(()=>Math.random()-.5).slice(0,ri(1,2)).map(i=>i.id)};
 if(S.auc.lots.length)mail({kind:'info',text:`Аукцион сезона: ${S.auc.lots.map(id=>'«'+lotDef(id).n+'»').join(', ')}. Не купишь до конца сезона — уйдёт к коллекционерам на пару лет.`})}
function bukRoll(){const pool=ITEMS.filter(i=>i.lot==='buk'&&GEN[i.gg]&&!hasThing(i.id));S.buk={w:S.w,lots:pool.length?[pick(pool).id]:[]};
 if(Math.random()<.05)lotAdd('r_dict',13,'У букиниста лежит');}
function lotBuy(id){let src=null,p=null;
 if(S.auc&&S.auc.lots.includes(id))src=S.auc.lots;else if(S.buk&&S.buk.lots.includes(id))src=S.buk.lots;else{const r=(S.rare||[]).find(x=>x.id===id);if(r){src='rare';p=r.p}}
 const it=lotDef(id);if(!src||!it||hasThing(id))return;if(it.req&&S.stage<it.req)return;const c=lotPrice(id,p);if(S.money<c)return;S.money-=c;
 if(src==='rare')S.rare=S.rare.filter(x=>x.id!==id);else src.splice(src.indexOf(id),1);
 giveThing(id);if(ITEMS.includes(it))wearItem(id);log(`Купил: «${esc(it.n)}»${c?' за '+kr(c):''}.`,1)}
function lateBuy(id){const L=lateDef(id);if(!L||lateOn(id)||L.ev||lateReq(L))return;const c=L.p*em();if(S.money<c)return;S.money-=c;(S.late=S.late||[]).push(id);if(id==='l_film')PC().filmW=S.w;if(L.buy)L.buy();log(`Своё дело: «${esc(L.n)}».`,1)}
function lateQuit(id){const L=lateDef(id);if(!L||!L.quit)return;S.late=S.late.filter(x=>x!==id);log(`Закрыл: «${esc(L.n)}».`,1)}
function lateReq(L){const a=[];if(L.st&&S.stage<L.st)a.push('ступень «'+STAGES[L.st]+'»');if(L.y&&year()<L.y)a.push('с '+L.y+' г.');return a.join(', ')}
const lateUp=()=>(S.late||[]).reduce((a,id)=>a+((lateDef(id)||{}).up||0),0);
function nextCardReady(B,cut){const c=B.cards.find(x=>!x.done&&x.prog<.99);if(!c)return null;if(cut&&c.tier>0)c.tier--;fill(c,1-c.prog);c.prog=.9999;return c}
function lotsWeek(){S.rare=(S.rare||[]).filter(r=>r.until>S.w);
 if(S.w%13===0){if(S.stage>=4)auctionRoll();if(S.stage>=3)bukRoll();if(Math.random()<.03)lotAdd('r_note',13,'На барахолке попалась');}
 // редкие находки
 if(S.w%52===39&&Math.random()<.1)lotAdd('r_tarot',4,'На осенней ярмарке гадалка продаёт');
 if(S.stories>=2&&!PC().clubAsk){PC().clubAsk=1;lotAdd('r_club',26,'Зовут в литкружок «Среда». Взнос за');}
 if(Math.random()<.02/52){if(Math.random()<.5)gift('r_watch','Выиграл в покер в баре.');else lotAdd('r_watch',4,'В ломбарде лежат');}
 if(!PC().readAsk&&(eduDone('univ')||S.books.length>=3)){PC().readAsk=1;lotAdd('r_read',52,'Профессор выхлопотал рекомендацию:');}
 if(age()>=30&&Math.random()<.005)gift('r_letters','Письмо нотариуса: покойный поэт завещал тебе свою переписку.');
 if(Math.random()<.003*(eqOn('w_port')||S.veh?3:1))gift('r_novel','Попутчик в поезде забыл тетрадь. В ней чужой неоконченный роман.');
 if(Math.random()<.003)lotAdd('r_typew',8,'Газета обанкротилась, в ломбарде распродают её машинки:');
 if(Math.random()<.002)lotAdd('r_pulp',8,'На чердаке умершего соседа нашлась');
 if(S.phoneW!=null&&S.w-S.phoneW>=52){S.phoneW=null;lotAdd('r_phone',26,'Линию провели! Осталось купить аппарат:');}
 if(!hasThing('r_pcat')&&!PC().pcatGone&&Math.random()<.004){const pis=Object.keys(PC().pubN||{}).map(Number).filter(i=>!PUBS[i].own);if(pis.length){S.pcatP=pick(pis);gift('r_pcat',`Снял с дерева кота редактора ${PUBS[S.pcatP].n}. Кот остался у тебя, редактор в восторге.`)}}
 if(cabOn('r_pcat')&&S.w%4===0&&Math.random()<.02){S.cab=S.cab.filter(x=>x!=='r_pcat');PC().pcatGone=1;(PC().pubHate=PC().pubHate||{})[S.pcatP]=1;log(`Кот издателя убежал. ${PUBS[S.pcatP].n} тебе этого не простит.`,1)}
 // эффекты
 if(eqOn('r_note')&&S.w%3===0&&S.job.on&&['rep','taxi','hotel'].includes(S.job.p)&&S.book&&S.book.phase==='work'&&!S.book.paused){const c=nextCardReady(S.book,1);if(c)log(`Записная книжка: на работе набросал «${esc(c.name)}».`)}
 if(eqOn('r_club')&&S.w%4===0&&S.book){const L=S.book.cards.filter(c=>c.done&&c.tier<8);if(L.length){const c=pick(L);c.tier++;log(`Литкружок разобрал «${esc(c.name)}»: теперь ${RAR[c.tier][0].toLowerCase()}.`)}
  if(Math.random()<.15&&S.ideas.length){const I=S.ideas.splice(Math.floor(Math.random()*S.ideas.length),1)[0];log(`На «Среде» кто-то увёл идею «${esc(I.title)}». Скоро она выйдет у ${pick(RIVALS)}.`,1)}}
 if(eqOn('r_tarot'))BKP.luzhin.wk();
 if(eqOn('a_ms')){const i=(S.burntMs||[]).findIndex(m=>m.burnW!=null&&S.w-m.burnW>=52);if(i>=0){const ms=S.burntMs.splice(i,1)[0];ms.stat='desk';ms.subs=[];ms.rej=[];ms.burnAsk=0;delete ms.burnW;S.mss.push(ms);log(`<b>Рукопись, которая не сгорела:</b> «${esc(ms.title)}» снова на столе.`,1)}}
 if(cabOn('a_skull')&&S.w%13===0)S.fame=Math.max(0,S.fame-1);
 if(cabOn('f_bedlamp')){if(!S.read){const b=S.shelfB.map(id=>BOOKS.find(x=>x.id===id)).find(b=>b&&!((S.readDone[b.id]||0)>0));if(b)startRead(b.id,false)}
  if(!S.an){const b=S.shelfB.map(id=>BOOKS.find(x=>x.id===id)).find(b=>b&&anOk(b));if(b){S.an={id:b.id,done:0};log(`Лампа у изголовья: сам собой начался разбор «${esc(b.t)}».`)}}}
 // лейтгейм
 for(const id of S.late||[]){const L=lateDef(id);if(L&&L.wk)L.wk()}
 if(lateOn('l_film')&&S.w-(PC().filmW||S.w)>=52){PC().filmW=S.w;const ok=S.books.some(b=>b.sale&&S.w-b.sale.relW<=52&&['Детектив','Приключения','Любовный роман'].includes(b.g));
  if(!ok){S.late=S.late.filter(x=>x!=='l_film');S.fame=Math.max(0,S.fame-10);log('Киностудия расторгла контракт: за год ни одной книги для экрана. −10 известности.',1)}}}
// меценат и тетрадь — на хуках
hook('onBookStart',x=>{if(eqOn('r_novel')){let n=0;for(let i=0;i<3;i++)if(nextCardReady(x.B,0))n++;x.B.novel=1;S.own=S.own.filter(id=>id!=='r_novel');for(const k in S.eq)if(S.eq[k]==='r_novel')delete S.eq[k];log(`В новую книгу ушли ${n} карточки из чужой тетради.`,1)}
 if(lateOn('l_patron')){const n=(PC().patN=(PC().patN||0)+1);if(n%3===0){S.patG=pick(genresOpen());mail({kind:'info',act:1,text:`Меценат: «Следующую хочу в жанре ${S.patG}». Не угодишь — полгода без денег.`})}}});
hook('onRelease',x=>{const ms=x.ms;if(ms.novel&&Math.random()<.1){S.fame=Math.max(0,S.fame-20);log(`Скандал: в «${esc(ms.title)}» узнали чужую тетрадь. −20 известности.`,1)}
 if(S.patG){if(ms.g!==S.patG){S.patCut=S.w+26;log(`Меценат хотел ${S.patG}, а вышло «${esc(ms.title)}». Полгода без его денег.`,1)}S.patG=null}
 if(!lateOn('l_patron')&&ms.r>=5&&Math.random()<.05){(S.late=S.late||[]).push('l_patron');log(`После «${esc(ms.title)}» объявился меценат: +40 кр в неделю, но с капризами.`,1)}});
LATE.forEach(L=>{for(const hn in L.on||{})hook(hn,x=>{if(lateOn(L.id))L.on[hn](x)})});
// «Маленькое издательство»: рукопись со стола уходит к себе, без аванса, роялти 40%
function ownPub(msId){const ms=S.mss.find(m=>m.id===msId);if(!lateOn('l_pub')||!ms||ms.pub||ms.subs.length||ms.stat!=='desk')return;const P=PUBS.find(p=>p.own);
 const o=offerFor(P,ms);o.adv=0;o.roy=.4;o.lead=6;signOffer(ms,o)}
