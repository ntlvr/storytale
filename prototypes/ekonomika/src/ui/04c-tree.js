// ===================== ЭКРАН ДЕРЕВА УМЕНИЙ (v32) =====================
// Ветка = своя вкладка; узлы стоят там, где PV расставил их в редакторе (v69: повёрнуты так, чтобы ветка росла снизу вверх). Клик по кругу — карточка умения поверх карты, кнопка «Взять».
const tBr=()=>S.tbr||'craft';
const tBrName=b=>(TREE.branches.find(x=>x.id===b)||TREE.genres.find(x=>x.id===b)||{n:b}).n;
const tBrSpent=b=>{let s=0;for(const id in S.tree||{}){const n=TNM[id];if(n&&n.b===b)s+=S.tree[id]*n.c}return s};
function tState(n){const r=tRank(n.id);if(tGenre(n))return 'lock';if(r>=n.mx)return 'full';if(tBlocker(n))return r?'own':'bl';if(r)return tWhyNot(n)?'own':'own can';if(!tAvail(n))return 'lock';return tPts()>=n.c?'can':'av'}
function treeHeader(){const L=alv(),a=S.axp,lo=lvXP(L),hi=lvXP(L+1),p=tPts();
 return `<div class="thead"><div><b style="font-size:18px">Уровень автора ${L}</b> <span class="small mute">${L<ALV_MAX?`<span class="bar" style="width:120px"><i style="width:${Math.round((a-lo)/Math.max(1,hi-lo)*100)}%"></i></span> <span class="num">${Math.floor(a-lo)}/${hi-lo}</span> до ${L+1}-го · опыт от письма, чтения, заказов, работы`:'максимум'}</span></div>
  <div class="row small" style="gap:6px;align-items:center"><span class="tpts${p>0?' on':''}">${p}</span><span class="mute">${p%10===1&&p%100!==11?'очко':p%10>=2&&p%10<=4&&(p%100<10||p%100>=20)?'очка':'очков'}${S.tpE?` (Разум +${S.tpE})`:''}</span>
  <button class="mini ${S.ttodo?'on':''}" data-act="ttodo">Заглушки и TODO</button><button class="mini" data-act="treset" title="Вернуть все очки (только в прототипе)">Сброс</button></div></div>`}
function treeTabs(){return `<div class="tbrs">${TMAIN.concat(['genres']).map(b=>{const n=b==='genres'?'Жанры':tBrName(b);const s=b==='genres'?0:tBrSpent(b);const B=TREE.branches.find(x=>x.id===b);
 return `<button class="${tBr()===b?'on':''}" data-act="tbr" data-v="${b}"><b>${esc(n)}</b>${s?` <span class="num small">${s}</span>`:''}<span class="small mute">${esc(B?B.s:'заглушка')}</span></button>`}).join('')}</div>`}
