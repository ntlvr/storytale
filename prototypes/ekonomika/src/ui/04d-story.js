// ===================== ЭКРАН «ИСТОРИЯ ПИШЕТСЯ» (v83) =====================
// Зачем: PV — «в колесе битвы было наглядно: видно, что автор сейчас написал (какую строку), синопсис в динамике.
//   Колесо не возвращаем, но хочу наглядно через дерево». Статичное дерево v76–v82 PV назвал некрасивым: тупики
//   кричали так же громко, как путь. Здесь история проигрывается по шагу:
//   • слева на пробковой доске прорастает ОБЛАКО СУДЬБЫ (09b e2Cloud): 200 настоящих прогонов той же идеи, где
//     по-разному упали кубики, склеенные по состоянию на каждом такте (PV: дерево из 1-шаговых «было бы» выглядело
//     «нарисованным заранее и наёбывающим»). Толщина ребра и размер узла = сколько историй там прошло; история
//     игрока — красная нитка поверх облака, её узлы — кнопки с иконкой; камера едет за кончиком;
//   • справа лист рукописи: на каждом шаге машинка допечатывает строку синопсиса этого узла, красная нитка
//     тянется от узла к строке (узел без строки = «за кадром», карандашная пометка на полях);
//   • развилка судьбы (кубик движка): ряд облака раскрывается, кубик щёлкает у узла игрока — видно, куда ещё могли
//     уйти истории и сколько их туда ушло; «если бы…» этого исхода — в карточке узла по наведению;
//   • развилка игрока — пауза: дороги раскрываются карточками внизу, выбранная растёт, остальные сохнут;
//   • в конце камера отъезжает: всё дерево + готовый синопсис, наведение на строку подсвечивает узел и наоборот,
//     внизу — итог идеи и кнопки «В папку / Выбросить».
// Данные: I.e2steps (js/09b-idea-e2.js e2Steps) — лента шагов {k:'sc'|'fx'|'fork', text, kind, fate, …}.
// Связи: открывается вместо окна идеи (A.idea → S.modal {kind:'battle', I}); modalHTML (04-books-skills-modal.js)
//   для e2-идеи отдаёт '', а этот модуль держит свой слой #story ВНЕ #modal, потому что render() перерисовывает
//   #modal целиком и сбивал бы анимацию. Кнопки слоя — обычные data-act (efork, eauto, bkeep, breplace, bdrop),
//   их ловит общий обработчик (ui/05-actions.js fire) → render() → storySync() (зовётся в конце render).
// Цикл: storySync → (новая идея) stOpen → stNext → stStep* (анимации таймерами) → … → stDone.
//   На невыбранной развилке stNext ждёт; после A.efork (e2Pick перепрогнал историю, у развилки появился pick)
//   storySync видит новый выбор и зовёт stNext дальше.
// В LÖVE: та же лента шагов; дерево — список узлов {x,y,icon}, лист — массив строк, анимации — твины.

// Иконки узлов по виду события (E2KIND в 09b): только типографские знаки, без эмодзи — в духе стола редактора.
const ST_ICON={start:'✎',hook:'✦',goal:'⚑',hstep:'➶',vtrace:'☠',strike:'⚔',twist:'↯',react:'⚔',join:'☺',argue:'❝',beat:'¶',finale:'♛',epi:'❧',coin:'☘',fx:'✗',fork:'⑂'};
// Геометрия (единицы SVG): ряд = такт (ROW по вертикали), колонка облака x (e2Cloud: цели + ранен/настороже) × COL,
//   веточки непринятых дорог уходят вбок на SIDE. Камера держит узел игрока последнего такта в центре.
const ST_ROW=64,ST_COL=58,ST_SIDE=96,ST_VW=380,ST_VH=560;
// Скорость: базовые длительности (мс) делятся на ST.speed (×1 / ×3 кнопкой «Быстрее»).
const ST_T={grow:380,dice:650,pop:260,char:20,typeMax:1500,pause:260,wither:500};
let ST=null; // состояние проигрывания (не сохраняется: при загрузке сейва окно идеи откроется заново с начала)

