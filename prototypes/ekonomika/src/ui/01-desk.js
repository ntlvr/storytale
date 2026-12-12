function cardHTML(c,i,opts={}){const p=Math.round(ptsSum(c));const B=S.book;const cur=opts.cur;
 let extra='';if(opts.rw){const o=rewriteOdds(c);extra=`<div class="small">${c.rw?{up:'<span class="okc">переписано: лучше</span>',down:'<span class="red">переписано: хуже</span>',same:'переписано: без изменений'}[c.rw]:(B&&B.rq.includes(i)?'в очереди на переписку':`<button class="mini" data-act="rw" data-v="${i}">Переписать 10 ч</button> <span class="mute">↑${o.up}% ↓${o.down}%</span>`)}</div>`}
 const up=opts.up?`<button class="mini" data-act="up" data-v="${i}" title="Сделать следующей">↑</button>`:'';
 return `<div class="card r${c.tier}${cur?' cur':''}${c.done?' done':''}"><div class="nm"${c.txt?` title="${esc(c.txt)}"`:''}>${esc(c.name)}</div>
 <div class="small"><span class="rt">${RAR[c.tier][0]}</span> · ${SKS[c.skill]} ${skI(c.skill)} ${up}</div>
 <div class="small mute">очки ${p}/${cap(c.tier)} · ${c.done?'готово':Math.round(c.prog*100)+'%'} · ${esc(c.src)}</div>
 <div class="pb"><i style="width:${Math.min(100,p/cap(c.tier)*100)}%"></i></div>${extra}</div>`}

function acCard(c,opt={}){const k=S.acKnown[c.id];const act=k&&k.act?(c.act?'акт '+['I','II','III'][c.act-1]:'любой акт'):'акт ?';
 const gs=k?Object.keys(k.g).map(g=>`<span class="${k.g[g]?'okc':'red'}">${k.g[g]?'✓':'✗'} ${esc(g)}</span>`).join(' '):'';
 return `<div class="card" style="--c:${opt.m!=null?(opt.m>1?'var(--ok)':opt.m<1?'var(--red)':'var(--sep)'):'var(--sep)'}"><div class="nm">${esc(c.n)}</div><div class="small mute">${c.tags.map(esc).join(' · ')}</div><div class="small">${esc(c.d)}</div><div class="small okc">${acEffTxt(c.e)}${opt.m!=null&&opt.m!==1?` <b class="${opt.m>1?'okc':'red'}">${fmtX(opt.m)}</b>`:''}</div><div class="small mute">${act}${gs?' · '+gs:''}</div>${opt.btn||''}</div>`}
function acSlots(B){const L=bookAC(B);const cb=bookCombos(B);
 let h=`<h3>Карточки автора</h3><div class="cards">${[0,1,2].map(i=>{const a=L[i],lk=slotLocked(B,i);
  return `<div class="card" style="--c:var(--red)"><div class="small mute">Акт ${['I','II','III'][i]}${lk?' · начат, менять нельзя':''}</div>${a?`<div class="nm">${esc(a.c.n)}</div><div class="small mute">${a.c.tags.map(esc).join(' · ')}</div><div class="small okc">${acEffTxt(a.c.e)}</div>`:'<div class="mute small">пусто</div>'}${lk?'':`<button class="mini" data-act="acslot" data-v="${i}">${a?'Сменить':'Выбрать'}</button>${a?` <button class="mini" data-act="acclear" data-v="${i}">Убрать</button>`:''}`}</div>`}).join('')}</div>`;
 if(cb.length)h+=`<p class="small">Комбо: ${cb.map(c=>S.combos[c.id]?`<b class="okc">«${esc(c.n)}»</b> <span class="mute">(${acEffTxt(c.e)})</span>`:'<b>???</b> <span class="mute">(неизвестное сочетание, откроется после сдачи)</span>').join(' · ')}</p>`;
 h+=`<p class="note">Одна карточка на акт. Эффект действует на карточки книги своего акта (очки, скорость, шанс тира) и на оценку (критики, читатели). Скрыто: в каком акте и в каком жанре карточка работает лучше (×1,3 в своём акте, ×0,6 не в своём, ×0,5 чужой жанр). Узнаешь после сдачи книги. Сочетание тегов трёх карточек может дать комбо (не больше 2 на книгу).</p>`;return h}
