// ===================== ТИК =====================
// ДЕНЬ: часы и Вдохновение идут по 1/7 недели; деньги, события и письма — в weekTick
function dayTick(){if(S.ended)return;const f=1/7;const e=eqEff(),c=cabEff(),hb=habEff();const sick=S.sick>0;if(sick)S.sickD=(S.sickD||0)+1;
 fixSched();const sm=strMult();let wr=0,ordH=0;
 let broke=false;if(!sick){let wh=(S.sch.write+hb.wr+(S.book?pfx('wrH'):0)+(S.book&&tOn(TN.auto)?jobH()+S.sch.read:0))*f*sm*inspMult();const pz=S.book&&S.book.paused,ew=edWork();if(pz&&!ew)wh=0;else if((S.book||ew)&&S.money<=0){wh=0;broke=true;if(!S.brokeLog||S.w-S.brokeLog>8){S.brokeLog=S.w;log('Нет денег на бумагу и чернила: книга стоит.',1)}}{const eu=edTick(wh);wr=eu+(pz?0:workBook(wh-eu))}if(wr>0)S.money-=wr/(sm*inspMult())*inkCost();ordH=workOrders(S.sch.ord*f*sm)+anTick((S.sch.an||0)*f*sm)}
 if(!sick)readTick((S.sch.read+(S.job.on&&S.read?(S.job.p==='lib'?5:S.job.p==='hotel'&&S.job.lvl===2?3:0):0))*f*sm);
 fixSched();
 const usedW=sick?0:wr/(sm*inspMult()||1),usedO=sick?0:ordH/sm;
 const idle=sick?0:Math.max(0,(S.sch.write+hb.wr)*f-usedW)+Math.max(0,S.sch.ord*f-usedO);
 S.idleH=idle*7;
 const rh=((sick?restH()*f:leisDay(restH()*f)*10)+idle)*(1+pfx('restIns')/100);
  let dI=(S.sch.read*.8+e.in+c.in+hb.in+(S.job.on&&S.job.p==='post'?1:0)+poorK(HOUSE[S.house].ins||0)+poorK(FOOD[staffOn('n_cook')?2:S.food].ins||0)+(S.job.on&&S.job.p==='fact'?-1:0)-(sidePay()?SIDE_INS:0)+(S.job.on&&S.job.p==='odd'?-3:0)+(S.job.on&&S.job.p==='radio'?-3:0)+(S.job.on&&S.job.p==='adv'?-4:0))*f+rh*.1;dI-=Math.max(0,S.insp-60)*.012*(1+pfx('inspDecay')/100);dI+=pfx('inspW')/7;dI+=inspCap()*pfx('inspReg')/100/7;dI-=usedW*.4+usedO*.2;S.dInsp=dI*7;
 S.insp=cl(S.insp+dI,0,inspCap());if(tOn(TN.neural))S.insp=.25*inspCap();
 S.d=(S.d||0)+1;if(S.d>=7){S.d=0;weekTick()}}
 function tick(){for(let i=0;i<7&&!S.ended;i++)dayTick()}
