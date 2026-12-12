// ===================== ИЗДАТЕЛИ =====================
function pubReq(p,ms){let req=[2,3,4][p.tier];if(p.tier===0&&pFav(p,ms.g))req=1;let extra=true;
 if(p.tier===1)extra=(S.fan||0)>=200||S.fame>=20;if(p.tier===2)extra=ms.lit>=65||S.fame>=60;return{req,extra}}
function acceptP(p,ms){if(bkOn('monte')&&(PC().monte||{})[PUBS.indexOf(p)])return .97;const {req,extra}=pubReq(p,ms);const e=eqEff();if(ms.r<req||!extra)return .02;
 return cl(.55+.15*(ms.r-req)+S.fame/300+(pFav(p,ms.g)?.1:0)+relAcc(PUBS.indexOf(p))+(S.job.p==='typo'?.05:0)+(S.job.on&&S.job.p==='hotel'?[0,0,0,.03,.05][S.job.lvl]:0)+e.pub/100+storyPub()+pfx('acc',ms)/100+(cabOn('r_pulp')&&p.tier>=1?-.2:0)+(cabOn('r_pcat')&&S.pcatP===PUBS.indexOf(p)?.3:0)+((PC().pubHate||{})[PUBS.indexOf(p)]?-.3:0),.08,.95)}
function submit(msId,pi){const ms=S.mss.find(m=>m.id===msId);if(!ms||ms.subs.length>=3||ms.subs.some(s=>s.pi===pi))return;
 const cost=1*em();if(S.money<cost)return;S.money-=cost;
 ms.subs.push({pi,due:cabOn('r_phone')?S.w+1:S.w+ri(2,8)-(S.job.p==='typo'?1:0)+(S.house===8?2:0)});ms.stat='sent';log(`Рукопись «${esc(ms.title)}» ушла в ${PUBS[pi].n} (марки и перепечатка ${kr(cost)}).`)}
function hint(ms,p){const w=GEN[ms.g].w,T=SK.reduce((a,k)=>a+ms.P[k],0)||1;let worst=SK[0],wv=9;SK.forEach(k=>{const v=(ms.P[k]/T)/w[k];if(v<wv){wv=v;worst=k}});
 const H={cre:'всё это мы уже где-то читали',plot:'сюжет буксует во втором акте',char:'герой картонный',dia:'диалоги деревянные',sty:'написано серо, глазу не за что зацепиться'};
 if(!pFav(p,ms.g)&&Math.random()<.4)return `${ms.g.toLowerCase()} не наш профиль`;if(ms.r<2&&Math.random()<.5)return 'рукопись сырая, правьте и приходите';return H[worst]}
// v40 (PV): известность сильно поднимает продажи: ×(1+известность/40) — на 100 ×3,5; от старта считается и бэклист
// v57 (PV): фанаты — один общий пул автора (S.fan), без жанров. Читающая публика страны READERS растёт с годами (3 млн в 1930 → 12 млн в 1980).
// Прирост фанатов ×(1−F/READERS)²: чем больше уже твоих, тем труднее новые. На старте продаж новую книгу берёт FAN_BUY доля фанатов; старт не больше LAUNCH_MAX всей публики (плавно, через 1−e^(−x)).
const READ0=3e6,READ_Y=1.8e5,LAUNCH_MAX=.25,FAN_BUY=.6;const readers=()=>READ0+READ_Y*Math.max(0,year()-1930);const fanRoom=()=>Math.pow(Math.max(0,1-(S.fan||0)/readers()),2);
const fameSales=ms=>ms&&ms.ps?1:1+S.fame/40;
function projCopies(ms,ad){const d=demand(ms.g);const trend=d>=70?1.5:d<30?.6:1;const q=.4+1.2*Math.pow(ms.read/100,1.5);const P=((S.fan||0)*FAN_BUY+ad*(d/50)*trend*q)*fameSales(ms);const R=readers()*LAUNCH_MAX;const start=R*(1-Math.exp(-P/R));const dec=Math.min(.93,.5+.42*ms.read/100);return {start,dec,total:start+start/4*dec/(1-dec)}}
function offerFor(p,ms){const t=p.tier;const pc=projCopies(ms,AD[t]).total;const adv=Math.round(ADVK[t]*pc*.35*em()*ROY[t]*(1+S.fame/200)*(1+pfx('adv')/100)*relAdv(PUBS.indexOf(p))*((PC().monte||{})[PUBS.indexOf(p)]&&bkOn('monte')?1.5:1)*rnd(.85,1.15)/5)*5;if(PC().monte)delete PC().monte[PUBS.indexOf(p)];const par=(S.cab||[]).includes('p_parrot')&&Math.random()<.05;if(par)log(`Попугай ляпнул при редакторе ${p.n} такое, что аванс урезали на 10%.`,1);const pi=PUBS.indexOf(p),E=edOf(pi);const luck=E&&E.luck&&Math.random()<.1;if(luck)log(`${p.n}: мадам Крейн разложила карты на «${esc(ms.title)}» — выпала удача, аванс ×1,3.`);
 const o={pi,adv:Math.max(20,Math.round(adv*(par?.9:1)*(E?E.adv:1)*(luck?1.3:1)/5)*5),roy:(E?E.roy:ROY[t])+pfx('roy')/100,ad:AD[t]*(E?E.ad:1),lead:E?E.lead:LEAD[t],parts:E?E.parts:3,tier:t,haggled:false};o.eds=edGen(pi,ms);return o}
