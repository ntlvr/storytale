// =====================================================================================
// СИМУЛЯТОР БАЛАНСА · report.js — сводка и HTML-отчёт по runs.jsonl
// -------------------------------------------------------------------------------------
// node tools/sim/balance/report.js [dist/balance] [выводы.html]
//   читает <папка>/runs.jsonl (из run.js), пишет <папка>/summary.json и <папка>/report.html.
//   Необязательный второй файл — готовый HTML-кусок «Выводы и правки» (пишется руками после прогона),
//   вставляется в отчёт сверху.
// Что считает (по каждому стилю, медиана и разброс p25–p75 по забегам):
//   графики по возрасту: деньги в кронах 1930 г. (лог. шкала), известность, сумма навыков, число книг;
//   вехи: первая книга, ушёл с работы, все навыки 99, известность 100, известность >100, 1 млн кр;
//   книги: сколько, средние критики/читатели, доля по уровням издательств, застрявшие рукописи;
//   дерево: как часто берут каждый узел (никогда = кандидат в «мёртвые»), к какому возрасту;
//   перки S (привязываются сами): у каких стилей и как часто — проверка, что условия ловят «свой» стиль.
// Графики — чистый SVG без библиотек (отчёт = один файл, открывается где угодно, публикуется артефактом).
// =====================================================================================
const fs=require('fs'),path=require('path');
const dir=path.resolve(process.argv[2]||'dist/balance');const notes=process.argv[3]?fs.readFileSync(process.argv[3],'utf8'):'';
const STY=require('./styles.json');
const TREE=JSON.parse(fs.readFileSync(path.join(__dirname,'../../../prototypes/ekonomika/skill-tree.json'),'utf8'));
const runs=fs.readFileSync(path.join(dir,'runs.jsonl'),'utf8').trim().split('\n').map(l=>JSON.parse(l)).filter(r=>!r.fatal);
const styles=Object.keys(STY).filter(k=>k!=='_'&&runs.some(r=>r.style===k));
// ---- статистика ----
const q=(a,p)=>{a=a.filter(x=>x!=null&&isFinite(x)).sort((x,y)=>x-y);if(!a.length)return null;const i=(a.length-1)*p,lo=Math.floor(i),hi=Math.ceil(i);return a[lo]+(a[hi]-a[lo])*(i-lo)};
const med=a=>q(a,.5),mean=a=>{a=a.filter(x=>x!=null);return a.length?a.reduce((s,x)=>s+x,0)/a.length:null};
// возраст, когда метрика впервые достигла порога (по срезам раз в 13 недель); null — не достиг
const firstAge=(r,f)=>{const s=r.samples.find(f);return s?s.age:null};
const S={};
for(const st of styles){const R=runs.filter(r=>r.style===st);const n=R.length;const len=Math.max(...R.map(r=>r.samples.length));
 const series=key=>{const m=[],lo=[],hi=[],age=[];for(let i=0;i<len;i++){const v=R.map(r=>r.samples[i]&&r.samples[i][key]).filter(x=>x!=null);if(!v.length)continue;age.push(R.find(r=>r.samples[i]).samples[i].age);m.push(med(v));lo.push(q(v,.25));hi.push(q(v,.75))}return {age,m,lo,hi}};
 const books=R.flatMap(r=>r.books);
 const ms=(f)=>{const v=R.map(f);const ok=v.filter(x=>x!=null);return {med:med(ok),p25:q(ok,.25),p75:q(ok,.75),hit:ok.length,n}};
 S[st]={n:STY[st].n,d:STY[st].d,runs:n,errs:R.reduce((a,r)=>a+r.errs.length,0),errSample:R.flatMap(r=>r.errs).slice(0,5),
  series:{moneyR:series('moneyR'),fame:series('fame'),sk:series('sk'),books:series('books'),lvl:series('lvl'),fan:series('fan'),insp:series('insp')},
  mile:{firstBook:ms(r=>r.books.length?Math.min(...r.books.map(b=>b.age)):null),quit:ms(r=>r.quitW!=null?20+r.quitW/52:null),
   sk99:ms(r=>firstAge(r,s=>s.skMin>=99)),crown90:ms(r=>firstAge(r,s=>s.skMax>=90)),fame100:ms(r=>firstAge(r,s=>s.fame>=100)),fameOver:ms(r=>r.fameOver!=null?20+r.fameOver/52:null),
   million:ms(r=>firstAge(r,s=>s.moneyR>=1e6)),lvl99:ms(r=>firstAge(r,s=>s.lvl>=99))},
  fin:{moneyR:med(R.map(r=>r.moneyR)),moneyRlo:q(R.map(r=>r.moneyR),.25),moneyRhi:q(R.map(r=>r.moneyR),.75),fame:med(R.map(r=>r.fame)),fameMax:Math.max(...R.map(r=>r.fame)),books:med(R.map(r=>r.books.length)),
   lit:mean(books.map(b=>b.lit)),read:mean(books.map(b=>b.read)),tiers:[-1,0,1,2].map(t=>books.filter(b=>b.tier===t).length/Math.max(1,books.length)),
   stuck:med(R.map(r=>r.stuck)),burn:mean(R.map(r=>r.burnouts)),debtW:med(R.map(r=>r.debtW)),bohW:mean(R.map(r=>r.bohW>0?1:0)),maxInsp:med(R.map(r=>r.maxInsp)),
   readN:med(R.map(r=>r.readN)),ordN:med(R.map(r=>r.ordN)),combos:mean(R.map(r=>r.combos.length)),edu:mean(R.map(r=>r.edu.length)),copiesMax:Math.max(0,...books.map(b=>b.copies)),
   earlyBooks:med(R.map(r=>r.books.filter(b=>b.age<35).length))},
  tree:Object.fromEntries(TREE.nodes.map(x=>[x.id,R.filter(r=>r.tree[x.id]!=null).length/n])),
  treeAge:Object.fromEntries(TREE.nodes.map(x=>[x.id,med(R.map(r=>r.tree[x.id]!=null?20+r.tree[x.id]/52:null).filter(v=>v!=null))])),
  perkS:(()=>{const c={};R.forEach(r=>r.perks.filter(p=>p.t==='S').forEach(p=>{c[p.n]=(c[p.n]||0)+1}));for(const k in c)c[k]/=n;return c})(),
  perkAll:(()=>{const c={};R.forEach(r=>r.perks.forEach(p=>{c[p.t+':'+p.n]=(c[p.t+':'+p.n]||0)+1}));for(const k in c)c[k]/=n;return c})()}}
