// v77 ДЕРЕВО РЕШЕНИЙ ИСТОРИИ (идея PV: дерево принятых и непринятых решений, карточки = узлы; v76-«плитка» была
//   нечитаемой). Рисуется SVG сверху вниз:
//   • ствол — вертикальная линия слева; на нём по порядку книги узлы-карточки (рамка цвета редкости, связки пунктиром);
//   • перед каждым актом — подпись «АКТ I/II/III»;
//   • развилка — красный ромб на стволе. Выбранная дорога — яркий узел прямо под ромбом (ствол идёт дальше через неё),
//     непринятые — бледные пунктирные узлы-тупики справа, к каждому от ромба идёт своя линия, на конце ✕;
//   • подписи короткие (одна строка ~44 знака), полный текст — по наведению (<title>).
// Вход: F — идея (09b-idea-e2.js): F.cards с ft (такт)/fa (акт)/fb (связка), F.e2path [{t, act, opts, pick, by}].
// Выход: HTML со <svg>. Зовёт окно «Идея готова» (ниже, kind 'battle'). В LÖVE — тот же список узлов и рёбер.
const RCOL=['#7a5230','#8d8d8d','#5b5b5b','#2f8a3a','#2a62c9','#8a3fc0','#c08a00','#c0261e','#d43f9a']; // = .r0…r8 в style.css
function e2FlowHTML(F){if(!F.cards.some(c=>c.fa!=null))return '';
 // 1) раскладываем карточки по актам; связка встаёт в акт соседа слева; карточки без акта (перк героя…) — в «Вне сюжета»
 const acts=[[],[],[]],extra=[];let lastA=0;
 for(const c of F.cards){if(c.fa!=null){lastA=c.fa;acts[c.fa].push(c)}else if(c.fb)acts[lastA].push(c);else extra.push(c)}
 // 2) плоский список шагов ствола: {k:'act'|'card'|'fork'}; развилка встаёт перед первой карточкой своего акта с тактом ≥ такта развилки
 const P=(F.e2path||[]).slice(),seq=[];
 acts.forEach((L,a)=>{if(!L.length&&!P.some(f=>f.act===a))return;seq.push({k:'act',a});
  for(const c of L){while(P.length&&P[0].act<=a&&c.ft!=null&&c.ft>=P[0].t)seq.push({k:'fork',f:P.shift()});seq.push({k:'card',c})}
  while(P.length&&P[0].act<=a)seq.push({k:'fork',f:P.shift()})});
 // 3) координаты: X0 — ствол, узлы ствола шириной NW, тупики справа с XB шириной BW; высота узла NH, шаг GAP
 const X0=22,NX=40,NW=330,XB=400,BW=300,NH=34,GAP=10,BH=30,cut=(t,n)=>t.length>n?t.slice(0,n).replace(/\s\S*$/,'')+'…':t;
 const E=[],N=[];let y=8;const sx=s=>esc(s);
 const box=(x,y0,w,h,col,o)=>`<rect x="${x}" y="${y0}" width="${w}" height="${h}" rx="6" fill="${o.fill||'#fffaf0'}" stroke="${col}" stroke-width="${o.sw||2}"${o.dash?` stroke-dasharray="4 3"`:''}${o.op?` opacity="${o.op}"`:''}/>`;
 let trunkTop=null,trunkBot=y,pend=null;
 const who=f=>f.by==='герой'?'решил герой':'твой выбор',key=t=>String(t).toLowerCase().replace(/[^а-яёa-z]/g,'').slice(0,14);
 const flushPend=()=>{if(!pend)return;const f=pend.f,cyy=pend.y;
  N.push(`<g><title>${who(f)}: ${sx(f.opts[f.pick])}</title>${box(NX,cyy,NW,NH+4,'#b0281c',{fill:'#b0281c14',sw:2.5})}<line x1="${X0}" y1="${cyy+NH/2}" x2="${NX}" y2="${cyy+NH/2}" stroke="#b0281c" stroke-width="2"/>`+
   `<text x="${NX+8}" y="${cyy+15}" class="tn tb">✔ ${sx(cut(f.opts[f.pick],44))}</text><text x="${NX+8}" y="${cyy+30}" class="tk" fill="#b0281c">${who(f)}</text></g>`);
  trunkBot=cyy+NH/2;y=Math.max(cyy+NH+4+GAP,pend.minY);pend=null};
 for(const st of seq){
  if(pend&&!(st.k==='card'&&key(st.c.name.replace(/^[^:]+: /,''))===key(pend.f.opts[pend.f.pick])))flushPend();
  if(st.k==='act'){y+=st.a?8:0;N.push(`<text x="${X0-14}" y="${y+12}" class="ta">АКТ ${['I','II','III'][st.a]}</text><line x1="${X0+40}" y1="${y+8}" x2="${XB+BW}" y2="${y+8}" stroke="#0002"/>`);y+=22;continue}
  if(st.k==='card'){const c=st.c,ch=pend,col=ch?'#b0281c':RCOL[c.tier]||'#555',title=c.name.replace(/^[^:]+: /,''),kind=c.name.split(':')[0];
   // ch — карточка совпала с выбранной дорогой: красная рамка, ✔ и «твой выбор / решил герой» перед типом
   N.push(`<g><title>${sx(c.txt||c.name)}</title>${box(NX,y,NW,NH,col,ch?{fill:'#b0281c14',sw:2.5}:{dash:c.fb})}<circle cx="${X0}" cy="${y+NH/2}" r="4" fill="${col}"/><line x1="${X0}" y1="${y+NH/2}" x2="${NX}" y2="${y+NH/2}" stroke="${col}"/>`+
    `<text x="${NX+8}" y="${y+14}" class="tn${ch?' tb':''}">${ch?'✔ ':''}${sx(cut(title,ch?44:46))}</text><text x="${NX+8}" y="${y+28}" class="tk" fill="${col}">${ch?who(ch.f)+' · ':''}${sx(kind)} · ${RAR[c.tier][0]}</text></g>`);
   trunkTop=trunkTop==null?y+NH/2:trunkTop;trunkBot=y+NH/2;y+=NH+GAP;if(ch){y=Math.max(y,ch.minY);pend=null}continue}
  // развилка: ромб на стволе, справа — непринятые тупики, под ромбом — выбранная дорога на стволе
  const f=st.f,dy=y+10;trunkTop=trunkTop==null?dy:trunkTop;
  N.push(`<g><title>Развилка: ${f.opts.length} дороги</title><path d="M${X0} ${dy-9}L${X0+9} ${dy}L${X0} ${dy+9}L${X0-9} ${dy}Z" fill="#b0281c"/><text x="${X0+16}" y="${dy+4}" class="tf" stroke="#f6f0e4" stroke-width="5" paint-order="stroke">развилка: куда свернёт герой?</text></g>`);
  // непринятые: от ромба вправо горизонталь до «шины» x=XB-16, по шине вниз, к каждому тупику короткий отвод.
  //   Первый тупик — на уровне ромба, так линии не пересекают выбранный узел под ромбом.
  const offs=f.opts.map((o,i)=>[o,i]).filter(x=>x[1]!==f.pick);let by=dy-BH/2;const bus=XB-16;
  if(offs.length)E.push(`<path d="M${X0+9} ${dy}H${bus}V${dy+(offs.length-1)*(BH+6)}" fill="none" stroke="#0005" stroke-dasharray="4 3"/>`);
  for(const [o] of offs){const cy=by+BH/2;
   E.push(`<path d="M${bus} ${cy}H${XB}" fill="none" stroke="#0005" stroke-dasharray="4 3"/>`);
   N.push(`<g opacity=".55"><title>Не выбрано: ${sx(o)}</title>${box(XB,by,BW,BH,'#0006',{dash:1,sw:1,fill:'#0000'})}<text x="${XB+8}" y="${by+19}" class="to">✕ ${sx(cut(o,40))}</text></g>`);by+=BH+6}
  // выбранная дорога: если следующая карточка — это то же событие (текст начинается так же), рисуем их одним узлом
  //   (карточка в красной рамке «твой выбор»); иначе — отдельный узел под ромбом (flushPend)
  pend={f,y:dy+22,minY:by+GAP};y=dy+22}
 flushPend();
 if(extra.length){y+=8;N.push(`<text x="${X0-14}" y="${y+12}" class="ta">ВНЕ СЮЖЕТА</text>`);y+=20;
  extra.forEach((c,i)=>{const col=RCOL[c.tier]||'#555',x=NX+(i%2)*(NW/2+4),yy=y+Math.floor(i/2)*(NH+6);N.push(`<g><title>${sx(c.name)}</title>${box(x,yy,NW/2-4,NH,col,{})}<text x="${x+6}" y="${yy+14}" class="tn">${sx(cut(c.name,22))}</text><text x="${x+6}" y="${yy+28}" class="tk" fill="${col}">${RAR[c.tier][0]}</text></g>`)});
  y+=Math.ceil(extra.length/2)*(NH+6)}
 const trunk=trunkTop!=null?`<line x1="${X0}" y1="${trunkTop}" x2="${X0}" y2="${trunkBot}" stroke="#3a2a1c" stroke-width="3"/>`:'';
 return `<div class="flow"><div class="fh">Дерево решений: ствол — история, как её написал движок; ◆ — развилка: яркая дорога выбрана, бледные ✕ — непринятые. Наведи на узел — полный текст.</div><svg width="${XB+BW+10}" height="${y+4}" viewBox="0 0 ${XB+BW+10} ${y+4}" style="max-width:100%;height:auto">${trunk}${E.join('')}${N.join('')}</svg></div>`}