// Вызывается в конце render() (04-books-skills-modal.js). Открывает/закрывает слой и продолжает после выбора.
function storySync(){const m=S&&S.modal,on=m&&m.kind==='battle'&&m.I&&m.I.e2steps;
 if(!on){if(ST)stClose();return}
 if(!ST||ST.I!==m.I){if(ST)stClose();stOpen(m)}
 ST.m=m;ST.steps=m.I.e2steps;
 // ждали выбора на развилке — выбор сделан (перепрогон дал pick): дальше. Перепрогон может чуть поменять
 //   начало ленты (синопсис связывает сцены «поэтому…» с учётом будущего), поэтому развилку ищем по номеру,
 //   а если начало изменилось — тихо перерисовываем его без анимации (stRedraw) и продолжаем с развилки.
 if(ST.wait!=null){const j=ST.steps.findIndex(s=>s.k==='fork'&&s.n===ST.waitN),s=ST.steps[j];
  if(s&&s.pick!=null){ST.wait=null;const same=j===ST.p&&ST.steps.slice(0,j).every((x,i)=>ST.seen[i]===x.k+'|'+x.text);
   if(!same)stRedraw(j);ST.p=j;stForkClear();stFoot();stNext()}}
 else stFoot()}

function stClose(){if(!ST)return;ST.timers.forEach(clearTimeout);ST.el&&ST.el.remove();ST=null}
// таймер, который знает про скорость и закрытие слоя
function stLater(ms,f){if(!ST)return;const me=ST,id=setTimeout(()=>{if(ST===me)f()},ms/ST.speed);ST.timers.push(id)}

function stOpen(m){const I=m.I;
 ST={I,m,steps:I.e2steps,p:0,speed:1,wait:null,done:false,timers:[],shown:-1,pn:[],nodes:[],lines:[],tip:null,cam:{x:0,y:0,s:1},fast:false};
 const el=document.createElement('div');el.id='story';el.className='stx';
 el.innerHTML=`<div class="stx-desk">
  <div class="stx-head"><b>История пишется</b> <span class="small">${esc(I.hero)} против: ${esc(I.vil)} · ${esc(I.g)}</span>
   <span class="stx-act small"></span><span style="flex:1"></span>
   <button class="mini" id="stxFast" title="Ускорить показ втрое">Быстрее ▸▸</button>
   <button class="mini" id="stxSkip" title="Дописать без анимации до ближайшей развилки или до конца">Дописать до развилки ⇥</button></div>
  <div class="stx-main">
   <div class="stx-board"><svg class="stx-svg"><g class="stx-cam"><g class="stx-e"></g><g class="stx-p"></g><g class="stx-n"></g></g></svg></div>
   <div class="stx-page"><div class="stx-paper"><div class="stx-title">${esc(I.hero)}<span class="small"> · черновик синопсиса</span></div><div class="stx-lines"></div><span class="stx-caret">▌</span></div></div>
   <svg class="stx-thread"><path/></svg>
   <div class="stx-tip" hidden></div>
  </div>
  <div class="stx-foot"></div></div>`;
 document.body.appendChild(el);ST.el=el;
 el.querySelector('#stxFast').onclick=()=>{ST.speed=ST.speed>1?1:3;el.querySelector('#stxFast').classList.toggle('on',ST.speed>1)};
 el.querySelector('#stxSkip').onclick=()=>stSkip();
 // колесо над доской двигает камеру вверх-вниз (посмотреть начало ветки; следующий шаг вернёт камеру к кончику)
 el.querySelector('.stx-board').addEventListener('wheel',ev=>{ev.preventDefault();const c=ST.cam;c.y-=ev.deltaY;const cam=ST.el.querySelector('.stx-cam');cam.style.transition='';cam.style.transform=`translate(${c.x}px,${c.y}px) scale(${c.s})`;stThread()},{passive:false});
 // подсветка узел ↔ строка и карточка узла по наведению (делегирование: узлы и строки знают номер шага data-s)
 el.addEventListener('mouseover',ev=>{const c=ev.target.closest('[data-c]');if(c){stCloudTip(c.dataset.c,ev);return}const t=ev.target.closest('[data-s]');stHover(t?+t.dataset.s:null,ev)});
 el.addEventListener('mousemove',ev=>{if(ST&&ST.tip!=null)stTipPos(ev)});
 window.addEventListener('resize',stThread);
 el.querySelector('.stx-lines').parentElement.addEventListener('scroll',stThread);
 stLater(200,stNext)}

