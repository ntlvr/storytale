// ===================== РЕДАКТОРЫ И ПРАВКИ ИЗДАТЕЛЯ (v67, PV 2026-12-12) =====================
// У каждого издателя редактор с характером ED[pi] (тот же индекс, что PUBS): свой оффер (аванс, роялти, части, срок,
// реклама), своя реакция на торг и свой вкус в правках. Правки видны прямо в оффере (o.eds), на этапе переговоров.
// Подписал → рукопись в статусе 'edit': пока все правки не закрыты (или не вышел срок), книга не выходит.
// На правку: Выполнить (часы письма, дело «Книга»; мелочь — сразу) / Упереться (шанс по характеру) / Продавить (рычаг).
// Редко правка прилетает и ПОСЛЕ подписи — чем хуже отношения, тем вероятнее. «Ультиматум» (дерево): правок нет вообще.
// Типы правок (pool): rw — переписать самую слабую карточку; rwk:<навык> — слабую карточку навыка; add:<навык> — дописать
// сцену; cut:<навык> / cutw — вырезать; end:light|dark — переделать финал; ac — сменить карточку автора по вкусу (want/hate);
// title — переименовать; ad — реклама в тексте; omen — «несчастливое число карточек»; pair — братья Ланге (два финала, одно на выбор).
// tl — сдвиг оценок за каждую выполненную правку (вкус издателя), help — + к шансу удачно переписать.
// hag: love — торг любит; hate — обижается; cold — непробиваем, но не обижается; eds — уступает, но добавляет правку.
const ED=[
 {nm:'Сэл Мароне',who:'делец с сигарой, читает только первую и последнюю страницу',q:'Читатель платит за трупы, а не за закаты.',adv:1.1,roy:.04,parts:1,lead:3,ad:1,hag:'love',help:0,y:.25,c:.35,tl:{lit:-2,read:3},
  pool:['add:plot','cut:sty','end:dark','ac','title'],want:['Насилие','Темп'],hate:['Обилие метафор','Символизм','Психологизм'],titles:['Пуля в спину','Смерть носит шляпу','Кровь на мостовой','Последний выстрел']},
 {nm:'мадам Ида Крейн',who:'суеверна, раскладывает карты на каждой рукописи',q:'Карты говорят «да». Но с условиями.',adv:1,roy:.06,parts:3,lead:4,ad:1,hag:'std',help:0,y:.4,c:.2,tl:{lit:0,read:0},luck:1,
  pool:['omen','ac','title','cutw'],want:['Тайна','Мрачность'],hate:['Юмор','Ирония'],titles:['Тринадцатая свеча','Шёпот за дверью','Чёрное зеркало','Дом без теней']},
 {nm:'Бетти Шоу',who:'уверена, что книгу продаёт обложка',q:'Девушка на обложке уже нарисована. Допишите под неё.',adv:.9,roy:.06,parts:3,lead:4,ad:1.5,hag:'std',help:0,y:.3,c:.3,tl:{lit:-2,read:2},sale:.08,
  pool:['add:char','title','end:light','ac'],want:['Романтика','Чудо'],hate:['Мрачность','Насилие'],titles:['Поцелуй под луной','Сердце в огне','Любовь и шпаги','Ночь в замке']},
 {nm:'Ларс Эклунд',who:'мечтатель, рисует карты выдуманных стран на салфетках',q:'Мир у вас тесный. Распахните окна!',adv:1,roy:.11,parts:3,lead:8,ad:1,hag:'std',help:20,y:.45,c:.2,tl:{lit:2,read:0},late:8,
  pool:['rwk:cre','add:cre','ac','rw'],want:['Богатый мир','Чудо'],hate:['Быт','Сухой слог']},
 {nm:'Отто и Феликс Ланге',who:'братья, вечно спорят и никогда не соглашаются',q:'Отто: «Мрачнее!» Феликс: «Светлее!» Решайте сами.',adv:1,roy:.10,parts:3,lead:8,ad:1,hag:'std',help:10,y:.35,c:.3,tl:{lit:0,read:0},
  pool:['pair','rw','cutw'],want:[],hate:[]},
 {nm:'вдова Агата Флёр',who:'моралистка с лорнетом',q:'Приличные люди такого не читают. Пока.',adv:.7,roy:.12,parts:3,lead:8,ad:1,hag:'hate',help:0,y:.15,c:.25,tl:{lit:-3,read:3},
  pool:['ac','cut:dia','end:light','cutw'],want:['Мораль','Семья'],hate:['Насилие','Мрачность','Месть']},
 {nm:'старый Ворон',who:'педант с красным карандашом; сын пока только носит чай',q:'Переписать. Ещё раз. Тогда поговорим.',adv:.75,roy:.13,parts:3,lead:12,ad:1,hag:'cold',help:35,y:.3,c:.1,tl:{lit:3,read:0},fame:2,respect:1,
  pool:['rw','rw','rw','end:dark'],want:[],hate:[]},
 {nm:'отдел юристов и маркетинга',who:'редактора в глаза никто не видел',q:'Согласно пункту 14.3 договора, просим внести изменения.',adv:1.35,roy:.09,parts:3,lead:12,ad:1.2,hag:'eds',help:0,y:.2,c:.5,tl:{lit:-1,read:1},
  pool:['ac','ad','title','end:light'],want:['Тайна','Неожиданный поворот','Эпическая история'],hate:[],titles:['{T}: Начало','{T}. Том первый','{T}. Книга 1 из 7']}
];
const edOf=pi=>pi>=0&&!(PUBS[pi]||{}).own?ED[pi]:null;
const ultim=()=>tOn(TN.ultim);
const ED_REQ=[2,3,4];
const edLever=pi=>{const p=PUBS[pi];return S.fame>=[15,35,60][p.tier]||relGet(pi)>=REL_ORD||perkOn('agent')||(S.staff||[]).includes('n_agent')};
const edLeverTxt=pi=>{const p=PUBS[pi];const o=[];if(S.fame>=[15,35,60][p.tier])o.push('известность');if(relGet(pi)>=REL_ORD)o.push('отношения');if(perkOn('agent')||(S.staff||[]).includes('n_agent'))o.push('литагент');return o.length?o.join(', '):`нужна известность ${[15,35,60][p.tier]}+, отношения ${REL_ORD}+ или литагент`};
// карточкам рукописи — постоянный id, чтобы правка не терялась, когда соседние вырезали/дописали
function edIds(ms){ms.ceid=ms.ceid||0;for(const c of ms.cards)if(c.eid==null)c.eid=++ms.ceid}
const edCard=(ms,eid)=>ms.cards.find(c=>c.eid===eid);
const weakest=(ms,k)=>ms.cards.filter(c=>!k||c.skill===k).reduce((a,c)=>!a||c.tier<a.tier||(c.tier===a.tier&&ptsSum(c)<ptsSum(a))?c:a,null);
const ACTN=['I','II','III'];
function edMake(kind,ms,E,used){const [t,k]=kind.split(':');const n=ms.cards.length;const nm=c=>`«${c.name}»`;
 if(t==='rw'||t==='rwk'){const c=ms.cards.filter(c=>(!k||c.skill===k)&&!used.has(c.eid)).reduce((a,c)=>!a||c.tier<a.tier?c:a,null);if(!c||c.tier>=8)return null;used.add(c.eid);
  return {k:'rw',e:c.eid,h:Math.round(rwNeed(c)*2),sk:c.skill,tx:`Переписать ${nm(c)} (${SKN[c.skill].toLowerCase()}, ${RAR[c.tier][0].toLowerCase()}): «${pick(['сцена провисает','это можно лучше','тут я заснул','перепишите, вы же умеете'])}»`}}
 if(t==='add'){const a=t==='add'&&k==='plot'?2:k==='char'?2:1;return {k:'add',sk:k,a,h:Math.round(30*hMult(sk(k))),tx:`Дописать сцену в акт ${ACTN[a-1]} (${SKN[k].toLowerCase()}): «${{plot:'нужен ещё один труп',char:'добавьте поцелуй',cre:'покажите мир шире',dia:'пусть поговорят',sty:'красивее'}[k]}»`}}
 if(t==='cut'||t==='cutw'||t==='omen'){if(n<=6)return null;const c=ms.cards.filter(c=>(!k||c.skill===k)&&!used.has(c.eid)).reduce((a,c)=>!a||c.tier<a.tier?c:a,null);if(!c)return null;used.add(c.eid);
  const why=t==='omen'?`в рукописи ${n} карточек, а это число мне не нравится`:t==='cut'?{sty:'режьте, это не Толстой',dia:'уберите эту сцену, прошу вас'}[k]||'лишнее':'лишнее, читатель заскучает';return {k:'cut',e:c.eid,h:0,tx:`Вырезать ${nm(c)}: «${why}»`}}
 if(t==='end'){const c=ms.cards[n-1];if(used.has('end'))return null;used.add('end');return {k:'end',to:k,e:c.eid,h:Math.round(rwNeed(c)*2),sk:c.skill,tx:k==='dark'?'Финал мрачнее: «пусть кто-нибудь умрёт»':'Финал светлее: «читатель должен уйти счастливым»'}}
 if(t==='title'){if(used.has('title')||!E.titles)return null;used.add('title');const nt=pick(E.titles).replace('{T}',ms.title);if(nt===ms.title)return null;return {k:'title',to:nt,h:0,tx:`Сменить название на «${nt}»${E.sale?' (обложка продаёт: старт продаж +'+Math.round(E.sale*100)+'%)':''}`}}
 if(t==='ad'){if(used.has('ad'))return null;used.add('ad');const b=pick(['сигареты «Поларис»','газировку «Звёздная»','авто «Меридиан»']);return {k:'ad',b,h:0,tx:`Вставить в главу ${ri(2,9)} ${b}: «реклама в тексте, аванс +20%» (критики −5)`}}
 if(t==='ac'){if(used.has('ac'))return null;const ac=ms.ac||[];const has=id=>ac.includes(id);
  const own=(S.acards||[]).filter(id=>ACM[id]&&!has(id));const want=id=>ACM[id].tags.some(x=>E.want.includes(x));const hate=id=>id&&ACM[id]&&ACM[id].tags.some(x=>E.hate.includes(x));
  let slot=[0,1,2].find(i=>hate(ac[i]));let to=null;
  if(slot!=null){const c=own.filter(id=>want(id)&&!hate(id));to=c.length?pick(c):null}
  else{if(ac.some(id=>id&&want(id)))return null;const c=own.filter(want);if(!c.length)return null;to=pick(c);const a=ACM[to].act;slot=a>=1&&a<=3?a-1:2}
  used.add('ac');const old=ac[slot]&&ACM[ac[slot]];
  return {k:'ac',slot,to,h:0,tx:old?(to?`Акт ${ACTN[slot]}: заменить карточку автора «${old.n}» на «${ACM[to].n}»`:`Акт ${ACTN[slot]}: убрать карточку автора «${old.n}» (${old.tags.filter(x=>E.hate.includes(x)).join(', ').toLowerCase()} — нельзя)`):`Акт ${ACTN[slot]}: поставить карточку автора «${ACM[to].n}» (${ACM[to].tags.filter(x=>E.want.includes(x)).join(', ').toLowerCase()})`}}
 return null}
