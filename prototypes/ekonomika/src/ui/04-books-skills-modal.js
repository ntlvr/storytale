// v78–v79 ДЕРЕВО РЕШЕНИЙ ИСТОРИИ — настоящее node tree по референсу PV (v76-плитка и v77-ствол были «линейкой»).
//   Корень сверху = начало истории (завязка). Каждая развилка — новый уровень: её дороги — братья-узлы на одном уровне,
//   рёбра от родителя веером вниз. Выбранная дорога (красная рамка, ✔) становится родителем следующего уровня,
//   непринятые (✕) — бледные. v79 (PV): под каждой непринятой ещё один уровень вглубь — узел «было бы» (что случилось
//   бы сразу после неё, e2Note/e2Alt в 09b-idea-e2.js, поле alts). Последний узел выбранной ветки — «Финал».
//   v80 (PV: «тут 4 шага, а у нас 15»): сцены больше НЕ свёрнуты — каждая карточка истории отдельным узлом
//   цепочкой по выбранной ветке (подпись «сцена N · такт T»), развилки встают между ними в своём месте.
//   Подписи в 2 строки (~24 знака), полный текст по наведению. Цвета — переменные темы (светлая и тёмная).
//   v81 (PV: «в движке тоже развилки — нашёл или не нашёл улику»): РАЗВИЛКИ СУДЬБЫ — исходы кубика движка (попытка
//   героя, допрос, стычка, финал; F.e2fate из 09b-idea-e2.js e2Fate). У такой сцены серый ромб ◆ и подпись исхода,
//   а сбоку бледный узел ◇ «если бы …» — честный перепрогон с перевёрнутым исходом (по наведению — что было бы дальше).
//   Сорвавшиеся попытки (F.e2fail) — тоже узлы цепочки (синопсис их не пишет, карточек у них нет).
//   Выбор игрока — красное (✔/✕, «развилка N»), судьба — серое (◆/◇): их не спутать.
// Раскладка (v81): главная ветка — прямой столб; ответвления — в ближайшую свободную колонку на своей глубине:
//   непринятые дороги левее выбранной — влево, правее — вправо, «если бы» судьбы — вправо. Так ширина остаётся
//   3–5 колонок даже при 15 развилках судьбы; на узком экране — прокрутка вбок.
// Вход: F — идея: F.cards с ft/fa/fb/fe, F.e2path [{t, act, opts, pick, by, alts}], F.e2fate, F.e2fail. Выход: HTML со <svg>.
// Зовёт окно «Идея готова» (ниже, kind 'battle'). В LÖVE — тот же список узлов {X,Y,label,kind} и рёбер.
function e2FlowHTML(F){if(!F.cards.some(c=>c.fa!=null))return '';
 // 1) сюжетные карточки по порядку (связка — в акт соседа слева), без «вне сюжета»
 const story=[];let lastA=0;for(const c of F.cards){if(c.fa!=null){lastA=c.fa;story.push(Object.assign({},c,{_a:c.fa}))}else if(c.fb)story.push(Object.assign({},c,{_a:lastA}))}
 // 1б) сорвавшиеся попытки — в сюжет по такту: после последней сцены с тактом ≤ такта попытки (акт = такт/5, формат book)
 for(const x of (F.e2fail||[])){let at=0;story.forEach((c,j)=>{if(c.ft!=null&&c.ft<=x.t)at=j+1});
  story.splice(Math.max(1,at),0,{name:x.text,txt:x.text,ft:x.t,fe:x.i,fail:1,_a:Math.min(2,Math.floor(x.t/5))})}
 const FT=F.e2fate||{};
 // 2) режем сюжет развилками на сегменты: seg[0] — до первой развилки (корень), seg[k] — после k-й развилки
 const P=(F.e2path||[]),segs=P.map(()=>[]);segs.push([]);let k=0;
 // у сцены с тактом решает такт (акт абзаца синопсиса бывает сдвинут), у связки — акт
 for(const c of story){while(k<P.length&&(c.ft!=null?c.ft>=P[k].t:c._a>P[k].act))k++;segs[k].push(c)}
 const W=184,H=50,VG=26,HG=14,LH=H+VG,cut=(t,n)=>t.length>n?t.slice(0,n).replace(/\s\S*$/,'')+'…':t,sx=s=>esc(s);
 const wrap=t=>{t=String(t).replace(/^[^:]{2,14}: /,'');const a=cut(t,24),rest=t.slice(a.replace(/…$/,'').length).trim();return [a.replace(/…$/,''),rest?cut(rest,23):'']};
  // 3) дерево узлов {kind, label, tip, kids}: сцены сегмента 0 цепочкой (первая — корень) → дороги развилки 1 →
 //    у выбранной — сцены сегмента 1 цепочкой → дороги развилки 2 … → финал. kind: root/sc (сцена), on/off (дороги),
 //    ghost («было бы» под непринятой; у старых идей без alts нет), end (последняя сцена-финал).
 // сцена; у сцены-исхода кубика (fate) подпись ◆ и бледный сосед ◇ «если бы» (kids[1], ставится в chain)
 let num=0;const OUT=f=>f.b?(f.ok?'бой выигран':'бой проигран'):(f.ok?'удалось':'сорвалось'),
  ALT=f=>f.b?(f.ok?'если бы проиграл':'если бы выиграл'):(f.ok?'если бы сорвалось':'если бы вышло');
 const scene=c=>{const f=c.fe!=null?FT[c.fe]:null;
  const n={kind:c.fail?'fx':'sc',label:c.name,tip:c.txt||c.name,sub:(c.fail?'попытка':'сцена '+(++num))+(c.fb?' · связка':c.ft!=null?' · такт '+c.ft:''),kids:[]};
  if(f){n.sub+=' · ◆ '+OUT(f);n.fate=f;n.tip+='\n\n◆ Случай: '+OUT(f)+'. '+ALT(f)+':\n'+f.alt+(f.next?'\n\nДальше было бы:\n'+f.next:'')}return n};
 const ghostOf=n=>({kind:'fq',label:n.fate.alt,tip:ALT(n.fate)+':\n'+n.fate.alt+(n.fate.next?'\n\nДальше было бы:\n'+n.fate.next:''),sub:'◇ '+ALT(n.fate),kids:[]});
 // та же сцена, что выбранная дорога? Дорога — это событие, которое сразу становится сценой («Тогда Эдвин…»), и без
 //   слияния узел повторялся бы дважды. Сравнение грубое: первые 3 слова дороги (без «тогда/однако/но») есть в тексте сцены.
 const norm=t=>String(t).toLowerCase().replace(/^[^:]{2,14}: /,'').replace(/[^а-яёa-z0-9 ]/g,' ').replace(/^\s*(тогда|однако|но|и)\s+/,'').trim();
 const same=(o,c)=>{const w=norm(o).split(/\s+/).slice(0,3).join(' ');return w.length>4&&norm(c.txt||c.name).includes(w)};
 // цепочка: каждая сцена — единственный ребёнок предыдущей; возвращает последний узел
 //   (сначала главный ребёнок, затем — «если бы» судьбы, если есть: раскладка ставит kids[mk] в столб)
 const chain=(par,L)=>{for(const c of L){const n=scene(c);par.kids.push(n);if(n.fate)par.kids.push(ghostOf(n));par=n}return par};
 const first=segs[0][0]||story[0];const root=first?scene(first):{kind:'sc',label:'Начало',sub:'начало',kids:[]};root.kind='root';root.fate=null;
 let cur=chain(root,(segs[0][0]?segs[0]:story).slice(1));
 P.forEach((f,i)=>{const kids=f.opts.map((o,j)=>{const on=j===f.pick,alt=f.alts&&f.alts[j];
   const n={kind:on?'on':'off',label:o,by:f.by,fk:i,kids:[],tip:on?(f.by==='герой'?'Решил герой':'Твой выбор')+': '+o:'Не выбрано: '+o};
   if(alt)n.kids.push({kind:'ghost',label:alt,tip:'Было бы, выбери ты «'+o+'»:\n'+alt,kids:[]});return n});
  const m0=cur.kids.length;cur.kids.push(...kids);cur.mk=m0+f.pick;const on=kids[f.pick],L=segs[i+1].slice();
  // слияние: выбранная дорога и есть первая сцена после развилки — номер сцены и такт пишем в узел дороги
  if(L[0]&&same(f.opts[f.pick],L[0])){const c=L.shift(),n=scene(c);on.sub=n.sub.replace(/ · такт \d+/,'').replace(/^(сцена \d+)/,'$1 · '+(f.by==='герой'?'решил герой':'твой выбор'));on.tip+='\n\n'+(c.txt||c.name)}
  cur=chain(on,L)});
 if(cur.kind==='sc'){cur.kind='end';cur.tip='Финал: '+(F.e2?F.e2.end:'')+'\n'+cur.tip}
 // 4) раскладка: столб + ответвления. place(n, d, c, dir): узел на глубину d в колонку c (если занята — дальше в сторону dir).
 //    Главный ребёнок (kids[mk], по умолчанию 0) — в ту же колонку; дети левее главного — влево, правее — вправо.
 //    Главная ветка раскладывается раньше боковых, поэтому столб всегда прямой.
 const all=[],occ=new Set,free=(d,c,dir)=>{while(occ.has(d+':'+c))c+=dir;return c};
 const place=(n,d,c,dir)=>{n.d=d;n.c=free(d,c,dir);occ.add(d+':'+n.c);all.push(n);if(!n.kids.length)return;
  const m=n.mk||0;place(n.kids[m],d+1,n.c,dir);
  for(let j=m-1;j>=0;j--)place(n.kids[j],d+1,n.c-1,-1);
  for(let j=m+1;j<n.kids.length;j++)if(n.kids[j].kind==='fq')later.push([n.kids[j],d+1,n.c+1]);else place(n.kids[j],d+1,n.c+1,1)};
 // «если бы» судьбы ставим последними: непринятые дороги игрока и их «было бы» встают ровно под родителя,
 //   а ◇ занимают то, что осталось справа
 const later=[];place(root,0,0,1);for(const [n,d,c] of later)place(n,d,c,1);const minC=Math.min(...all.map(n=>n.c)),col=Math.max(...all.map(n=>n.c))-minC+1;
 for(const n of all){n.X=10+(n.c-minC)*(W+HG);n.Y=22+n.d*LH}
 // 5) рёбра родитель → ребёнок: красные по выбранному пути, пунктир к непринятым, точки к «было бы»
 const E=[],N=[];
 for(const p of all)for(const n of p.kids){const x1=p.X+W/2,y1=p.Y+H,x2=n.X+W/2,y2=n.Y,my=(y1+y2)/2;
  E.push(`<path class="${n.kind==='off'?'eo':n.kind==='ghost'||n.kind==='fq'?'eg':'ee'}" d="M${x1} ${y1}C${x1} ${my} ${x2} ${my} ${x2} ${y2}"/>`)}
 // серый ромб на ребре к сцене-исходу кубика: здесь судьба ветвится (выбор игрока — без ромба, красной подписью)
 for(const n of all)if(n.fate&&n.d>0)E.push(`<path class="fd" d="M${n.X+W/2} ${n.Y-17}l7 7l-7 7l-7-7z"><title>Случай: ${OUT(n.fate)}</title></path>`);
 // подписи уровней: над каждой строкой дорог — «развилка N · акт»
 // подпись уровня развилки — над строкой её дорог (глубина выбранной дороги)
 all.filter(n=>n.kind==='on').forEach(n=>{const f=P[n.fk],i=n.fk;N.push(`<text class="tl" x="2" y="${n.Y-6}">развилка ${i+1} · акт ${['I','II','III'][f.act]||'I'}</text>`)});
 const SUB={root:n=>n.sub,sc:n=>n.sub,fx:n=>n.sub,fq:n=>n.sub,end:n=>n.sub+' · финал · '+sx((F.e2&&F.e2.end)||''),on:n=>n.sub||(n.by==='герой'?'решил герой':'твой выбор'),off:()=>'не выбрано',ghost:()=>'было бы · упущено'};
 for(const n of all){const [l1,l2]=wrap(n.label),cls={root:'nr',sc:'ns',fx:'nx',on:'no',off:'nf',end:'ne',ghost:'ng',fq:'nq'}[n.kind],tc=n.kind==='off'?' tx':n.kind==='ghost'||n.kind==='fq'?' tg':'';
  N.push(`<g><title>${sx(n.tip||n.label)}</title><rect class="${cls}" x="${n.X}" y="${n.Y}" width="${W}" height="${H}" rx="${n.kind==='off'||n.kind==='ghost'||n.kind==='fq'?8:10}"/>`+
   `<text class="tt${tc}" x="${n.X+10}" y="${n.Y+17}">${n.kind==='on'?'✔ ':n.kind==='off'?'✕ ':n.kind==='ghost'?'… ':''}${sx(l1)}</text>`+
   (l2?`<text class="tt${tc}" x="${n.X+10}" y="${n.Y+31}">${sx(l2)}</text>`:'')+
   `<text class="ts" x="${n.X+10}" y="${n.Y+44}">${SUB[n.kind](n)}</text>`+
   `</g>`)}
 const w=col*(W+HG)+10,h=22+(Math.max(...all.map(n=>n.d))+1)*LH;
 return `<div class="flow"><div class="fh">Дерево решений: сверху начало истории, на каждой развилке дорога ветвится вниз. ✔ — выбранная (растёт дальше), ✕ — непринятые, под ними «…» — что было бы, пойди герой туда. Серый ромб ◆ — развилка судьбы (кубик движка: удалась ли попытка, выигран ли бой), сбоку ◇ — что было бы при другом исходе. Все сцены — узлы по порядку; полный текст — наведи на узел.</div><div class="fsc"><svg data-cx="${root.X+W/2}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${E.join('')}${N.join('')}</svg></div></div>`}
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
// v79: окно перерисовывается целиком на каждом render(); дерево решений шире окна и прокручивается вбок —
//   сохраняем прокрутку (.fsc) между перерисовками, а при первом показе ставим в центр корень истории (svg data-cx).
function modalPut(){const o=document.querySelector('#modal .fsc'),sl=o?o.scrollLeft:null;$('modal').innerHTML=modalHTML();
 const f=document.querySelector('#modal .fsc');if(!f)return;const sv=f.querySelector('svg');
 f.scrollLeft=sl!=null?sl:Math.max(0,(+sv.dataset.cx||0)-f.clientWidth/2)}
function render(){if(!S){startScreen();return}fixSched();document.body.classList.toggle('help',!!S.help);renderStats();
 const ae=document.activeElement;if(ae&&ae.id==='dil'){modalPut();return}
 const T={desk:deskTab,life:lifeTab,job:jobTab,ord:ordTab,pub:pubTab,mkt:mktTab,shelf:shelfTab,shop:shopTab,books:booksTab,acards:acTab,tree:treeTab,perks:perksTab,skills:skillsTab,log:logTab}[S.tab]||deskTab;
 const openD=[...document.querySelectorAll('#main details[open]')].length;
 if(!(openD&&S.tab==='shelf'&&S.spd>0)){$('main').innerHTML=subTabs()+T();if(S.tab==='tree')treeAfter()}
 const sh=salesHTML();const se=$('sales');se.innerHTML=sh;se.style.display=sh?'':'none';se.classList.toggle('min',!!S.salesMin);document.body.classList.toggle('hasSales',!!sh&&!S.salesMin);
 modalPut()}