function perksTab(){const hs=headSt();const nx=HEAD.find(x=>x[0]>readN());const L=S.perks.slice().sort((a,b)=>TIERS.indexOf(b.t)-TIERS.indexOf(a.t));
 const row=p=>`<div class="card" style="--c:${p.t==='S'?'var(--red)':p.t==='A'||p.t==='B'?'var(--ok)':'var(--sep)'};${p.on?'':'opacity:.6'}"><div class="nm">${p.t} · ${esc(p.n)}</div><div class="small">${esc(perkTxt(p))}</div><div class="small mute">${esc(p.src||'')}${PERKS[p.id]&&PERKS[p.id].b?' · билд: '+PERKS[p.id].b:''}</div>${p.lock?'<div class="small red">не снимается</div>':`<div class="row"><button class="mini" data-act="ptog" data-v="${p.id}" ${!p.on&&perkUsed()>=perkSlots()?'disabled':''}>${p.on?'Выключить':'Включить'}</button><button class="mini" data-act="pdrop" data-v="${p.id}">Выбросить</button></div>`}</div>`;
 return `<h1>Перки и голова</h1><div class="grid"><div><div class="panel"><h2>Голова автора</h2><p><b>${esc(hs[1][0].toUpperCase()+hs[1].slice(1))}</b> · прочитано книг ${readN()}</p><p class="small">Активных слотов: <b>${perkUsed()}/${perkSlots()}</b>${nx?` · следующая стадия «${nx[1]}» на ${nx[0]} книгах (+1 слот)`:' · дальше расти некуда'}</p>
 <p class="note">Голова растёт от прочитанного, и в неё помещается больше приёмов. Перки S слотов не занимают.</p></div>
 <div class="panel"><h2>Тиры</h2><p class="small"><b>D, C</b>: ремесло из прочитанных книг: карточки навыка +25% (D) или +40% (C) скорости, у каждой книги своё правило.<br><b>B, A</b>: сильные приёмы, приходят за поступки (как играешь, а не случай). Меняют правила, у многих есть минус.<br><b>S</b>: прилипают сами за устойчивый стиль игры. С плюсом и минусом, отказаться нельзя.</p>
 <p class="small mute">Пока не открыто из S: ${Object.keys(PERKS).filter(id=>PERKS[id].t==='S'&&!perkGet(id)).length} шт. Условия держатся в секрете.</p><p class="small mute">Предложения приходят в почту по одному${(S.pq||[]).length?`, в очереди ещё ${S.pq.length}`:''}. От отказанного перка 2 года тишина${S.pdecl&&Object.keys(S.pdecl).filter(id=>perkDeclined(id)).length?`: сейчас ${Object.keys(S.pdecl).filter(id=>perkDeclined(id)).map(id=>PERKS[id]?PERKS[id].n:id).join(', ')}`:''}.</p></div></div>
 <div><div class="panel"><h2>Мои перки <span class="mute small">${S.perks.length}</span></h2>${L.length?`<div class="cards">${L.map(row).join('')}</div>`:'<p class="mute small">Пока пусто. Читай книги и живи жизнь: перки придут в почту.</p>'}</div></div></div>`}
function acTab(){const own=S.acards.map(id=>ACM[id]).filter(Boolean);const nCb=Object.keys(S.combos).length;
 let h=`<h1>Карточки автора</h1><div class="panel"><h2>Коллекция <span class="mute small">${own.length}/${AC.cards.length}</span></h2><p class="small mute">Новые карточки дают рост навыков (уровни 2, 4, 6), прочитанные книги и случаи из жизни. «Акт ?» и жанры раскрываются, когда сдашь книгу с этой карточкой.</p><div class="cards">${own.map(c=>acCard(c)).join('')}</div></div>`;
 h+=`<div class="panel"><h2>Журнал комбо <span class="mute small">${nCb}/${AC.combos.length}</span></h2>`;
 for(const g of ['',...GL]){const L=AC.combos.filter(c=>c.g===g);if(!L.length)continue;
  h+=`<h3>${g?esc(g):'Универсальные'} <span class="mute small">${L.filter(c=>S.combos[c.id]).length}/${L.length}</span></h3>`+L.map(c=>S.combos[c.id]?`<p class="small"><b class="okc">«${esc(c.n)}»</b>: ${esc(c.d)} <span class="mute">(${c.tags.map(esc).join(' + ')}; ${acEffTxt(c.e)})</span></p>`:`<p class="small mute">??? · ${c.tags[0]===undefined?'':esc(c.tags[0])} + ещё ${c.tags.length-1}</p>`).join('')}
 return h+'</div>'}
