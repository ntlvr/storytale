function ctl(lab,key,max){return `<div class="ctl"><span class="lab">${lab}</span><button class="mini" data-act="sch" data-k="${key}" data-v="-5">−5</button><button class="mini" data-act="sch" data-k="${key}" data-v="-1">−1</button><b class="v num">${S.sch[key]}</b><button class="mini" data-act="sch" data-k="${key}" data-v="1">+1</button><button class="mini" data-act="sch" data-k="${key}" data-v="5">+5</button></div>`}
function lifeTab(){const P=PROF[S.job.p];const f=freeH();const e=eqEff(),hb=habEff();
 return `<h1>Распорядок и быт</h1><div class="grid"><div>
 <div class="panel"><h2>Часы недели</h2><p class="small mute">168 ч − сон 56 − быт 35 − работа ${jobH()}${studyH()?' − учёба '+studyH():''}${e.hr?' + кружка '+e.hr:''}${hb.free?' '+hb.free+' прогулка':''} = <b>${f} ч свободно</b></p>
 ${focusRow()}
 <p class="small">Дело: <b>${S.sch.write+S.sch.ord+(S.sch.an||0)} ч</b>${S.column?' (из них колонка 5)':''} · отдых <b>${restH()} ч</b> (+0,8 Силы/ч) · чтение перед сном ${S.sch.read} ч</p>
 <p class="note">Часы больше не распределяются вручную: всё свободное время, кроме отдыха (половина, не меньше 10 ч), уходит на текущее дело. Книга из лавки читается перед сном (3 ч из сна) и отнимает у дела 1 ч. Если дела нет, часы уходят в отдых.</p>
 <p class="note">Силы ниже 30: работа над карточками ×0,6. Ноль: болезнь на 2–4 недели. Вдохновение тратится на идеи и тает за письмом (−0,4 за час), скорость письма = 0,25 + 1,05·√(вдохн./100): на нуле ×0,25, на 25 ×0,78, на 50 ×0,99, на 100 ×1,3. Очки карточек: от ×0,8 до ×1,1. Бумага и чернила: ${kr(inkCost())} за час письма.</p>
 <h3>Привычки</h3>${HAB.map(h=>`<label class="ctl"><input type="checkbox" data-act="hab" data-v="${h.id}" ${S.hab.includes(h.id)?'checked':''}> <span class="lab">${h.n} <span class="mute small">${h.d}</span></span></label>`).join('')}</div>
 <div class="panel"><h2>Быт</h2>
 <p class="small">Жильё: ${HOUSE.map((x,i)=>`<button class="mini ${S.house===i?'on':''}" data-act="house" data-v="${i}" ${i===2&&S.stage<4&&S.house!==2?'disabled':''}>${x.n} ${x.buy?kr(x.buy*em())+' + ':''}${kr(x.rent*em())}/нед</button>`).join(' ')}</p>
 <p class="small">Еда: ${FOOD.map((x,i)=>`<button class="mini ${S.food===i?'on':''}" data-act="food" data-v="${i}">${x.n} ${kr(x.c*em())}</button>`).join(' ')}</p>
 <p class="small mute">Жильё и еда меняют восстановление Сил. Свой дом открывается на ступени «Профессионал».</p></div>
 </div><div>
${eduPanel()}
 </div></div>`}