// ---------- лента ----------
function stNext(){if(!ST||ST.wait!=null)return;const s=ST.steps[ST.p];
 if(!s){stDone();return}
 const act=['I','II','III'][s.act||0];ST.el.querySelector('.stx-act').textContent=' · акт '+act;
 if(s.k==='fork'&&s.pick==null){ST.wait=ST.p;ST.waitN=s.n;ST.seen=ST.steps.slice(0,ST.p).map(x=>x.k+'|'+x.text);stForkOpen(s);stFoot();return}
 const go=()=>{ST.p++;stLater(ST_T.pause,stNext)};
 if(s.k==='fork')stForkResolve(s,go);else stScene(s,go)}

// Стереть доску и лист и проиграть шаги [0, upto) без анимации. upto не задан — до ближайшей невыбранной
//   развилки или до конца. Зовут: «Дописать до развилки» (stSkip) и возврат после выбора, если начало ленты изменилось.
function stRedraw(upto){ST.timers.forEach(clearTimeout);ST.timers=[];
 ['.stx-e','.stx-p','.stx-n','.stx-lines'].forEach(q=>ST.el.querySelector(q).innerHTML='');
 Object.assign(ST,{shown:-1,pn:[],nodes:[],lines:[],lastAct:undefined,focus:null,forkTw:null,p:0,fast:true});
 while(ST.p<ST.steps.length&&(upto==null||ST.p<upto)){const s=ST.steps[ST.p];if(s.k==='fork'&&s.pick==null)break;
  if(s.k==='fork')stForkResolve(s,()=>{});else stScene(s,()=>{});ST.p++}
 ST.fast=false;stScrollPage();stCam()}
// «Дописать до развилки»: без анимации до ближайшей невыбранной развилки или до конца (не остаётся недопечатанных строк)
function stSkip(){if(!ST||ST.wait!=null)return;stRedraw();stNext()}
function stForkClear(){(ST.forkTw||[]).forEach(x=>x.remove());ST.forkTw=null}

const SVGNS='http://www.w3.org/2000/svg',stEl=(tag,cls,attrs)=>{const e=document.createElementNS(SVGNS,tag);if(cls)e.setAttribute('class',cls);for(const k in attrs||{})e.setAttribute(k,attrs[k]);return e};
const stY=t=>40+t*ST_ROW,stX=x=>Math.round(x*ST_COL);
const stCloud=()=>ST.I.e2cloud;
// такт шага: у сцены — её такт; у вступления — 0; у эпилога (такта нет, акт III) — последний такт
const stTact=s=>{const C=stCloud();return s.t!=null?Math.min(s.t,C.T-1):(s.act===2?C.T-1:0)};

// Раскрыть ряды облака до такта t включительно (по одному, с ростом рёбер), затем done.
//   Ряд r: рёбра из r-1 (толщина ~ √доли историй), узлы-кружки (размер ~ √доли), узел игрока — кнопка с иконкой.
function stRows(t,done){const C=stCloud();if(ST.shown>=t){done();return}const r=++ST.shown,N=C.N;
 const ge=ST.el.querySelector('.stx-e'),gp=ST.el.querySelector('.stx-p'),gn=ST.el.querySelector('.stx-n'),pk=C.path[r];
 const nodeX=(row,key)=>{const n=(C.rows[row]||[]).find(n=>n.key===key);return n?stX(n.x):0};
 if(r>0)for(const [a,b,n] of C.edges[r]||[]){const x1=nodeX(r-1,a),x2=nodeX(r,b),y1=stY(r-1),y2=stY(r),my=(y1+y2)/2,mine=a===C.path[r-1]&&b===pk;
  const e=stEl('path',mine?'ce mine':'ce',{d:`M${x1} ${y1}C${x1} ${my} ${x2} ${my} ${x2} ${y2}`,'stroke-width':mine?4:(1+9*Math.sqrt(n/N)).toFixed(1)});
  (mine?gp:ge).appendChild(e);if(!ST.fast)stGrow(e)}
 for(const n of C.rows[r]||[]){if(n.key===pk)continue;const c=stEl('circle','cn'+(ST.fast?'':' pop'),{cx:stX(n.x),cy:stY(r),r:(3+10*Math.sqrt(n.n/N)).toFixed(1)});
  c.dataset.c=r+'|'+n.key;gn.appendChild(c)}
 const me=(C.rows[r]||[]).find(n=>n.key===pk)||{x:0,n:1};
 const g=stEl('g','sn path'+(ST.fast?'':' pop'),{transform:`translate(${stX(me.x)},${stY(r)})`});g.dataset.p=r;
 g.innerHTML=`<circle r="15"/><text class="si" y="5">•</text><text class="sc" x="-22" y="4" text-anchor="end"></text>`;gn.appendChild(g);
 const node={t:r,x:stX(me.x),y:stY(r),g,lines:[],n:me.n};ST.nodes.push(node);ST.pn[r]=node;
 if(ST.fast){stRows(t,done);return}stCam();stLater(ST_T.grow*0.7,()=>stRows(t,done))}