function edGen(pi,ms,mode){const E=edOf(pi);if(!E||ultim())return [];edIds(ms);const p=PUBS[pi];const req=ED_REQ[p.tier]-(p.tier===0&&pFav(p,ms.g)?1:0);
 let n=[1,1,2][p.tier]+(pFav(p,ms.g)?0:1)+(ms.r<=req?1:0)-(ms.r>=req+3?1:0)-(relGet(pi)>=75?1:0);if(mode==='pord')n=Math.random()<.5?0:1;if(mode==='late')n=1;n=cl(n,0,3);
 const out=[],used=new Set();const pool=E.pool.slice();let guard=0;
 while(out.length<n&&guard++<20){const kind=pool.length?pool.splice(ri(0,pool.length-1),1)[0]:pick(['rw','cutw']);
  if(kind==='pair'){if(used.has('end'))continue;used.add('end');const c=ms.cards[ms.cards.length-1];const h=Math.round(rwNeed(c)*2);
   out.push({k:'end',to:'dark',e:c.eid,h,sk:c.skill,grp:1,tx:'Отто: «Финал мрачнее! Пусть герой проиграет.»'},{k:'end',to:'light',e:c.eid,h,sk:c.skill,grp:1,tx:'Феликс: «Финал светлее! Пусть герой победит.» (выполнишь одно — второй брат обидится)'});n++;continue}
  const d=edMake(kind,ms,E,used);if(d)out.push(d)}
 out.forEach((d,i)=>{d.id=i+1;d.st='open';d.hd=0});return out}