function jobTab(){const P=PROF[S.job.p];
 return `<h1>Работа</h1><div class="grid"><div>
 <div class="panel"><h2>Работа</h2>
 ${S.job.on&&S.job.p!=='odd'?`<p><b>${esc(P.t[S.job.lvl])}</b> (${esc(P.n)}), уровень ${S.job.lvl+1}/${P.t.length} · ${kr(salary())}/нед · ${jobH()} ч</p>
 <p class="small">Опыт в профессии: <b>${Math.round(S.job.prog)}</b>${promoTop()?` · попросить повышение можно с ${promoMin()} (шанс 15%), к ${jobNeed()} шанс 85%`:' · выше расти некуда'}</p>
 ${promoTop()?`<div class="row"><button class="mini pri" data-act="promo" ${promoOk()?'':'disabled'}>Запросить повышение${promoOk()?` (${promoChance()}%)`:''}</button>${S.job.cd>S.w?`<span class="small mute">после отказа можно снова с ${dateStr(S.job.cd)}</span>`:''}</div>`:''}
 <p class="small mute">Бонус профессии: ${esc(P.perk)}</p>
 <div class="row"><button class="mini ${S.job.effort?'on':''}" data-act="effort">Стараться (+5 ч, опыт в 1,5 раза быстрее)</button><button class="mini ${S.job.part?'on':''}" data-act="part">Полставки</button><button class="mini" data-act="quit">Уволиться</button></div>`
 :`<p>Не работаешь${S.house===3?', живёшь в ночлежке':''}.</p>${S.search?`<p class="small">Ищешь работу: <b>${esc(PROF[S.search.p].n)}</b>, ответ через ${S.search.left} нед. (шанс ${searchChance(S.search.p)}%)</p>`:`<p class="small">Поиск работы 1–4 недели, шанс зависит от навыка профессии. Пока ищешь, можно перебиваться подёнщиной.</p>`}
 ${S.search?'':`${(()=>{const row=k=>{const P=PROF[k];return `<tr><td><b>${P.n}</b><br><span class="small mute">${P.t.join(' → ')}</span></td><td class="small">${P.h} ч · ${kr(P.sal[0]*em())}…${kr(P.sal[P.sal.length-1]*em())}${P.uni?' · <b>после университета</b>':''}<br><span class="mute">${esc(P.perk)}</span></td><td>${careerOpen(k)?`<button class="mini" data-act="seek" data-v="${k}">Искать (${searchChance(k)}%)</button>`:`<span class="small mute">${PROF[k].uni&&!eduDone('univ')?'нужен диплом':'с '+PROF[k].y+' г.'}</span>`}</td></tr>`};const a=CAREERS.filter(k=>!PROF[k].uni),b=CAREERS.filter(k=>PROF[k].uni);return `<div class="scroll"><table class="tbl">${a.map(row).join('')}</table></div>`+(eduDone('univ')?`<h3>После университета</h3><div class="scroll"><table class="tbl">${b.map(row).join('')}</table></div>`:`<details><summary class="small">После университета (нужен диплом): ${b.map(k=>PROF[k].n).join(', ')}</summary><div class="scroll"><table class="tbl">${b.map(row).join('')}</table></div></details>`)})()}`}`}
 ${!S.job.on||S.job.p==='odd'?`<div class="row" style="margin-top:6px">${S.job.p==='odd'&&S.job.on?`<span class="small">Сейчас: подёнщина, ${kr(salary())}/нед, ${jobH()} ч.</span><button class="mini" data-act="quit">Бросить подёнщину</button>`:`<button class="mini" data-act="hire" data-v="odd">Подёнщина: ${kr(PROF.odd.sal[0]*em())}/нед, ${PROF.odd.h} ч, −3 Силы, −2 Вдохн.</button>`}</div>`:''}
 </div>
 </div><div>
 <div class="panel"><h2>Карьера писателя</h2><table class="tbl">${[1,2,3,4,5].map(i=>`<tr><td>${i<=S.stage?'✓':''}</td><td><b>${STAGES[i]}</b></td><td class="small">${['','старт','3 принятых рассказа ('+S.stories+'/3)','первая изданная книга','письмо 26 недель подряд даёт больше зарплаты ('+kr(S.wInc.reduce((a,b)=>a+b,0))+' / '+kr((S.job.p?PROF[S.job.p].sal[Math.min(S.job.lvl,PROF[S.job.p].sal.length-1)]:18)*em()*26)+')','премия или тираж 100 тыс.'][i]}</td></tr>`).join('')}</table></div>
 </div></div>`}
