// ===================== ДЕЙСТВИЯ =====================
const A={...TREE_ACT,skb(d){skBuy(d.v,+d.n||1)},
 start(){const nm=$('nm').value.trim()||'Аноним';const pf=null;const g=document.querySelector('input[name=sg]:checked').value;const cr=document.querySelector('input[name=cr]:checked').value;newGame(nm,pf,g,cr)},
 cont(){S=load();S.spd=0;if(S.fan==null)S.fan=Object.values(S.fans||{}).reduce((a,b)=>a+b,0);if(!S.late)S.late=[];if(!S.rare)S.rare=[];if(!S.staff)S.staff=[];if(S.veh===undefined)S.veh=null;if(!S.store){S.store=[];S.hown=S.house===2?[2]:[];S.cab=(S.cab||[]).filter(id=>CAB.some(c=>c.id===id))}if(!S.anDone){S.anDone={};S.an=null}if(!S.cli){S.cli={};S.test=null}if(!S.readDone){S.read=null;S.readDone={};S.shelfB=[];S.libB=[];S.perks=[];S.buffs={};refreshLib()}if(!S.acards){S.acards=AC.cards.filter(c=>c.src.start).map(c=>c.id);S.acKnown={};S.combos={};checkSkillAC();for(const id in S.readDone){const bc=AC.cards.find(c=>c.src.book===id);if(bc&&!S.acards.includes(bc.id))S.acards.push(bc.id)}}if(S.job.p&&!PROF[S.job.p]){S.job={p:null,on:false,part:false,effort:false,lvl:0,wk:0,prog:0}}if(S.job.p&&S.job.lvl>=PROF[S.job.p].t.length)S.job.lvl=PROF[S.job.p].t.length-1;if(S.search===undefined)S.search=null;if(!S.edu)S.edu={cur:null,done:{},exam:false,spec:null};if(S.book&&!S.book.ac)S.book.ac=[null,null,null];if(!S.hist){S.hist=[];S.ordN=S.stories||0;let n=0;S.perks.forEach(p=>{const b=BOOKS.find(x=>x.p&&x.p.n===p.n);p.id=b?'bk_'+b.id:'old_'+(++n);p.t=p.v<=6?'D':'C';p.on=false});S.perks.slice(0,perkSlots()).forEach(p=>p.on=true)}render()},
 reset(){if(S&&!S.confirmReset&&!S.ended){S.confirmReset=1;log('<b>Нажми «Новая игра» ещё раз, чтобы стереть сохранение.</b>',1);render();setTimeout(()=>{if(S)S.confirmReset=0},5000);return}try{localStorage.removeItem('chernila-eco')}catch(e){}S=null;render()},
 spd(d){setSpeed(+d.v)},
 tab(d){S.tab=d.v;S.lastSub=S.lastSub||{};S.lastSub[sectOf(d.v)[0]]=d.v},
 sect(d){const sc=SECT.find(x=>x[0]===d.v);S.tab=(S.lastSub&&S.lastSub[d.v])||sc[2][0][0]},
 help(){S.help=!S.help},
 author(){S.modal={kind:'author'}},
 readall(){S.mail=S.mail.filter(m=>m.kind!=='info')},
 idea(d){const g=d.v;const c=ideaCost(g);if(S.insp<c)return;S.insp-=c;S.lastIdeaG=g;const I=genIdea(g);S.modal={kind:'battle',I,step:0};if(!I.choices.length&&!I.fork)S.modal.F=finalizeIdea(I);setSpeed(0)},
 // v74 окно идеи с развилками боя (09b-idea-e2.js, окно — ui/04-books-skills-modal.js kind 'battle'):
 // efork — выбор варианта d.v на текущей развилке I.fork; eauto — остальные развилки решает герой. Когда
 // развилок больше нет (I.fork=null), идея собирается finalizeIdea (09-idea-book.js) и окно показывает итог.
 efork(d){const m=S.modal;e2Pick(m.I,+d.v);if(!m.I.fork)m.F=finalizeIdea(m.I)},
 eauto(){const m=S.modal;m.F=finalizeIdea(e2Auto(m.I))},
 bpick(d){const m=S.modal;const ch=m.I.choices[m.step];const c=ch.opts[+d.v];m.I.cards[ch.t-1]=c;m.step++;if(m.step>=m.I.choices.length){m.F=finalizeIdea(m.I)}},
 // v83: служебные данные экрана «История пишется» (облако, лента, развилки судьбы) в папку не берём — тяжёлые
 bkeep(){for(const k of ['e2cloud','e2steps','e2fate','e2fail'])delete S.modal.F[k];S.ideas.push(S.modal.F);log(`Новая идея в папке: «${esc(S.modal.F.title)}» (${RAR[S.modal.F.rar][0].toLowerCase()}, ${S.modal.F.cards.length} карт.).`,1);S.modal=null},
 breplace(d){S.ideas=S.ideas.filter(x=>x.id!==+d.v);A.bkeep()},
 pacc(d){const m=S.mail.find(x=>x.id===+d.v);if(!m)return;S.mail=S.mail.filter(x=>x!==m);const p=Object.assign({},m.p,{on:perkUsed()<perkSlots()});S.perks.push(p);log(`Перк ${p.t} «${esc(p.n)}» принят${p.on?' и включён':', но слотов нет: включи на вкладке «Перки и голова»'}.`,1);perkMail()},
 pdec(d){const m=S.mail.find(x=>x.id===+d.v);if(!m)return;S.mail=S.mail.filter(x=>x!==m);(S.pdecl=S.pdecl||{})[m.p.id]=S.w;log(`Отказался от перка «${esc(m.p.n)}». Снова его предложат не раньше чем через 2 года.`);perkMail()},
 ptog(d){const p=perkGet(d.v);if(!p||p.lock)return;if(!p.on&&perkUsed()>=perkSlots())return;p.on=!p.on},
 pdrop(d){const p=perkGet(d.v);if(!p||p.lock)return;S.perks=S.perks.filter(x=>x!==p);log(`Выбросил из головы перк «${esc(p.n)}».`)},
 acslot(d){if(!S.book||slotLocked(S.book,+d.v))return;S.modal={kind:'acpick',slot:+d.v}},
 acput(d){const B=S.book,m=S.modal;if(!B||!m)return;B.ac[m.slot]=d.v;S.modal=null;save()},
 acclear(d){if(!S.book||slotLocked(S.book,+d.v))return;S.book.ac[+d.v]=null},
 bdrop(){S.modal=null;log('Идея ушла в мусорную корзину.')},
 take(d){if(S.book)return;const I=S.ideas.find(x=>x.id===+d.v);S.ideas=S.ideas.filter(x=>x!==I);S.focus='book';S.book=Object.assign(I,{phase:'work',rq:[],rqh:0,started:S.w,ac:[null,null,null]});treeBookStart(S.book);runHook('onBookStart',{B:S.book});log(`Начата работа над «${esc(I.title)}».`,1)},
 toss(d){S.ideas=S.ideas.filter(x=>x.id!==+d.v)},
 tostory(d){if(S.order||S.test)return;const I=S.ideas.find(x=>x.id===+d.v);S.ideas=S.ideas.filter(x=>x!==I);const best=I.cards.slice().sort((a,b)=>b.tier-a.tier).slice(0,3);
  S.order={n:`Рассказ из идеи «${I.title}»`,title:I.title,t:best[0].tier>=4?'prest':'pulp',h:bkOn('chekhov')?8:20,done:0,sk:[...new Set(best.map(c=>c.skill))],pay:best[0].tier>=4?[40,150]:[5,20],jr:best[0].tier>=4?4:2,g:I.g,bonus:best.reduce((a,c)=>a+c.tier,0)/3*3};log(`Идея «${esc(I.title)}» пойдёт в рассказ.`)},
 up(d){const B=S.book;const i=+d.v;const cur=B.cards.findIndex(c=>!c.done);if(cur<0||i<=cur)return;const [c]=B.cards.splice(i,1);B.cards.splice(cur,0,c)},
 rw(d){const B=S.book;const i=+d.v;const c=B.cards[i];if(tOn(TN.nodraft))return;if((c.rw&&!cabOn('a_basket')&&!(eqOn('c_half')&&(c.rwN||0)<3)&&!(tOn(TN.rw2)&&(c.rwN||0)<2))||B.rq.includes(i))return;B.rq.push(i)},
 finish(){finishBook(false);setSpeed(0)},
 pauseb(){S.book.paused=!S.book.paused;log(S.book.paused?`Работа над «${esc(S.book.title)}» приостановлена. Часы письма уходят в отдых, бумага не тратится.`:`Вернулся к «${esc(S.book.title)}».`)},
 raw(){finishBook(true);setSpeed(0)},
 title(d){shipBook(S.modal.titles[+d.v])},
 mclose(){S.modal=null},
 runlog(){S.modal={kind:'log'};setSpeed(0)},
 copylog(){const t=runLogText();try{navigator.clipboard.writeText(t).then(()=>{S.logCopied=1;render()},()=>{S.logCopied=-1;render()})}catch(e){S.logCopied=-1}},
 focus(d){S.focus=d.v;fixSched()},
 leis(d){if(LEIS[d.v])S.leis=d.v},
 hab(d){const i=S.hab.indexOf(d.v);if(i>=0)S.hab.splice(i,1);else S.hab.push(d.v);fixSched()},
 house(d){moveHouse(+d.v);fixSched()},
 food(d){S.food=+d.v},
 effort(){if((bkOn('oblomov')||tOn(TN.idler))&&!S.job.effort)return;S.job.effort=!S.job.effort;fixSched()},
 part(){S.job.part=!S.job.part;fixSched()},
 side(){S.job.side=!S.job.side;fixSched();log(S.job.side?'Взял подработку по вечерам: разгружаю вагоны и клею афиши.':'Бросил вечернюю подработку.')},
 quit(){const odd=S.job.p==='odd';S.lastLvl=S.job.lvl;S.job.on=false;S.job.effort=false;S.job.part=false;S.job.side=false;if(!odd)S.job.p=null;log(odd?'Бросил подёнщину.':'Уволился. Теперь только письмо.',1)},
 promo(){if(!promoOk())return;const ch=promoChance();if(Math.random()*100<ch){S.job.lvl++;S.job.prog=0;S.job.posW=S.w;S.job.told=0;log(`<b>Повышение!</b> ${PROF[S.job.p].t[S.job.lvl]}, ${kr(salary())} в неделю (шанс был ${ch}%).`,1)}else{S.job.cd=S.w+13;S.job.prog*=.9;log(`Начальство отказало в повышении (шанс был ${ch}%). Следующая попытка через квартал.`,1)}},
 seek(d){if(S.search||(S.job.on&&S.job.p!=='odd')||!careerOpen(d.v))return;S.search={p:d.v,left:ri(1,4)*(bkOn('oblomov')?2:1)};log(`Начал искать работу: ${PROF[d.v].n.toLowerCase()}.`)},
 hire(d){if(S.job.on)S.lastLvl=S.job.lvl;S.job={p:d.v,on:true,part:false,effort:false,lvl:resumeLvl(d.v),wk:0,prog:0,posW:S.w};fixSched();log(`Устроился: ${PROF[d.v].n.toLowerCase()}.`,1)},
 takeord(d){if(ordBlock())return;const o=S.board.find(x=>x.id===+d.v);if(!o||ordLv(o.sk)<(o.req||1))return;S.board=S.board.filter(x=>x!==o);S.order=Object.assign({},o,{done:0,tw:S.w});S.focus='ord'},
 dropord(){S.order=null},
 ordbest(){S.ordBest=!S.ordBest},
 collect(){makeCollection()},
 bksort(d){S.bkSort=d.v},
 salesmin(){S.salesMin=!S.salesMin},
 test(d){const C=CLIENTS.find(c=>c.id===d.v);if(S.test||S.order||ordLv(C.sk)<C.req)return;const st=S.cli[C.id];if(st&&(st.st==='ok'||(st.st==='fail'&&S.w<st.cd)))return;const fee=C.fee*em();if(S.money<fee)return;S.money-=fee;S.test={c:C.id,done:0};log(`Записался на тестовое: ${esc(C.n)}${fee?' (дорога и костюм '+kr(fee)+')':''}.`)},
 droptest(){S.test=null},
 dropcol(){S.column=null;log('Бросил колонку.')},
 sub(d){submit(+d.m,+d.v)},
 unburn(){unburn()},mentor(d){const c=5*em();if(S.money<c)return;S.money-=c;S.mail=S.mail.filter(x=>x.id!==+d.v);const n=pcInc('mentor');log(n<3?`Угостил старого писателя. Он разобрал твою главу по косточкам (${n}/3).`:'Третий вечер в баре. Старик сказал: «Ладно. Приходи по четвергам».',1);checkStyle()},salon(){const c=6*em();if(S.money<c||PC().salonW===S.w)return;S.money-=c;PC().salonW=S.w;const n=pcInc('salon');S.fame+=.2;S.insp=Math.min(inspCap(),S.insp+3);log(`Сходил на литературный приём (${n}-й). Знакомства, сплетни, бокал игристого.`);if(Math.random()<.2){hangover();log('Наутро похмелье.')}checkStyle()},burnAsk(d){const ms=S.mss.find(m=>m.id===+d.v);if(ms)ms.burnAsk=1},burnNo(d){const ms=S.mss.find(m=>m.id===+d.v);if(ms)ms.burnAsk=0},burn(d){burnMs(+d.v)},
 self(d){selfPub(S.mss.find(m=>m.id===+d.v))},
 acc(d){const m=S.mail.find(x=>x.id===+d.v);const ms=S.mss.find(x=>x.id===m.ms);S.mail=S.mail.filter(x=>x!==m);if(!ms||ms.pub)return;signOffer(ms,m.o);S.mail=S.mail.filter(x=>!(x.kind==='offer'&&x.ms===ms.id))},
 hag(d){const m=S.mail.find(x=>x.id===+d.v);if(m)haggle(m)},
 edDo(d){edDo(+d.m,+d.v)},edStub(d){edStub(+d.m,+d.v)},edPush(d){edPush(+d.m,+d.v)},
 dec(d){const m=S.mail.find(x=>x.id===+d.v);if(m&&m.kind==='offer'){relAdd(m.o.pi,-5,'ты отказал в предложении');const ms=S.mss.find(y=>y.id===m.ms);if(ms){ms.rej.push(m.o.pi);if(!ms.subs.length&&ms.stat!=='signed')ms.stat='desk'}}S.mail=S.mail.filter(x=>x.id!==+d.v)},
 col(d){S.column={miss:0};S.mail=S.mail.filter(x=>x.id!==+d.v);log('Взял колонку в «Вечернем курьере».',1);if(false)log('Внимание: на заказы меньше 5 часов, колонка будет срываться.',1)},
 buy(d){const it=ITEMS.find(i=>i.id===d.v);const p=it.p*em()*dandyK(it);if(S.money<p||it.ev||it.lot||it.p<0||(it.req&&S.stage<it.req)||S.own.includes(it.id))return;S.money-=p;S.own.push(it.id);wearItem(it.id,d.s);log(`Куплено: ${esc(it.n)}.`)},
 wear(d){wearItem(d.v,d.s)},
 hirest(d){hire(d.v)},lotbuy(d){lotBuy(d.v)},pordacc(d){pordAccept(+d.v)},pordno(d){pordDecline(+d.v)},pordgive(d){pordDeliver(+d.v)},latebuy(d){lateBuy(d.v)},latequit(d){lateQuit(d.v)},phoneapply(){if(S.phoneW==null&&!hasThing('r_phone'))S.phoneW=S.w},ownpub(d){ownPub(+d.v)},fire(d){fireStaff(d.v)},buyveh(d){buyVeh(d.v)},sellveh(){S.veh=null},
 cab(d){cabBuy(d.v)},cplace(d){cabPlace(d.v)},cstore(d){cabStore(d.v)},
 edu(d){const E=EDU.find(e=>e.id===d.v);if(!E||S.edu.cur||!eduOpen(E))return;const free=eduFree(E),loan=!free&&!!d.loan&&!!E.yr;const fee=(E.fee+E.yr)*em();if(!free&&!loan&&S.money<fee)return;if(!free&&!loan)S.money-=fee;S.edu.cur={id:E.id,wk:0,paidY:1,loan,debt:loan?fee:0};if(E.spec)S.edu.spec=d.k;S.edu.quit=0;fixSched();log(`Поступил: ${esc(E.n)}${E.spec?` (специализация ${SKN[d.k]})`:''}. ${free?'Бюджетное место, стипендия.':loan?'В учебный кредит: '+kr(fee)+' в долг.':'Заплачено '+kr(fee)+'.'}`,1)},
 eduresume(){const C=S.edu.cur;if(!C)return;const E=EDU.find(e=>e.id===C.id);const fee=E.yr*em();if(S.money<fee)return;S.money-=fee;C.paidY++;C.paused=false;fixSched();log(`Вернулся к учёбе: ${esc(E.n)}.`,1)},
 eduquit(){if(!S.edu.quit){S.edu.quit=1;return}const C=S.edu.cur;if(C){log(`Бросил: ${esc(EDU.find(e=>e.id===C.id).n)}.`,1);if(C.loan&&C.debt>0){const d=C.debt*LOAN_K;S.loan=(S.loan||0)+d;S.loanW=S.loan/LOAN_WK;log(`Кредит всё равно возвращать: ${kr(d)}, по ${kr(S.loanW)}/нед.`,1)}}S.edu.cur=null;S.edu.quit=0},
 eduexam(){if(S.w<S.edu.retry||S.money<20*em())return;S.money-=20*em();const ch=examChance();if(Math.random()*100<ch){S.edu.exam=true;S.edu.retry=0;log(`<b>Пересдал вступительный</b> (шанс ${ch}%). Университет открыт.`,1)}else{S.edu.retry=S.w+26;log(`Пересдача провалена (шанс ${ch}%). Следующая через полгода.`,1)}},
 ap(){S.autoPause=!S.autoPause},
 buyb(d){const b=BOOKS.find(x=>x.id===d.v);const p=bkPrice(b);if(S.money<p||S.shelfB.includes(b.id)||S.shelfB.length>=shelfCap())return;S.money-=p;S.shelfB.push(b.id);S.libB=S.libB.filter(x=>x!==b.id);if(S.shopB)S.shopB=S.shopB.filter(x=>x!==b.id);log(`Купил книгу «${esc(b.t)}» за ${kr(p)}.`);if(!S.read)startRead(b.id,false)},
 readb(d){startRead(d.v,loans().some(x=>x.id===d.v))},
 anb(d){const b=anBook(d.v);if(!b||!anOk(b))return;if(S.an&&S.an.id!==b.id){const c=anBook(S.an.id);if(c)log(`Бросил разбор «${esc(c.t)}», прогресс пропал.`)}S.an={id:b.id,done:0};S.focus='an';fixSched();log(`Сел разбирать «${esc(b.t)}».`)},
 libb(d){if(loanN()>=LOAN_MAX)return;pcInc('libN');startRead(d.v,true);S.libB=S.libB.filter(x=>x!==d.v)}
};
// Окно идеи (развилки и итог) защищено от «проскока»: после того как окно открылось или сменило шаг, его кнопки
//   ~0,45 с не нажимаются. Иначе двойной клик по «Новая идея» или по варианту развилки проваливается в кнопку,
//   которая только что появилась на том же месте (v74, PV не увидел развилок: окно пролистало их само).
const MODAL_ACTS=new Set(['efork','eauto','bpick','bkeep','breplace','bdrop']),MODAL_GUARD=450;let modalAt=0;
const fire=el=>{const a=A[el.dataset.act];if(!a)return;const k=el.dataset.act;if(MODAL_ACTS.has(k)&&performance.now()-modalAt<MODAL_GUARD)return;
 const m0=S&&S.modal,f0=m0&&m0.I&&m0.I.e2ch?m0.I.e2ch.length:-1;
 if(S)traceAct(k,el.dataset);a(el.dataset);
 // окно идеи открылось или перешло на следующую развилку → запускаем паузу заново
 const m1=S&&S.modal;if(m1&&m1.kind==='battle'&&(m1!==m0||(m1.I&&m1.I.e2ch?m1.I.e2ch.length:-1)!==f0||m1.F))modalAt=performance.now();
 if(S)save();render()};