// оценка без шума: та же формула, что при сдаче книги, но с постоянным «случаем», чтобы видеть чистую разницу от правок
function edEval(ms){const r=Math.random;Math.random=()=>.5;try{return evalBook(ms,false)}finally{Math.random=r}}
function edRecalc(ms){const E=ms.ed;const v=edEval(ms);
 ms.lit=Math.round(litClamp(E.l0+v.lit-E.b.lit+E.adj.lit));ms.read=Math.round(readClamp(E.r0+v.read-E.b.read+E.adj.read));ms.r=rarIdx((ms.lit+ms.read)/2,ms.lit,ms.read);
 ms.P=v.P;ms.match=v.match;ms.seam=v.seam;ms.combos=v.combos;for(const id of v.combos)if(!S.combos[id]){S.combos[id]=S.w;log(`<b>Открыто комбо «${esc(CBM[id].n)}»!</b> ${esc(CBM[id].d)}`,1)}}
function edStart(ms,ds,late){const o=ms.pub;ms.stat='edit';const E=edOf(o.pi);
 if(!ms.ed){const b=edEval(ms);ms.ed={pi:o.pi,ds:[],b:{lit:b.lit,read:b.read},l0:ms.lit,r0:ms.read,adj:{lit:0,read:0}}}
 const base=ms.ed.ds.length;ds.forEach((d,i)=>{d.id=base+i+1;ms.ed.ds.push(d)});ms.ed.due=S.w+(late?ri(4,6):ri(6,10)+ds.length*2);ms.ed.late=late?1:0;
 log(`${late?'Уже после подписи ':''}${PUBS[o.pi].n} прислал правки по «${esc(ms.title)}» (${ds.length}). Редактор ${E.nm}: «${E.q}» Срок до ${dateStr(ms.ed.due)}.`,1);
 mail({kind:'info',act:1,text:`Правки по «${ms.title}» от ${PUBS[o.pi].n}: ${ds.length}. Пока не закроешь, книга не выйдет. Смотри «Издатели».`})}
