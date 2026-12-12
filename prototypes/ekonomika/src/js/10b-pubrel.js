// ===================== ИЗДАТЕЛИ: любимые жанры, отношения, заказы (v54, PV) =====================
// S.rel[pi] 0..100 (старт REL0). Растёт: контракт, книга отбила аванс, сданный заказ. Падает: отказ от предложения,
// обидный торг, книга не отбила аванс, сорванный заказ. Раз в квартал на 1 пункт тянется к REL0.
// Влияние: шанс принятия (relAcc) и аванс (relAdv). С отношений REL_ORD издатель сам приходит с ЗАКАЗОМ:
// жанр из его любимых, минимальная редкость его яруса, срок, часть аванса сразу. Сдал — аванс ×1,3 и без рассмотрения.
const REL0=25,REL_ORD=55,ORD_K=1.3,ORD_UP=[60,150,400];
const pFav=(p,g)=>(p.favs||[]).includes(g);
const favTxt=p=>(p.favs||[]).join(', ').toLowerCase();
const relGet=pi=>{const r=S.rel||{};return r[pi]==null?REL0:r[pi]};
function relAdd(pi,d,why){if(pi==null||pi<0||!PUBS[pi]||PUBS[pi].own)return;const r=S.rel=S.rel||{};const a=relGet(pi);if(d>0&&tOn(TN.pet))d*=2;r[pi]=cl(a+d,0,100);
 if(why&&Math.round(r[pi])!==Math.round(a))log(`${PUBS[pi].n}: ${why} (отношения ${d>0?'+':''}${Math.round(r[pi]-a)}, теперь ${Math.round(r[pi])}).`)}
const relAcc=pi=>PUBS[pi]&&PUBS[pi].own?0:(relGet(pi)-REL0)/250;
const relAdv=pi=>PUBS[pi]&&PUBS[pi].own?1:1+(relGet(pi)-REL0)/250;
const relName=v=>v<15?'на ножах':v<35?'знают по имени':v<55?'тепло':v<75?'ждут рукописей':'свой автор';
const relBar=pi=>{const v=relGet(pi);return `<span class="bar" title="${relName(v)}"><i style="width:${v}%;background:${v<15?'var(--red)':v>=REL_ORD?'var(--ok)':'var(--sep)'}"></i></span> <span class="small mute num">${Math.round(v)}</span>`};
function pordOffer(pi){const p=PUBS[pi];const G=(p.favs||[]).filter(g=>genresOpen().includes(g));if(!G.length)return;const g=pick(G);const req=[2,3,4][p.tier];
 const up=Math.round(ORD_UP[p.tier]*em()*(1+S.fame/200)*relAdv(pi)/5)*5;const wk=ri(52,78);
 mail({kind:'pord',act:1,po:{pi,g,req,up,wk},text:`${p.n} заказывает книгу: ${g}, не ниже «${RAR[req][0]}», срок ${wk} нед. Сразу ${kr(up)}, при сдаче аванс ×${String(ORD_K).replace('.',',')} без рассмотрения. Сорвёшь — вернёшь деньги и испортишь отношения.`})}
function pordAccept(mid){const m=S.mail.find(x=>x.id===mid);if(!m||S.pord)return;const o=m.po;S.mail=S.mail.filter(x=>x!==m);
 S.pord={pi:o.pi,g:o.g,req:o.req,up:o.up,due:S.w+o.wk,w:S.w};S.money+=o.up;incWrite(o.up);log(`Взял заказ ${PUBS[o.pi].n}: ${o.g}, срок до ${dateStr(S.pord.due)}. Получено ${kr(o.up)}.`,1)}
function pordDecline(mid){const m=S.mail.find(x=>x.id===mid);if(!m)return;S.mail=S.mail.filter(x=>x!==m);relAdd(m.po.pi,-3,'обиделись, что не взял заказ')}
const pordFits=ms=>S.pord&&ms.stat==='desk'&&!ms.subs.length&&ms.g===S.pord.g;
function pordDeliver(msId){const ms=S.mss.find(m=>m.id===msId);if(!ms||!pordFits(ms))return;const O=S.pord;const p=PUBS[O.pi];
 if(ms.r<O.req){relAdd(O.pi,-8,`вернули «${ms.title}»: «не дотягивает до заказанного»`);ms.rej.push(O.pi);return}
 const o=offerFor(p,ms);o.eds=edGen(O.pi,ms,'pord');o.adv=Math.max(0,Math.round((o.adv*ORD_K-O.up)/5)*5);S.pord=null;signOffer(ms,o);relAdd(O.pi,15,'заказ сдан');pcInc('pordN')}
function pubRelWeek(){
 if(S.pord&&S.w>=S.pord.due){const O=S.pord;S.pord=null;S.money-=O.up;relAdd(O.pi,-25,'сорван заказ');log(`Заказ ${PUBS[O.pi].n} сорван: вернул ${kr(O.up)}.`,1)}
 if(S.w%13===0)for(const k in S.rel||{}){const v=S.rel[k];if(v>REL0&&!tOn(TN.pet))S.rel[k]=v-1;else if(v<REL0)S.rel[k]=v+1}
 if(!S.pord&&!S.mail.some(m=>m.kind==='pord'))PUBS.forEach((p,pi)=>{const v=relGet(pi);if(p.own||v<REL_ORD||S.mail.some(m=>m.kind==='pord'))return;if(Math.random()<.015*(1+(v-REL_ORD)/45))pordOffer(pi)})}
