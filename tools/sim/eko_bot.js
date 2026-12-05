// бот прототипа экономики: node tools/sim/eko_bot.js dist/ekonomika.html [недель]. Один seed, случайные клики + тики; хэш состояния сравнивать между сборками
const {chromium}=require('playwright');const crypto=require('crypto');
(async()=>{const file=process.argv[2],weeks=+(process.argv[3]||520);
const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
await p.addInitScript(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648};
 window.claude={hot:{snapshot(f){window.__S=f}}};localStorage.clear()});
await p.route('**/fonts.googleapis.com/**',r=>r.abort());
await p.goto('file://'+require('path').resolve(file));
const r=await p.evaluate(async(weeks)=>{const st=document.querySelector('[data-act="start"]');st.click();
 const skip=/^(reset|spd|help|quit|start|cont)$/;let clicks=0;
 for(let w=0;w<weeks;w++){render();
  const bs=[...document.querySelectorAll('[data-act]')].filter(e=>!e.disabled&&e.tagName!=='INPUT'&&!skip.test(e.dataset.act));
  for(let k=0;k<3&&bs.length;k++){const e=bs[Math.floor(Math.random()*bs.length)];if(document.body.contains(e)){e.click();clicks++}}
  const S=__S();if(S.ended)break;for(let d=0;d<7;d++)dayTick();weekTick()}
 render();const S=__S();return {w:S.w,money:Math.round(S.money),books:S.books.length,stage:S.stage,job:S.job.p+'/'+S.job.lvl,clicks,json:JSON.stringify(S),html:document.body.innerHTML.length}},weeks);
console.log(JSON.stringify({w:r.w,money:r.money,books:r.books,stage:r.stage,job:r.job,clicks:r.clicks,html:r.html,hash:crypto.createHash('md5').update(r.json).digest('hex'),errs}));
await b.close()})();