const edOpen=ms=>ms.ed?ms.ed.ds.filter(d=>d.st==='open'||d.st==='work'):[];
const edWork=()=>S.mss.some(m=>m.stat==='edit'&&m.ed&&m.ed.ds.some(d=>d.st==='work'));
function edApply(ms,d,worst){const E=edOf(ms.ed.pi);const c=d.e!=null?edCard(ms,d.e):null;let res='';
 const clampPts=c=>{const k=cap(c.tier)/Math.max(1,ptsSum(c));if(k<1)for(const s of SK)c.pts[s]*=k};
 if(d.k==='rw'){if(!c){res='карточки уже нет'}else{const o=rewriteOddsT(c);const up=worst?0:Math.min(90,o.up+(E.help||0)+10),dn=worst?60:o.down;const x=Math.random()*100;c.rwN=(c.rwN||0)+1;
  if(x<dn&&c.tier>0){c.tier--;clampPts(c);res=`вышло хуже: ${RAR[c.tier][0].toLowerCase()}`}else if(x<dn+up&&c.tier<8){c.tier++;const k=cap(c.tier)*.9/Math.max(1,ptsSum(c));if(k>1)for(const s of SK)c.pts[s]*=k;res=`удачно: ${RAR[c.tier][0].toLowerCase()}`}else res='ни лучше, ни хуже'}}
 else if(d.k==='add'){const n=ms.cards.length;const avgT=ms.cards.reduce((a,c)=>a+c.tier,0)/Math.max(1,n);let t=Math.round(avgT)-(worst?2:0);if(!worst){const x=Math.random()*100;if(x<Math.max(0,(sk(d.sk)-5)*8))t++;else if(x>100-(sk(d.sk)<4?20:5))t--}t=cl(t,0,8);
  const dl=ms.cards.filter(c=>c.dil!=null).map(c=>c.dil);const pts={};const C=cap(t)*.85;for(const s of SK)pts[s]=C*(s===d.sk?.6:.1);
  const nc={name:'Вставка: '+d.tx.split('«')[1].replace('»',''),skill:d.sk,tier:t,pts,done:true,prog:1,dil:dl.length?dl.reduce((a,x)=>a+x,0)/dl.length:50,eid:++ms.ceid,ins:1};
  let at=n;for(let i=n-1;i>=0;i--)if(actOf(i,n)<=d.a){at=i+1;break}ms.cards.splice(at,0,nc);res=`${RAR[t][0].toLowerCase()} карточка в акте ${ACTN[d.a-1]}`}
 else if(d.k==='cut'){if(c){ms.cards=ms.cards.filter(x=>x!==c);res='вырезано'}}
 else if(d.k==='end'){const s=d.to==='dark'?{lit:4,read:-3}:{lit:-3,read:5};ms.ed.adj.lit+=s.lit*(worst?1.5:1);ms.ed.adj.read+=s.read*(worst?.5:1);if(c)c.rwN=(c.rwN||0)+1;res=d.to==='dark'?'финал стал мрачнее':'финал стал светлее';
  if(d.grp)for(const x of ms.ed.ds)if(x!==d&&x.grp===d.grp&&(x.st==='open'||x.st==='work')){x.st='gone';x.res='брат проиграл спор';relAdd(ms.ed.pi,-4,d.to==='dark'?'Феликс обиделся за светлый финал':'Отто обиделся за мрачный финал')}}
 else if(d.k==='title'){res=`было «${ms.title}»`;ms.title=d.to;if(E.sale)ms.edSale=(ms.edSale||0)+E.sale}
 else if(d.k==='ad'){const o=ms.pub;const add=Math.round(o.adv*.2/5)*5;if(o.paid>=3){const a=bookInc(add,1);S.money+=a;incWrite(a)}else o.adv+=add;ms.ed.adj.lit-=5;res=`аванс +${kr(add)}`}
 else if(d.k==='ac'){ms.ac=(ms.ac||[null,null,null]).slice();ms.ac[d.slot]=d.to;res=d.to?`теперь «${ACM[d.to].n}»`:'карточки нет'}
 if(E.tl){ms.ed.adj.lit+=E.tl.lit;ms.ed.adj.read+=E.tl.read}
 d.st='done';d.res=res+(worst?' (правил редактор сам)':'');edRecalc(ms);
 log(`Правка «${esc(ms.title)}»: ${esc(d.tx.split(':')[0])} — ${esc(d.res)}. Теперь критики ${ms.lit}, читатели ${ms.read}.`)}