function stGrow(p){const L=p.getTotalLength();p.style.strokeDasharray=L;p.style.strokeDashoffset=L;p.getBoundingClientRect();
 p.style.transition=`stroke-dashoffset ${ST_T.grow/ST.speed}ms ease-out`;p.style.strokeDashoffset=0;stLater(ST_T.grow+30,()=>{p.style.strokeDasharray='';p.style.transition=''})}
// веточка непринятой дороги игрока: бледная точка вбок-вниз от узла, короткая подпись; полный текст по наведению
function stTwig(si,from,dx,label,tip){const b={x:from.x+dx,y:from.y+ST_ROW*0.55},my=(from.y+b.y)/2;
 const e=stEl('path','se dry',{d:`M${from.x} ${from.y+15}C${from.x} ${my} ${b.x} ${my} ${b.x} ${b.y-6}`});ST.el.querySelector('.stx-e').appendChild(e);if(!ST.fast)stGrow(e);
 const g=stEl('g','tw'+(ST.fast?' dry':''),{transform:`translate(${b.x},${b.y})`});g.dataset.s=si;g.dataset.tw=tip;
 g.innerHTML=`<circle r="6"/><text x="${dx>0?10:-10}" y="4" text-anchor="${dx>0?'start':'end'}">${esc(label.length>22?label.slice(0,21)+'…':label)}</text>`;
 ST.el.querySelector('.stx-n').appendChild(g);if(!ST.fast)stLater(ST_T.grow,()=>{g.classList.add('dry');e.classList.add('dried')});else e.classList.add('dried');return g}

const stLast=()=>ST.pn[ST.shown]||null;
const ST_ALT=f=>f.b?(f.ok?'если бы проиграл':'если бы выиграл'):(f.ok?'если бы сорвалось':'если бы вышло');
const ST_OUT=f=>f.b?(f.ok?'бой выигран':'бой проигран'):(f.ok?'удалось':'сорвалось');
// узел игрока такта получает иконку и подпись последнего главного шага (у «за кадром» — только если узел пуст)
function stMark(node,s,si){const icon=s.k==='fx'?ST_ICON.fx:(ST_ICON[s.kind]||'•');
 if(s.k!=='fx'||node.icon==null){node.icon=icon;node.g.querySelector('.si').textContent=icon;
  node.g.querySelector('.sc').textContent=(s.k==='fx'?'за кадром':(E2KIND[s.kind]||['Сцена'])[0])+' · '+node.t;node.g.dataset.s=si;
  node.g.classList.toggle('fx',s.k==='fx');if(!ST.fast){node.g.classList.remove('pop');node.g.getBoundingClientRect();node.g.classList.add('pop')}}
 if(s.fate)node.fate=s.fate}

// Сцена / сорвавшаяся попытка: раскрыть облако до её такта → (кубик) → иконка на узле игрока → строка на листе.
function stScene(s,done){ST.cur={p:ST.p};const si=ST.p,tt=stTact(s);
 stRows(tt,()=>{const node=ST.pn[tt];
  const land=()=>{stMark(node,s,si);stType(si,s,node,done)};
  if(!s.fate||ST.fast){land();return}
  // кубик у узла игрока: ряд облака уже раскрыт — видно, сколько историй ушло по другим дорогам
  const d=stEl('text','dice',{x:node.x+30,y:node.y-12});d.textContent='⚂';ST.el.querySelector('.stx-n').appendChild(d);stCam();
  const faces='⚀⚁⚂⚃⚄⚅';let k=0;const roll=()=>{if(!ST||!d.isConnected)return;d.textContent=faces[k++%6];if(k<9)stLater(ST_T.dice/9,roll)};roll();
  stLater(ST_T.dice,()=>{d.textContent=s.fate.ok?'⚅':'⚀';d.classList.add('set');const ti=stEl('title');ti.textContent='Случай: '+ST_OUT(s.fate);d.appendChild(ti);land()})})}