const ver=runs[0]&&runs[0].ver;
fs.writeFileSync(path.join(dir,'summary.json'),JSON.stringify({ver,runs:runs.length,styles:S},null,1));
// ---- HTML ----
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const fmt=(x,d=0)=>x==null?'—':Number(x).toLocaleString('ru-RU',{maximumFractionDigits:d,minimumFractionDigits:0});
const big=x=>x==null?'—':x>=1e9?fmt(x/1e9,1)+' млрд':x>=1e6?fmt(x/1e6,1)+' млн':x>=1e4?fmt(x/1e3,0)+' тыс':fmt(x);
const COL=['#257de0','#f47230','#00b894','#f2a600','#ee7fac','#008a17'],COLD=['#338ced','#e76624','#00a888','#d28e05','#e24d8b','#0aac23'];
// lineChart: медианы стилей по возрасту, полоса p25–p75 у наведённого/выбранного стиля не рисуется (чтобы не мешать) — разброс в подсказке
function lineChart(id,title,key,{log=false,yMax=null,ref=null,unit=''}={}){
 const W=640,H=260,L=52,Rm=12,T=14,B=30;const all=styles.flatMap(s=>S[s].series[key].m);const mx=yMax??Math.max(1,...all);
 const yv=v=>log?Math.log10(Math.max(1,v)):v;const y1=log?Math.ceil(yv(mx)):mx;
 const X=a=>L+(a-20)/50*(W-L-Rm),Y=v=>T+(1-yv(v)/y1)*(H-T-B);
 let g='';const ticks=log?Array.from({length:y1+1},(_,i)=>Math.pow(10,i)).filter((_,i)=>i%Math.ceil((y1+1)/6)===0):[0,.25,.5,.75,1].map(f=>Math.round(mx*f));
 for(const t of ticks)g+=`<line x1="${L}" x2="${W-Rm}" y1="${Y(t)}" y2="${Y(t)}" class="grid"/><text x="${L-6}" y="${Y(t)+4}" class="tick" text-anchor="end">${big(t)}</text>`;
 for(const a of [20,30,40,50,60,70])g+=`<text x="${X(a)}" y="${H-10}" class="tick" text-anchor="middle">${a}</text>`;
 if(ref)g+=`<line x1="${L}" x2="${W-Rm}" y1="${Y(ref.v)}" y2="${Y(ref.v)}" class="ref"/><text x="${W-Rm}" y="${Y(ref.v)-5}" class="tick" text-anchor="end">${esc(ref.t)}</text>`;
 styles.forEach((s,i)=>{const z=S[s].series[key];g+=`<path d="${z.age.map((a,j)=>(j?'L':'M')+X(a).toFixed(1)+' '+Y(z.m[j]).toFixed(1)).join('')}" class="ln" style="stroke:var(--s${i+1})" data-s="${i}"/>`});
 const data={styles:styles.map(s=>S[s].n),age:S[styles[0]].series[key].age,v:styles.map(s=>S[s].series[key]),unit};
 return `<figure class="chart" id="${id}"><figcaption>${esc(title)}</figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}">${g}<line class="cross" y1="${T}" y2="${H-B}" x1="-10" x2="-10"/><rect x="${L}" y="${T}" width="${W-L-Rm}" height="${H-T-B}" fill="transparent" class="hit"/></svg><div class="tip"></div><script type="application/json">${JSON.stringify(data)}</script></figure>`}
