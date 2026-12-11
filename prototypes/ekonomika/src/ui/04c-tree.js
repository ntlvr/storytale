// ===================== ЭКРАН ДЕРЕВА УМЕНИЙ (v32) =====================
// Ветка = своя вкладка; раскладка своя (tLayout), связи и наследование — из редактора. Клик по узлу — карточка умения справа, кнопка «Взять».
let TSCR={};
const TW=124,TH=60;
const tBr=()=>S.tbr||'craft';
const tBrName=b=>(TREE.branches.find(x=>x.id===b)||TREE.genres.find(x=>x.id===b)||{n:b}).n;
const tBrSpent=b=>{let s=0;for(const id in S.tree||{}){const n=TNM[id];if(n&&n.b===b)s+=S.tree[id]*n.c}return s};
function tState(n){const r=tRank(n.id);if(tGenre(n))return 'lock';if(r>=n.mx)return 'full';if(tBlocker(n))return r?'own':'bl';if(r)return tWhyNot(n)?'own':'own can';if(!tAvail(n))return 'lock';return tPts()>=n.c?'can':'av'}
function treeHeader(){const L=alv(),a=S.axp,lo=lvXP(L),hi=lvXP(L+1),p=tPts();
 return `<div class="thead"><div><b style="font-size:18px">Уровень автора ${L}</b> <span class="small mute">${L<ALV_MAX?`<span class="bar" style="width:120px"><i style="width:${Math.round((a-lo)/Math.max(1,hi-lo)*100)}%"></i></span> <span class="num">${Math.floor(a-lo)}/${hi-lo}</span> до ${L+1}-го · опыт от письма, чтения, заказов, работы`:'максимум'}</span></div>
  <div class="row small" style="gap:6px;align-items:center"><span class="tpts${p>0?' on':''}">${p}</span><span class="mute">${p%10===1&&p%100!==11?'очко':p%10>=2&&p%10<=4&&(p%100<10||p%100>=20)?'очка':'очков'}${S.tpE?` (Разум +${S.tpE})`:''}</span>
  ${[0.6,0.8,1,1.25].map(z=>`<button class="mini ${(S.tz||1)===z?'on':''}" data-act="tzoom" data-v="${z}">${Math.round(z*100)}%</button>`).join('')}
  <button class="mini ${S.ttodo?'on':''}" data-act="ttodo">Заглушки и TODO</button><button class="mini" data-act="treset" title="Вернуть все очки (только в прототипе)">Сброс</button></div></div>`}
function treeTabs(){return `<div class="tbrs">${TMAIN.concat(['genres']).map(b=>{const n=b==='genres'?'Жанры':tBrName(b);const s=b==='genres'?0:tBrSpent(b);const B=TREE.branches.find(x=>x.id===b);
 return `<button class="${tBr()===b?'on':''}" data-act="tbr" data-v="${b}"><b>${esc(n)}</b>${s?` <span class="num small">${s}</span>`:''}<span class="small mute">${esc(B?B.s:'заглушка')}</span></button>`}).join('')}</div>`}