function edCheckDone(ms){if(ms.stat!=='edit'||edOpen(ms).length)return;const o=ms.pub;const E=edOf(o.pi);ms.stat='signed';
 o.release=S.w+Math.max(2,Math.round(o.lead*(ms.ed.late?.5:1)));if(o.paid===1)o.next=S.w+4+(E&&E.late||0);
 if(!ms.ed.miss)relAdd(o.pi,3,'правки сданы в срок');log(`Правки по «${esc(ms.title)}» закрыты: ${rtag(ms.r)} · критики ${ms.lit} · читатели ${ms.read}. Выход ${dateStr(o.release)}.`,1)}
// часы правок идут из письма раньше книги в работе: издатель ждать не любит
function edTick(H){let used=0;for(const ms of S.mss){if(ms.stat!=='edit')continue;for(const d of ms.ed.ds){if(d.st!=='work')continue;if(H-used<=1e-3)break;
  const u=Math.min(H-used,d.h-d.hd);d.hd+=u;used+=u;if(d.sk)addXP(d.sk,u);if(d.hd>=d.h-1e-3)edApply(ms,d)}edCheckDone(ms)}return used}
function edDo(msId,id){const ms=S.mss.find(m=>m.id===msId);if(!ms||ms.stat!=='edit')return;const d=ms.ed.ds.find(x=>x.id===id);if(!d||d.st!=='open'||(d.grp&&ms.ed.ds.some(x=>x!==d&&x.grp===d.grp&&x.st==='work')))return;
 if(!d.h){edApply(ms,d);edCheckDone(ms);return}d.st='work';if(!S.book||S.book.paused)S.focus='book';fixSched();log(`Сел за правку: ${esc(d.tx.split(':')[0])} (${d.h} ч из часов письма).`)}