function weekTick(){if(S.ended)return;traceWeek();S.w++;S.lrd=0;S.pulpW=0;burnWeek();perkWeek();houseWeek();gearWeek();lotsWeek();pubRelWeek();edWeek();treeWeek();
 S.wIncCur=0;
 const sick=S.sick>0;if(sick)S.sick--;
 // деньги
 let sal=salary();if(sick)sal/=2;if(S.job.on&&!sick){const jp=S.job.p,L=S.job.lvl;if(jp==='wait'&&L>=3)sal+=rnd(1,3)*em();if(jp==='hotel'&&L===1)sal+=rnd(0,2)*em();if(jp==='hotel'&&L>=3)sal+=rnd(2,4)*em();
  if(jp==='taxi'){sal=rnd(5,18)*em();if(Math.random()<.06){S.insp=Math.min(inspCap(),S.insp+5);log(pick(['Пассажир всю дорогу рассказывал, как его бросила жена. Записал на салфетке.','Ночью подвёз странного человека с саквояжем. Он вышел у кладбища.','Пассажирка плакала до самого вокзала и оставила щедрые чаевые.'])+' +5 вдохновения.')}}}
 if(sick&&S.job.on&&S.job.p==='taxi')sal=0;if(sick&&S.job.on&&S.job.p==='office')sal=salary();
 if(!sick)sal+=sidePay();S.money+=sal-weekCost();if(S.loan>0){S.loan=Math.max(0,S.loan-loanPay());if(S.loan<.01){S.loan=0;log('Учебный кредит погашен.',1)}}
 // работа
 if(S.job.on&&!sick){S.job.wk++;S.job.prog+=(S.job.effort?1.5:1)*(eqOn('c_sleeve')?1.25:1)*(1+pfx('promo')/100);if(promoOk()&&!S.job.told){S.job.told=1;mail({kind:'info',text:`Опыта хватает, чтобы попросить повышение (${PROF[S.job.p].n}, шанс ${promoChance()}%).`})}
  const pk=S.job.p==='odd'?null:PROF[S.job.p].sk;if(pk)addXP(pk,1);if(S.job.p==='radio'&&S.w%13===0)S.fame+=1}
 eduTick(sick);fixSched();
 // долг
 if(S.money<0&&S.house===3){S.money=0;S.insp=Math.max(0,S.insp-3);if(!S.flopLog||S.w-S.flopLog>12){S.flopLog=S.w;log('Нечем платить даже за ночлежку: ночуешь на вокзале, ешь бесплатную похлёбку. −3 Силы.',1)}}
 if(S.money<0){S.debtW++;if(S.debtW===4)log('Долг за жильё растёт. Хозяйка смотрит косо.',1);if(S.debtW>=8&&S.house!==3){S.house=3;S.food=0;S.insp=Math.max(0,S.insp-10);S.money=0;S.debtW=0;log('<b>Выселили за долги.</b> Теперь ночлежка: дёшево, тесно, шумно. вдохновение тает быстрее.',1);mail({kind:'info',act:1,text:'Выселили за долги, долг списан. Живёшь в ночлежке. Найди работу или подёнщину и съезжай.'})}}else S.debtW=0;
 if(S.money<40*em()&&Math.random()<.012*(pfx('luck')?2:1)){const g=Math.round(ri(10,25)*em());S.money+=g;log(`Письмо от родни: «Держись там». В конверте ${kr(g)}.`,1);mail({kind:'info',text:`Письмо от родни, внутри ${kr(g)}.`})}
 if(S.search&&!sick){S.search.left--;if(S.search.left<=0){const k=S.search.p;const ch=searchChance(k);S.search=null;
  if(Math.random()*100<ch){S.job={p:k,on:true,part:false,effort:false,lvl:resumeLvl(k),wk:0,prog:0,posW:S.w};fixSched();log(`<b>Взяли на работу:</b> ${PROF[k].t[0].toLowerCase()} (${PROF[k].n.toLowerCase()}).`,1);mail({kind:'info',act:1,text:`Взяли: ${PROF[k].t[0]}. ${kr(PROF[k].sal[0]*em())} в неделю.`})}
  else{log(`Отказ: ${PROF[k].n.toLowerCase()} (шанс был ${ch}%). Можно искать дальше.`,1);mail({kind:'info',text:`${PROF[k].n}: отказали. Ищи дальше.`})}}}
 // рукописи у издателей
 for(const ms of S.mss){
  for(const sb of ms.subs.slice()){if(S.w>=sb.due){ms.subs=ms.subs.filter(x=>x!==sb);const p=PUBS[sb.pi];
   if(Math.random()<acceptP(p,ms)){const o=offerFor(p,ms);mail({kind:'offer',ms:ms.id,o,act:1,text:`${p.n} (${TIERN[p.tier]}) берёт «${ms.title}»: аванс ${kr(o.adv)}${o.parts===1?' сразу целиком':''}, роялти ${Math.round(o.roy*100)}%, выход через ${o.lead} нед.${o.eds&&o.eds.length?` после правок (${o.eds.length}):`:''}`})}
   else{pcInc('rejN');if(eqOn('t_shoe')&&Math.random()<.2){log(`${p.n}: «Пришлите ещё, присмотримся». Подкова сработала, можно послать снова.`,1)}else{ms.rej.push(sb.pi);(PC().monte=PC().monte||{})[sb.pi]=1;log(`${p.n} отказал по «${esc(ms.title)}»: «${hint(ms,p)}».`,1)}}
   if(!ms.subs.length&&ms.stat==='sent')ms.stat='desk'}}
  const o=ms.pub;if(o&&ms.stat==='signed'){if(o.paid===1&&S.w>=o.next){const a=bookInc(o.adv/3,1);S.money+=a;incWrite(a);o.paid=2}if(S.w>=o.release){if(o.paid===2){const a=bookInc(o.adv/3,1);S.money+=a;incWrite(a);o.paid=3}release(ms)}}}
 // продажи
 let soldAll=0;
 for(const b of S.books){const s=b.sale;if(!s||s.done)continue;s.wk++;let cp=s.wk<=4?s.start/4:s.last*s.dec;s.last=cp;s.fl=(s.fl==null?tailFloor(b):s.fl*tailKeep(b));const back=s.wk>4&&s.fl>cp;if(back)cp=s.fl;const bp=s.bump||0;s.bump=bp*.8;if(s.bump<1)s.bump=0;cp+=bp;cp*=Math.max(0,1-s.total/readers());if(S.prize>S.w)cp*=prizeMul();if(lateOn('l_radio'))cp*=1.15;if(lateOn('l_school'))cp*=.9;cp=Math.round(cp);s.tail=back?1:0;s.wkCp=s.done?0:cp;s.wkRoy=0;
  if(s.wk>4&&cp<15){s.done=true;s.back=0;if(b.pub&&b.pub.pi>=0){if(s.earned>=b.pub.adv)relAdd(b.pub.pi,10,`«${b.title}» отбила аванс`);else relAdd(b.pub.pi,-6,`«${b.title}» не отбила аванс`)}log(`«${esc(b.title)}» ушла из магазинов. Всего ${s.total.toLocaleString('ru-RU')} экз.`);continue}
  s.total+=cp;soldAll+=cp;const rev=cp*s.price;s.earned+=rev*b.pub.roy;
  const owe=Math.max(0,s.earned-b.pub.adv)-s.paidRoy;if(owe>0){const got=bookInc(owe);S.money+=got;s.paidRoy+=owe;incWrite(got);s.wkRoy=got}
  S.fan=(S.fan||0)+fanRoom()*cp*(.04+.08*b.read/100)*(1+pfx('fanGain')/100)*(b.combos||[]).reduce((a,id)=>a*((CBM[id]&&CBM[id].e.fans)||1),1);
  if(s.total>=100000&&!b.big){b.big=1;S.fame+=10;log(`«${esc(b.title)}» перевалила за 100 000 экз.!`,1);if(S.stage<5){S.stage=5;stageMsg()}}
  if(b.revDue&&S.w>=b.revDue){b.revDue=0;reviews(b)}}
 S.fame=famePut(S.fame+soldAll/40000*fameK());
 // рынок
 for(const g of GL)S.sat[g]*=.9;if(S.w-Math.max(-999,...GL.map(g=>S.lastG[g]))>156)S.fan*=.995;

 if(Math.random()<.015*(pfx('luck')?2:1)){const ev=AC.cards.filter(c=>c.src.event&&!S.acards.includes(c.id));if(ev.length){const c=pick(ev);grantAC(c.id,'случай: '+c.src.event.toLowerCase())}}
 if(Math.random()<.12){const g=pick(GL);S.sat[g]+=4;S.rivalNews={w:S.w,t:`${pick(RIVALS)} выпустил(а) ${g.toLowerCase()} «${pick(GEN[g].beats)}»`}}
 // колонка: часы копятся по дням
 if(S.column){const sc=S.column;if((sc.acc||0)>=4.99){const pay=(4+(sk('dia')+sk('sty'))/2*.6)*em();S.money+=pay;incWrite(pay);addXP('dia',2.5);addXP('sty',2.5);sc.miss=0}
  else if(!S.sickD){sc.miss++;S.fame=Math.max(0,S.fame-1);log('Колонка не сдана в срок. Редактор недоволен.');if(sc.miss>=3){S.column=null;S.fame=Math.max(0,S.fame-3);log('Колонку отдали другому автору.',1)}}
  if(S.column)S.column.acc=0}
 S.sickD=0;
 // доска
 if(S.w%4===0){refreshBoard();refreshLib()}if(!S.shopB||S.w-(S.shopW||0)>=(lateOn('l_shop')?1:13))refreshShop();
 if(S.stage>=2&&S.house!==8&&cliOk('kurier')&&!S.column&&S.w-S.colOffered>=26&&!S.mail.some(m=>m.kind==='column')){S.colOffered=S.w;const pay=(4+(sk('dia')+sk('sty'))/2*.6)*em();mail({kind:'column',act:1,text:`«Вечерний курьер» предлагает колонку: около ${kr(pay)} в неделю, 5 часов из «Заказов». Три срыва подряд — колонку отнимут.`})}
 // премии
 if(S.w%52===50)prizes();
 // доход от письма
 S.wInc.push(S.wIncCur);if(S.wInc.length>26)S.wInc.shift();
 if(S.stage===3&&S.wInc.length>=26){const sum=S.wInc.reduce((a,b)=>a+b,0);const ref=(S.job.p?PROF[S.job.p].sal[Math.min(S.job.lvl,PROF[S.job.p].sal.length-1)]:18)*em()*26;if(sum>ref){S.stage=4;stageMsg()}}
 if(age()>=70){S.ended=true;setSpeed(0);S.modal={kind:'end'}}
 if(S.w%8===0)save()}