function bookPanel(){const B=S.book;if(!B)return `<div class="panel"><h2>Книга в работе</h2><p class="mute">Сейчас ничего не пишется. Возьми идею из папки ниже.</p></div>`;
 const done=B.cards.filter(c=>c.done).length;const cur=B.cards.findIndex(c=>!c.done);
 const tot=B.cards.reduce((a,c)=>a+(c.done?0:(1-c.prog)*cardHours(c)),0);
 const wh=B.paused?0:(S.sch.write+habEff().wr)*strMult()*inspMult();
 const ev=evalBook(B,true);
 let h=`<div class="panel"><h2>${esc(B.title)}${B.paused?' <span class="red small">· на паузе</span>':''}</h2><p class="small mute">${esc(B.g)} · идея ${rtag(B.rar)} · карточек ${B.cards.length} · готово ${done}/${B.cards.length}</p>
 <details class="syn"><summary class="small">Синопсис</summary><p class="small">${B.syn.map(esc).join(' ')}</p></details>`;
 if(B.phase==='work'){h+=`<p class="small">Осталось примерно <b class="num">${Math.round(tot)} ч</b> · пишешь ${wh.toFixed(0)} ч/нед${strMult()<1?' <span class="red">(устал, ×0,6)</span>':''} <span class="${inspMult()<1?'red':'okc'}">(вдохновение: скорость ${fmtX(inspMult())}, очки ${fmtX(inspQ())})</span> · бумага и чернила ${kr(inkCost()*(S.sch.write+habEff().wr))}/нед${S.money<=0?' <span class="red">(денег нет, книга стоит)</span>':''} → <b>${wh>0?Math.ceil(tot/wh)+' нед.':'никогда (0 часов на письмо)'}</b></p>`}
 else h+=`<p class="small"><b>Все карточки заполнены.</b> Можно переписать каждую по разу (шанс виден на карточке) или закончить книгу. ${B.rq.length?`В очереди ${B.rq.length} (по 10 ч).`:''}</p>`;
 h+=`<p class="small mute">Если сдать сейчас: ${rtag(ev.r)} · критики ${ev.lit} · читатели ${ev.read} · попадание в жанр ${ev.match}%${ev.seam?` · <span class="red">шов −${ev.seam}</span>`:''}</p>`;
 if(B.phase==='work'){const d=dilV();h+=`<div class="ctl" style="flex-wrap:wrap"><span class="lab"><b>Усердие:</b> ${dilName(d)} <span class="num">${d}</span><br><span class="small mute">время ${fmtX(dilT(d))} · очки ${fmtX(dilQ(d))} · потолок карточки ${fmtX(dilCap(d))}${dilUp(d)?' · шанс тира +'+dilUp(d).toFixed(0)+'%':''}${dilDown(d)?' · <span class="red">риск уронить тир '+dilDown(d).toFixed(0)+'%</span>':''}</span></span>
 <input type="range" id="dil" min="0" max="${dilMax()}" step="5" value="${d}" style="width:180px;accent-color:var(--red)"></div>
 <p class="note">Ползунок на всю книгу. Менять можно, но резкая смена посреди книги оставляет шов: критики заметят, что куски писались по-разному.</p>`}
 h+=acSlots(B);
 const op=S.cardsOpen||B.phase==='rewrite';
 h+=`<details class="bkc" data-k="cardsOpen" ${op?'open':''}><summary><span class="small">Карточки книги ${done}/${B.cards.length}</span> <span class="strip">${B.cards.map((c,i)=>`<i class="r${c.tier}${c.done?' d':''}${i===cur&&B.phase==='work'?' c':''}" title="${esc(c.name)}: ${RAR[c.tier][0]}" style="--p:${Math.round(c.prog*100)}%"></i>`).join('')}</span></summary><div class="cards">${B.cards.map((c,i)=>cardHTML(c,i,{cur:i===cur&&B.phase==='work',up:B.phase==='work'&&!c.done&&i!==cur,rw:B.phase==='rewrite'})).join('')}</div></details>
 <div class="row" style="margin-top:8px">${B.phase==='rewrite'?`<button class="pri" data-act="finish">Закончить книгу</button>`:''}
 <button data-act="pauseb">${B.paused?'▶ Продолжить работу':'⏸ Приостановить'}</button><button data-act="raw">Сдать сырым</button><span class="small mute">недоделанные карточки −2 тира</span></div>
 <p class="note">Заполнение без риска: карточка набирает очки по навыкам автора (её навык ×6, остальные ×1) до потолка своего тира. Часы на карточку = 30 × множитель навыка (×2 на 1, ×1 на 5, ×0,5 на 10). На навыке 7+ при завершении шанс поднять тир (навык−6)×5%.</p></div>`;
 return h}