function cliPanel(){let h='<div class="panel"><h2>Заказчики</h2><p class="small mute">Чтобы брать заказы, сначала надо пройти тестовое. Оно идёт из часов «Заказы», вместо заказа. Провалил — следующая попытка через 13 недель.</p><div class="scroll"><table class="tbl">';
 for(const C of CLIENTS){const st=S.cli[C.id];const lv=ordLv(C.sk);let act;
  if(!C.ok(S))act='<span class="small mute">ещё не время</span>';
  else if(st&&st.st==='ok')act='<span class="okc small">работаем ✓</span>';
  else if(S.test&&S.test.c===C.id)act=`<span class="small">тестовое ${Math.round(S.test.done)}/${C.th} ч</span>`;
  else if(st&&st.st==='fail'&&S.w<st.cd)act=`<span class="small red">отказ, снова с ${dateStr(st.cd)}</span>`;
  else if(lv<C.req)act=`<span class="small red">не позовут: ${C.sk.map(k=>SKS[k]).join('/')} ${C.req}+ (у тебя ${lv})</span>`;
  else act=`<button class="mini pri" data-act="test" data-v="${C.id}" ${S.test||S.order||S.money<C.fee*em()?'disabled':''}>Тестовое: ${C.th} ч${C.fee?', '+kr(C.fee*em()):''}, шанс ~${testChance(C)}%</button>`;
  h+=`<tr><td><b>${esc(C.n)}</b><br><span class="small mute">${esc(C.d)} Ждут ${RAR[C.pass][0].toLowerCase()}+.</span></td><td>${act}</td></tr>`}
 return h+'</table></div></div>'}
function ordTab(){let h=`<h1>Доска заказов</h1><p class="mute small">Обновляется раз в 4 недели. На доске только заказчики, которые тебя уже взяли. Заказ идёт из часов «Заказы».</p><div class="grid"><div>${cliPanel()}<div class="panel"><h2>На доске</h2>`;
 if(!S.board.length)h+=`<p class="mute">${CLIENTS.some(c=>cliOk(c.id))?'Пусто до следующего обновления.':'Доска закрыта: тебя пока никто не знает. Пройди тестовое хотя бы у «Районного листка».'}</p>`;
 for(const o of S.board){const sc=o.sk.reduce((a,k)=>a+sk(k),0)/o.sk.length*8+12;h+=`<div class="letter"><b>${esc(o.n)}</b>${o.jr?' · '+esc(o.g):''}<br><span class="small">${o.h} ч · ${o.sk.map(k=>SKS[k]).join(', ')} · ${kr(o.pay[0]*em())}–${kr(o.pay[1]*em())}${o.jr?' · журналу нужно '+RAR[o.jr][0].toLowerCase()+'+':''}</span><br><span class="small mute">ожидаемо около ${RAR[rarIdx(sc)][0].toLowerCase()}</span>
  <div class="row">${ordLv(o.sk)>=(o.req||1)?`<button class="mini pri" data-act="takeord" data-v="${o.id}" ${S.order?'disabled':''}>Взять</button>`:`<span class="small red">Не возьмут: нужно ${o.sk.map(k=>SKS[k]).join('/')} ${o.req}+ (у тебя ${ordLv(o.sk)})</span>`}</div></div>`}
 h+=`</div></div><div><div class="panel"><h2>В работе</h2>${S.test?`<p>Тестовое для ${esc(CLIENTS.find(c=>c.id===S.test.c).n)}: ${Math.round(S.test.done)}/${CLIENTS.find(c=>c.id===S.test.c).th} ч</p><button class="mini" data-act="droptest">Бросить</button>`:''}${S.order?`<p><b>${esc(S.order.n)}</b> ${Math.round(S.order.done)}/${S.order.h} ч</p><p class="small">При ${S.sch.ord} ч/нед ≈ ${S.sch.ord?Math.ceil((S.order.h-S.order.done)/Math.max(1,S.sch.ord-(S.column?5:0))):'∞'} нед.</p><button class="mini" data-act="dropord">Бросить</button>`:(S.test?'':'<p class="mute">Нет заказа.</p>')}
 ${hasOrd()&&effFocus()!=='ord'?`<p class="small red">Сейчас занят другим делом: на заказ часы не идут. <button class="mini" data-act="focus" data-v="ord">Взяться за заказ</button></p>`:''}</div>
 <div class="panel"><h2>Колонка</h2>${S.column?`<p>Колонка в «Вечернем курьере»: 5 ч/нед, ${kr((4+(sk('dia')+sk('sty'))/2*.6)*em())}/нед. Срывов подряд: ${S.column.miss}/3.</p><button class="mini" data-act="dropcol">Бросить колонку</button>`:`<p class="mute small">${S.stage>=2&&cliOk('kurier')?'Предложение придёт письмом.':'Нужно 3 принятых рассказа и работа с «Вечерним курьером».'}</p>`}</div>
 <div class="panel small">Принятых рассказов: ${S.stories} · лучший: ${S.bestStory?RAR[S.bestStory][0]:'—'}</div></div></div>`;return h}