// Машинка: строка шага печатается на листе; у «за кадром» — карандашная пометка на полях
function stType(si,s,node,done){const box=ST.el.querySelector('.stx-lines');let p=s.merge?box.querySelector('.fkm:last-of-type'):null;
 const off=s.k==='fx';const line=document.createElement(off?'div':'span');line.dataset.s=si;line.className=off?'off':'ln';
 const pre=off?'за кадром: ':'',txt=(s.text||'').trim()+(off?'':' ');
 if(p&&s.merge){p.after(line)}else box.appendChild(line);
 // абзац на акт: перед первой строкой нового акта — пометка акта красным карандашом
 if(!off&&s.act!=null&&s.act!==ST.lastAct){ST.lastAct=s.act;const h=document.createElement('div');h.className='actm';h.textContent='Акт '+['I','II','III'][s.act];line.before(h)}
 ST.lines[si]=line;node.lines=(node.lines||[]).concat(si);ST.focus={node,line};
 if(ST.fast){line.textContent=pre+txt;done();return}
 const n=Math.max(1,Math.min(txt.length,Math.round(ST_T.typeMax/ST_T.char))),per=Math.max(1,Math.ceil(txt.length/n));let i=0;
 line.textContent=pre;const tick=()=>{i=Math.min(txt.length,i+per);line.textContent=pre+txt.slice(0,i);stScrollPage();stThread();if(i<txt.length)stLater(ST_T.char,tick);else done()};tick()}

// ---------- развилка игрока ----------
// Ждём выбора: облако раскрыто до такта перед развилкой; дороги — бледные точки под узлом игрока, карточки — внизу
function stForkOpen(s){stRows(Math.max(0,s.t-1),()=>{const prev=stLast();if(!prev||ST.wait==null)return;stForkClear();ST.forkTw=[];
 s.opts.forEach((o,j)=>{const dx=(j-(s.opts.length-1)/2)*ST_SIDE,b={x:prev.x+dx,y:prev.y+ST_ROW*0.6},my=(prev.y+b.y)/2;
  const e=stEl('path','se fkw',{d:`M${prev.x} ${prev.y+15}C${prev.x} ${my} ${b.x} ${my} ${b.x} ${b.y-9}`});ST.el.querySelector('.stx-e').appendChild(e);stGrow(e);
  const c=stEl('circle','fkdot',{cx:b.x,cy:b.y,r:9});ST.el.querySelector('.stx-n').appendChild(c);ST.forkTw.push(e,c)});stCam()})}
// Выбор сделан (игроком сейчас, раньше или героем): чужие дороги — засохшие веточки, у узла игрока красный ⑂
function stForkResolve(s,done){ST.cur={p:ST.p};stForkClear();const si=ST.p;
 stRows(Math.max(0,s.t-1),()=>{const prev=stLast();
  if(prev){s.opts.forEach((o,j)=>{if(j===s.pick)return;const dx=(j<s.pick?-1:1)*ST_SIDE*(1+Math.abs(j-s.pick)*0.4);
    stTwig(si,prev,dx,o,'Не выбрано: '+o+(s.alts&&s.alts[j]?'\n\nБыло бы: '+s.alts[j]:''))});
   const b=stEl('text','fkb',{x:prev.x+16,y:prev.y+24});b.textContent='⑂';b.dataset.s=si;ST.el.querySelector('.stx-n').appendChild(b)}
  const box=ST.el.querySelector('.stx-lines'),m=document.createElement('div');m.className='fkm';m.dataset.s=si;
  m.textContent='⑂ '+(s.by==='герой'?'герой сам':'ты')+': '+s.opts[s.pick];box.appendChild(m);ST.lines[si]=m;
  if(prev){prev.lines.push(si);prev.si=si}ST.focus={node:prev,line:m};stScrollPage();
  if(ST.fast){done();return}stCam();stLater(ST_T.pop+ST_T.pause,()=>{stThread();done()})})}

