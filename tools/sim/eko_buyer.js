// покупатель: node tools/sim/eko_buyer.js dist/ekonomika.html <seed> <профессия> <навыки>: играет разумно (навыки не ниже N, вдохновение не ниже 70), копит и покупает список по порядку; в конце — когда что купил
// пилот: играет «разумно», ничего не покупает, пишет доход по годам
const {chromium}=require('playwright');(async()=>{const file=process.argv[2],seed=+(process.argv[3]||7),prof=process.argv[4]||'wait',buy=process.argv[5]||'';
const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
await p.addInitScript((seed)=>{let s=seed;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648};window.claude={hot:{snapshot(f){window.__S=f}}};localStorage.clear()},seed);
await p.route('**/fonts.googleapis.com/**',r=>r.abort());await p.goto('file://'+require('path').resolve(file));
const r=await p.evaluate(async([prof,buy])=>{document.querySelector('[data-act="start"]').click();const S=__S();const LV=+buy||0;if(LV)for(const k in S.sk)S.sk[k]=Math.max(S.sk[k],LV);const A=__A;const rows=[];A.food({v:0});let y0=0,e0=0,m0=S.money,spent=0;
 const q=s=>[...document.querySelectorAll(s)].filter(e=>!e.disabled);
 for(let w=0;w<52*(LV?20:50)&&!S.ended;w++){render();
  if(!S.job.on&&!S.search)A.seek({v:prof});
  if(S.job.on)A.promo();if(S.house===3&&S.money>40)A.house({v:0});
  if(!S.read){if(S.libB.length)A.libb({v:S.libB[0]})}
  if(S.modal&&S.modal.kind==='battle'){while(!S.modal.F)A.bpick({v:0});A.bkeep();S.modal=null}
  if(S.modal&&S.modal.kind==='title'){A.title({v:0});S.modal=null}
  if(!S.book&&S.ideas.length)A.take({v:S.ideas[0].id});
  if(!S.book&&!S.ideas.length&&S.insp>50){const g=S.lastIdeaG||genresOpen()[0];A.idea({v:genresOpen().includes(S.crown)?g:g});if(S.modal&&S.modal.kind==='battle'){while(!S.modal.F)A.bpick({v:0});A.bkeep();S.modal=null}}
  if(S.book&&!S.book.paused&&(S.insp<15||S.money<15))A.pauseb();if(S.book&&S.book.paused&&S.insp>65&&S.money>30)A.pauseb();
  if(S.book&&S.book.phase==='rewrite'){A.finish();if(S.modal)A.title({v:0});S.modal=null}
  for(const ms of S.mss)if(ms.stat==='desk'&&!ms.subs.length){if(S.pord&&ms.g===S.pord.g)A.pordgive({v:ms.id});if(ms.stat!=='desk')continue;const L=__X.PUBS.map((pp,i)=>[i,pp]).filter(([i,pp])=>!pp.own&&!ms.rej.includes(i)).map(([i,pp])=>[i,acceptP(pp,ms)]).sort((a,b)=>b[1]-a[1]).slice(0,3);if(!L.length||L[0][1]<.1){A.self&&0;continue}for(const [i] of L)A.sub({m:ms.id,v:i})}
  for(const m of S.mail.slice()){if(!S.mail.includes(m))continue;if(m.kind==='offer')A.acc({v:m.id});else if(m.kind==='perk')A.pdec({v:m.id});else if(m.kind==='pord')A.pordacc({v:m.id});else if(m.kind==='mentor')A.dec({v:m.id});else if(m.kind==='column')A.col({v:m.id})}
  if(LV){S.insp=Math.max(S.insp,70);for(const k in S.sk)S.sk[k]=Math.max(S.sk[k],LV)}if(LV){const L=[['buy','tw'],['cab','bed'],['buy','gl2'],['buy','mug3'],['house',1],['cab','desk'],['buy','w_port'],['buy','c_suit'],['buy','etw'],['house',2],['cab','f_oak'],['cab','f_fire'],['buy','c_half'],['hirest','n_typist'],['buyveh','v_car'],['house',9],['hirest','n_butler'],['house',11],['latebuy','l_pub']];
   window.__bought=window.__bought||{};for(const [a,v] of L){const k=a+':'+v;if(__bought[k])continue;const m0=S.money,h0=S.house,st0=JSON.stringify([S.own,S.cab,S.staff,S.veh,S.late]);if(S.money>(a==='house'&&v===1?400:60))A[a]({v});if(S.money!==m0||S.house!==h0||JSON.stringify([S.own,S.cab,S.staff,S.veh,S.late])!==st0){__bought[k]=(1930+S.w/52).toFixed(1)+' ('+Math.round(m0-S.money)+' кр)'}break}}
  const mb=S.money;for(let d=0;d<7;d++)dayTick();weekTick();
  if(S.w%52===0){const yr=1930+S.w/52;rows.push([yr,Math.round(S.money),Math.round(S.money-y0),Math.round((S.totalEarnedWrite||0)-e0),Math.round(salary()),Math.round(weekCost()),S.books.length,S.stage,S.job.p+'/'+S.job.lvl,Math.round(S.fame)]);y0=S.money;e0=S.totalEarnedWrite||0}}
 return rows.concat([[JSON.stringify(window.__bought||{}),S.house,S.cab.join(),S.store.join(),S.own.join()]])},[prof,buy]);
console.log('год | деньги | Δ за год | письмо за год | зп/нед | расход/нед | книг | ступень | работа | изв');for(const x of r)console.log(x.join(' | '));console.log(errs.slice(0,3));await b.close()})();