function treeInfo(){const n=TNM[S.tsel];if(!n||(tBr()!=='genres'&&n.b!==tBr())||(tBr()==='genres'&&!tGenre(n)))return `<div class="card tinfo small mute">Нажми на круг, чтобы прочитать умение и взять его. Карту можно тянуть, колесо или щипок меняют масштаб, ⤢ показывает всю ветку. Буквы А/Б/В и красное «или» — развилка: взял одно, соседи закрываются.</div>`;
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
// v69: карта как в редакторе PV — круги-узлы, связи со стрелками, «или» у развилок. Каждая ветка повёрнута так, чтобы росла снизу вверх
// (корень и плашка ветки внизу, ульты наверху). Карта во всё окно: тянуть мышью/пальцем, колесо или щипок — масштаб, без полос прокрутки.
let TVB={},TMH=0,TDR=null,TGD=[];const TGRID=10;
// v70: правка раскладки прямо в игре. Координаты узлов (уже «снизу вверх») по веткам: вшитые из репо (tree-layout.json) <- localStorage <- база артефакта (db: layout/<ветка>)
const TLAY=/*TLAY*/@@TLAY@@/*/TLAY*/;let TEDIT=false,TDB=null,TSAVE='';
try{const l=JSON.parse(localStorage.getItem('chernila-tlay')||'{}');for(const b in l)TLAY[b]=Object.assign(TLAY[b]||{},l[b])}catch(e){}
function tLayKeep(b){try{const l=JSON.parse(localStorage.getItem('chernila-tlay')||'{}');l[b]=TLAY[b];localStorage.setItem('chernila-tlay',JSON.stringify(l))}catch(e){}}
async function tLaySave(b){tLayKeep(b);if(!TDB){TSAVE='сохранено в этом браузере (база недоступна)';return}TSAVE='сохраняю…';
 try{await TDB.doc('layout/'+b).set({p:TLAY[b]||{},at:Date.now()});TSAVE='сохранено в базу'}catch(e){TSAVE='не сохранилось в базу: '+(e.message||'ошибка')+' (в браузере осталось)'}if(S&&S.tab==='tree')render()}
(async()=>{try{TDB=window.claude&&window.claude.use?await window.claude.use('db'):null}catch(e){TDB=null}if(!TDB)return;
 TDB.collection('layout').onSnapshot(snap=>{if(snap.metadata&&snap.metadata.fromCache&&!snap.docs.length)return;let ch=0;for(const d of snap.docs){const v=d.data();if(v&&v.p){TLAY[d.id]=Object.assign({},v.p);delete TPOS[d.id];ch=1}}if(ch&&S&&S.tab==='tree'&&!TDR)render()},()=>{})})();
const TCOL=['#d08a4e','#6fa3c8','#7fb46a','#c873a0','#b8a24f','#8d86d6'];
const tCol=b=>TCOL[Math.max(0,TREE.branches.findIndex(x=>x.id===b))%6];
function tWrap(t,n){const w=String(t).split(' '),L=[];let s='';for(const x of w){if(s&&(s+' '+x).length>n){L.push(s);s=x}else s=s?s+' '+x:x}if(s)L.push(s);return L.slice(0,3)}
// повёрнутые координаты ветки: направление из редактора (угол ветки a) смотрит вверх
const TPOS={};
function tPos(b){if(TPOS[b])return TPOS[b];const B=TREE.branches.find(x=>x.id===b),N=TREE.nodes.filter(n=>n.b===b),h=TREE.hubs[b]||[0,0];
 let a;if(B&&B.a!=null)a=B.a*Math.PI/180;else{let sx=0,sy=0;N.forEach(n=>{sx+=n.x-h[0];sy+=n.y-h[1]});a=Math.atan2(sy,sx)}
 const t=-Math.PI/2-a,c=Math.cos(t),s=Math.sin(t),R=(x,y)=>[(x-h[0])*c-(y-h[1])*s,(x-h[0])*s+(y-h[1])*c];
 const P={};N.forEach(n=>P[n.id]=R(n.x,n.y));
 // плашка ветки — прямо под корнями (в редакторе она могла стоять далеко)
 const roots=N.filter(n=>!n.r.some(id=>P[id]));const rs=roots.length?roots:N;
 P.hub=[rs.reduce((a,n)=>a+P[n.id][0],0)/rs.length,Math.max(...rs.map(n=>P[n.id][1]))+130];
 const O=TLAY[b]||{};for(const k in O)if(P[k]&&Array.isArray(O[k]))P[k]=[+O[k][0],+O[k][1]];return TPOS[b]=P}
function tBox(b){const P=tPos(b);let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const k in P){const[x,y]=P[k];x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}
 return {x:x0-120,y:y0-120,w:x1-x0+240,h:y1-y0+270}}