function signOffer(ms,o){const r0=relGet(o.pi);ms.pub=o;ms.stat='signed';ms.subs=[];o.paid=0;relAdd(o.pi,8,'подписан контракт');
 const one=o.parts===1;const part=bookInc(one?o.adv:o.adv/3,1);S.money+=part;(PC().pubN=PC().pubN||{})[o.pi]=(PC().pubN[o.pi]||0)+1;if(bkOn('stulya')&&Math.random()<.1){S.money-=part;log(`${PUBS[o.pi].n} «передумал» и потребовал первую часть аванса назад.`,1)}o.paid=one?3:1;incWrite(part);const E=edOf(o.pi);o.next=S.w+4+(E&&E.late||0);o.release=S.w+o.lead;
 log(`Подписан контракт с ${PUBS[o.pi].n}: аванс ${kr(o.adv)} ${one?'сразу целиком':'тремя частями'}, роялти ${Math.round(o.roy*100)}%. Выход через ${o.lead} нед.`,1);
 if(!S.own.includes('fee')&&!S.books.length&&!S.mss.some(m=>m!==ms&&m.pub)){S.own.push('fee');log('Первый гонорар не потратил, а вставил в рамку. Новый талисман в магазине.',1)}
 if(o.eds&&o.eds.length&&!ultim())edStart(ms,o.eds.map(d=>Object.assign({},d)));
 else if(E&&!ultim()&&Math.random()<(r0>=REL_ORD?0:r0>=35?.04:.12+(35-r0)/100))o.lateEd=S.w+ri(1,3)}
const SELFC=()=>200*em();
function selfPub(ms){const c=SELFC();if(S.money<c)return;S.money-=c;ms.pub={pi:-1,adv:0,roy:.25,ad:250+S.fame*8,lead:3,tier:-1,paid:3,release:S.w+3};ms.stat='signed';ms.subs=[];
 log(`«${esc(ms.title)}» издаётся за свой счёт: ${kr(c)} в типографию. Выход через 3 недели.`,1)}
// v35 (PV): хвост продаж. Бэклист: у хорошей книги продажи не падают ниже «пола» (доля стартовой недели),
// у классики (эпическая+ или читатели 85+) пол почти не тает. Новый релиз подтягивает старые книги: фанаты докупают.
function tailFloor(b){const q=b.read/100;if(q<.4&&b.r<5)return 0;return b.sale.start/4*(.01+.06*Math.pow(cl((q-.4)/.6,0,1),1.5)+(b.r>=6?.03:0))}
const tailKeep=b=>{if(lateOn('l_shop'))return 1;const k=b.r>=6||b.read>=85||(bkOn('idiot')&&b.lit>=70)?.9995:.996;return metroKeep(perkOn('metro')?1-(1-k)/2:k)};
function release(ms){const o=ms.pub;const g=ms.g;const d=demand(g);if(perkOn('pseudo')&&ms.lit<50){ms.ps=1;log(`«${esc(ms.title)}» выходит под псевдонимом: твоё имя тут ни при чём.`)}
 if(!PC().plag&&readN()>=10&&ms.lit<50&&Math.random()<.3){PC().plag=1;S.fame=Math.max(0,S.fame-3);log(`Критик написал, что «${esc(ms.title)}» подозрительно похожа на одну классическую книгу. −3 известности. А ведь сработало...`,1)}
 const trend=d>=70?1.5:d<30?.6:1;
 const pc=projCopies(ms,o.ad);const start=pc.start*rnd(.85,1.15)*(ms.col?(bkOn('zhivago')?1.2:.7):1)*relStartK(ms,d)*(1+(ms.edSale||0));
 let dec=pc.dec;if(ms.r>=6&&Math.random()<.5)dec=.97;
 ms.stat='sale';ms.sale={wk:0,start,dec,last:0,total:0,earned:0,paidRoy:0,price:.35*em(),relW:S.w};
 let pulled=0;for(const b of S.books){const s=b.sale;if(!s)continue;const add=start/4*.05*(b.g===g?1:.5)*(.4+b.read/100);s.bump=(s.bump||0)+add;pulled+=add;if(s.done&&add>=15){s.done=false;s.back=1;log(`«${esc(b.title)}» допечатали: новая книга напомнила о ней.`)}}
 S.sat[g]+=(3+rnd(0,5))*(tOn(TN.niche)?.5:1);S.lastG[g]=S.w;if(inWave(g)){pcInc('waveRun');pcInc('waveN')}else PC().waveRun=0;
 S.books.push(ms);S.mss=S.mss.filter(m=>m!==ms);
 ms.relReal=S.realMs;
 ms.revs=[];ms.revDue=S.w+ri(2,3);
 log(`Книга «${esc(ms.title)}» вышла! Спрос на ${g.toLowerCase()} ${d}${trend>1?' (в тренде, ×1,5)':trend<1?' (не сезон, ×0,6)':''}.`,1);
 runHook('onRelease',{ms});const E=edOf(o.pi);if(E&&E.fame){S.fame+=E.fame;log(`«${esc(ms.title)}» вышла у ${PUBS[o.pi].n}: престиж, +${E.fame} известности.`)}
 if(S.stage<3&&o.pi>=0){S.stage=3;stageMsg()}}
function incWrite(x){S.totalEarnedWrite+=x;S.wIncCur=(S.wIncCur||0)+x}

