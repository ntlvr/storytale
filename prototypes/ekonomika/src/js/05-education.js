// ===================== ОБРАЗОВАНИЕ (вместо курсов) =====================
// Дорого и долго; после окончания — постоянный бонус к опыту. Плата: взнос при поступлении + каждый учебный год.
const EDU=[
 {id:'prep',n:'Подготовка к экзаменам',d:'Репетитор по вечерам. В конце вступительный экзамен в университет.',wk:26,h:8,fee:50,yr:0,req:null,xp:0,sk:['sty','plot']},
 {id:'univ',n:'Университет, вечерний филфак',d:'Четыре года лекций, сессий и курсовых. Диплом филолога.',wk:208,h:12,fee:60,yr:150,req:'exam',xp:15,lit:2,sk:SK},
 {id:'mag',n:'Магистратура',d:'Два года, своя специализация: один навык растёт заметно быстрее.',wk:104,h:14,fee:80,yr:220,req:'univ',xp:10,spec:20,sk:SK},
 {id:'asp',n:'Аспирантура',d:'Три года и диссертация. Кандидат филологии: уважение критиков и газет.',wk:156,h:10,fee:100,yr:260,req:'mag',xp:10,lit:2,fame:5,sk:SK}];
// v39 (PV: универ должен быть реальным выбором на старте). Подготовка дешевле (50 кр).
// Бюджетное место: сдал вступительный с запасом (бросок ниже половины шанса) — университет бесплатно и стипендия 3 кр/нед.
// Учебный кредит: универ/магистратура/аспирантура без денег вперёд; после выпуска долг ×1,2 гасится 5 лет понедельно.
const STIP=3,LOAN_K=1.2,LOAN_WK=260;
const loanPay=()=>S.loan>0?Math.min(S.loan,S.loanW||0):0;
const stipend=()=>S.edu&&S.edu.cur&&!S.edu.cur.paused&&S.edu.cur.id==='univ'&&S.edu.budget?STIP*em():0;
const eduFree=E=>E.id==='univ'&&S.edu.budget;
const eduDone=id=>!!(S.edu&&S.edu.done[id]);
const examChance=()=>Math.round(cl(30+avgSk()*10+pfx('uniCh'),5,95));
function eduMul(k){if(!S.edu)return 1;let m=1;for(const e of EDU)if(eduDone(e.id)){m+=e.xp/100;if(e.spec&&S.edu.spec===k)m+=e.spec/100}return 1+(m-1)*(1+pfx('eduB')/100)}
const eduLit=()=>EDU.filter(e=>eduDone(e.id)).reduce((a,e)=>a+(e.lit||0),0)*(1+pfx('eduB')/100);
const studyH=()=>S.edu&&S.edu.cur&&!S.edu.cur.paused?EDU.find(e=>e.id===S.edu.cur.id).h:0;
const eduOpen=e=>!e.req||(e.req==='exam'?S.edu.exam:eduDone(e.req));
function eduTick(sick){const C=S.edu&&S.edu.cur;if(!C||C.paused)return;const E=EDU.find(e=>e.id===C.id);
 if(C.wk>0&&C.wk%52===0&&C.paidY<C.wk/52+1&&E.yr&&(eduFree(E)||C.loan)){C.paidY++;if(C.loan){C.debt+=E.yr*em();log(`${C.wk/52+1}-й год (${E.n}) записан в учебный кредит: долг ${kr(C.debt)}.`)}}
 if(C.wk>0&&C.wk%52===0&&C.paidY<C.wk/52+1&&E.yr){const fee=E.yr*em();if(S.money<fee){C.paused=true;log(`Нечем платить за ${C.wk/52+1}-й год (${E.n}, ${kr(fee)}). Учёба на паузе, место за тобой сохранили.`,1);mail({kind:'info',act:1,text:`${E.n}: не хватило денег на учебный год. Вернёшься, когда накопишь.`});return}S.money-=fee;C.paidY++;log(`Оплачен ${C.wk/52+1}-й год: ${E.n}, ${kr(fee)}.`)}
 if(sick)return;C.wk++;for(const k of E.sk)addXP(k,E.h*.25/E.sk.length);
 if(C.wk>=E.wk){S.edu.cur=null;
  if(E.id==='prep'){const ch=examChance();const roll=Math.random()*100;if(roll<ch){S.edu.exam=true;S.edu.done.prep=S.w;S.edu.budget=roll<ch/2;log(`<b>Вступительный сдан</b> (шанс был ${ch}%).${S.edu.budget?' <b>Бюджетное место:</b> университет бесплатно и стипендия.':' Платное место: можно учиться в кредит.'}`,1);mail({kind:'info',act:1,text:S.edu.budget?'Вступительный сдан на бюджет! Университет бесплатно, стипендия '+kr(STIP*em())+'/нед.':'Вступительный сдан. Место платное: плати сам или бери учебный кредит.'})}
   else{S.edu.retry=S.w+26;S.edu.done.prep=S.w;log(`Вступительный провален (шанс был ${ch}%). Пересдача через полгода, без репетитора.`,1);mail({kind:'info',act:1,text:`Вступительный провален. Пересдать можно с ${dateStr(S.edu.retry)}.`})}}
  else{S.edu.done[E.id]=S.w;if(E.fame)S.fame+=E.fame;if(C.loan&&C.debt>0){const d=C.debt*LOAN_K;S.loan=(S.loan||0)+d;S.loanW=S.loan/LOAN_WK;log(`Учебный кредит: долг ${kr(d)} гасится по ${kr(S.loanW)}/нед пять лет.`,1)}log(`<b>Окончено: ${esc(E.n)}.</b> Навсегда: опыт +${E.xp}%${E.spec?`, ${SKN[S.edu.spec]} ещё +${E.spec}%`:''}${E.lit?`, критики +${E.lit}`:''}${E.fame?`, известность +${E.fame}`:''}.`,1);mail({kind:'info',act:1,text:`Окончено: ${E.n}. Постоянный бонус к опыту.`})}}}