function treeCanvas(b){const N=TREE.nodes.filter(n=>n.b===b),P=tPos(b),col=tCol(b);const vb=TVB[b]||(TVB[b]=tBox(b));
 const on=id=>tOn(id);let E='',A='',O='',G='';
 for(const n of N){const [cx,cy]=P[n.id];let ps=n.r.filter(id=>P[id]);const hubE=!ps.length;if(hubE)ps=['hub'];
  for(const p of ps){const [px,py]=P[p];const st=p==='hub'?(on(n.id)?'on':'av'):on(p)&&on(n.id)?'on':on(p)?'av':'';
   const all=n.rq==='all'&&n.r.length>1,fk=n.f&&(TFG[n.b+'|'+(p==='hub'?'':p)]||[]).length>1;
   E+=`<line class="te ${st}${all?' all':''}${fk?' fk':''}" x1="${px}" y1="${py}" x2="${cx}" y2="${cy}" stroke="${col}"/>`;
   if(all)E+=`<line class="tein" x1="${px}" y1="${py}" x2="${cx}" y2="${cy}"/>`;
   const dx=cx-px,dy=cy-py,L=Math.hypot(dx,dy)||1,ux=dx/L,uy=dy/L,mx=px+dx*.55,my=py+dy*.55;
   A+=`<path class="ta ${st}${fk?' fk':''}" fill="${col}" d="M${mx+ux*9},${my+uy*9} L${mx-ux*7-uy*8},${my-uy*7+ux*8} L${mx-ux*7+uy*8},${my-uy*7-ux*8}Z"/>`}}
 // развилки: соседей-«или» соединяет красный пунктир
 const FG={};N.forEach(n=>{if(!n.f)return;(n.r.length?n.r:['']).forEach(p=>{const k=p;(FG[k]=FG[k]||[]).push(n)})});
 for(const k in FG){const L=FG[k];if(L.length<2)continue;L.sort((a,b)=>P[a.id][0]-P[b.id][0]);for(let i=1;i<L.length;i++){const a=P[L[i-1].id],c=P[L[i].id];O+=`<line class="tor" x1="${a[0]}" y1="${a[1]}" x2="${c[0]}" y2="${c[1]}"/><text class="tort" x="${(a[0]+c[0])/2}" y="${(a[1]+c[1])/2+5}">или</text>`}}
 for(const n of N){const [x,y]=P[n.id],r=[18,23,26][n.k]||18,rk=tRank(n.id),s=tState(n),stub=TSTUB[n.id]||tGenre(n);
  const L=tWrap(n.n,14);const y0=-(r+(n.k===2?17:12))-(L.length-1)*20;
  let pips='';if(n.mx>1){const rr=r+(n.k===2?7:0)+7;for(let j=0;j<n.mx;j++){const an=Math.PI/2+(j-(n.mx-1)/2)*.42;pips+=`<circle class="tpip${j<rk?' on':''}" r="4.5" cx="${Math.cos(an)*rr}" cy="${Math.sin(an)*rr}"/>`}}
  G+=`<g class="tnd ${s}${stub?' stub':''}${n.k===2?' k2':n.k===1?' k1':''}${S.tsel===n.id?' sel':''}" data-tn="${n.id}" transform="translate(${x},${y})"><title>${esc(n.n)}: ${esc(n.d)}</title>
   <circle class="tglow" r="${r+(n.k===2?14:9)}"/>${n.k===2?`<circle class="tk2" r="${r+7}" stroke="${col}"/>`:''}<circle class="tbody" r="${r}" fill="${col}"/>
   <text class="tcost" y="4">${s.includes('full')||(s.includes('own')&&rk>=n.mx)?'✓':n.c}</text>${pips}
   ${n.f?`<g transform="translate(${r*.78},${-r*.78})"><circle class="tfb" r="9"/><text class="tfl" y="4">${esc(n.f)}</text></g>`:''}
   ${n.rq==='all'&&n.r.length>1?`<text class="tallb" y="${r+20}">нужны все</text>`:''}
   ${L.map((l,j)=>`<text class="tlbl" y="${y0+j*20}">${esc(l)}</text>`).join('')}</g>`}
 const hw=Math.max(120,tBrName(b).length*11+28);
 const hub=`<g class="thb" data-tn="hub" transform="translate(${P.hub[0]},${P.hub[1]})"><rect x="${-hw/2}" y="-20" width="${hw}" height="40" rx="8" stroke="${col}"/><text y="6">${esc(tBrName(b))}</text></g>`;
 const leg=`<div class="tlegm"><span><i style="background:${col};box-shadow:0 0 0 3px #f2c14e"></i>взято</span><span><i class="pul" style="background:${col}"></i>можно взять</span><span><i style="background:${col};opacity:.45"></i>мало очков</span><span><i style="background:#4a3f33"></i>закрыто</span><span><i style="background:#2b241d;box-shadow:0 0 0 2px #ff7a6e"></i>закрыто «или»</span><span><i style="background:none;border:2px dashed #a8987f"></i>заглушка</span><span><i style="background:${col};box-shadow:0 0 0 3px #16130f,0 0 0 5px ${col}"></i>ульта</span><span>тянуть — двигать, колесо — масштаб, клик по кругу — описание</span></div>`;
 return `<div class="tmap${TEDIT?' tedit':''}" id="tmap" data-b="${b}" style="height:${TMH||560}px"><svg id="tsvg" viewBox="${vb.x} ${vb.y} ${vb.w} ${vb.h}"><g>${E}${A}${O}${hub}${G}${TDR&&TDR.move?TGD.map(g=>`<line class="tgd ${g[4]}" x1="${g[0]}" y1="${g[1]}" x2="${g[2]}" y2="${g[3]}"/>`).join(''):''}</g></svg>
  ${leg}<div class="tzm"><button class="mini" data-act="tzoom" data-v="0.8" title="Крупнее">+</button><button class="mini" data-act="tzoom" data-v="1.25" title="Мельче">−</button><button class="mini" data-act="tzoom" data-v="0" title="Вся ветка">⤢</button></div>
  <div class="tedb">${TEDIT?`<b>Правка раскладки</b> тяни круги (с Shift — вместе со всем, что выше по ветке) и плашку ветки. Круги липнут к мелкой сетке, к линиям других кругов и к зеркальному месту относительно родителя (жёлтый пунктир). ${esc(TSAVE)} <button class="mini" data-act="tlres" title="Вернуть автоматическую раскладку этой ветки">Сбросить ветку</button> <button class="mini pri" data-act="tedit">Готово</button>`:`<button class="mini" data-act="tedit">Двигать узлы</button>`}</div>
  ${S.tsel&&TNM[S.tsel]&&TNM[S.tsel].b===b?treeInfo():''}</div>`}