const legend=`<div class="legend">${styles.map((s,i)=>`<span><i style="background:var(--s${i+1})"></i>${esc(S[s].n)}</span>`).join('')}</div>`;
const mrow=(lab,k,unit='')=>`<tr><th>${lab}</th>${styles.map(s=>{const m=S[s].mile[k];return `<td>${m.hit?fmt(m.med,1)+(m.hit<m.n?` <span class="mute">(${m.hit}/${m.n})</span>`:''):'<span class="mute">никогда</span>'}</td>`}).join('')}</tr>`;
const frow=(lab,f)=>`<tr><th>${lab}</th>${styles.map(s=>`<td>${f(S[s].fin,S[s])}</td>`).join('')}</tr>`;
const pct=x=>x==null?'—':Math.round(x*100)+'%';
// дерево: по веткам, узлы с долей забегов (по всем стилям), никогда не взятые — отдельным списком
const BR=Object.fromEntries(TREE.branches.map(b=>[b.id,b.n]));
const nodeAll=n=>mean(styles.map(s=>S[s].tree[n.id]));
const realNodes=TREE.nodes.filter(n=>BR[n.b]);const TOTAL=realNodes.reduce((a,n)=>a+n.c*n.mx,0);
const never=realNodes.filter(n=>nodeAll(n)===0);
const rare=realNodes.filter(n=>{const v=nodeAll(n);return v>0&&v<.1});
const byBranch=TREE.branches.map(b=>{const N=realNodes.filter(n=>n.b===b.id);return {b,N,never:N.filter(n=>nodeAll(n)===0).length,took:mean(N.map(nodeAll))}});
const perkNames=[...new Set(styles.flatMap(s=>Object.keys(S[s].perkS)))].sort();
const html=`<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Чернила · симулятор баланса (${esc(ver)})</title><meta name="claude:search" content="Отчёт симулятора баланса экономики игры про писателя: боты-стили проживают жизнь автора с 20 до 70 лет сотни раз. Графики денег, известности, навыков и книг по возрасту, таблицы вех и итогов, частота узлов дерева умений и перков, выводы и список предлагаемых правок.">
<style>
.viz-root{color-scheme:light;--bg:#faf7f0;--surface-1:#fffdf8;--text-primary:#1f1b16;--text-secondary:#6b6258;--grid:#e8e1d4;--accent:#9b2c2c;${COL.map((c,i)=>`--s${i+1}:${c};`).join('')}}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--bg:#16130f;--surface-1:#1f1b16;--text-primary:#efe9df;--text-secondary:#a39a8c;--grid:#3a342c;--accent:#e07a7a;${COLD.map((c,i)=>`--s${i+1}:${c};`).join('')}}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--bg:#16130f;--surface-1:#1f1b16;--text-primary:#efe9df;--text-secondary:#a39a8c;--grid:#3a342c;--accent:#e07a7a;${COLD.map((c,i)=>`--s${i+1}:${c};`).join('')}}
body{margin:0}.viz-root{background:var(--bg);color:var(--text-primary);font:15px/1.5 Georgia,'PT Serif',serif;padding:24px;max-width:1080px;margin:auto}
h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:32px 0 8px;border-bottom:1px solid var(--grid);padding-bottom:4px}h3{font-size:16px;margin:18px 0 6px}
.mute{color:var(--text-secondary)}.small{font-size:13px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:16px}
.chart{margin:0;background:var(--surface-1);border:1px solid var(--grid);border-radius:6px;padding:10px;position:relative}
figcaption{font-weight:bold;font-size:14px;margin-bottom:4px}svg{width:100%;height:auto;display:block}
.grid{stroke:var(--grid);stroke-width:1}.tick{fill:var(--text-secondary);font:11px system-ui,sans-serif}.ref{stroke:var(--accent);stroke-dasharray:4 4;stroke-width:1.5}
.ln{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}.ln.dim{opacity:.15}.cross{stroke:var(--text-secondary);stroke-width:1}
.tip{position:absolute;pointer-events:none;background:var(--surface-1);border:1px solid var(--grid);border-radius:4px;padding:6px 8px;font:12px system-ui,sans-serif;display:none;box-shadow:0 2px 8px #0002;z-index:2}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;margin:8px 0;font:13px system-ui,sans-serif}.legend span{cursor:pointer}.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}
table{border-collapse:collapse;width:100%;font:13px system-ui,sans-serif;background:var(--surface-1)}th,td{border-bottom:1px solid var(--grid);padding:5px 8px;text-align:left;vertical-align:top}thead th{font-weight:600}
.notes{background:var(--surface-1);border-left:4px solid var(--accent);padding:4px 18px 10px;border-radius:4px}
.chips span{display:inline-block;border:1px solid var(--grid);border-radius:10px;padding:1px 8px;margin:2px;font:12px system-ui,sans-serif}
details{margin:6px 0}summary{cursor:pointer}
</style></head><body><div class="viz-root">
<h1>Чернила · симулятор баланса экономики</h1>
<p class="mute">Прототип ${esc(ver)} · ${runs.length} забегов 20 → 70 лет (${styles.length} стилей × ${S[styles[0]].runs}) · боты жмут те же кнопки, что игрок · медианы по забегам, в подсказке разброс p25–p75 · код: <code>tools/sim/balance/</code></p>
${notes?`<div class="notes">${notes}</div>`:''}
<h2>Кривые по возрасту</h2>${legend}
<div class="grid2">
${lineChart('c-money','Деньги, кроны 1930 г. (без инфляции), лог. шкала','moneyR',{log:true})}
${lineChart('c-fame','Известность (обычный потолок 100)','fame',{ref:{v:100,t:'потолок 100'},yMax:Math.min(2000,Math.max(...styles.flatMap(s=>S[s].series.fame.m)))})}
${lineChart('c-sk','Сумма навыков (5 × 1–99)','sk',{ref:{v:420,t:'цель v73 к 70: ≈ 90+80+80+75+75'}})}
${lineChart('c-books','Вышло книг (накопительно)','books')}
</div>
<h2>Вехи: медианный возраст</h2>
<p class="small mute">В скобках — в скольких забегах вообще случилось (если не во всех).</p>
<table><thead><tr><th></th>${styles.map(s=>`<th>${esc(S[s].n)}</th>`).join('')}</tr></thead><tbody>
${mrow('Первая книга вышла','firstBook')}${mrow('Ушёл с работы (живёт письмом)','quit')}${mrow('Коронный навык 90','crown90')}${mrow('Все навыки 99','sk99')}${mrow('Уровень автора 99','lvl99')}${mrow('Известность 100','fame100')}${mrow('Известность выше 100','fameOver')}${mrow('1 млн кр (в ценах 1930)','million')}
</tbody></table>
<h2>Итог к 70 годам</h2>
<table><thead><tr><th></th>${styles.map(s=>`<th>${esc(S[s].n)}</th>`).join('')}</tr></thead><tbody>
${frow('Деньги (1930 г.), медиана',f=>big(f.moneyR)+`<br><span class="mute">${big(f.moneyRlo)}–${big(f.moneyRhi)}</span>`)}
${frow('Известность, медиана / макс',f=>fmt(f.fame)+' / '+big(f.fameMax))}
${frow('Книг всего / до 35 лет',f=>fmt(f.books)+' / '+fmt(f.earlyBooks))}
${frow('Средние оценки: критики / читатели',f=>fmt(f.lit)+' / '+fmt(f.read))}
${frow('Где изданы: сам / 0 / 1 / 2 уровень',f=>f.tiers.map(pct).join(' / '))}
${frow('Рекорд тиража одной книги',f=>big(f.copiesMax))}
${frow('Застряло рукописей (некуда слать)',f=>fmt(f.stuck))}
${frow('Недель в долгу / выгораний',f=>fmt(f.debtW)+' / '+fmt(f.burn,1))}
${frow('Пик вдохновения / был «Богемой»',f=>big(f.maxInsp)+' / '+pct(f.bohW))}
${frow('Прочитано книг / заказов / комбо',f=>fmt(f.readN)+' / '+fmt(f.ordN)+' / '+fmt(f.combos,1))}
${frow('Ступеней образования',f=>fmt(f.edu,1))}
${frow('Ошибок в забегах',(f,s)=>s.errs?`<b>${s.errs}</b>`:'0')}
</tbody></table>
<h2>Дерево умений</h2>
<p class="small">Доля забегов, где узел взяли (среднее по стилям). Всё дерево стоит ${TOTAL} очков, а уровень автора даёт максимум ~98, так что за жизнь берут около ${Math.round(98/TOTAL*100)}% дерева. Боты тратят очки сразу и дёшево-первым в своих ветках, поэтому «ни разу» здесь — в основном дорогие ульты (10 очков) и узлы за развилками, а не обязательно «мёртвые». Число серым — медианный возраст покупки.</p>
<table><thead><tr><th>Ветка</th><th>Узлов</th><th>Берут в среднем</th><th>Ни разу</th></tr></thead><tbody>${byBranch.map(x=>`<tr><td>${esc(x.b.n)}</td><td>${x.N.length}</td><td>${pct(x.took)}</td><td>${x.never}</td></tr>`).join('')}</tbody></table>
<h3>Боты ни разу не взяли (${never.length})</h3><div class="chips">${never.map(n=>`<span title="${esc(n.d)}">${esc(BR[n.b])}: ${esc(n.n)} · ${n.c} оч.</span>`).join('')}</div>
<h3>Редко, меньше 10% забегов (${rare.length})</h3><div class="chips">${rare.map(n=>`<span title="${esc(n.d)}">${esc(BR[n.b])}: ${esc(n.n)} · ${pct(nodeAll(n))}</span>`).join('')}</div>
<details><summary>Все узлы по стилям</summary><table><thead><tr><th>Узел</th>${styles.map(s=>`<th>${esc(S[s].n)}</th>`).join('')}</tr></thead><tbody>${realNodes.map(n=>`<tr><td>${esc(BR[n.b])}: ${esc(n.n)}</td>${styles.map(s=>`<td>${pct(S[s].tree[n.id])}${S[s].treeAge[n.id]?` <span class="mute">${fmt(S[s].treeAge[n.id])}</span>`:''}</td>`).join('')}</tr>`).join('')}</tbody></table></details>
<h2>Перки S (привязываются сами за стиль игры)</h2>
<p class="small">Доля забегов стиля, где перк прилип к 70 годам. Хороший перк стиля ловит «своего» и редко — чужих.</p>
<table><thead><tr><th>Перк</th>${styles.map(s=>`<th>${esc(S[s].n)}</th>`).join('')}</tr></thead><tbody>${perkNames.map(p=>`<tr><td>${esc(p)}</td>${styles.map(s=>`<td>${pct(S[s].perkS[p]||0)}</td>`).join('')}</tr>`).join('')}</tbody></table>
<h2>Как играют боты</h2><table><tbody>${styles.map(s=>`<tr><th>${esc(S[s].n)}</th><td>${esc(S[s].d)}</td></tr>`).join('')}</tbody></table>
<p class="small mute">Не покрыто ботами: мебель и питомцы, прислуга, транспорт, аукцион/букинист/редкие находки, своё дело (лейтгейм), разбор книг, сжигание. Подробно: tools/sim/balance/README.md.</p>
</div>
<script>
// подсказка: вертикаль на возрасте под курсором, значения всех стилей (медиана и p25–p75); клик по легенде — выделить стиль
document.querySelectorAll('.chart').forEach(f=>{const d=JSON.parse(f.querySelector('script').textContent),svg=f.querySelector('svg'),tip=f.querySelector('.tip'),cr=f.querySelector('.cross'),hit=f.querySelector('.hit');
 const fm=x=>x>=1e9?(x/1e9).toFixed(1)+' млрд':x>=1e6?(x/1e6).toFixed(1)+' млн':x>=1e4?Math.round(x/1e3)+' тыс':Math.round(x).toLocaleString('ru-RU');
 hit.addEventListener('mousemove',e=>{const r=svg.getBoundingClientRect(),vb=svg.viewBox.baseVal,x=(e.clientX-r.left)/r.width*vb.width;const L=52,W=640,Rm=12;const age=20+(x-L)/(W-L-Rm)*50;
  let j=0;d.age.forEach((a,i)=>{if(Math.abs(a-age)<Math.abs(d.age[j]-age))j=i});const X=L+(d.age[j]-20)/50*(W-L-Rm);cr.setAttribute('x1',X);cr.setAttribute('x2',X);
  tip.innerHTML='<b>'+d.age[j].toFixed(1)+' лет</b><br>'+d.styles.map((s,i)=>{const v=d.v[i];return v.m[j]==null?'':'<span style="color:var(--s'+(i+1)+')">■</span> '+s+': <b>'+fm(v.m[j])+'</b> <span style="opacity:.6">('+fm(v.lo[j])+'–'+fm(v.hi[j])+')</span>'}).join('<br>');
  tip.style.display='block';const px=(e.clientX-f.getBoundingClientRect().left);tip.style.left=Math.min(px+14,f.clientWidth-230)+'px';tip.style.top='30px'});
 hit.addEventListener('mouseleave',()=>{tip.style.display='none';cr.setAttribute('x1',-10);cr.setAttribute('x2',-10)})});
let sel=null;document.querySelectorAll('.legend span').forEach((sp,i)=>sp.addEventListener('click',()=>{sel=sel===i?null:i;document.querySelectorAll('.ln').forEach(l=>l.classList.toggle('dim',sel!=null&&+l.dataset.s!==sel))}));
</script></body></html>`;
fs.writeFileSync(path.join(dir,'report.html'),html);console.log('отчёт:',path.join(dir,'report.html'),'·',runs.length,'забегов');