// кнопки срабатывают на нажатие: на большой скорости экран перерисовывается быстрее, чем успевает пройти обычный клик
document.addEventListener('toggle',ev=>{const k=ev.target.dataset&&ev.target.dataset.k;if(k&&S)S[k]=ev.target.open},true);
document.addEventListener('change',ev=>{if(ev.target.id==='dil'&&S&&S.book){const v=S.house===10?Math.max(80,+ev.target.value):+ev.target.value;const o=dilV();S.book.dil=v;if(Math.abs(v-o)>=30&&S.book.cards.some(c=>c.done))log(`Усердие резко сменилось (${o} → ${v}). На стыке останется шов.`);ev.target.blur();save();render()}});
// Кнопки срабатывают уже на pointerdown (быстрее отклик), а click того же нажатия надо погасить.
// v74 баг (PV не видел развилок в окне идеи): нажатие перерисовывает экран, и под пальцем/курсором оказывается
//   НОВАЯ кнопка (например «Пусть решает герой» или вариант развилки в только что открытом окне). Click того же
//   нажатия прилетал уже в неё и выбирал за игрока. Раньше гасили флагом data-fired на СТАРОЙ кнопке — новая его
//   не знает. Теперь помним само нажатие: pdFired = «этот pointerdown уже что-то нажал», и следующий click
//   (где бы он ни оказался) съедаем. Каждый pointerdown сбрасывает флаг заново, так что «залипнуть» он не может.
//   Клик с клавиатуры (Enter/пробел) приходит с ev.detail===0 и без pointerdown — он работает всегда.
let pdFired=false;
document.addEventListener('pointerdown',ev=>{pdFired=false;if(ev.button)return;const el=ev.target.closest('[data-act]');if(!el||el.tagName==='INPUT'||el.disabled)return;ev.preventDefault();pdFired=true;fire(el)});
document.addEventListener('click',ev=>{const el=ev.target.closest('[data-act]');if(pdFired&&ev.detail!==0){pdFired=false;return}if(!el)return;if(!document.body.contains(el))return;fire(el)});
window.claude?.hot?.snapshot?.(()=>S);if(window.claude?.hot){window.__A=A;window.__X={PUBS,ITEMS,CAB,HOUSE,STAFF,VEH,LATE,FOOD};window.__T={TREE,TNM,TN,tOn,tPts,tGenre,TSTUB}} // для тестов
const boot=d=>{if(d&&d.w!=null){S=d;S.spd=0}render()};
window.claude?.hot?.ready?window.claude.hot.ready(boot):boot(window.claude?.hot?.data??null);