function treeGenres(){return `<div class="card small mute">Жанровые ветки остались от первого наброска дерева: показаны как есть, взять пока нельзя (нужны опыт и очки жанра).</div><div class="tgen">${TREE.genres.map(g=>{const N=TREE.nodes.filter(n=>n.b===g.id);
 return `<div><h3>${esc(g.n)}</h3>${N.map(n=>`<div class="tn lock stub${S.tsel===n.id?' sel':''}" style="position:relative;margin:0 0 8px" data-act="tsel" data-v="${n.id}"><b>${esc(n.n)}</b><span class="tm"><span></span><span class="num">${n.c} оч.</span></span></div>`).join('')}</div>`}).join('')}</div>`}
function treeTodo(){const by={};for(const id in TSTUB){const n=TNM[id];if(n)(by[n.b]=by[n.b]||[]).push(n)}
 return `<div class="card"><h3 style="margin-top:0">Заглушки (умение берётся, эффекта пока нет)</h3>${TMAIN.filter(b=>by[b]).map(b=>`<p class="small"><b>${esc(tBrName(b))}:</b><br>${by[b].map(n=>`<span class="tlink" data-act="tgo" data-v="${n.id}">${esc(n.n)}</span> — ${esc(TSTUB[n.id])}`).join('<br>')}</p>`).join('')}
 <h3>Упрощено</h3><p class="small">${Object.keys(TPART).map(id=>`<span class="tlink" data-act="tgo" data-v="${id}">${esc(TNM[id].n)}</span> — ${esc(TPART[id])}`).join('<br>')}</p>
 <h3>Открытые вопросы (не трогал)</h3><p class="small">${TODO_OPEN.map(esc).join('<br>')}</p></div>`}
const TODO_OPEN=['Навыки (v73): ульта жанровой ветки должна поднимать 2 навыка с потолка 99 до 120 (S.skUn) — жанровые ветки ещё не сделаны.','Мосты «Склонность к…»: удвоение цены умений своей ветки не сделано.','Бесконечные стаки без потолка (Быстро не значит плохо, Распознавание паттернов, Жанровик, Коллекционер, Келья, Гол да сокол): убывающая отдача — решить.','Механика рассудка (Раздвоение личности, Вахтовый метод) — PV накидает сам.','Суб-ветки Нянька и Пьяный мастер отложены.','Жанровые ветки и очки жанра (Разум должен давать их тоже).','«Карьерист-достигатор» должен открывать финальное повышение: сейчас все ступени открыты всем, закрывать без PV не стал.','Перки старой системы пока живут рядом с деревом; сжигание рукописей теперь открывает «Пироман 17» (или перк «Сжигатель»).'];
function treeTab(){tInit();const b=tBr();
 return treeHeader()+treeTabs()+(S.ttodo?treeTodo():'')+(b==='genres'?`<div class="tgrid"><div>${treeGenres()}</div>${treeInfo()}</div>`:treeCanvas(b))}