function ideasPanel(){const cap=foldCap();const g=genresOpen();
 let h=`<div class="panel"><h2>Папка идей <span class="mute small">${S.ideas.length}/${cap} (от Креативности)</span></h2>
 <div class="row">${g.map(x=>`<button data-act="idea" data-v="${esc(x)}" ${S.insp<ideaCost(x)?'disabled':''}>Новая идея: ${esc(x)} (−${inspCostShow(ideaCost(x)).toLocaleString('ru-RU')} вдохн.)</button>`).join('')}</div>`;
 if(S.lastIdeaG)h+=`<p class="small mute">Идея в том же жанре, что прошлая (${esc(S.lastIdeaG)}), стоит вдвое дороже.</p>`;
 for(const I of S.ideas){h+=`<div class="letter"><b>${esc(I.title)}</b> · ${esc(I.g)} · ${rtag(I.rar)} · ${I.cards.length} карт.<details class="syn"><summary class="small">Синопсис</summary><span class="small">${I.syn.map(esc).join(' ')}</span></details>
  <div class="small mute">${SK.map(k=>SKS[k]+' '+I.cards.filter(c=>c.skill===k).length).join(' · ')} · придумана ${dateStr(I.created)}</div>
  <div class="row" style="margin-top:4px"><button class="mini pri" data-act="take" data-v="${I.id}" ${S.book?'disabled':''}>Взять в работу · бумага и чернила ≈ ${kr(I.cards.reduce((a,c)=>a+30*hMult(sk(c.skill)),0)*inkCost())}</button><button class="mini" data-act="tostory" data-v="${I.id}" ${S.order||S.test?'disabled':''} title="${(()=>{const t=Math.max(...I.cards.map(c=>c.tier));return t>=4?'Лучшая карточка редкая: рассказ уйдёт в престижный журнал, 40–150 кр и +2 известности, если выйдет не хуже Редкой':'Рассказ уйдёт в «Пёстрый журнал», 5–20 кр, если выйдет не хуже Обычной'})()}. Пишется 20 ч как заказ. Принятый рассказ даёт фанатов жанра; 3 принятых рассказа открывают «Журнального автора».">Рассказ в журнал (20 ч)</button><button class="mini" data-act="toss" data-v="${I.id}">Выбросить</button></div></div>`}
 if(!S.ideas.length)h+='<p class="mute small">Пусто. Новая идея = битва (здесь заглушка: синопсис, редкость, 15–20 карточек).</p>';
 return h+'</div>'}
function letterHTML(m){let h=`<div class="letter"><span class="small mute">${dateStr(m.w)}</span><br>${esc(m.text)}<div class="row" style="margin-top:4px">`;
  if(m.kind==='offer'){const E=edOf(m.o.pi);h=h.replace(/<div class="row"[^>]*>$/,'')+(E?`<div class="small mute">Редактор ${esc(E.nm)}: «${esc(E.q)}»</div>`:'')+edListHTML(m.o.eds)+'<div class="row" style="margin-top:4px">';h+=`<button class="mini pri" data-act="acc" data-v="${m.id}">Подписать</button>${m.o.haggled&&!(cabOn('r_phone')&&!m.o.hag2)?'':`<button class="mini" data-act="hag" data-v="${m.id}">Поторговаться</button>`}<button class="mini" data-act="dec" data-v="${m.id}">Отказать</button>`}
  else if(m.kind==='pord'){h+=`<button class="mini pri" data-act="pordacc" data-v="${m.id}" ${S.pord?'disabled title="Сначала сдай текущий заказ"':''}>Взять заказ</button><button class="mini" data-act="pordno" data-v="${m.id}">Отказаться</button>`}
  else if(m.kind==='perk'){h+=`<button class="mini pri" data-act="pacc" data-v="${m.id}">Принять</button><button class="mini" data-act="pdec" data-v="${m.id}">Отказаться</button>`}
  else if(m.kind==='mentor'){h+=`<button class="mini pri" data-act="mentor" data-v="${m.id}" ${S.money<5*em()?'disabled':''}>Угостить (${kr(5*em())})</button><button class="mini" data-act="dec" data-v="${m.id}">Не сегодня</button>`}
  else if(m.kind==='column'){h+=`<button class="mini pri" data-act="col" data-v="${m.id}">Взять колонку</button><button class="mini" data-act="dec" data-v="${m.id}">Отказать</button>`}
  else h+=`<button class="mini" data-act="dec" data-v="${m.id}">Прочитано</button>`;
  return h+'</div></div>'}
