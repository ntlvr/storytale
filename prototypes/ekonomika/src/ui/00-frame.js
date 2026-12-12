// ===================== РЕНДЕР =====================
const SECT=[['desk','Стол',[['desk','Стол']]],['life','Жизнь',[['life','Распорядок и быт'],['shop','Магазин']]],['career','Карьера',[['job','Работа'],['ord','Заказы'],['pub','Издатели'],['shelf','Моя полка'],['mkt','Рынок']]],['read','Чтение',[['books','Лавка и библиотека']]],['author','Автор',[['tree','Умения'],['skills','Навыки'],['perks','Перки и голова'],['acards','Карточки автора'],['log','Журнал']]]];
const sectOf=t=>SECT.find(x=>x[2].some(y=>y[0]===t))||SECT[0];
function subTabs(){const sc=sectOf(S.tab);if(sc[2].length<2)return '';return `<div class="subtabs">${sc[2].map(([k,l])=>`<button class="${S.tab===k?'on':''}" data-act="tab" data-v="${k}">${l}${k==='tree'&&tPts()>0?` <span class="badge">${tPts()}</span>`:''}${k==='skills'&&skCanAny()?' <span class="badge">+</span>':''}${k==='perks'&&perkUsed()<perkSlots()&&S.perks.some(p=>!p.on&&p.t!=='S')?' <span class="badge">!</span>':''}</button>`).join('')}</div>`}
function renderStats(){if(!S)return;const e=$('stats');
 const b=(v,low)=>`<span class="bar${v<low?' low':''}"><i style="width:${v}%"></i></span>`;
 e.innerHTML=`<span class="stat"><b id="dnow" class="num">${fullDate()}</b> · ${Math.floor(age())} лет</span>
 <span class="stat">Деньги <b class="${S.money<0?'red':''}">${kr(S.money)}</b> ${(()=>{const d=netWeek();return `<span class="small ${d<0?'red':'mute'}">(${d>=0?'+':''}${kr(d)}/нед)</span>`})()}</span>
 <span class="stat" title="Предел растёт с навыками. Выше 60 тает быстрее, но пишешь быстрее и лучше; выше 100 растёт шанс поднять тир.">Вдохн. ${b(S.insp/inspCap()*100,30*100/inspCap())} <b>${inspFmt(S.insp)}</b><span class="small mute">/${inspFmt(inspCap())}</span>${burnSt()?` <span class="red small" title="Опыт ×${burnMul()}, шанс слечь. Подними вдохновение выше 10.">${burnSt()===2?'выгорание':'хандра'}</span>`:S.insp<10&&S.lowW?` <span class="red small">без вдохновения ${S.lowW} нед.</span>`:''}</span>
 <span class="stat">Известность <b>${S.fame.toFixed(0)}</b></span>
 <span class="stat" title="Уровень автора: очки умений за каждый уровень"><button class="mini" data-act="tab" data-v="tree">Ур. ${alv()}${tPts()>0?` · <b class="red">${tPts()} оч.</b>`:''}</button></span>
 <span class="stat mute">${STAGES[S.stage]}</span>
 <span class="speed"><button class="mini" data-act="author" title="Все текущие модификаторы автора">Автор</button><button class="mini ${S.help?'on':''}" data-act="help" title="Показать или спрятать пояснения">?</button>${['⏸','▶','▶▶','▶▶▶','⏩'].map((l,i)=>`<button class="mini ${S.spd===i?'on':''}" data-act="spd" data-v="${i}" title="${i?['','3 c/нед','1,2 c/нед','0,4 c/нед','0,1 c/нед (тест)'][i]:'пауза'}">${l}</button>`).join('')}</span>`;
 const n=S.mail.filter(m=>m.act).length;
 const cur=sectOf(S.tab)[0];
 $('tabs').innerHTML=SECT.map(([k,l,subs])=>`<button class="${cur===k?'on':''}" data-act="sect" data-v="${k}">${l}${k==='desk'&&n?`<span class="badge">${n}</span>`:''}${k==='author'&&(tPts()>0||skCanAny())?`<span class="badge">${tPts()||'+'}</span>`:''}</button>`).join('');
 $('week').innerHTML=weekLine()}
