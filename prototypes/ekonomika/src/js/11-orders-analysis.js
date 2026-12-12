// ===================== ЗАКАЗЫ =====================
// v33 (PV): фильтр «Лучшие предложения» — ожидаемый заработок в час; копеечные заказы прячутся и реже попадают на доску
function ordExp(o){const r=rarIdx(o.sk.reduce((a,k)=>a+sk(k),0)/o.sk.length*8+12);const pay=(o.pay[0]+(o.pay[1]-o.pay[0])*Math.pow(r/8,1.5))*em();return {pay,ph:pay/o.h}}
const ORD_CUT=.4; // «копеечный» = меньше 40% от лучшего доступного кр/ч
function ordBestPh(L){return Math.max(0,...L.filter(o=>ordLv(o.sk)>=(o.req||1)).map(o=>ordExp(o).ph))}
function refreshBoard(){let pool=ORD.filter(o=>o.ok(S)&&cliOk(o.c));if(!pool.length){S.board=[];return}const n=3+(S.job.p==='rep'?1:0)+(S.fame>=30?1:0)+(eqOn('r_typew')?2:0);S.board=[];
 if(S.ordBest){const best=ordBestPh(pool);const good=pool.filter(o=>ordExp(o).ph>=best*ORD_CUT);if(good.length)pool=good}
 const can=pool.filter(o=>ordLv(o.sk)>=o.req);
 for(let i=0;i<n;i++){const o=i===0&&can.length?pick(can):pick(pool);S.board.push({id:++S.uid,c:o.c,t:o.id,n:o.n,h:o.h,sk:o.sk,pay:o.pay,jr:o.jr,req:o.req,g:pick(genresOpen())})}}
// v37 (PV): рассказы значимы — известность, фанаты жанра, +3% к принятию книги за принятый рассказ (до +15%),
// и сборник: от 5 принятых несобранных рассказов можно собрать книгу и отнести издателям.
const storyPub=()=>Math.min(.15,.03*(S.stories||0));
const storyFree=()=>(S.pubSt||[]).filter(x=>!x.rej&&!x.col);
const COL_MIN=5,COL_MAX=8;
function makeCollection(){const L=storyFree().sort((a,b)=>b.r-a.r).slice(0,COL_MAX);if(L.length<COL_MIN)return;
 const gc={};L.forEach(x=>gc[x.g]=(gc[x.g]||0)+1);const g=Object.keys(gc).sort((a,b)=>gc[b]-gc[a])[0];
 const r=Math.min(8,Math.round(L.reduce((a,x)=>a+x.r,0)/L.length)+(L.length>=COL_MAX?1:0));const sc=Math.min(100,RAR[r][1]+5);
 const P={};SK.forEach(k=>P[k]=GEN[g].w[k]*100);const best=L.find(x=>x.n);
 const title=best?`«${best.n}» и другие рассказы`:`Рассказы (${L.length})`;
 const ms={id:++S.uid,title:title.replace(/[«»]/g,''),g,seam:0,ac:[],combos:[],col:1,syn:[`Сборник из ${L.length} рассказов, напечатанных в журналах.`],lit:sc,read:sc,r,P,match:100,ideaR:r,
  cards:L.map(x=>({name:'Рассказ: '+(x.n||'рассказ на заказ'),tier:x.r,pts:{}})),raw:false,done:S.w,stat:'desk',subs:[],rej:[],pub:null};
 L.forEach(x=>x.col=1);S.mss.push(ms);
 log(`<b>Собран сборник «${esc(ms.title)}»</b>: ${L.length} рассказов, ${RAR[r][0].toLowerCase()}. Неси издателям.`,1);S.tab='pub'}