// v76: путь по развилкам e2 (I.e2path из 09b-idea-e2.js e2Note) — цепочка «акт → выбранная дорога».
//   full=1 — в итоге идеи (все шаги), иначе — над текущей развилкой (что уже выбрано).
function e2PathHTML(P,full){if(!P||!P.length)return '';return `<ol class="small" style="margin:4px 0 8px 18px;padding:0">${P.map(x=>`<li>акт ${['I','II','III'][x.act]||'I'} → ${esc(x.text)} <span class="mute">· ${x.by==='герой'?'решил герой':x.auto?'ты, как и герой бы':'ты'}</span></li>`).join('')}</ol>`}
function bookRow(b,mode){const own=S.shelfB.includes(b.id),n=S.readDone[b.id]||0,reading=S.read&&S.read.id===b.id;const part=S.readDone[b.id+'_p'];
 let act='';if(reading)act='<b>читаю</b>';else if(mode==='shop')act=own?`<button class="mini" data-act="readb" data-v="${b.id}">Читать</button>`:`<button class="mini" data-act="buyb" data-v="${b.id}" ${S.money<bkPrice(b)||S.shelfB.length>=shelfCap()?'disabled':''} title="${S.shelfB.length>=shelfCap()?'Полки полны: купи полку в «Быте»':''}">Купить ${kr(bkPrice(b))}</button>`;
 else if(mode==='lib')act=`<button class="mini" data-act="libb" data-v="${b.id}" ${loanN()>=LOAN_MAX?'disabled title="На руках уже '+LOAN_MAX+' библиотечные книги"':''}>Взять бесплатно</button>`;
 else if(mode==='loan'){const ln=loans().find(x=>x.id===b.id);act=`<button class="mini" data-act="readb" data-v="${b.id}">Читать сейчас</button><br><span class="small mute">до ${dateStr(ln.due)}${ln.done?', прочитано '+Math.round(ln.done)+' ч':''}</span>`}
 else act=`<button class="mini" data-act="readb" data-v="${b.id}">${n?'Перечитать':'Читать'}</button>`+(S.an&&S.an.id===b.id?' <b>разбираю</b>':S.anDone[b.id]?' <span class="small okc">разобрана</span>':` <button class="mini" data-act="anb" data-v="${b.id}" ${anOk(b)?'':'disabled'} title="${n?'':'сначала прочитай'}">Разобрать ${anH(b)} ч</button>`);
 return `<tr><td><b>${esc(b.t)}</b><br><span class="small mute">${esc(b.a)}, ${b.y}${b.g?' · '+esc(b.g):''}</span></td><td class="small">${SKS[b.k]} +${Math.round(bkXP(b)*XPK)}, ${SKS[b.k2]} +${Math.round(bkXP(b)*.4*XPK)}${b.pg>=BIG?'<br>+20% опыта на полгода':''}</td><td class="num small">${b.pg} стр<br>${b.h} ч${part?'<br>прочитано '+Math.round(part):''}</td><td class="small">${n?'прочитано'+(n>1?' ×'+n:''):'перк '+Math.round(perkChance(b))+'%'}</td><td>${act}</td></tr>`}