function treeInfo(){const n=TNM[S.tsel];if(!n||(tBr()!=='genres'&&n.b!==tBr())||(tBr()==='genres'&&!tGenre(n)))return `<div class="card tinfo small mute">Нажми на умение, чтобы прочитать и взять. <span class="tleg"><i class="tn full"></i>взято <i class="tn can"></i>можно взять <i class="tn av"></i>не хватает очков <i class="tn lock"></i>закрыто <i class="tn bl"></i>закрыто развилкой <i class="tn stub"></i>заглушка</span> Узлы с буквой А/Б/В — развилка «или»: взял один, соседи с другой буквой закрываются. Ульты — в двойной рамке.</div>`;
 const r=tRank(n.id),why=tWhyNot(n),st=TSTUB[n.id],pt=TPART[n.id];
 const par=n.r.map(id=>TNM[id]).filter(Boolean);
 const forks=[];if(n.f)for(const p of(n.r.length?n.r:[''])){const G=TFG[n.b+'|'+p]||[];if(G.length>1)G.forEach(y=>{if(y!==n&&y.f!==n.f&&!forks.includes(y))forks.push(y)})}
 const kids=TREE.nodes.filter(x=>x.r.includes(n.id));
 const give=n.id===TN.giver&&r?`<div class="row small" style="margin-top:6px"><button class="mini" data-act="tgive" data-v=".1" ${S.money<10?'disabled':''}>Раздать 10% (${kr(Math.max(0,S.money*.1))})</button><button class="mini" data-act="tgive" data-v=".5" ${S.money<10?'disabled':''}>Раздать половину</button><span class="mute">Раздал за жизнь ${kr(S.given||0)}: +${zeros(S.given||0)}% к скорости и лимиту карточек</span></div>`:'';
 return `<div class="card tinfo"><div class="row" style="justify-content:space-between;gap:8px;align-items:flex-start"><div>
  <h3 style="margin:0">${esc(n.n)} ${n.f?`<span class="tf">${esc(n.f)}</span>`:''}${n.k===2?' <span class="small red">ульта</span>':''}</h3>
  <div class="small mute">${esc(tBrName(n.b))} · ${n.mx>1?`ранг ${r}/${n.mx}, ${n.c} оч. за ранг`:`${n.c} оч.`}${r>=n.mx?' · <b class="okc">взято</b>':''}</div></div>
  <div>${tGenre(n)?'':`<button class="pri" data-act="tbuy" data-v="${n.id}" ${why?'disabled':''}>${r?'Ещё ранг':'Взять'} · ${n.c} оч.</button>`}${why&&r<n.mx?`<div class="small red" style="text-align:right">${esc(why)}</div>`:''}</div></div>
  <p style="white-space:pre-line;margin:6px 0">${esc(n.d)}</p>
  ${st?`<p class="small"><b class="red">Заглушка:</b> ${esc(st)}</p>`:pt?`<p class="small"><b>Работает упрощённо:</b> ${esc(pt)}</p>`:tGenre(n)?'<p class="small"><b class="red">Заглушка:</b> жанровые ветки и очки жанра ещё не сделаны.</p>':'<p class="small okc">Работает в прототипе.</p>'}
  ${n.note?`<p class="small mute">Заметка из редактора: ${esc(n.note)}</p>`:''}
  <p class="small mute">${par.length?`Нужно: ${par.map(p=>`${tOn(p.id)?'✓':'○'} ${esc(p.n)}`).join(n.rq==='all'?' <b>и</b> ':' или ')}`:'Корень ветки.'}${forks.length?` · Развилка с: ${forks.map(y=>esc(y.n)).join(', ')}`:''}${kids.length?` · Открывает: ${kids.map(y=>esc(y.n)).join(', ')}`:''}</p>${give}</div>`}
// Раскладка: ярусы по глубине (самая длинная цепочка от корня), каждый узел под «главным» родителем
// (самым глубоким из родителей, при равенстве — ближайшим по редактору), братья-развилки рядом, порядок слева направо — как у PV в редакторе.
// Дети центрируются под родителем, поддеревья поджимаются друг к другу по ярусам. Связи — ровные «оргсхемой».
const TLC={};
function tLayout(b){if(TLC[b])return TLC[b];const N=TREE.nodes.filter(n=>n.b===b),M={};N.forEach(n=>M[n.id]=n);
 const par=n=>n.r.filter(id=>M[id]);const dep={};const D=n=>dep[n.id]!=null?dep[n.id]:(dep[n.id]=-1,dep[n.id]=par(n).length?1+Math.max(...par(n).map(id=>D(M[id]))):0);N.forEach(D);
 const pri={},kids={};N.forEach(n=>{const ps=par(n).map(id=>M[id]);if(!ps.length)return;ps.sort((p,q)=>dep[q.id]-dep[p.id]||Math.abs(p.x-n.x)-Math.abs(q.x-n.x));pri[n.id]=ps[0].id;(kids[ps[0].id]=kids[ps[0].id]||[]).push(n)});
 for(const k in kids)kids[k].sort((p,q)=>(p.f||'').localeCompare(q.f||'')*0||p.x-q.x);
 const col={},free={};const sub=n=>[n].concat(...(kids[n.id]||[]).map(sub));
 const place=n=>{const K=kids[n.id]||[];K.forEach(place);const d=dep[n.id];let c=K.length?(col[K[0].id]+col[K[K.length-1].id])/2:(free[d]||0);
  if(c<(free[d]||0)){const sh=free[d]-c;sub(n).forEach(x=>{if(x!==n)col[x.id]+=sh});c+=sh}col[n.id]=c;sub(n).forEach(x=>{const dd=dep[x.id];free[dd]=Math.max(free[dd]||0,col[x.id]+1)})};
 const roots=N.filter(n=>!pri[n.id]).sort((p,q)=>p.x-q.x);roots.forEach((r,i)=>{if(i){const m=Math.max(0,...Object.values(free));sub(r).forEach(x=>{});}place(r)});
 const rows=Math.max(0,...N.map(n=>dep[n.id]))+1,cols=Math.max(1,...N.map(n=>col[n.id]+1));
 const hub=roots.length?(Math.min(...roots.map(r=>col[r.id]))+Math.max(...roots.map(r=>col[r.id])))/2:0;
 return TLC[b]={N,M,par,pri,dep,col,rows,cols,hub,roots}}
