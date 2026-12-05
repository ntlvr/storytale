// Выгрузка «каста» жанров e2 из сборки битвы для экономики:
//   python3 build.py && node tools/sim/e2_cast_dump.js dist/bitva-na-stranice.html prototypes/ekonomika/e2-cast.json
// Берёт живые библии базы (SIMF_*) по жанру так же, как cast() в e2ui/adapter.js, плюс архетипы и веса,
// чтобы экономика могла прогонять движок e2 без старой базы.
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
(async()=>{const [src,out]=process.argv.slice(2);
const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(/^https?:/,r=>r.abort());
await p.goto('file://'+path.resolve(src));await p.waitForTimeout(500);
const r=await p.evaluate(()=>{const res={};
 for(const g of ['fantasy','detective']){simUseGenre(g);
  const H={},V={},C={},D={},HA={},VA={},VG={};
  for(const k in SIMF_HEROES){const h=SIMF_HEROES[k];H[k]={full:h.full,f:h.f,close:h.close,elder:h.elder,past:h.past,end:h.end,start:h.start};HA[k]=h.arch}
  for(const k in SIMF_VILLAINS){const v=SIMF_VILLAINS[k];
   V[k]={full:v.full,f:v.f,M:v.M,M1:v.M1,L:v.L,weak:Object.fromEntries(Object.entries(v.weak).map(([w,x])=>[w,{secret:x.secret,has:x.has}])),
    goals:Object.fromEntries(Object.entries(v.goals).map(([q,x])=>[q,{aim:x.aim,done:x.done,why:x.why,quote:x.quote}]))};
   VA[k]=v.arch;VG[k]=Object.fromEntries(Object.entries(v.goals).map(([q,x])=>[q,{arch:x.arch||null,take:(x.conds||[]).some(c=>c.take)}]))}
  const pre='comp-'+g+'-';for(const k in BOOK_NOUNS.ru)if(k.startsWith(pre))C[k.slice(pre.length)]=BOOK_NOUNS.ru[k];
  const DH={};for(const k in SIMF_DESIRE){const d=SIMF_DESIRE[k];D[k]={name:d.name,intro:d.intro,res:d.res,meet:d.meet,epi:d.epi};DH[k]=d.hook}
  res[g]={cast:{H,V,C,D},heroArch:HA,villArch:VA,villGoals:VG,desireHook:DH,fate:{w:SIMF_FATE.w,vYield:SIMF_FATE.vYield,t:SIMF_FATE.t}}}
 res.arch=Object.fromEntries(Object.entries(SIMF_ARCH).map(([k,a])=>[k,{n:a.n||a.name||k,w:a.w}]));res.goalW=SIMF_GOALW;return res});
fs.writeFileSync(out,JSON.stringify(r,null,1));console.log('ok',out,fs.statSync(out).size,'байт',errs.length?errs:'');await b.close()})();