function booksTab(){const R=S.read;const rb=R&&BOOKS.find(b=>b.id===R.id);if(!S.shopB)refreshShop();
 const sortRow=`<div class="row small"><span class="mute">Сортировать:</span>${Object.keys(BK_SORT).map(k=>`<button class="mini ${(S.bkSort||'k')===k?'on':''}" data-act="bksort" data-v="${k}">${BK_SORT[k][0]}</button>`).join('')}</div>`;
 const shop=bkSorted(S.shopB.map(id=>BOOKS.find(b=>b.id===id)).filter(b=>b&&!S.shelfB.includes(b.id)));const nextW=(S.shopW||0)+13;
 const shelf=S.shelfB.map(id=>BOOKS.find(b=>b.id===id));const grp={};for(const b of bkSorted(shelf))(grp[b.k]=grp[b.k]||[]).push(b);
 let h=`<h1>Лавка и библиотека</h1><div class="grid"><div>
 <div class="panel"><h2>Сейчас читаю</h2>${rb?`<p><b>${esc(rb.t)}</b>, ${esc(rb.a)}: ${Math.round(R.done)}/${rb.h} ч${R.lib?` · вернуть в библиотеку до ${dateStr(R.due)}`:''}</p><p class="small">При ${S.sch.read} ч чтения в неделю ≈ ${S.sch.read?Math.ceil((rb.h-R.done)/S.sch.read)+' нед.':'никогда, добавь часы чтения в Распорядке'}</p>`:'<p class="mute">Ничего. Часы чтения дают только вдохновение.</p>'}
 <p class="note">Дочитанная книга даёт опыт главному навыку и половину второму, +10 вдохновения и опыт жанра. Толстые книги (от 400 страниц) ещё полгода ускоряют опыт своего навыка на 20%. С шансом выпадает перк книги: карточки её навыка пишутся быстрее (перки одного навыка складываются до +20%). Перечитывание даёт 40% опыта и без перка.</p></div>
 <div class="panel"><h2>Книжная лавка</h2><p class="small mute">На витрине ${SHOP_N} книг, новый завоз раз в сезон (следующий ${dateStr(nextW)}). Книги дорогие: дешевле взять в библиотеке.</p>${sortRow}<div class="scroll"><table class="tbl"><tr><th>Книга</th><th>Даёт</th><th>Объём</th><th></th><th></th></tr>${shop.map(b=>bookRow(b,'shop')).join('')||'<tr><td class="mute">Витрина пуста до завоза</td></tr>'}</table></div></div></div>
 <div><div class="panel"><h2>Библиотека</h2><p class="small mute">Бесплатно, но выбор на месяц и вернуть через 10 недель: не успел дочитать — прогресс пропал.</p>${loans().length?`<h3>Взял, лежат в стопке <span class="small mute">${loanN()}/${LOAN_MAX} на руках</span></h3><p class="small mute">Начну по очереди, когда дочитаю текущую. Прогресс отложенной библиотечной книги сохраняется до срока возврата.</p><table class="tbl">${loans().map(x=>bookRow(BOOKS.find(b=>b.id===x.id),'loan')).join('')}</table><h3>На полках</h3>`:''}<div class="scroll"><table class="tbl">${S.libB.map(id=>BOOKS.find(b=>b.id===id)).map(b=>bookRow(b,'lib')).join('')||'<tr><td class="mute">Всё уже прочитано</td></tr>'}</table></div></div>
 <div class="panel"><h2>Мой книжный шкаф <span class="small mute">${S.shelfB.length}</span></h2>${S.books.length?`<details data-k="shelfG_own" ${S.shelfG_own?'open':''}><summary><b>Мои книги</b> <span class="small mute">${S.books.length} · разобрано ${ownBooks().filter(b=>S.anDone[b.id]).length} · опыта за разбор ×${OWN_K.toString().replace('.',',')}</span></summary><div class="scroll"><table class="tbl">${ownBooks().map(b=>{const x=bkXP(b)*.6*OWN_K;return `<tr><td><b>${esc(b.t)}</b><br><span class="small mute">${esc(b.g)} · ${RAR[b.r][0].toLowerCase()}</span></td><td class="small">${SKS[b.k]} +${Math.round(x*XPK)}, ${SKS[b.k2]} +${Math.round(x*XPK)}</td><td>${S.an&&S.an.id===b.id?'<b>разбираю</b>':S.anDone[b.id]?'<span class="small okc">разобрана</span>':`<button class="mini" data-act="anb" data-v="${b.id}">Разобрать ${anH(b)} ч</button>`}</td></tr>`}).join('')}</table></div></details>`:''}${S.shelfB.length?sortRow+SK.filter(k=>grp[k]).map(k=>`<details data-k="shelfG_${k}" ${S['shelfG_'+k]?'open':''}><summary><b>${SKN[k]}</b> <span class="small mute">${grp[k].length} · прочитано ${grp[k].filter(b=>S.readDone[b.id]).length}</span></summary><div class="scroll"><table class="tbl">${grp[k].map(b=>bookRow(b,'shelf')).join('')}</table></div></details>`).join(''):'<p class="mute small">Купленные книги стоят здесь, их можно перечитать.</p>'}<p class="note">Разбор: прочитанную купленную книгу можно разобрать с карандашом. Идёт вместо текущего дела (часы как на книгу или заказ), один раз на книгу. Даёт по 60% опыта книги обоим её навыкам и опыт жанра. Библиотечную не разберёшь: на полях писать нельзя.</p></div>
 <div class="panel"><h2>Перки</h2><p class="small">Перки из книг теперь приходят в почту, а включаются на вкладке «Перки и голова» (слоты: ${perkUsed()}/${perkSlots()}).</p>
 ${Object.keys(S.buffs).filter(k=>S.buffs[k].until>S.w).map(k=>`<p class="small okc">${SKN[k]}: +20% опыта до ${dateStr(S.buffs[k].until)} («${esc(S.buffs[k].src)}»)</p>`).join('')}</div></div></div>`;return h}