function mailPanel(){const L=S.mail.slice().reverse();const act=L.filter(m=>m.kind!=='info'),inf=L.filter(m=>m.kind==='info');
 let h=`<div class="panel"><h2>Почта${act.length?` <span class="badge">${act.length}</span>`:''}</h2>`;
 if(!L.length)h+='<p class="mute small">Писем нет.</p>';
 h+=act.map(letterHTML).join('');
 if(inf.length)h+=`<details class="inf" data-k="infOpen" ${S.infOpen?'open':''}><summary class="small">Уведомления: ${inf.length}</summary>${inf.map(letterHTML).join('')}<button class="mini" data-act="readall">Прочитать все</button></details>`;
 return h+'</div>'}
function focusRow(){const ef=effFocus();const b=(k,l,dis)=>`<button class="mini ${ef===k?'on':''}" data-act="focus" data-v="${k}" ${dis?'disabled':''}>${l}</button>`;
 return `<div class="row focus"><span class="small"><b>Сейчас:</b></span>${b('book',edWork()?'Книга и правки':'Книга',(!S.book||S.book.paused)&&!edWork())}${b('ord',S.test?'Тестовое':'Заказ',!hasOrd())}${b('an','Разбор книги',!S.an)}${b('rest','Отдых')}<span class="small mute">${ef==='rest'?'все свободные часы на отдых':(S.sch.write+S.sch.ord+(S.sch.an||0))+' ч в неделю'}</span></div>`}
function leisRow(){const k=leis();const b=x=>`<button class="mini ${k===x?'on':''}" data-act="leis" data-v="${x}" title="${LEIS[x].d}">${LEIS[x].n}</button>`;
 const ex=k==='read'?` · книги ${Math.round(S.lrd||0)}/${LEIS_RD} ч${canRd()?'':' (книги нет — читаешь газеты)'}`:k==='watch'?` · записная книжка +${noteBonus().toFixed(1)} к идее`:'';
 return `<div class="row focus"><span class="small"><b>Свободное время ${restH()} ч/нед:</b></span>${Object.keys(LEIS).map(b).join('')}<span class="small mute">${LEIS[k].d}${ex}</span></div>`}
function deskTab(){return `${focusRow()}${leisRow()}<div class="grid desk"><div>${bookPanel()}${ideasPanel()}</div><div>${mailPanel()}</div></div>`}
function quickLife(){const f=freeH();return `<div class="panel"><h2>Неделя</h2>
 <p class="small">Вдохновение ${S.dInsp!=null?(S.dInsp>=0?'+':'')+S.dInsp.toFixed(1)+'/нед':''} · письмо −0,4 за час, чтение +0,8 за час (выше 70 вдвое меньше)</p>
 <p class="small">Свободно <b>${f} ч</b>: письмо ${S.sch.write}${habEff().wr?'+'+habEff().wr:''} · заказы ${S.sch.ord} · чтение ${S.sch.read} · отдых ${restH()}</p>
 <p class="small">Работа: ${S.job.on?esc(PROF[S.job.p].t[S.job.lvl])+(S.job.part?' (полставки)':'')+', '+jobH()+' ч, '+kr(salary()):'не работаешь'} · траты ${kr(weekCost())}/нед <span class="mute">(жильё, еда, налоги и мелочи 1 кр + 15% зарплаты)</span></p>
 <p class="small">Читаю: ${S.read?esc(BOOKS.find(b=>b.id===S.read.id).t)+' '+Math.round(S.read.done)+'/'+BOOKS.find(b=>b.id===S.read.id).h+' ч':'<span class="red">ничего</span>'}</p>
 <p class="small">Заказ: ${S.test?'тестовое, ':''}${S.order?esc(S.order.n)+' '+Math.round(S.order.done)+'/'+S.order.h+' ч':'нет'}${S.column?' · колонка':''}</p>
 ${S.idleH>0.5?`<p class="small red">Простаивает ${Math.round(S.idleH)} ч в неделю (нет книги или заказа). Эти часы уходят в отдых.</p>`:''}
 <button class="mini" data-act="tab" data-v="life">Распорядок →</button> <button class="mini" data-act="tab" data-v="job">Работа →</button></div>`}
