const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR '+String(e))); p.on('console', m => { if (m.type()==='error' && !/404|Failed to load/.test(m.text())) errs.push(m.text()); });
  await p.goto('file://' + __dirname + '/' + (process.argv[2]||'v119d.html')); await p.waitForTimeout(1500);
  await p.addScriptTag({content: fs.readFileSync('harness.js','utf8')});
  const runs = []; const H=["oscar","nora","glenn"], V=["self","time","past"];
  const N = +(process.argv[3]||30), G = process.argv[4]||"drama";
  for (let i=0;i<N;i++){ const sk = 1+ (i%10); runs.push({genre:G, hero:(G==="drama"?H:G==="detective"?["inspector","reporter","coroner"]:["knight","archer","shepherd"])[i%3], villain:(G==="drama"?V:G==="detective"?["widow","banker","professor"]:["wizard","darkknight","orc"])[Math.floor(i/3)%3], seed:1000+i*17, skills:{creativity:sk,plot:sk,chars:sk,dialog:sk,style:sk}}); }
  const out = await p.evaluate(c => window.__batch(c), {runs});
  fs.writeFileSync('out_'+G+'_'+(process.argv[2]||'v119d.html')+'.json', JSON.stringify(out,null,1));
  const er = out.filter(x=>x.err); console.log('runs', out.length, 'errors', er.length, er.slice(0,2).map(x=>x.err.slice(0,600)));
  console.log('page errs', errs.slice(0,5));
  const sh={}; out.forEach(x=>{ if(!x.err) sh[x.shape]=(sh[x.shape]||0)+1; }); console.log(sh);
  await b.close();
})();