// высота карты = до низа окна; перетаскивание, колесо и щипок двигают viewBox ветки (переживает перерисовку)
function treeAfter(){const m=$('tmap');if(!m)return;const h=Math.max(420,Math.round(innerHeight-(m.getBoundingClientRect().top+scrollY)-12));if(Math.abs(h-TMH)>2){TMH=h;m.style.height=h+'px'}}
addEventListener('resize',()=>{TMH=0;treeAfter()});
function tApply(b){const v=TVB[b],s=$('tsvg');if(v&&s)s.setAttribute('viewBox',`${v.x} ${v.y} ${v.w} ${v.h}`)}
function tScale(b){const m=$('tmap'),v=TVB[b];if(!m||!v)return 1;const r=m.getBoundingClientRect();return Math.max(v.w/r.width,v.h/r.height)}
function tZoomAt(b,f,cx,cy){const m=$('tmap'),v=TVB[b];if(!m||!v)return;const r=m.getBoundingClientRect(),k=tScale(b);
 if(cx==null){cx=r.left+r.width/2;cy=r.top+r.height/2}
 const ox=v.x+v.w/2+(cx-r.left-r.width/2)*k,oy=v.y+v.h/2+(cy-r.top-r.height/2)*k;const B=tBox(b);
 const nw=Math.min(Math.max(B.w,B.h)*3,Math.max(260,v.w*f)),q=nw/v.w;TVB[b]={x:ox-(ox-v.x)*q,y:oy-(oy-v.y)*q,w:v.w*q,h:v.h*q};tApply(b)}
const TPT=new Map();
document.addEventListener('pointerdown',e=>{const m=e.target.closest&&e.target.closest('#tmap');if(!m||e.button||e.target.closest('button,.tinfo,.tlegm'))return;
 TPT.set(e.pointerId,{x:e.clientX,y:e.clientY});const b=m.dataset.b;
 if(TPT.size===2){const[a,c]=[...TPT.values()];TDR={b,pinch:Math.hypot(a.x-c.x,a.y-c.y),mv:true};return}
 const g=e.target.closest('[data-tn]');TDR={b,id:g&&g.dataset.tn,x0:e.clientX,y0:e.clientY,v0:{...TVB[b]},k:tScale(b),mv:false};
 if(TEDIT&&TDR.id){const P=tPos(b),ids=[TDR.id];if(e.shiftKey&&TDR.id!=='hub'){const up=new Set([TDR.id]);let ch=1;while(ch){ch=0;for(const n of TREE.nodes)if(n.b===b&&!up.has(n.id)&&n.r.some(r=>up.has(r))){up.add(n.id);ch=1}}ids.splice(0,1,...up)}
  TDR.move=ids.map(id=>[id,P[id][0],P[id][1]])}
 e.preventDefault()});
