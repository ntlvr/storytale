// дерево умений в прототипе экономики: node tools/sim/eko_tree.js dist/ekonomika.html [скриншоты-в-папку]
// 1) набирает опыт до 99 ур. и берёт всё, что можно (по веткам, жадно), 2) гоняет 10 лет со случайными кликами, 3) снимает экраны веток
const {chromium}=require('playwright');(async()=>{const file=process.argv[2],shots=process.argv[3];
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:900}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
await p.addInitScript(()=>{let s=4242;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648};window.claude={hot:{snapshot(f){window.__S=f}}};localStorage.clear()});
await p.route('**/fonts.googleapis.com/**',r=>r.abort());await p.goto('file://'+require('path').resolve(file));
const r=await p.evaluate(()=>{const {TREE,tOn,tPts,tGenre}=__T,A=__A;document.querySelector('[data-act="start"]').click();const S=__S();S.axp=1e9;S.tpE=600;let got=[],loop=1;
 while(loop){loop=0;for(const n of TREE.nodes){if(!tWhyNot(n)){tBuy(n.id);got.push(n.id);loop=1}}}
 const out={lvl:alv(),pts:tPts(),taken:Object.keys(S.tree).length,blocked:TREE.nodes.filter(n=>!tGenre(n)&&!tOn(n.id)).map(n=>n.n)};
 const skip=/^(reset|spd|help|quit|start|cont|treset)$/;
 for(let w=0;w<520;w++){render();const bs=[...document.querySelectorAll('[data-act]')].filter(e=>!e.disabled&&e.tagName!=='INPUT'&&!skip.test(e.dataset.act));
  for(let k=0;k<3&&bs.length;k++){const e=bs[Math.floor(Math.random()*bs.length)];if(document.body.contains(e))e.click()}
  if(!S.book&&S.ideas.length)A.take({v:S.ideas[0].id});if(!S.book&&!S.ideas.length){S.insp=Math.max(S.insp,70);A.idea({v:genresOpen()[0]});if(S.modal&&S.modal.kind==='battle'){let g=0;while(!S.modal.F&&g++<50)A.bpick({v:0});A.bkeep();S.modal=null}}
  if(S.book&&S.book.phase==='rewrite'){A.finish();if(S.modal)A.title({v:0});S.modal=null}
  if(S.ended)break;for(let d=0;d<7;d++)dayTick();weekTick()}
 out.after={hist:(S.hist||[]).length,book:S.book?S.book.phase+(S.book.paused?"-p":"")+S.book.cards.filter(c=>c.done).length:null,ideas:S.ideas.length,w:S.w,books:S.books.length,mss:S.mss.length,insp:Math.round(S.insp),fame:Math.round(S.fame),money:Math.round(S.money),ash:S.ash,spd:pfx('spd'),cap_:pfx('cap',S.book&&S.book.g)};
 return out});
console.log(JSON.stringify(r,null,0));
if(shots){require('fs').mkdirSync(shots,{recursive:true});await p.evaluate(()=>{const S=__S();S.tab='tree';S.modal=null;render()});
 for(const br of ['craft','read','life','home','market','fame','genres']){await p.evaluate(br=>{const {TREE}=__T;const S=__S();S.tbr=br;S.tsel=TREE.nodes.find(n=>n.b===br&&n.k===2)?.id||null;S.tz=0.8;render()},br);await p.screenshot({path:`${shots}/${br}.png`})}}
console.log('errs',errs.slice(0,5));await b.close()})();