// ---------- камера и нитка ----------
// Камера: держит кончик ветки в нижней трети окна; в конце (ST.done) — всё дерево целиком
function stCam(){if(!ST)return;const svg=ST.el.querySelector('.stx-svg'),cam=ST.el.querySelector('.stx-cam'),W=svg.clientWidth||ST_VW,H=svg.clientHeight||ST_VH;
 let s=1,tx,ty;const last=stLast();
 // в конце — отъезд: всё облако и исходы в окно (по высоте и ширине), но не мельче 0,25; остальное — колесом мыши
 // Рамку берём у самого нарисованного (getBBox группы камеры): так в неё попадают и ряды облака, и исходы, и подписи.
 if(ST.done){const bb=cam.getBBox(),x0=bb.x-20,x1=bb.x+bb.width+20,y0=bb.y-10,h=bb.height+20;
  s=Math.max(0.25,Math.min(1,H/h,W/(x1-x0)));tx=W/2-(x0+x1)/2*s;ty=h*s<=H?(H-h*s)/2-y0*s:16-y0*s}
 else{tx=W*0.5-(last?last.x:0);ty=H*0.6-(last?last.y:0)}
 cam.style.transition=ST.fast?'':'transform .55s ease';cam.style.transform=`translate(${tx}px,${ty}px) scale(${s})`;
 ST.cam={x:tx,y:ty,s};stLater(600,stThread)}
function stScrollPage(){const pg=ST.el.querySelector('.stx-page');pg.scrollTop=pg.scrollHeight}
// Красная нитка от активного узла (или наведённого) к его строке на листе. Координаты — экранные (getBoundingClientRect).
function stThread(){if(!ST)return;const f=ST.hl!=null?{node:ST.nodes.find(n=>(n.lines||[]).includes(ST.hl)),line:ST.lines[ST.hl]}:ST.focus;
 const path=ST.el.querySelector('.stx-thread path');if(!f||!f.node||!f.line){path.setAttribute('d','');return}
 const box=ST.el.querySelector('.stx-main').getBoundingClientRect(),a=f.node.g.getBoundingClientRect(),rs=f.line.getClientRects(),b=rs[0]||f.line.getBoundingClientRect();
 const pg=ST.el.querySelector('.stx-page').getBoundingClientRect();
 const x1=a.right-box.left,y1=a.top+a.height/2-box.top,x2=Math.max(pg.left-box.left+6,b.left-box.left-2),y2=Math.min(Math.max(b.top+b.height/2,pg.top+8),pg.bottom-8)-box.top,mx=(x1+x2)/2;
 path.setAttribute('d',`M${x1} ${y1}C${mx} ${y1+18} ${mx} ${y2-18} ${x2} ${y2}`)}

// ---------- наведение ----------
function stHover(si,ev){if(!ST)return;const tw=ev&&ev.target.closest('[data-tw]');
 ST.el.querySelectorAll('.hl').forEach(x=>x.classList.remove('hl'));
 if(si==null){ST.hl=null;ST.tip=null;ST.el.querySelector('.stx-tip').hidden=true;stThread();return}
 const s=ST.steps[si];ST.hl=si;
 ST.el.querySelectorAll(`[data-s="${si}"]`).forEach(x=>x.classList.add('hl'));
 // узел-развилка, на который смёрджена сцена: подсветить и её строку
 // узел игрока этого шага: подсветить его и ВСЕ строки такта (на узле их бывает несколько)
 const owner=ST.nodes.find(n=>(n.lines||[]).includes(si));if(owner){owner.g.classList.add('hl');owner.lines.forEach(k=>ST.lines[k]&&ST.lines[k].classList.add('hl'))}
 // карточка узла
 const tip=ST.el.querySelector('.stx-tip');let h='';
 if(tw)h=`<b>${esc(tw.querySelector('text').textContent)}</b><p>${esc(tw.dataset.tw).replace(/\n/g,'<br>')}</p>`;
 else if(s&&s.k==='fork')h=`<b>⑂ Развилка ${s.n+1}</b><p>${s.pick!=null?esc((s.by==='герой'?'Герой выбрал: ':'Ты выбрал: ')+s.opts[s.pick]):'ждёт выбора'}</p>`;
 else if(s)h=(owner?`<p class="small mute">Такт ${owner.t} · этим путём прошли ${owner.n} из ${stCloud().N} историй</p>`:'')+`<b>${s.k==='fx'?'✗ Попытка · за кадром':esc((E2KIND[s.kind]||['Сцена'])[0])}${s.t!=null?' · такт '+s.t:''}</b><p>${esc(s.text||'')}</p>${s.fate?`<p class="small">⚂ Случай: ${ST_OUT(s.fate)}. ${esc(ST_ALT(s.fate))}: ${esc(s.fate.alt)}</p>`:''}`;
 tip.innerHTML=h;tip.hidden=!h;ST.tip=si;stTipPos(ev);stThread()}
