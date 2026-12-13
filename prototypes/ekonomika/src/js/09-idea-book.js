// ===================== ИДЕЯ (заглушка битвы) =====================
function ideaCost(g){return S.lastIdeaG===g?60:30}
function genIdea(g){
 const G=GEN[g];
 const score=avgSk()*6+20+(S.job.on&&S.job.p==='arch'?4:0)+Math.min(8,(S.insp-50)/10)+Math.min(8,S.gxp[g]*1.2)+noteBonus()+rnd(-12,12);S.note=0;
 const it=cl(Math.round((rarIdx(score)+rarIdx(score+8))/2),0,8);
 const hero=pick(G.hero),vil=pick(G.vil);
 const syn=G.syn.map(a=>pick(a).replace(/\{h\}/g,hero).replace(/\{v\}/g,vil));
 const beats=G.beats.slice().sort(()=>Math.random()-.5);let bi=0;
 const mk=(tact,src)=>{const s=wpick(G.w);const t=cl(Math.round(it+gauss()-(S.insp<25?1:0)),0,8);
  return {name:(ROLE[tact]?ROLE[tact]+': ':'')+beats[(bi++)%beats.length],skill:s,tier:t,tier0:t,prog:0,pts:{cre:0,plot:0,char:0,dia:0,sty:0},done:false,src:src||('такт '+tact),rw:null}};
 const cards=[],choices=[];
 for(let t=1;t<=15;t++){
  if(t===5||t===10||t===15){const opts=[mk(t),mk(t),mk(t)];opts[0].tier=opts[0].tier0=Math.max(opts[0].tier,it);
   const used=new Set();opts.forEach(o=>{while(used.has(o.skill)&&used.size<5)o.skill=pick(SK);used.add(o.skill)});
   choices.push({t,opts});cards.push(null)}
  else cards.push(mk(t))}
 const nx=Math.min(5,ri(0,1)+(skI('cre')>=5?1:0)+(skI('cre')>=8?1:0)+(Math.random()<.15?1:0));
 const xs=['перк героя','приём автора','редкое событие боя','перк злодея','приём автора'];
 const extra=[];for(let i=0;i<nx;i++){const c=mk(0,xs[i]);c.name=beats[(bi++)%beats.length];extra.push(c)}
 return {id:++S.uid,g,hero,vil,syn,cards,choices,extra,created:S.w,real:S.realMs}}
function finalizeIdea(I){
 I.cards=I.cards.concat(I.extra).slice(0,20);delete I.extra;delete I.choices;delete I.fork;delete I.e2xb; /* служебные поля окна развилок (09b-idea-e2.js); паспорт e2p, выборы e2ch и story остаются */
 const avg=I.cards.reduce((a,c)=>a+c.tier,0)/I.cards.length;I.rar=cl(Math.round(avg),0,8);
 I.title=titleFor(I,I.rar);return I}
function titleFor(I,r){const gw={'Фэнтези':'приключение','Детектив':'детектив','Драма':'драма','Хоррор':'хоррор','Любовный роман':'роман','Фантастика':'история'}[I.g];
 const end={'приключение':'ое','детектив':'ый','хоррор':'ый','роман':'ый'}[gw]||'ая';
 const adj=RAR[r][0].replace(/ая$/,end).replace(/([кгх])ый$/,'$1ий');
 return `${adj} ${gw}: ${I.hero.split(',')[0]}`}