function eduPanel(){const C=S.edu.cur;const CE=C&&EDU.find(e=>e.id===C.id);
 let h=`<div class="panel"><h2>Образование</h2><p class="small mute">Долго: часы учёбы забирают свободное время каждую неделю. Платить можно сразу, в учебный кредит (после выпуска долг ×1,2 на 5 лет) или поступить на бюджет: сдай вступительный с запасом — учёба бесплатно и стипендия. Бонус к опыту навсегда.${S.loan>0?` <b>Кредит: осталось ${kr(S.loan)}, ${kr(loanPay())}/нед.</b>`:''}${S.edu.budget&&!eduDone('univ')?' <b>У тебя бюджетное место.</b>':''} Сейчас: опыт ×${eduMul('cre').toFixed(2).replace('.',',')}${S.edu.spec?`, ${SKN[S.edu.spec]} ×${eduMul(S.edu.spec).toFixed(2).replace('.',',')}`:''}${eduLit()?`, критики +${eduLit()}`:''}.</p>`;
 if(C)h+=`<div class="letter"><b>${esc(CE.n)}</b>${C.paused?' <span class="red">· на паузе</span>':''}${eduFree(CE)?' · бюджет, стипендия '+kr(stipend())+'/нед':C.loan?' · в кредит, долг '+kr(C.debt):''}<br><span class="small">${C.wk}/${CE.wk} нед. (${Math.round(C.wk/CE.wk*100)}%) · ${CE.h} ч/нед${CE.yr&&!eduFree(CE)&&!C.loan?` · следующий год ${kr(CE.yr*em())}`:''}</span><span class="bar" style="display:block;margin-top:4px"><i style="width:${C.wk/CE.wk*100}%"></i></span>
  ${C.paused?`<button class="mini pri" data-act="eduresume" ${S.money<CE.yr*em()?'disabled':''}>Оплатить год и вернуться (${kr(CE.yr*em())})</button>`:''}<button class="mini" data-act="eduquit">${S.edu.quit?'Точно бросить? Деньги не вернут':'Бросить'}</button></div>`;
 for(const E of EDU){const done=eduDone(E.id)&&E.id!=='prep'||E.id==='prep'&&S.edu.exam;const cost=(E.fee+E.yr)*em();
  let st='';if(done)st='<span class="okc">окончено</span>';else if(C&&C.id===E.id)st='<span class="mute">учишься</span>';
  else if(!eduOpen(E))st=`<span class="mute">сначала ${E.req==='exam'?'сдай вступительный':esc(EDU.find(x=>x.id===E.req).n.toLowerCase())}</span>`;
  else if(C)st='<span class="mute">одно обучение за раз</span>';
  else if(E.id==='prep'&&S.edu.retry){st=S.w>=S.edu.retry?`<button class="mini pri" data-act="eduexam" ${S.money<20*em()?'disabled':''}>Пересдать (${kr(20*em())}, шанс ${examChance()}%)</button>`:`<span class="mute">пересдача с ${dateStr(S.edu.retry)}</span>`}
  else if(eduFree(E))st=`<button class="mini pri" data-act="edu" data-v="${E.id}">Поступить на бюджет (бесплатно, стипендия ${kr(STIP*em())}/нед)</button>`;
  else{const ln=E.yr?(k)=>` <button class="mini" data-act="edu" data-v="${E.id}" data-loan="1"${k?` data-k="${k}"`:''}>${k?SKS[k]+' в кредит':'В кредит'}</button>`:()=>'';st=E.spec?`<span class="small">Специализация:</span> ${SK.map(k=>`<button class="mini" data-act="edu" data-v="${E.id}" data-k="${k}" ${S.money<cost?'disabled':''}>${SKS[k]}</button>`+ln(k)).join(' ')}`:`<button class="mini pri" data-act="edu" data-v="${E.id}" ${S.money<cost?'disabled':''}>Поступить</button>`+ln()}
  h+=`<div style="margin:6px 0;border-top:1px solid var(--line);padding-top:6px"><b>${esc(E.n)}</b> <span class="small mute">· ${E.wk>=52?(E.wk/52)+' г.':Math.round(E.wk/4.3)+' мес.'} · ${E.h} ч/нед · взнос ${kr(E.fee*em())}${E.yr?` + ${kr(E.yr*em())} в год`:''}</span><br><span class="small">${esc(E.d)}${E.xp?` <span class="okc">Навсегда: опыт +${E.xp}%${E.spec?`, навык специализации ещё +${E.spec}%`:''}${E.lit?`, критики +${E.lit}`:''}${E.fame?`, известность +${E.fame}`:''}.</span>`:` <span class="okc">Шанс сдать сейчас: ${examChance()}%.</span>`}</span><div>${st}</div></div>`}
 return h+'</div>'}
const foldCap=()=>{const c=skI('cre');return (c<=2?1:c<=5?2:c<=8?3:4)+cabEff().fold};