function weekLine(){const rb=S.read&&BOOKS.find(b=>b.id===S.read.id);const B=S.book;const ef=effFocus();const G=[];
 const cut=t=>esc(t.length>28?t.slice(0,26)+'…':t);
 const pg=(ic,lab,p,on,tail)=>`<span class="pg${on?' on':''}"><span class="ic">${ic}</span>${lab} <span class="bar"><i style="width:${Math.max(0,Math.min(100,p))}%"></i></span> <b>${Math.round(p)}%</b>${tail?' <span class="mute">'+tail+'</span>':''}</span>`;
 if(B){const n=B.cards.length,p=n?B.cards.reduce((a,c)=>a+(c.done?1:c.prog||0),0)/n*100:0;const d=B.cards.filter(c=>c.done).length;
  G.push(pg('✎',`«${cut(B.title)}»`,p,ef==='book',B.phase==='rewrite'?(B.rq&&B.rq.length?'переписка, в очереди '+B.rq.length:'можно сдавать'):`${d}/${n} карт.`+(ef==='book'?' · '+(S.sch.write+habEff().wr)+' ч/нед':'')+(B.paused?' · <span class="red">пауза</span>':'')))}
 for(const m of S.mss)if(m.stat==='edit'){const D=m.ed.ds,dn=D.filter(d=>d.st==='done'||d.st==='gone').length,w=D.find(d=>d.st==='work');G.push(pg('✏',`правки «${cut(m.title)}»`,dn/D.length*100,ef==='book'&&!!w,(w?Math.round(w.hd)+'/'+w.h+' ч · ':'')+'до '+dateStr(m.ed.due)))}
 if(S.test){const C=CLIENTS.find(c=>c.id===S.test.c);G.push(pg('✉','тестовое: '+cut(C.n),S.test.done/C.th*100,ef==='ord',Math.round(S.test.done)+'/'+C.th+' ч'))}
 if(S.order){const O=S.order;G.push(pg('✉',cut(O.n),O.done/O.h*100,ef==='ord',Math.round(O.done)+'/'+O.h+' ч'))}
 if(S.an){const ab=anBook(S.an.id);G.push(pg('🔍','разбор «'+cut(ab.t)+'»',S.an.done/anH(ab)*100,ef==='an',Math.round(S.an.done)+'/'+anH(ab)+' ч'))}
 if(rb)G.push(pg('📖',`«${cut(rb.t)}»`,S.read.done/rb.h*100,true,Math.round(S.read.done)+'/'+rb.h+' ч'+(leis()==='read'&&canRd()?' · +'+LEIS_RD+' ч/нед днём':'')));
 const C=S.edu&&S.edu.cur;if(C){const E=EDU.find(e=>e.id===C.id);G.push(pg('🎓',esc(E.n),(C.wk+(C.paused?0:(S.d||0)/7))/E.wk*100,!C.paused,C.paused?'<span class="red">пауза</span>':C.wk+'/'+E.wk+' нед'))}
 const P=[];if(ef==='rest')P.push('<span class="red">дела нет, отдыхаю</span>');if(!rb)P.push('<span class="mute">ничего не читаю</span>');
 P.push(`<span title="Неделя 168 ч: сон 56, быт 35, работа ${jobH()}${studyH()?', учёба '+studyH():''}${freeH()-(168-56-35-jobH()-studyH())?', вещи/привычки '+(freeH()-(168-56-35-jobH()-studyH())):''}. Остаток ${freeH()} ч свободного: дело ${S.sch.write+S.sch.ord+(S.sch.an||0)}, свободное время ${restH()} (${LEIS[leis()].n.toLowerCase()}). Чтение перед сном (3 ч) идёт из сна.">${LEIS[leis()].n.toLowerCase()} ${restH()} ч/нед</span>`);if(S.idleH>0.5)P.push(`<span class="red">простой ${Math.round(S.idleH)} ч</span>`);
 return (G.length?`<div class="pgs">${G.join('')}</div>`:'')+`<div>${P.join(' · ')}</div>`}
