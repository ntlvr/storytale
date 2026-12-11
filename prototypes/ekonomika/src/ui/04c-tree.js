// ===================== ЭКРАН ДЕРЕВА УМЕНИЙ (v32) =====================
// Ветка = своя вкладка; узлы стоят там, где PV расставил их в редакторе. Клик по узлу — карточка умения сверху, кнопка «Взять».
let TSCR={};
const TK=1.25,TW=118,TH=60,TPAD=70;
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
function treeCanvas(b){const N=TREE.nodes.filter(n=>n.b===b);const hub=TREE.hubs[b];
 const xs=N.map(n=>n.x).concat(hub?[hub[0]]:[]),ys=N.map(n=>n.y).concat(hub?[hub[1]]:[]);
 const x0=Math.min(...xs),y0=Math.min(...ys),W=(Math.max(...xs)-x0)*TK+TPAD*2+TW,H=(Math.max(...ys)-y0)*TK+TPAD*2+TH;
 const P=(x,y)=>[(x-x0)*TK+TPAD+TW/2,(y-y0)*TK+TPAD+TH/2];
 let L='';for(const n of N){const [cx,cy]=P(n.x,n.y);const ps=n.r.map(id=>TNM[id]).filter(p=>p&&p.b===b);
  if(!ps.length&&hub){const [hx,hy]=P(hub[0],hub[1]);L+=`<line x1="${hx}" y1="${hy}" x2="${cx}" y2="${cy}" class="${tOn(n.id)?'on':'av'}"/>`}
  for(const p of ps){const [px,py]=P(p.x,p.y);L+=`<line x1="${px}" y1="${py}" x2="${cx}" y2="${cy}" class="${tOn(p.id)&&tOn(n.id)?'on':tOn(p.id)?'av':''}${n.rq==='all'?' all':''}"/>`}}
 const z=S.tz||1;
 const hubH=hub?(()=>{const [hx,hy]=P(hub[0],hub[1]);return `<div class="thub" style="left:${hx-46}px;top:${hy-46}px">${esc(tBrName(b))}</div>`})():'';
 const cards=N.map(n=>{const [cx,cy]=P(n.x,n.y);const r=tRank(n.id);
  return `<div class="tn ${tState(n)}${TSTUB[n.id]?' stub':''}${n.k===2?' k2':n.k===1?' k1':''}${S.tsel===n.id?' sel':''}" style="left:${cx-TW/2}px;top:${cy-TH/2}px" data-act="tsel" data-v="${n.id}" title="${esc(n.d)}">
  ${n.f?`<span class="tf">${esc(n.f)}</span>`:''}<b>${esc(n.n)}</b><span class="tm">${n.mx>1?`<span class="num">${r}/${n.mx}</span>`:r?'✓':''}<span class="num">${n.c} оч.</span></span></div>`}).join('');
 const [fx,fy]=hub?P(hub[0],hub[1]):[W/2,H/2];
 return `<div class="tcv" id="tcv" data-b="${b}" data-fx="${((fx+W/2)/2)*z}" data-fy="${((fy+H/2)/2)*z}"><div style="width:${W*z}px;height:${H*z}px;position:relative"><div class="tin" style="width:${W}px;height:${H}px;transform:scale(${z})"><svg width="${W}" height="${H}">${L}</svg>${hubH}${cards}</div></div></div>`}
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
function treeAfter(){const c=$('tcv');if(!c)return;const b=c.dataset.b,s=TSCR[b];if(s){c.scrollLeft=s[0];c.scrollTop=s[1]}else{c.scrollLeft=+c.dataset.fx-c.clientWidth/2;c.scrollTop=+c.dataset.fy-c.clientHeight/2}}
const TREE_ACT={tsel(d){S.tsel=d.v},tbuy(d){tBuy(d.v)},tbr(d){S.tbr=d.v;S.tsel=null},tzoom(d){const c=$('tcv');const z0=S.tz||1;S.tz=+d.v;if(c)TSCR[c.dataset.b]=[c.scrollLeft*S.tz/z0,c.scrollTop*S.tz/z0]},ttodo(){S.ttodo=!S.ttodo},
 treset(){if(confirm('Сбросить все умения и вернуть очки?'))tReset()},tgo(d){const n=TNM[d.v];if(!n)return;S.tbr=tGenre(n)?'genres':n.b;S.tsel=n.id;S.ttodo=false;TSCR[S.tbr]=null},
 tgive(d){if(!tOn(TN.giver)||S.money<10)return;const g=Math.round(S.money*(+d.v||.1));S.money-=g;S.given=(S.given||0)+g;log(`Раздал нуждающимся ${kr(g)}. За жизнь: ${kr(S.given)}.`,1)}};