function effTxt(e){const a=[];if(e.sp)a.push(`+${e.sp}% скорость`);if(e.sps)a.push(`+${e.sps.v}% ${SKS[e.sps.k]}`);if(e.gs)a.push(`+${e.gs.v}% ${e.gs.g}`);if(e.ch)a.push(`+${e.ch}% шансы`);if(e.in)a.push(`${e.in>0?'+':''}${e.in} вдохн./нед`);if(e.hr)a.push(`+${e.hr} ч/нед`);if(e.pub)a.push(`${e.pub}% к принятию`);if(e.fold)a.push(`+${e.fold} место в папке`);if(e.food)a.push(`ест ${e.food} кр/нед`);return a.join(', ')}
function skillsTab(){const e=eqEff(),c=cabEff(),hb=habEff();skInit();const f=Math.floor(S.fxp||0);
 let h=`<h1>Навыки и бонусы</h1><div class="grid"><div><div class="panel"><h2>Навыки</h2>
 <p class="small">Свободный опыт: <b class="num${skCanAny()?' red':''}">${f}</b> <span class="mute">· копится за письмо, чтение, заказы, учёбу и работу; уровень автора считается по всему опыту и не падает. Пункт стоит ${SKK}×значение; если навык далеко впереди среднего по остальным, дороже. Потолок ${SKCAP}, ульта жанра поднимает два навыка до ${SKMAX}.</span></p>
 <div class="scroll"><table class="tbl"><tr><th>Навык</th><th>Значение</th><th>Следующий пункт</th><th></th><th>Часы на карточку</th><th>Переписка</th></tr>`;
 for(const k of SK){const s=sk(k),v=S.sv[k],cap=skCap(k),pr=skPrice(k),pn=skPen(k),why=skWhyNot(k);const o=rewriteOdds({skill:k});
  h+=`<tr><td>${S.crown===k?'★ ':''}${SKN[k]}</td><td class="num"><b>${v}</b><span class="mute">/${cap}</span> <span class="bar" style="width:70px"><i style="width:${v/cap*100}%"></i></span></td>
  <td class="small">${v>=cap?'<span class="mute">'+esc(why)+'</span>':`<span class="num">${pr}</span> оп.${pn.k>1.005?` <span class="red" title="Навык на ${pn.gap} впереди среднего по остальным: каждый пункт дороже">×${pn.k.toFixed(2).replace('.',',')} за перекос (+${pn.gap} к среднему)</span>`:''}`}</td>
  <td style="white-space:nowrap"><button class="mini" data-act="skb" data-v="${k}" data-n="1" ${why?'disabled':''}>+1</button> <button class="mini" data-act="skb" data-v="${k}" data-n="10" ${why?'disabled':''}>+10</button></td>
  <td class="num">${(30*hMult(s)).toFixed(0)}</td><td class="small">${o.up?'<span class="okc">↑'+o.up+'%</span>':o.down?'<span class="red">↓'+o.down+'%</span>':'без изменений'}</td></tr>`}
 h+=`</table></div><p class="note">Переписка (решение PV): навык 1–3 хуже 15/10/5%, 4–6 без изменений, 7–10 лучше 5/10/15/20% (+шансы от шмота). Пометка: на 1–6 переписка сейчас даёт только опыт; возможно, на 4–6 стоит дать маленький шанс в обе стороны.</p></div></div>
 <div><div class="panel"><h2>Слои силы автора</h2><table class="tbl">
 <tr><td><b>Навыки</b> (~60%)</td><td class="small">средний ${avgSk().toFixed(1)}: скорость карточек ×${(1/hMult(avgSk())).toFixed(2)}, очки и потолок идей</td></tr>
 <tr><td><b>Шмот</b></td><td class="small">скорость +${e.sp}% (потолок 30), шансы +${e.ch}% (потолок 10), вдохн. ${e.in>=0?'+':''}${e.in}, часы +${e.hr}</td></tr>
 <tr><td><b>Кабинет</b></td><td class="small">вдохн. +${c.in}, папка +${c.fold}</td></tr>
 <tr><td><b>Привычки</b></td><td class="small">письмо +${hb.wr} ч, вдохн. ${hb.in}</td></tr>
 <tr><td><b>Перки</b></td><td class="small">слоты ${perkUsed()}/${perkSlots()} · ${S.perks.length?SK.filter(k=>perkSp(k)).map(k=>SKS[k]+' +'+perkSp(k)+'%').join(', '):'<span class="mute">нет</span>'} (потолок 20% на навык)</td></tr>
 <tr><td><b>Черты автора</b></td><td class="small mute">позже (пассивки)</td></tr>
 <tr><td><b>Связи</b></td><td class="small mute">позже (наставник, муза, друг-критик)</td></tr></table></div>
 <div class="panel"><h2>Опыт жанров</h2><p class="small">${GL.map(g=>`${g}: ${S.gxp[g]}`).join(' · ')}</p><p class="small mute">Опыт жанра чуть поднимает качество новых идей в этом жанре.</p></div>
 <div class="panel"><h2>Игра</h2><label class="small"><input type="checkbox" data-act="ap" ${S.autoPause?'checked':''}> Пауза, когда приходит важное письмо</label><div class="row" style="margin-top:6px"><button class="mini" data-act="reset">Новая игра</button></div></div></div></div>`;return h}