const ordLv=ks=>Math.floor(ks.reduce((a,k)=>a+sk(k),0)/ks.length+1e-9);
function ordXPtxt(O){return ' · опыт '+O.sk.map(k=>SKS[k]+' +'+(O.h/O.sk.length*1.2*XPK*(S.crown?(k===S.crown?CROWN:OTHER):1)).toFixed(1)).join(', ')}
function finishOrder(){const O=S.order;S.order=null;S.ordN=(S.ordN||0)+1;if(O.tw!=null&&S.w-O.tw<=1)pcInc('fastOrd');checkStyle();const def=ORD.find(x=>x.id===O.t)||{};
 const sc=(O.sk.reduce((a,k)=>a+sk(k),0)/O.sk.length*8+12+rnd(-10,12)+(O.bonus||0))*(O.jr?1+pfx('storySc')/100:1);const r=Math.min(8,rarIdx(sc)+(O.jr&&tOn(TN.brevity)?1:0));
 const jr=O.jr;
 if(!jr&&r<1&&Math.random()<.6){log(`«${esc(O.n)}»: заказчик прочитал, поморщился и не заплатил${ordXPtxt(O)}.`);return}
 if(jr&&r<jr&&Math.random()<.75&&!(Math.random()*100<pfx('storyAcc'))){pcInc('stRej');checkStyle();(S.pubSt=S.pubSt||[]).push({n:O.title||null,g:O.g,r,pay:0,w:S.w,mag:O.t==='prest'?'«Литературный вестник»':'«Пёстрый журнал»',idea:!!O.title,rej:RAR[jr][0]});log(`«${esc(O.n)}» вернули: ${RAR[r][0].toLowerCase()}, журналу нужно хотя бы ${RAR[jr][0].toLowerCase()}${ordXPtxt(O)}.`);return}
 if(jr)PC().stRej=0;const pay=(O.pay[0]+(O.pay[1]-O.pay[0])*Math.pow(r/8,1.5))*em()*(1+pfx('ordPay')/100)*(jr?1+pfx('storyPay')/100:1);S.money+=pay;incWrite(pay);
 let ex='';
 if(jr){S.stories++;S.bestStory=Math.max(S.bestStory,r);(S.pubSt=S.pubSt||[]).push({n:O.title||null,g:O.g,r,pay,w:S.w,mag:O.t==='prest'?'«Литературный вестник»':'«Пёстрый журнал»',idea:!!O.title});const f=Math.round(20+r*15);S.fan=(S.fan||0)+f;ex=` · +${f} фанатов`;if(O.t==='prest'){S.fame+=2;ex+=' · +2 известности'}else{S.fame+=.5;ex+=' · +0,5 известности'}if(S.stories<=5)ex+=` · редакторы издательств тебя запомнили (+${Math.round(storyPub()*100)}% к принятию книги)`}
 if(O.t==='review'){S.insp=Math.min(inspCap(),S.insp+5);ex=' · +5 вдохновения'}
 if(O.t==='ghost'&&Math.random()<.06){S.fame=Math.max(0,S.fame-8);ex=' · ой, авторство всплыло: скандал, −8 известности'}
 if(O.t==='script'){S.fame+=4;ex=' · +4 известности'}
 log(`${esc(O.n)}: ${RAR[r][0].toLowerCase()}, заплатили ${kr(pay)}${ex}${ordXPtxt(O)}.`,1);
 if(S.stage<2&&S.stories>=3){S.stage=2;stageMsg()}}

function finishTest(){const T=S.test;S.test=null;const C=CLIENTS.find(c=>c.id===T.c);
 const sc=testBase(C)+rnd(-10,12);const r=rarIdx(sc);
 if(r>=C.pass){S.cli[C.id]={st:'ok'};log(`<b>${esc(C.n)} берёт тебя!</b> Тестовое вышло ${RAR[r][0].toLowerCase()}. Их заказы теперь будут на доске.`,1);mail({kind:'info',act:1,text:`${C.n}: тестовое принято, можно брать их заказы.`});
  const extra=ORD.filter(o=>o.c===C.id&&o.ok(S));if(extra.length&&S.board.length<6){const o=pick(extra);S.board.push({id:++S.uid,c:o.c,t:o.id,n:o.n,h:o.h,sk:o.sk,pay:o.pay,jr:o.jr,req:o.req,g:pick(genresOpen())})}}
 else{S.cli[C.id]={st:'fail',cd:S.w+13};log(`${esc(C.n)} отказал после тестового: ${RAR[r][0].toLowerCase()}, а ждали ${RAR[C.pass][0].toLowerCase()}+. Снова можно через 13 недель.`,1)}}
function workOrders(H){let used=0;
 if(S.column){const t=Math.min(H,5/7);H-=t;used+=t;S.column.acc=(S.column.acc||0)+t}
 if(S.test&&H>0){const T=S.test;const C=CLIENTS.find(c=>c.id===T.c);const use=Math.min(H,C.th-T.done);T.done+=use;used+=use;H-=use;for(const k of C.sk)addXP(k,use/C.sk.length*1.2);if(T.done>=C.th-0.001)finishTest()}
 if(S.order&&H>0){const O=S.order;const om=1+pfx('ordSpd')/100;const use=Math.min(H,(O.h-O.done)/om);O.done+=use*om;used+=use;for(const k of O.sk)addXP(k,use/O.sk.length*1.2*(1+pfx('ordXP')/100));if(O.done>=O.h-0.001)finishOrder()}
 return used}