// ===================== КНИГА В РАБОТЕ =====================
const cap=t=>12+11*t;
function potential(card){const s=sk(card.skill);let tot=6*s;const sh={};sh[card.skill]=6*s;for(const k of SK)if(k!==card.skill){sh[k]=sk(k);tot+=sh[k]}return{tot,sh}}
const ptsSum=c=>SK.reduce((a,k)=>a+c.pts[k],0);
function fill(card,frac){const {tot,sh}=potential(card);const am=acMod(card);const pb=am.pts[card.skill]||0;const room=cap(card.tier)*(1+pfx('cap',S.book&&S.book.g)/100)*dilCap(dilV())*(1+pb/200)*Math.max(.2,1+am.cap/100)-ptsSum(card);if(room<=0)return;
 const w={};let wt=0;for(const k of SK){w[k]=sh[k]*(1+(am.pts[k]||0)/100);wt+=w[k]}const add=Math.min(room,wt*frac*inspQ()*dilQ(dilV())*Math.max(.1,1+am.pm/100));for(const k of SK)card.pts[k]+=add*w[k]/wt}
function perkSp(k){return (S.perks||[]).filter(p=>p.on&&p.k===k).reduce((a,p)=>a+p.v*(cabOn('a_sobr')&&String(p.id).startsWith('bk_')?1.5:1),0)}
// Усердие (ползунок перфекциониста), 0..100 на всю книгу
const dilV=()=>{let v=S.book&&S.book.dil!=null?S.book.dil:50;v=Math.min(dilMax(),v);if(tOn(TN.auto))v=Math.min(30,v);return S.house===10?Math.max(80,v):v};
const dilT0=d=>d<=50?.3+.7*Math.pow(d/50,1.3):1+3*Math.pow((d-50)/50,2); // время: 0→×0,3, 50→×1, 75→×1,75, 100→×4
const dilQ0=d=>.5+1*d/100;                            // плотность очков: 0→×0,7, 100→×1,3
const dilUp0=d=>Math.max(0,(d-50)*.4);                // +% к шансу поднять тир: до +12%
const dilCap0=d=>.7+.65*d/100;                          // потолок очков карточки: 0→×0,8, 100→×1,2
const dilDown0=d=>Math.max(0,(35-d)*.75);               // халтура: шанс уронить тир до 15%
// дерево: «Семь раз отмерь» усиливает плюсы усердия, «Один раз отрежь» и «Нет предела» ослабляют минусы
const dPos=()=>1+pfx('dilPos')/100,dNeg=()=>Math.max(0,1-pfx('dilNeg')/100);
const dilT=d=>{const t=dilT0(d);return t<1?Math.max(.05,1-(1-t)*dPos()):1+(t-1)*dNeg()};
const dilQ=d=>{const q=dilQ0(d);return q>1?1+(q-1)*dPos():1-(1-q)*dNeg()};
const dilCap=d=>{const q=dilCap0(d);return q>1?1+(q-1)*dPos():1-(1-q)*dNeg()};
const dilUp=d=>dilUp0(d)*dPos();
const dilDown=d=>dilDown0(d)*dNeg();
const dilName=d=>d<15?'халтура':d<35?'на скорую руку':d<65?'ровно':d<85?'тщательно':'перфекционизм';
function cardHours(card){const e=eqEff();let sp=1+e.sp/100+(e.sps[card.skill]||0)/100+perkSp(card.skill)/100+((e.gs[S.book&&S.book.g]||0)/100);sp+=pfx('spd')/100;return 30*hMult(sk(card.skill))/Math.max(.1,sp)*(tOn(TN.auto)?2:1)*dilT(dilV())/Math.max(.3,1+acMod(card).spd/100)}
// v34 (PV): Сил больше нет — всё в Вдохновении. Предел вдохновения растёт с суммой уровней навыков;
// выше 60 оно тает быстрее (−1,2% излишка в день), зато скорость и очки растут дальше, а выше 100 — ещё и шанс поднять тир.
function strMult(){return 1}
// v36 (PV): шкала до 99 999. Внутри S.insp — «уровень» 0..400; до 100 показываем как есть, дальше степенью:
// 200 → 1 000, 300 → 10 000, 400 → 99 999. Притоки и траты считаются в уровнях, показ — в числах.
const inspCap=()=>perkOn('underground')?50:staffOn('l_shrink')?Math.min(130,inspCap0()):inspCap0();
const inspCap0=()=>Math.round((80+320*cl((SK.reduce((a,k)=>a+skI(k),0)-5)/45,0,1))*Math.max(.3,1+pfx('inspCap')/100));
const inspShow=(e=S.insp)=>Math.min(99999,Math.round(e<=100?e:100*Math.pow(10,(e-100)/100)));
const inspFmt=e=>inspShow(e).toLocaleString('ru-RU');
const inspCostShow=c=>Math.max(1,inspShow(S.insp)-inspShow(Math.max(0,S.insp-c)));
const inspTier=()=>Math.max(0,(S.insp-100)/10);
function netWeek(){const wh=S.book&&!S.book.paused?(S.sch.write+habEff().wr):0;return salary()+sidePay()+(S.job.on&&S.job.p==='wait'&&S.job.lvl>=3?2*em():0)+(S.job.on&&S.job.p==='hotel'?[0,1,0,3,3][S.job.lvl]*em():0)-weekCost()-wh*inkCost()}
// Вдохновение — нелинейный множитель (корень): быстро растёт со дна, у потолка почти не прибавляет
const inspEffK=()=>Math.max(0,1+pfx('inspEff')/100);
function inspMult(){return Math.max(.05,1+(.25+1.05*Math.sqrt(Math.max(0,S.insp)/100)-1)*inspEffK())}
function inspQ(){return Math.max(.05,1+(.8+.3*Math.sqrt(Math.max(0,S.insp)/100)-1)*inspEffK())}
const fmtX=x=>'×'+x.toFixed(2).replace('.',',');
const INK=.3; // кр за час письма: бумага, чернила, лента
const inkCost=()=>INK*em()*(eqOn('a_gogol')?5:1);
function tierChance(card){return Math.max(0,(sk(card.skill)-6))*5+inspTier()+eqEff().ch+dilUp(dilV())+acMod(card).tier+ashTier()+pfx('tierCh')}
function rewriteOdds(card){const s=skI(card.skill),b=eqEff().ch;
 if(s<=3)return{down:[15,10,5][s-1],up:0};if(s<=6)return{down:0,up:0};return{down:0,up:Math.min(50,[5,10,15,20,25,30][Math.min(s,12)-7]+b)+(eqOn('c_half')?10:0)}}