function logTab(){return `<h1>Журнал</h1><div class="row" style="margin-bottom:8px"><button class="mini pri" data-act="runlog">Лог забега для Claude</button><span class="small mute">скопируй и пришли вместе с описанием</span></div><div class="panel log">${S.log.map(l=>`<div class="${l.imp?'':'mute'}"><span class="num small">${dateStr(l.w)}</span> ${l.t}</div>`).join('')}</div>`}
function startScreen(){$('stats').innerHTML='';$('tabs').innerHTML='';
 $('main').innerHTML=`<h1 class="keep">Чернила: экономика</h1><p class="mute">Текстовый прототип глобального уровня по дизайн-доку. Битва заменена заглушкой.</p>
 <div class="panel" style="max-width:640px"><h2>Новый автор</h2><p><input type="text" id="nm" value="Аноним Перьев" maxlength="40"></p>
 <h3>Коронный навык</h3><p class="small mute">Растёт в 2 раза быстрее остальных (опыт ×1,6, остальные ×0,8).</p>${SK.map((k,i)=>`<label class="ctl"><input type="radio" name="cr" value="${k}" ${i===0?'checked':''}> <span class="lab">${SKN[k]}</span></label>`).join('')}
 <h3>Стартовый жанр</h3>${BASEG.map((g,i)=>`<label class="ctl"><input type="radio" name="sg" value="${g}" ${i===0?'checked':''}> <span class="lab">${g} <span class="small mute">спрос в 1930 ≈ ${GEN[g].wave[0]}</span></span></label>`).join('')}
 <div class="row" style="margin-top:10px"><button class="pri" data-act="start">Начать: 1930, 20 лет</button>${load()?'<button data-act="cont">Продолжить сохранение</button>':''}</div></div>`}