function stTipPos(ev){const tip=ST.el.querySelector('.stx-tip');if(tip.hidden||!ev)return;const box=ST.el.querySelector('.stx-main').getBoundingClientRect();
 tip.style.left=Math.min(box.width-300,ev.clientX-box.left+14)+'px';tip.style.top=Math.max(0,ev.clientY-box.top+14)+'px'}

// карточка узла облака: сколько историй здесь прошло, в каком состоянии, чем чаще всего был занят такт
function stCloudTip(id,ev){const [t,key]=id.split('|'),C=stCloud(),n=(C.rows[+t]||[]).find(n=>n.key===key);if(!n)return;
 ST.el.querySelectorAll('.hl').forEach(x=>x.classList.remove('hl'));ST.hl=null;
 const st=['целей добыто: '+n.g,n.w?'герой ранен':'',n.a?'злодей настороже':''].filter(Boolean).join(' · ');
 const tip=ST.el.querySelector('.stx-tip');tip.innerHTML=`<b>Такт ${t} · ${n.n} из ${C.N} историй</b><p class="small">${st}</p>${n.top.length?'<p>Чаще всего здесь:</p>'+n.top.map(([l,k])=>`<p class="small">• ${esc(l)} <span class="mute">${Math.round(100*k/n.n)}%</span></p>`).join(''):''}`;
 tip.hidden=false;ST.tip=id;stTipPos(ev);stThread()}
// Исходы под облаком: «победа · 152 из 200», исход игрока — красный, к нему — красная нитка от последнего узла
function stEnds(){const C=stCloud(),y=stY(C.T)+10,last=stLast(),gn=ST.el.querySelector('.stx-n'),k=C.ends.length;
 C.ends.forEach((e,i)=>{const x=(last?last.x:0)+(i-(k-1)/2)*150,mine=e.end===C.end;
  if(last){const my=(last.y+y)/2;const p=stEl('path',mine?'ce mine':'ce',{d:`M${last.x} ${last.y+15}C${last.x} ${my} ${x} ${my} ${x} ${y-12}`,'stroke-width':mine?4:(1+9*Math.sqrt(e.n/C.N)).toFixed(1)});ST.el.querySelector(mine?'.stx-p':'.stx-e').appendChild(p)}
  const g=stEl('g','endc'+(mine?' mine':''),{transform:`translate(${x},${y})`});
  g.innerHTML=`<rect x="-66" y="-12" width="132" height="34" rx="6"/><text y="2" text-anchor="middle">${esc(e.end)}</text><text class="n" y="16" text-anchor="middle">${e.n} из ${C.N}${mine?' · твоя':''}</text>`;gn.appendChild(g)})}

// ---------- низ: карточки выбора / итог ----------
function stFoot(){if(!ST)return;const foot=ST.el.querySelector('.stx-foot'),s=ST.steps[ST.p];
 if(ST.wait!=null&&s&&s.k==='fork'){foot.innerHTML=`<div class="stx-q"><b>Развилка ${s.n+1} · акт ${['I','II','III'][s.act]||'I'}.</b> Куда свернёт ${esc(ST.I.hero)}?</div>
  <div class="stx-cards">${s.opts.map((o,i)=>`<button class="stx-card" data-act="efork" data-v="${i}"><span class="ic">${['↖','↓','↗'][i]||'→'}</span>${esc(o)}${i===s.auto?'<span class="small mute"> · так решил бы сам герой</span>':''}</button>`).join('')}</div>
  <div class="row"><button class="mini" data-act="eauto">Пусть решает герой (до конца)</button></div>`;return}
 if(ST.done&&ST.m.F){foot.innerHTML=ideaDoneHTML(ST.m.F,1);return}
 foot.innerHTML=`<div class="small mute">${ST.done?'':'Машинка стучит… наведи на узел или строку, чтобы увидеть связь.'}</div>`}

// Конец: камера отъезжает на всё дерево, лист — весь синопсис, внизу итог идеи
function stDone(){if(!ST)return;ST.fast=true;stRows(stCloud().T-1,()=>{});ST.fast=false;stEnds();ST.done=true; /* остаток облака — сразу, без роста */ST.focus=null;ST.el.classList.add('done');ST.el.querySelector('.stx-act').textContent=' · готово';
 ST.el.querySelector('.stx-caret').hidden=true;stFoot();stCam();stThread()} // stCam после stFoot: панель итога ужимает доску, мерить надо уже её