const rewriteOddsT=c=>{const o=rewriteOdds(c);const u=pfx('rwUp')+(tOn(TN.rw2)&&(c.rwN||0)>=1?10:0);return u?{down:o.down,up:o.up+u}:o};
const rwNeed=c=>(eqOn('c_half')?20:10)*(1+pfx('rwTime')/100)*(tOn(TN.rw2)&&(c.rwN||0)>=1?2:1);
function workBook(H){const B=S.book;if(!B)return 0;let used=0;
 while(H>0.001){
  if(B.phase==='work'){
   let c=B.cards.find(c=>!c.done);if(!c){B.phase='rewrite';log(`Все карточки книги «${esc(B.title)}» заполнены. Можно переписать слабые или закончить книгу.`,1);mail({kind:'info',text:`Книга «${B.title}» дописана: переписывай карточки (по разу) или жми «Закончить книгу».`,act:1});break}
   const need=cardHours(c);const use=Math.min(H,(1-c.prog)*need);const frac=use/need;c.prog+=frac;fill(c,frac);
   addXP(c.skill,use*(staffOn('n_typist')?.7:1));
   H-=use;used+=use;
   if(c.prog>=.9999){c.prog=1;c.done=true;c.dil=dilV();const dn=perkOn('drafts')?0:dilDown(c.dil);if(dn>0&&c.tier>0&&Math.random()*100<dn){c.tier--;c.dropped=1;const k=cap(c.tier)/Math.max(1,ptsSum(c));if(k<1)for(const s2 of SK)c.pts[s2]*=k;log(`Карточку «${esc(c.name)}» написал наспех: упала до ${RAR[c.tier][0].toLowerCase()}.`)}cardDoneFinal(runHook('onCardDone',{card:c,d:0,min:0}));const ch=tierChance(c);if(ch>0&&Math.random()*100<ch&&c.tier<8){c.tier++;log(`Карточка «${esc(c.name)}» сама поднялась до ${RAR[c.tier][0].toLowerCase()} (шанс был ${ch.toFixed(0)}%).`)}}
  }else if(B.phase==='rewrite'){
   if(!B.rq.length)break;const c=B.cards[B.rq[0]];const need=rwNeed(c);const use=Math.min(H,need-(B.rqh||0));B.rqh=(B.rqh||0)+use;H-=use;used+=use;addXP(c.skill,use*1.5);
   if(B.rqh>=need-0.001){B.rqh=0;B.rq.shift();doRewrite(c)}
  }else break}
 return used}