function edStub(msId,id){const ms=S.mss.find(m=>m.id===msId);if(!ms||ms.stat!=='edit')return;const d=ms.ed.ds.find(x=>x.id===id);if(!d||d.st!=='open'||d.firm)return;
 const pi=ms.ed.pi,E=edOf(pi),o=ms.pub;const y=E.y+S.fame/300,x=Math.random();
 if(x<y){d.st='gone';d.res='редактор уступил';if(E.respect)relAdd(pi,3,`${E.nm} уважает упрямых`);log(`Упёрся по «${esc(ms.title)}»: ${E.nm} махнул рукой, правку сняли.`,1)}
 else if(x<y+E.c){d.st='gone';const cut=Math.round(o.adv*.15/5)*5;if(o.paid>=3)S.money-=cut;else o.adv-=cut;d.res=`сняли, но аванс −${kr(cut)}`;relAdd(pi,-2);log(`Упёрся по «${esc(ms.title)}»: правку сняли, но ${PUBS[pi].n} урезал аванс на ${kr(cut)}.`,1)}
 else{d.firm=1;relAdd(pi,-3,'спор из-за правки');log(`Упёрся по «${esc(ms.title)}»: ${E.nm} стоит на своём. Эту правку придётся сделать или продавить.`,1)}
 edCheckDone(ms)}
function edPush(msId,id){const ms=S.mss.find(m=>m.id===msId);if(!ms||ms.stat!=='edit')return;const d=ms.ed.ds.find(x=>x.id===id);const pi=ms.ed.pi;if(!d||d.st!=='open'||!edLever(pi))return;
 d.st='gone';d.res='продавил';if(!tOn(TN.pet))relAdd(pi,-5,'продавил правку');log(`Продавил правку по «${esc(ms.title)}»: ${esc(d.tx.split(':')[0])} — снято.`,1);edCheckDone(ms)}
function edWeek(){for(const ms of S.mss.slice()){const o=ms.pub;if(!o)continue;
 if(ms.stat==='edit'&&S.w>=ms.ed.due){ms.ed.miss=1;for(const d of edOpen(ms))edApply(ms,d,1);relAdd(o.pi,-6,`сорван срок правок «${ms.title}»`);log(`Срок правок «${esc(ms.title)}» вышел: ${PUBS[o.pi].n} отредактировал без тебя.`,1);edCheckDone(ms)}
 if(ms.stat==='signed'&&o.lateEd&&S.w>=o.lateEd){delete o.lateEd;if(S.w<o.release-1&&!ultim()){const ds=edGen(o.pi,ms,'late');if(ds.length)edStart(ms,ds,1)}}}}