function modalHTML(){const m=S.modal;if(!m)return '';if(m.kind==='author')return authorModal();
 if(m.kind==='battle'){const I=m.I;const ch=!m.F&&I.choices[m.step];
  // v74 развилка боя e2 (I.fork из 09b-idea-e2.js e2Build): тот же выбор, что на колесе в битве (e2ui/karta.js forkAsk).
  //   Над вопросом — абзацы синопсиса прошлых актов (I.syn[0..act-1]); в акте I — первая фраза завязки.
  //   Кнопки → A.efork / A.eauto (ui/05-actions.js); после выбора движок перепрогоняет историю и окно рисуется заново.
  const fk=!m.F&&I.fork;
  if(fk){const A=['I','II','III'][fk.act]||'I',prev=I.syn.slice(0,fk.act).filter(Boolean);
   const pth=I.e2path||[]; // сколько всего развилок, заранее не знаем: выбор меняет дальнейшую историю
   // v76: явная «схема» пути — номер развилки, пройденные шаги стрелками, варианты как дороги
   return `<div class="modal"><div class="panel"><h2>Развилка ${pth.length+1} · акт ${A}</h2>${e2PathHTML(pth)}<p class="small">${esc(I.hero)} против: ${esc(I.vil)}.</p>${prev.length?prev.map(p=>`<p class="small mute">${esc(p)}</p>`).join(''):`<p class="small mute">${esc(String(I.syn[0]).split(/(?<=[.!?])\s/)[0])}</p>`}<p><b>Куда свернёт герой?</b> Выбери дорогу, это и есть развилка истории:</p><div style="display:flex;flex-direction:column;gap:6px">${fk.opts.map((o,i)=>`<button data-act="efork" data-v="${i}" style="text-align:left">${['↖','↑','↗'][i]||'→'} ${esc(o)}${i===fk.auto?' <span class="small mute">· так решил бы сам герой</span>':''}</button>`).join('')}</div><p class="small mute" style="margin-top:8px">Выбор меняет историю дальше: другие сцены, другой финал, другая оценка истории.</p><button class="mini" data-act="eauto">Пусть решает герой</button></div></div>`}
  if(ch)return `<div class="modal"><div class="panel"><h2>Битва-заглушка: ${esc(I.g)}</h2><p class="small">Герой: ${esc(I.hero)}. Против: ${esc(I.vil)}.</p><p class="small mute">Акт ${m.step+1}. ${esc(I.syn[m.step])}</p><p>Ключевой такт ${ch.t}: выпали три карточки, возьми одну.</p><div class="cards">${ch.opts.map((c,i)=>`<div style="cursor:pointer" data-act="bpick" data-v="${i}">${cardHTML(c,i)}</div>`).join('')}</div><p class="small mute" style="margin-top:8px">Остальные такты акта дали по одной случайной карточке.</p></div></div>`;
  const F=m.F;return `<div class="modal"><div class="panel"><h2>Идея готова: ${esc(F.title)}</h2><p>${rtag(F.rar)} · ${F.cards.length} карточек</p>${F.e2?`<p class="small mute">Черновик просчитан движком: ${esc(F.hero)} (${esc(F.e2.ha)}) против: ${esc(F.vil)} (${esc(F.e2.va)}). Желание: ${esc(F.e2.want)}. Исход: ${esc(F.e2.end)} · связность ${F.e2.dens}%${F.e2.coins?` · совпадений ${F.e2.coins}`:''}.</p>`:''}${F.e2?e2FlowHTML(F):''}${/* v74: оценка истории идеи против «обычной» и её вклад в оценку книги (09b-idea-e2.js e2Bonus) */''}${F.story&&F.e2exp?`<p class="small">Оценка истории: критики ${F.story.lit} · читатели ${F.story.read} (обычно у тебя выходит ${F.e2exp.lit} / ${F.e2exp.read}). К оценке книги: ${(b=>`критики ${b.lit>=0?'+':''}${b.lit}, читатели ${b.read>=0?'+':''}${b.read}`)(e2Bonus(F))}.</p>`:''}${F.e2?F.syn.filter(Boolean).map(p=>`<p class="small">${esc(p)}</p>`).join(''):`<p class="small">${F.syn.map(esc).join(' ')}</p>`}<div class="cards">${F.cards.map((c,i)=>cardHTML(c,i)).join('')}</div>
  <div class="row" style="margin-top:8px">${S.ideas.length<foldCap()?'<button class="pri" data-act="bkeep">В папку</button>':`<span class="red small">Папка полна (${foldCap()}).</span> ${S.ideas.map(x=>`<button class="mini" data-act="breplace" data-v="${x.id}">Заменить «${esc(x.title)}»</button>`).join('')}`}<button data-act="bdrop">Выбросить</button></div></div></div>`}
 if(m.kind==='acpick'){const B=S.book;const used=(B.ac||[]).filter((x,j)=>x&&j!==m.slot);const L=S.acards.filter(id=>!used.includes(id)).map(id=>ACM[id]);
  return `<div class="modal"><div class="panel"><h2>Карточка автора на акт ${['I','II','III'][m.slot]}</h2><p class="small mute">${esc(B.g)}. Множитель виден, только если ты уже пробовал карточку в этом акте и жанре.</p><div class="cards">${L.map(c=>{const k=S.acKnown[c.id];const known=k&&k.act&&k.g[B.g]!=null;return acCard(c,{m:known?acFit(c.id,m.slot,B.g):null,btn:`<button class="mini" data-act="acput" data-v="${c.id}">Взять</button>`})}).join('')}</div><button class="mini" data-act="mclose">Отмена</button></div></div>`}
 if(m.kind==='log'){const c=S.logCopied;S.logCopied=0;return `<div class="modal"><div class="panel"><h2>Лог забега</h2><p class="small">Нажми «Скопировать» и вставь в чат вместе со своим описанием. Если кнопка не сработала, выдели текст в поле (Ctrl+A) и скопируй руками.</p><textarea id="runlog" readonly style="width:100%;height:46vh;font:12px/1.4 'PT Mono',monospace">${esc(runLogText())}</textarea><div class="row"><button class="mini pri" data-act="copylog">Скопировать</button>${c===1?'<span class="small okc">скопировано ✓</span>':c===-1?'<span class="small red">браузер не дал скопировать, выдели текст руками</span>':''}<button class="mini" data-act="mclose">Закрыть</button></div></div></div>`}
 if(m.kind==='title')return `<div class="modal"><div class="panel"><h2>Название книги</h2><p>${rtag(m.ev.r)} · критики ${m.ev.lit} · читатели ${m.ev.read} · попадание в жанр ${m.ev.match}%</p>${m.ev.sb?`<p class="small mute">Из них история (развилки и бой): критики ${m.ev.sb.lit>=0?'+':''}${m.ev.sb.lit}, читатели ${m.ev.sb.read>=0?'+':''}${m.ev.sb.read}.</p>`:''}<div class="row">${m.titles.map((t,i)=>`<button data-act="title" data-v="${i}">${esc(t)}</button>`).join('')}</div><p class="small mute">С навыком Стиль варианты станут лучше (пока косметика).</p><button class="mini" data-act="mclose">Назад к работе</button></div></div>`;
 if(m.kind==='end'){const best=S.books.slice().sort((a,b)=>b.lit+b.read-a.lit-a.read)[0];const tot=S.books.reduce((a,b)=>a+b.sale.total,0);
  return `<div class="modal"><div class="panel"><h2>Наследие</h2><p>${esc(S.name)}, 70 лет. Книг: <b>${S.books.length}</b>, продано ${tot.toLocaleString('ru-RU')} экз., известность ${S.fame.toFixed(0)}, ступень «${STAGES[S.stage]}».</p>
  ${best?`<p>Лучшая книга: «${esc(best.title)}» ${rtag(best.r)}.</p>`:''}<p class="small">Реального времени: ${(S.realMs/3600000).toFixed(1)} ч. Рассказов принято: ${S.stories}. Заработано письмом: ${kr(S.totalEarnedWrite)}.</p>${lateOn('l_vault')&&S.mss.some(m=>!m.pub)?`<p class="small">Из банковской ячейки посмертно изданы ${S.mss.filter(m=>!m.pub).length} рукописей: в наследии каждая идёт ×3.</p>`:''}${lateOn('l_prize')?`<p class="small">Премию твоего имени вручают до сих пор.</p>`:''}${cabOn('p_turtle')||(S.store||[]).includes('p_turtle')?`<p class="small">Черепаха Гомер пережила хозяина.</p>`:''}
  <div class="row"><button class="pri" data-act="reset">Новая жизнь</button></div></div></div>`}
 return ''}