const CW=142,RH=104,TPX=40,TPY=34;
function treeCanvas(b){const T=tLayout(b);const z=S.tz||1;
 const X=id=>TPX+T.col[id]*CW+TW/2,Y=id=>TPY+(T.dep[id]+1)*RH+TH/2;
 const W=TPX*2+T.cols*CW,H=TPY*2+(T.rows+1)*RH;const hx=TPX+T.hub*CW+TW/2,hy=TPY+TH/2;
 const el=(x1,y1,x2,y2)=>{const m=y2-TH/2-16;return `M${x1} ${y1}V${m}H${x2}V${y2-TH/2}`};
 let L='',L2='';
 for(const r of T.roots)L+=`<path d="${el(hx,hy+34,X(r.id),Y(r.id))}" class="${tOn(r.id)?'on':'av'}"/>`;
 for(const n of T.N)for(const p of T.par(n)){const main=T.pri[n.id]===p;const c=`${tOn(p)&&tOn(n.id)?'on':tOn(p)?'av':''}${n.rq==='all'?' all':''}${main?'':' sec'}`;
  const d=el(X(p),Y(p)+TH/2,X(n.id),Y(n.id));if(main)L+=`<path d="${d}" class="${c}"/>`;else L2+=`<path d="${d}" class="${c}"/>`}
 const cards=T.N.map(n=>{const r=tRank(n.id);
  return `<div class="tn ${tState(n)}${TSTUB[n.id]?' stub':''}${n.k===2?' k2':n.k===1?' k1':''}${S.tsel===n.id?' sel':''}" style="left:${X(n.id)-TW/2}px;top:${Y(n.id)-TH/2}px" data-act="tsel" data-v="${n.id}" title="${esc(n.d)}">
  ${n.f?`<span class="tf">${esc(n.f)}</span>`:''}<b>${esc(n.n)}</b><span class="tm">${n.mx>1?`<span class="num">${r}/${n.mx}</span>`:r?'✓':''}<span class="num">${n.c} оч.</span></span></div>`}).join('');
 return `<div class="tcv" id="tcv" data-b="${b}" data-fx="${hx*z}" data-top="1"><div style="width:${W*z}px;height:${H*z}px;position:relative"><div class="tin" style="width:${W}px;height:${H}px;transform:scale(${z})"><svg width="${W}" height="${H}">${L2}${L}</svg><div class="thub" style="left:${hx-80}px;top:${hy-30}px">${esc(tBrName(b))}</div>${cards}</div></div></div>`}