function reviews(b){const n=3+(b.pub.tier===2?2:b.pub.tier===1?1:0);let fame=0;
 for(let i=0;i<n;i++){const sc=Math.round(cl(b.lit+rnd(-12,12),0,100));const c=pick(b.cards).name.replace(/^[^:]+: /,'');
  let q=sc>=80?`«Сцена „${c}“ — лучшее, что я читал в этом году.»`:sc>=60?`«Крепко сделано. „${c}“ запоминается.»`:sc>=40?`«Читается, но „${c}“ хочется переписать.»`:`«Автору стоит вернуться на почту. „${c}“ — это пытка.»`;
  if(i===0&&b.seam>=3)q=pick(['«Начало и конец будто писали разные люди.»','«Первую половину автор вылизывал, вторую, похоже, диктовал в трамвае.»','«Книга распадается на куски, как плохо сшитый переплёт.»']);
  b.revs.push({p:pick(PAPERS),sc,q});fame+=Math.max(0,sc-60)/25*(b.pub.tier===2?1.5:1)+(tOn(TN.black)&&sc<60?(60-sc)/50:0);if(sc<40&&b.pub.tier===2&&!tOn(TN.black))fame-=1;if(sc<30&&!PC().barFight){PC().barFight=1;log('Встретил того критика в баре и высказал ему всё. Весь город пересказывает.',1);checkStyle()}if(sc<40){pcInc('badRev');if(bkOn('gorod'))S.fame+=5;if(perkOn('spite')){PC().spite=1;S.insp=Math.min(inspCap(),S.insp+40)}}}
 if(b.ps)fame=0;else fame*=fame>0?fameK()*(1+pfx('relFame')/100):1;S.fame=famePut(S.fame+fame);log(`Рецензии на «${esc(b.title)}»: ${b.revs.map(r=>r.sc).join(', ')}. Известность ${fame>=0?'+':''}${fame.toFixed(1)}.`,1)}