function doRewrite(c){const o=rewriteOddsT(c);c.rwN=(c.rwN||0)+1;const x=Math.random()*100;
 if(x<o.down&&c.tier>0){c.tier--;const k=cap(c.tier)/Math.max(1,ptsSum(c));if(k<1)for(const s of SK)c.pts[s]*=k;c.rw='down';log(`Переписал «${esc(c.name)}» и испортил: теперь ${RAR[c.tier][0].toLowerCase()}.`,1)}
 else if(x<o.down+o.up&&c.tier<8){c.tier++;fill(c,1);c.rw='up';log(`Переписал «${esc(c.name)}» удачно: теперь ${RAR[c.tier][0].toLowerCase()}.`,1)}
 else{c.rw='same';log(`Переписал «${esc(c.name)}»: ни лучше, ни хуже. Зато опыт.`)}}
// дерево: «Критика чистого разума» снимает потолок 100 и даёт +15%, «грязного» — читатели ×2, но не выше 79
const litClamp=v=>tOn(TN.pure)?Math.max(0,v*1.15):cl(v,0,100);
const readClamp=v=>tOn(TN.dirty)?Math.min(79,cl(v,0,100)*2):cl(v,0,100);
function evalBook(B,raw){
 const cards=B.cards.map(c=>{const x=JSON.parse(JSON.stringify(c));if(raw&&!x.done){x.tier=Math.max(0,x.tier-2);const k=cap(x.tier)/Math.max(1,ptsSum(x));if(k<1)for(const s of SK)x.pts[s]*=k}return x});
 const P={cre:0,plot:0,char:0,dia:0,sty:0};cards.forEach(c=>SK.forEach(k=>P[k]+=c.pts[k]));
 const T=Math.max(1,SK.reduce((a,k)=>a+P[k],0)),n=cards.length;
 const avgP=T/n,avgT=cards.reduce((a,c)=>a+c.tier,0)/n;const w=GEN[B.g].w;
 let mis=0;SK.forEach(k=>mis+=Math.abs(P[k]/T-w[k]));const match=1-mis/2;
 const dl=cards.filter(c=>c.dil!=null).map(c=>c.dil);let jump=0;for(let i=1;i<dl.length;i++)jump=Math.max(jump,Math.abs(dl[i]-dl[i-1]));
 let dsum=0;for(let i=1;i<dl.length;i++)dsum+=Math.abs(dl[i]-dl[i-1]);
 const seam=perkOn('drafts')||(bkOn('voina')&&n>=12)?0:Math.round(Math.max(0,jump-25)*.06+Math.max(0,dsum-60)*.02);
 const base=(8+.75*avgP+2.5*avgT)*(.88+.12*match)-seam;
 const litS=(P.cre+P.char+P.sty)/T,readS=(P.plot+P.dia)/T;
 const hx=runHook('onBookEval',{B,lit:0,read:0,mul:1});const combos=bookCombos(B).map(c=>c.id);
 // sb — бонус истории из прогона e2 (09b-idea-e2.js e2Bonus): насколько история идеи лучше/хуже «обычной»
 //   для навыков автора, ±15 максимум. null для жанров без e2 и старых сейвов. Прибавляется до зажима и до
 //   множителя хуков (hx.mul), поэтому карточки автора и перки умножают и его. Через lit/read идёт в продажи
 //   (10-publishers.js projCopies/tailFloor), рецензии и издателей.
 const sb=typeof e2Bonus==='function'?e2Bonus(B):null;
 const lit=Math.round(litClamp((base+40*(litS-.6)+hx.lit+(sb?sb.lit:0)+rnd(-3,3))*hx.mul)),read=Math.round(readClamp((base+40*(readS-.4)+hx.read+(sb?sb.read:0)+rnd(-3,3))*hx.mul));
 const r=rarIdx((lit+read)/2,lit,read);
 return {lit,read,r,P,match:Math.round(match*100),avgT,cards,seam,combos,acLit:Math.round(hx.lit),acRead:Math.round(hx.read),sb}}