function treeGenres(){return `<div class="card small mute">Жанровые ветки остались от первого наброска дерева: показаны как есть, взять пока нельзя (нужны опыт и очки жанра).</div><div class="tgen">${TREE.genres.map(g=>{const N=TREE.nodes.filter(n=>n.b===g.id);
 return `<div><h3>${esc(g.n)}</h3>${N.map(n=>`<div class="tn lock stub${S.tsel===n.id?' sel':''}" style="position:relative;margin:0 0 8px" data-act="tsel" data-v="${n.id}"><b>${esc(n.n)}</b><span class="tm"><span></span><span class="num">${n.c} оч.</span></span></div>`).join('')}</div>`}).join('')}</div>`}
function treeTodo(){const by={};for(const id in TSTUB){const n=TNM[id];if(n)(by[n.b]=by[n.b]||[]).push(n)}
 return `<div class="card"><h3 style="margin-top:0">Заглушки (умение берётся, эффекта пока нет)</h3>${TMAIN.filter(b=>by[b]).map(b=>`<p class="small"><b>${esc(tBrName(b))}:</b><br>${by[b].map(n=>`<span class="tlink" data-act="tgo" data-v="${n.id}">${esc(n.n)}</span> — ${esc(TSTUB[n.id])}`).join('<br>')}</p>`).join('')}
 <h3>Упрощено</h3><p class="small">${Object.keys(TPART).map(id=>`<span class="tlink" data-act="tgo" data-v="${id}">${esc(TNM[id].n)}</span> — ${esc(TPART[id])}`).join('<br>')}</p>
 <h3>Открытые вопросы (не трогал)</h3><p class="small">${TODO_OPEN.map(esc).join('<br>')}</p></div>`}
const TODO_OPEN=['Мосты «Склонность к…»: удвоение цены умений своей ветки не сделано.','Бесконечные стаки без потолка (Быстро не значит плохо, Распознавание паттернов, Жанровик, Коллекционер, Келья, Гол да сокол): убывающая отдача — решить.','Механика рассудка (Раздвоение личности, Вахтовый метод) — PV накидает сам.','Суб-ветки Нянька и Пьяный мастер отложены.','Жанровые ветки и очки жанра (Разум должен давать их тоже).','«Карьерист-достигатор» должен открывать финальное повышение: сейчас все ступени открыты всем, закрывать без PV не стал.','Перки старой системы пока живут рядом с деревом; сжигание рукописей теперь открывает «Пироман 17» (или перк «Сжигатель»).'];
function treeTab(){tInit();const b=tBr();
 return treeHeader()+treeTabs()+(S.ttodo?treeTodo():'')+`<div class="tgrid"><div>${b==='genres'?treeGenres():treeCanvas(b)}</div>${treeInfo()}</div>`}
// скролл холста переживает перерисовку; при первом входе в ветку — к её центру
document.addEventListener('scroll',e=>{const t=e.target;if(t&&t.id==='tcv')TSCR[t.dataset.b]=[t.scrollLeft,t.scrollTop]},true);
function treeAfter(){const c=$('tcv');if(!c)return;const b=c.dataset.b,s=TSCR[b];if(s){c.scrollLeft=s[0];c.scrollTop=s[1]}else{c.scrollLeft=+c.dataset.fx-c.clientWidth/2;c.scrollTop=0}}
const TREE_ACT={tsel(d){S.tsel=d.v},tbuy(d){tBuy(d.v)},tbr(d){S.tbr=d.v;S.tsel=null},tzoom(d){const c=$('tcv');const z0=S.tz||1;S.tz=+d.v;if(c)TSCR[c.dataset.b]=[c.scrollLeft*S.tz/z0,c.scrollTop*S.tz/z0]},ttodo(){S.ttodo=!S.ttodo},
 treset(){if(confirm('Сбросить все умения и вернуть очки?'))tReset()},tgo(d){const n=TNM[d.v];if(!n)return;S.tbr=tGenre(n)?'genres':n.b;S.tsel=n.id;S.ttodo=false;TSCR[S.tbr]=null},
 tgive(d){if(!tOn(TN.giver)||S.money<10)return;const g=Math.round(S.money*(+d.v||.1));S.money-=g;S.given=(S.given||0)+g;log(`Раздал нуждающимся ${kr(g)}. За жизнь: ${kr(S.given)}.`,1)}};