// торг по характеру редактора
function haggle(m){const o=m.o;const E=edOf(o.pi);const h=E?E.hag:'std';if(o.haggled)o.hag2=true;o.haggled=true;const x=Math.random();const P=PUBS[o.pi].n;
 const win=()=>{o.adv=Math.round(o.adv*1.2/5)*5;o.roy+=.01;relAdd(o.pi,-2);m.text=`${P} уступил: аванс ${kr(o.adv)}, роялти ${Math.round(o.roy*100)}%.`};
 const lose=()=>{S.mail=S.mail.filter(y=>y!==m);const ms=S.mss.find(y=>y.id===m.ms);if(ms){ms.rej.push(o.pi);if(!ms.subs.length)ms.stat='desk'}relAdd(o.pi,-10);log(`${P} обиделся на торг и отозвал предложение.`,1)};
 const safe=perkOn('insider')||bkOn('hamlet');
 if(h==='eds'){const ms=S.mss.find(y=>y.id===m.ms);win();const add=ms&&!ultim()?edGen(o.pi,ms,'late'):[];if(add.length){add.forEach(d=>{d.id=(o.eds||[]).length+1;(o.eds=o.eds||[]).push(d)});m.text+=' «Но тогда ещё одна правка» (пункт 14.4).'}return}
 const pw=h==='love'?(o.hag2?.45:.7):h==='hate'?.25:h==='cold'?.4:.55,pk=h==='love'?(o.hag2?.25:.3):h==='hate'?.35:h==='cold'?.6:.25;
 if(x<pw)win();else if(x<pw+pk||cabOn('r_phone')||h==='cold')m.text+=h==='cold'?' Ворон даже не поднял глаз от рукописи.':' Редактор поморщился и оставил как было.';
 else if(safe)m.text+=' Свой человек шепнул: дальше не дави. Предложение в силе.';else lose()}
// HTML: список правок в оффере и панель правок у рукописи
const edListHTML=ds=>ds&&ds.length?`<ul class="small edl">${ds.map(d=>`<li>${esc(d.tx)}${d.h?` <span class="mute">· ${d.h} ч</span>`:''}</li>`).join('')}</ul>`:'<div class="small okc">Без правок: «печатаем как есть».</div>';
function edPanelHTML(ms){const E=ms.ed,pi=E.pi,ed=edOf(pi),lev=edLever(pi);const left=E.due-S.w;
 let h=`<div class="small"><b>Правки ${esc(PUBS[pi].n)}</b> · редактор ${esc(ed.nm)} (${esc(ed.who)}) · до ${dateStr(E.due)} <span class="${left<=2?'red':'mute'}">(осталось ${left} нед.)</span>. Пока не закроешь, книга не выходит; часы правок идут из письма раньше книги. Не успеешь — отредактируют без тебя и хуже.</div><ul class="small edl">`;
 for(const d of E.ds){h+=`<li>${d.st==='gone'?'<s>':''}${esc(d.tx)}${d.st==='gone'?'</s>':''} `;
  if(d.st==='open')h+=`<button class="mini pri" data-act="edDo" data-m="${ms.id}" data-v="${d.id}">${d.h?`Выполнить (${d.h} ч)`:'Выполнить'}</button><button class="mini" data-act="edStub" data-m="${ms.id}" data-v="${d.id}" ${d.firm?'disabled title="Уже упирался: редактор стоит на своём"':`title="Шанс, что уступит ~${Math.round(Math.min(1,ed.y+S.fame/300)*100)}%, что урежет аванс ~${Math.round(ed.c*100)}%"`}>Упереться</button><button class="mini" data-act="edPush" data-m="${ms.id}" data-v="${d.id}" ${lev?'':'disabled'} title="${esc(edLeverTxt(pi))}${tOn(TN.pet)?'':'; отношения −5'}">Продавить</button>`;
  else if(d.st==='work')h+=`<span class="mute">пишу ${Math.round(d.hd)}/${d.h} ч</span>`;
  else h+=`<span class="${d.st==='done'?'okc':'mute'}">${d.st==='done'?'✓ ':''}${esc(d.res||'')}</span>`;
  h+='</li>'}
 return h+'</ul>'}