function finishBook(raw){const B=S.book;const ev=evalBook(B,raw);
 const titles=[titleFor(B,ev.r),pick(GEN[B.g].beats)+(skI('sty')>=5?': '+B.syn[2].split(' ').slice(0,3).join(' ')+'…':''),`${B.hero.split(',')[0][0].toUpperCase()+B.hero.split(',')[0].slice(1)} и ${B.vil}`];
 S.modal={kind:'title',titles,ev,raw}}
function shipBook(title){const B=S.book,m=S.modal,ev=m.ev;
 const ms={id:++S.uid,title,g:B.g,seam:ev.seam,ac:(B.ac||[]).slice(),combos:ev.combos,syn:B.syn,lit:ev.lit,read:ev.read,r:ev.r,P:ev.P,match:ev.match,ideaR:B.rar,cards:ev.cards,raw:m.raw,story:B.story,sb:ev.sb,e2p:B.e2p,e2ch:B.e2ch, /* v74: история и паспорт идеи (09b-idea-e2.js): по ним движок в любой момент пересоберёт ту же историю (игрок бой не смотрит) */ 
  done:S.w,real0:B.real,stat:'desk',subs:[],rej:[],pub:null,dh:B.dh};
 bookAC(B).forEach(a=>{if(!a)return;const k=S.acKnown[a.c.id]=S.acKnown[a.c.id]||{g:{}};k.act=1;k.g[B.g]=!a.c.genres.length||a.c.genres.includes(B.g)?1:0});
 for(const id of ev.combos)if(!S.combos[id]){S.combos[id]=S.w;log(`<b>Открыто комбо «${esc(CBM[id].n)}»!</b> ${esc(CBM[id].d)}`,1)}
 const dl=B.cards.filter(c=>c.dil!=null).map(c=>c.dil);const ct=ev.cards.map(c=>c.tier),nC=ct.length,a1=ct.slice(0,Math.round(nC/3));(S.hist=S.hist||[]).push({hero:heroName(B),g:B.g,dil:dl.length?dl.reduce((a,x)=>a+x,0)/dl.length:50,lit:ev.lit,read:ev.read,r:ev.r,ideaR:B.rar,w:S.w,winter:isWinter(),tramW:B.tramW||0,finT:ct[nC-1],a1up:a1.length&&Math.min(...a1)>Math.max(...ct.slice(a1.length))});
 S.mss.push(ms);S.gxp[B.g]++;S.lastShip=S.w;S.book=null;S.modal=null;checkStyle();if(perkOn('burner')&&Math.random()<.15){log(`Сжигатель: в порыве бросил «${esc(title)}» в огонь.`,1);burnMs(ms.id)}
 log(`Рукопись «${esc(title)}» готова: ${RAR[ev.r][0].toLowerCase()} ${ms.raw?'(сдана сырой) ':''}· критики ${ev.lit} · читатели ${ev.read}. Опыт жанра ${B.g}: ${S.gxp[B.g]}.`,1);
 S.tab='pub';render()}