function prizes(){if(perkOn('trendy'))return;const y=year();const mine=S.books.filter(b=>b.sale&&1930+Math.floor(b.sale.relW/52)===y);
 const lit=mine.filter(b=>b.lit>=(tOn(TN.laur)?65:75)).sort((a,b)=>b.lit-a.lit)[0];
 const pop=mine.filter(b=>b.sale.total>=50000)[0];
 let won=null;
 const tx=eqOn('c_tux')?2:1;
 for(let t=0;t<tx&&!won;t++){if(lit&&Math.random()<.35+(lit.lit-75)*.03+(tOn(TN.leo)?.1*(S.leo||0):0))won=[lit,'премию «Золотое перо» за литературу'];
 else if(pop&&Math.random()<.3)won=[pop,'народную премию читателей'];}
 if(tx>1&&(lit||pop))S.fame=famePut(S.fame+3*fameK());if(lit&&tOn(TN.laur))S.fame=famePut(S.fame+5);
 if(won){S.leo=0;S.fame=famePut(S.fame+15*(tOn(TN.merit)?1.5:1));S.prize=S.w+26;won[0].prize=won[1];if(!S.own.includes('laur'))S.own.push('laur');
  log(`<b>«${esc(won[0].title)}» получает ${won[1]}!</b> +15 известности, продажи всех книг ×1,3 на полгода, Перо лауреата в магазине.`,1);
  mail({kind:'info',act:1,text:`Премия! «${won[0].title}» получает ${won[1]}.`});if(S.stage<5){S.stage=5;stageMsg()}}
 else if(lit){S.leo=(S.leo||0)+1;log(`«${esc(lit.title)}» была в номинантах, но премию отдали другому.`)}}