// v40 (PV): продажи поверх экрана, как отдельный слой — видно цифры недели без похода во вкладку
function salesHTML(){const on=S.books.filter(b=>b.sale&&!b.sale.done);const soon=S.mss.filter(m=>m.stat==='signed'&&m.pub&&m.pub.release>S.w);
 if(!on.length&&!soon.length)return '';const wk=on.reduce((a,b)=>a+(b.sale.wkCp||0),0),roy=on.reduce((a,b)=>a+(b.sale.wkRoy||0),0);
 return `<div class="sh"><span><b>Продажи</b> <span class="small mute">за неделю ${wk.toLocaleString('ru-RU')} экз.${roy?' · +'+kr(roy):''} · известность ×${fameSales().toFixed(1).replace('.',',')}</span></span><button class="mini" data-act="salesmin">${S.salesMin?'▴':'▾'}</button></div>
 <div class="sb">${on.map(b=>{const s=b.sale;const up=s.wk<=4;return `<div class="sr"><b title="${esc(b.title)}">${esc(b.title)}</b><span class="num small">${(s.wkCp||0).toLocaleString('ru-RU')}/нед${up?' ▲':s.tail?' <span class="okc">бэклист</span>':' ▼'}</span><span class="num small mute">всего ${s.total.toLocaleString('ru-RU')}</span><span class="small mute" style="grid-column:1/-1">${esc(b.g)} · ${s.wk} нед. в продаже · роялти ${kr(s.paidRoy)}${s.earned<b.pub.adv?' (аванс не отбит)':''}${s.wkRoy?' · <span class="okc">+'+kr(s.wkRoy)+' за неделю</span>':''}</span></div>`}).join('')}${soon.map(m=>`<div class="sr"><b>${esc(m.title)}</b><span class="small mute" style="grid-column:2/-1">выйдет через ${m.pub.release-S.w} нед.</span></div>`).join('')}</div>`}
function render(){if(!S){startScreen();return}fixSched();document.body.classList.toggle('help',!!S.help);renderStats();
 const ae=document.activeElement;if(ae&&ae.id==='dil'){$('modal').innerHTML=modalHTML();return}
 const T={desk:deskTab,life:lifeTab,job:jobTab,ord:ordTab,pub:pubTab,mkt:mktTab,shelf:shelfTab,shop:shopTab,books:booksTab,acards:acTab,tree:treeTab,perks:perksTab,skills:skillsTab,log:logTab}[S.tab]||deskTab;
 const openD=[...document.querySelectorAll('#main details[open]')].length;
 if(!(openD&&S.tab==='shelf'&&S.spd>0)){$('main').innerHTML=subTabs()+T();if(S.tab==='tree')treeAfter()}
 const sh=salesHTML();const se=$('sales');se.innerHTML=sh;se.style.display=sh?'':'none';se.classList.toggle('min',!!S.salesMin);document.body.classList.toggle('hasSales',!!sh&&!S.salesMin);
 $('modal').innerHTML=modalHTML()}