document.addEventListener('pointermove',e=>{if(!TDR)return;if(TPT.has(e.pointerId))TPT.set(e.pointerId,{x:e.clientX,y:e.clientY});const b=TDR.b;
 if(TDR.pinch&&TPT.size===2){const[a,c]=[...TPT.values()];const d=Math.hypot(a.x-c.x,a.y-c.y);tZoomAt(b,TDR.pinch/d,(a.x+c.x)/2,(a.y+c.y)/2);TDR.pinch=d;return}
 const dx=e.clientX-TDR.x0,dy=e.clientY-TDR.y0;if(!TDR.mv&&Math.hypot(dx,dy)<5)return;TDR.mv=true;$('tmap')&&$('tmap').classList.add('drag');
 if(TDR.move){const O=TLAY[b]=TLAY[b]||{};const [mid,mx0,my0]=TDR.move[0];const k=TDR.k,thr=9*k;
  // сетка с привязкой (шаг TGRID), потом направляющие: та же вертикаль/горизонталь, что у другого круга, и зеркало относительно родителя
  let x=Math.round((mx0+dx*k)/TGRID)*TGRID,y=Math.round((my0+dy*k)/TGRID)*TGRID;const P=tPos(b),mv=new Set(TDR.move.map(m=>m[0])),G=[];
  const oth=Object.keys(P).filter(id=>!mv.has(id));let bx=null,by=null;
  for(const id of oth){const [ox,oy]=P[id];if(Math.abs(ox-x)<thr&&(!bx||Math.abs(ox-x)<Math.abs(bx[1]-x)))bx=[id,ox];if(Math.abs(oy-y)<thr&&(!by||Math.abs(oy-y)<Math.abs(by[1]-y)))by=[id,oy]}
  if(bx)x=bx[1];if(by)y=by[1];
  const n=TNM[mid];const par=n?(n.r.find(r=>P[r]&&!mv.has(r))||'hub'):null;let sym=null;
  if(par&&P[par]){const ax=P[par][0];for(const id of oth){if(id===par)continue;const [ox,oy]=P[id];if(Math.abs(2*ax-ox-x)<thr&&Math.abs(oy-y)<thr&&Math.abs(ox-ax)>TGRID){sym=[id,ax];x=2*ax-ox;y=oy;break}}}
  if(bx||sym)G.push([x,y,(sym?2*sym[1]-x:bx[1]),sym?y:P[bx[0]][1],'v']);
  if(by&&!sym)G.push([x,y,P[by[0]][0],y,'h']);
  if(sym){const ax=sym[1],y0=Math.min(y,P[par][1])-60,y1=Math.max(y,P[par][1])+20;G.push([ax,y0,ax,y1,'ax'])}
  if(bx&&sym)G.push([x,y,bx[1],P[bx[0]][1],'v']);
  TGD=G;const ddx=x-mx0,ddy=y-my0;for(const [id,ox,oy] of TDR.move)O[id]=[Math.round(ox+ddx),Math.round(oy+ddy)];delete TPOS[b];if(!TDR.raf)TDR.raf=requestAnimationFrame(()=>{if(TDR)TDR.raf=0;render()});return}
 TVB[b]={...TDR.v0,x:TDR.v0.x-dx*TDR.k,y:TDR.v0.y-dy*TDR.k};tApply(b)});
const tUp=e=>{TPT.delete(e.pointerId);if(!TDR)return;const d=TDR;if(TPT.size)return;TDR=null;$('tmap')&&$('tmap').classList.remove('drag');
 if(d.move){TGD=[];if(d.mv){tLaySave(d.b);render();return}}
 if(!d.mv&&e.type==='pointerup'){if(d.id==='hub')return;const v=d.id?(S.tsel===d.id?null:d.id):null;if(v!==(S.tsel||null)){S.tsel=v;render()}}};
document.addEventListener('pointerup',tUp);document.addEventListener('pointercancel',tUp);
document.addEventListener('wheel',e=>{const m=e.target.closest&&e.target.closest('#tmap');if(!m||e.target.closest('.tinfo'))return;e.preventDefault();const dy=e.deltaMode===1?e.deltaY*16:e.deltaY;tZoomAt(m.dataset.b,Math.exp(dy*.0015),e.clientX,e.clientY)},{passive:false});
const TREE_ACT={tsel(d){S.tsel=d.v},tbuy(d){tBuy(d.v)},tbr(d){S.tbr=d.v;S.tsel=null},tzoom(d){const b=tBr();if(+d.v)tZoomAt(b,+d.v);else TVB[b]=tBox(b)},ttodo(){S.ttodo=!S.ttodo},tedit(){TEDIT=!TEDIT;TSAVE=''},tlres(){const b=tBr();if(!confirm('Вернуть автоматическую раскладку ветки «'+tBrName(b)+'»?'))return;TLAY[b]={};delete TPOS[b];TVB[b]=null;tLaySave(b)},
 treset(){if(confirm('Сбросить все умения и вернуть очки?'))tReset()},tgo(d){const n=TNM[d.v];if(!n)return;S.tbr=tGenre(n)?'genres':n.b;S.tsel=n.id;S.ttodo=false;const P=tPos(n.b)[n.id];if(P&&!tGenre(n)){const v=TVB[n.b]||tBox(n.b);TVB[n.b]={...v,x:P[0]-v.w/2,y:P[1]-v.h/2}}},
 tgive(d){if(!tOn(TN.giver)||S.money<10)return;const g=Math.round(S.money*(+d.v||.1));S.money-=g;S.given=(S.given||0)+g;log(`Раздал нуждающимся ${kr(g)}. За жизнь: ${kr(S.given)}.`,1)}};