// разбор купленной прочитанной книги: часы текущего дела, опыт обоим навыкам книги, один раз на книгу
const anH=b=>Math.round(b.h*1.5);
const anOk=b=>b.own?!S.anDone[b.id]:S.shelfB.includes(b.id)&&(S.readDone[b.id]||0)>0&&!S.anDone[b.id];
// v44 (PV): свои изданные книги стоят в шкафу, их можно разобрать — опыта в 1,5 раза больше
const OWN_K=1.5;
// Сжечь рукопись (моя механика по просьбе PV): половина опыта разбора сразу, катарсис вдохновения, «пепел» навсегда +1% шанса тира (до +10)
function unburn(){if(!bkOn('master')||S.w-(PC().unburnW||-999)<260||!(S.burntMs||[]).length)return;const ms=S.burntMs.pop();ms.stat='desk';ms.subs=[];ms.rej=[];ms.burnAsk=0;S.mss.push(ms);PC().unburnW=S.w;log(`<b>Рукописи не горят:</b> «${esc(ms.title)}» снова на столе. Пепел остался.`,1)}
const ASH_MAX=10,ashTier=()=>(perkOn('burner')?Math.min(50,5*(S.ash||0)):Math.min(ASH_MAX,S.ash||0))*ashPow();
function burnMs(id){const ms=S.mss.find(m=>m.id===id);if(!ms||ms.stat==='signed'||ms.stat==='edit'||ms.subs.length)return;
 const b=ownBook(ms);const gg=perkOn('gogol');const x=bkXP(b)*.6*OWN_K*(gg?1:.5),s0=S.sk[b.k],s1=S.sk[b.k2];addXP(b.k,x);addXP(b.k2,x);const g0=S.sk[b.k]-s0,g1=S.sk[b.k2]-s1;if(ms.g)S.gxp[ms.g]=(S.gxp[ms.g]||0)+.5;
 const br=bkOn('bradbury');const i0=S.insp;S.insp=Math.min(inspCap(),S.insp+25*(br?3:1));S.ash=(S.ash||0)+(br?2:1)*(gg?2:1)*((S.cab||[]).includes('f_fire')?2:1)*(1+pfx('ashK')/100);treeBurn(ms);if(gg){S.fame+=15;log('Наследство Гоголя: о сожжённой рукописи ходят легенды. +15 известности.',1)}checkStyle();S.burnt=(S.burnt||[]);S.burnt.push(ms.title);(S.burntMs=S.burntMs||[]).push(Object.assign(JSON.parse(JSON.stringify(ms)),{burnW:S.w}));if(eqOn('a_poker')&&ms.r>=4){const G=PC().pokerG=PC().pokerG||{};G[ms.g]=(G[ms.g]||0)+5;log(`Кочерга: потолок карточек в жанре ${ms.g} +5% навсегда.`,1)}
 S.mss=S.mss.filter(m=>m!==ms);S.mail=S.mail.filter(m=>m.ms!==ms.id);
 log(`Сжёг рукопись «${esc(ms.title)}» в печке. ${SKN[b.k]} +${g0.toFixed(1)}, ${SKN[b.k2]} +${g1.toFixed(1)} опыта, вдохновение +${inspCostShow(S.insp-i0)}. Пепел: ${S.ash}${S.ash<=ASH_MAX?' (+1% к шансу поднять тир навсегда)':' (больше не прибавляет)'}.`,1)}
function ownBook(ms){const P=ms.P||{};const ks=SK.slice().sort((a,b)=>(P[b]||0)-(P[a]||0));return {id:'own_'+ms.id,own:1,t:ms.title,a:S.name,k:ks[0],k2:ks[1],h:20+3*ms.r,pg:0,y:year(),g:ms.g,r:ms.r}}
const ownBooks=()=>S.books.map(ownBook);
const anBook=id=>String(id).startsWith('own_')?ownBooks().find(b=>b.id===id):BOOKS.find(x=>x.id===id);
function anTick(H){const A=S.an;if(!A||H<=0)return 0;const b=anBook(A.id);if(!b){S.an=null;return 0}const use=Math.min(H,anH(b)-A.done);A.done+=use;
 if(A.done>=anH(b)-0.001){S.an=null;S.anDone[b.id]=1;const x=bkXP(b)*.6*(b.own?OWN_K:1)*(1+pfx('anXP')/100);addXP(b.k,x);addXP(b.k2,x);if(b.g)S.gxp[b.g]+=.5;
  log(`Разобрал «${esc(b.t)}» по косточкам, с карандашом на полях: ${SKN[b.k]} +${Math.round(x*XPK)}, ${SKN[b.k2]} +${Math.round(x*XPK)}${b.g?', опыт жанра '+b.g+' +0,5':''}.`,1)}
 return use}


// v61: почему нельзя взять заказ (пусто — можно)
function ordBlock(){if(S.order)return 'уже есть заказ в работе';if(S.test)return 'сначала закончи тестовое';if(perkOn('proud')&&S.money<100*em())return '«Бедный, но гордый»: пока денег меньше '+kr(100*em())+', заказы не берёшь';if(S.house===8)return HOUSE[8].n+': заказы сюда не доходят';return ''}
