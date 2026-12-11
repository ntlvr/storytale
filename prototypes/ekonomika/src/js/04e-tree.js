// ===================== ДЕРЕВО УМЕНИЙ (v32, PV 2026-12-11) =====================
// Узлы, цены, развилки — из редактора дерева (prototypes/derevo: tree.json + правки PV), см. ../skill-tree.json и tree_sync.py.
// Очки: 1 за уровень автора (макс. 99). Опыт автора = весь опыт навыков (общий, своего опыта у узлов нет).
// Эффекты узлов идут через pfx(key,arg) (TFX: число = за ранг, функция (ранг,arg)) и через флаги tOn(id) в нужных местах кода.
// Где механики в прототипе нет — заглушка: узел покупается (он нужен как проход), но эффекта нет; причина в TSTUB (видно в игре и в TODO-derevo.md).
const TREE=/*TREE*/@@TREE@@/*/TREE*/;
const TNM={};TREE.nodes.forEach(n=>TNM[n.id]=n);
const TMAIN=['craft','read','life','home','market','fame'];
// развилки «или»: узлы с буквой f у одного родителя в одной ветке (как в редакторе)
const TFG={};TREE.nodes.forEach(n=>{if(!n.f)return;(n.r.length?n.r:['']).forEach(p=>{const k=n.b+'|'+p;(TFG[k]=TFG[k]||[]).push(n)})});
const TN={pyro:'new_mxdw9e98',phoenix:'new_mxgsb01',ashK:'new_mxgsb02',readBurn:'new_mxgsr7h8',fire:'new_mxe0ksnh',rw2:'new_mxe142tq',limitless:'new_mxe1giyr',
 flat:'new_mxfcb05',drink:'new_mxfcb06',grey:'new_mxfcb04',hand:'new_mxdyvuuq',nodraft:'new_mxe3pqqi',plain:'new_mxfbas15',auto:'new_mxfbassu',
 resume:'new_mxchuhu9',workah:'new_mxchefo5',idler:'new_mxchwxx5',soul:'new_mxcil1a6',yes:'new_mxdy3olt',brevity:'new_mxdy3jkw',
 habits:'new_mxckzb78',pure:'new_mxclkuzn',dirty:'new_mxcllcza',razum:'new_mxclpovi',neural:'new_mxclqqwr',
 muse:'new_mxlh24',giver:'new_mxlh25',dandy:'new_mxlh22',hoard:'new_mxlh15',bare:'new_mxlh02',cell:'new_mxlh03',
 pet:'new_mxmk12',metro:'new_mxmk21',niche:'new_mxmk23',wave:'new_mxmk24',transl:'new_mxmk31',
 black:'new_mxfm03',duck:'new_mxfm05',famous:'new_mxfm06',leo:'new_mxfm07',laur:'new_mxfm08',merit:'new_mxfm09',press:'new_mxfm11'};
const tRank=id=>(S&&S.tree&&S.tree[id])||0;
const tOn=id=>tRank(id)>0;
// уровень автора
const ALV_MAX=99,ALV_XP=6000,ALV_P=1.5;
const lvXP=L=>L<=1?0:Math.round(ALV_XP*Math.pow((L-1)/(ALV_MAX-1),ALV_P));
function tInit(){if(S.tree)return;S.tree={};S.axp=SK.reduce((a,k)=>a+(S.sk[k]||0),0);S.tpE=0}
function alv(){if(!S)return 1;tInit();let L=1;while(L<ALV_MAX&&S.axp>=lvXP(L+1))L++;return L}
function gainAXP(v){if(!(v>0))return;const b=alv();S.axp+=v;const a=alv();if(a<=b)return;let n=a-b;
 for(let L=b+1;L<=a;L++)if(tOn(TN.razum)&&Math.random()<.33){S.tpE++;n++}
 log(`<b>Уровень автора ${a}.</b> +${n} ${n===1?'очко':'очка'} умений (свободно ${tPts()}). Вкладка «Автор → Умения».`,1)}
const tSpent=()=>{let s=0;for(const id in S.tree||{})if(TNM[id])s+=S.tree[id]*TNM[id].c;return s};
const tPts=()=>alv()-1+(S.tpE||0)-tSpent();
const tAvail=n=>{if(!n.r.length)return true;const ok=n.r.map(p=>tOn(p));return n.rq==='all'?ok.every(Boolean):ok.some(Boolean)};
function tBlocker(n){if(!n.f)return null;for(const p of(n.r.length?n.r:[''])){const G=TFG[n.b+'|'+p]||[];if(G.length<2)continue;for(const y of G)if(y!==n&&y.f!==n.f&&tOn(y.id))return y}return null}
const tGenre=n=>!TMAIN.includes(n.b);
function tWhyNot(n){const r=tRank(n.id);if(tGenre(n))return 'жанровые ветки пока заглушка';if(r>=n.mx)return 'взято полностью';
 const bl=tBlocker(n);if(bl)return `развилка: уже выбрано «${bl.n}»`;if(!tAvail(n))return n.rq==='all'?'нужны все узлы ниже':'нужен узел ниже';
 if(tPts()<n.c)return `не хватает очков (${tPts()} из ${n.c})`;return ''}
function tBuy(id){const n=TNM[id];if(!n||tWhyNot(n))return;S.tree[id]=tRank(id)+1;
 if(id===TN.razum&&S.tree[id]===1){let k=0;for(let L=2;L<=alv();L++)if(Math.random()<.33)k++;S.tpE+=k;if(k)log(`Разум: бросок за прошлые уровни дал +${k} оч.`,1)}
 log(`Умение «${esc(n.n)}»${n.mx>1?' '+S.tree[id]+'/'+n.mx:''} взято.${TSTUB[id]?' (пока заглушка)':''}`,1)}
function tReset(){S.tree={};S.tpE=0;log('Дерево умений сброшено (кнопка прототипа).',1)}
// ---------- помощники для эффектов ----------
const wkWriteH=()=>S.book&&!S.book.paused?(S.sch.write||0)+habEff().wr:0;
const zeros=x=>x<100?0:5*(Math.floor(Math.log10(x))-1);
const CLOTH=['Голова','Тело','Руки'];
const emptyCloth=()=>CLOTH.filter(s=>!S.eq[s]).length;
const emptyPl=()=>Math.max(0,slotsMax()-slotsUsed());
const ashPow=()=>1+pfx('ashPow')/100;
const posYears=()=>S.job.on?Math.floor((S.w-(S.job.posW!=null?S.job.posW:S.w-S.job.wk))/52):0;
const museOn=()=>(S.muse||0)>S.w;
const prizeN=()=>S.books.filter(b=>b.prize).length;
// эффекты: ключ pfx -> число за ранг или функция (ранг, arg)
const TFX={
 // ---- Ремесло
 fast:{spd:10},
 new_mxcxq64e:{cap:5},
 new_mxfcb01:{inspEff:10},
 new_mxcxrk14:{dilNeg:10},
 new_mxcxs0dp:{dilPos:10},
 new_mxdyocta:{inspReg:2},
 new_mxe0giku:{spd:()=>dilV()>80?25:0},
 new_mxe0glb1:{acPow:10},
 new_mxe10gj8:{rwUp:25,rwTime:100},
 new_mxe13uf2:{spd:()=>wkWriteH(),tierCh:()=>wkWriteH(),cap:()=>wkWriteH()},
 new_mxe1giyr:{dilMax:r=>[0,10,25,50][r],dilNeg:50},
 new_mxe2n3p1:{inspCap:r=>alv()*[0,1,1.5,2][r],inspEff:r=>alv()*[0,1,1.5,2][r]},
 new_mxfcb02:{inspCap:r=>alv()*[0,1,1.5,2][r]},
 new_mxfcb04:{spd:()=>(S.grey||{}).spd||0,cap:()=>(S.grey||{}).cap||0,dilPos:()=>(S.grey||{}).dilPos||0,inspEff:()=>(S.grey||{}).inspEff||0},
 new_mxfcb07:{inspReg:3},
 new_mxgr2j5l:{cap:(r,g)=>g?r*Math.floor(S.gxp[g]||0):0},
 new_mxgr2zt5:{acPow:r=>[0,25,50,100][r],comboPow:r=>[0,25,50,100][r]},
 new_mxdznrjr:{spd:()=>S.insp<.4*inspCap()?25:0},
 new_mxdznu9r:{cap:()=>dilV()<40?15:0},
 new_mxe3pqqi:{spd:25,tierCh:10},
 new_mxfbas15:{cap:33},
 new_mxfbatkj:{spd:()=>5*(S.razgon||0),cap:()=>2*(S.razgon||0)},
 new_mxfbauc8:{spd:r=>r*S.books.length,cap:r=>r*S.books.length},
 new_mxe0ksnh:{cap:(r,g)=>g?Math.min(20,2*((S.burnG||{})[g]||0)):0},
 new_mxgsb02:{ashK:r=>[0,50,100,150][r]},
 new_mxgst4p3:{inspCap:()=>Math.min(100,3*(S.ash||0))*ashPow()},
 new_mxgst66n:{ashPow:20},
 // ---- Карьера
 sleep:{sal:5,inspW:-1},
 new_mxch3dl3:{promo:10},
 new_mxch10h4:{sal:r=>5*r*posYears()},
 new_mxchefo5:{sal:()=>S.job.effort?20:0},
 new_mxci3fx3:{inspReg:5},
 new_mxcikj4s:{sal:()=>S.job.on?Math.floor((S.job.wk||0)/100):0},
 new_mxcikyqc:{sal:()=>Math.round(S.fame)},
 new_mxcy4qjb:{ordXP:15},
 new_mxdw1wg2:{ordPay:10},
 new_mxdw2sdu:{storySc:10},
 // ---- Начитанность
 new_mxcjpidk:{uniCh:()=>readN()},
 new_mxcju7nr:{anXP:10},
 new_mxck926o:{eduB:10},
 new_mxckzb78:{spd:()=>Math.floor(readN()/10)},
 new_mxckzfj0:{xp:10},
 new_mxcl4oxy:{cap:5},
 new_mxclq4f3:{spd:()=>(S.hist||[]).length},
 new_mxclqcs4:{inspCap:()=>readN()},
 new_mxclqp3w:{cap:()=>alv()},
 // ---- Жизнь
 new_mxlh11:{restIns:25},
 new_mxlh01:{poorNeg:25},
 new_mxlh21:{walk:r=>[0,20,35,50][r]},
 new_mxlh02:{spd:()=>5*emptyCloth(),cap:()=>5*emptyCloth(),inspCap:()=>5*emptyCloth()},
 new_mxlh03:{spd:()=>3*emptyPl(),cap:()=>3*emptyPl(),inspCap:()=>3*emptyPl(),inspEff:()=>3*emptyPl()},
 new_mxlh12:{xp:()=>freeH()},
 new_mxlh22:{dandy:10},
 new_mxlh24:{spd:()=>museOn()?25:(S.museSad||0)>S.w?-15:0,cap:()=>museOn()?20:0,acPow:()=>museOn()?25:0,comboPow:()=>museOn()?25:0,inspDecay:()=>museOn()?50:0},
 new_mxlh17:{spd:()=>zeros(S.money),inspCap:()=>zeros(S.money)},
 new_mxlh25:{spd:()=>zeros(S.given||0),cap:()=>zeros(S.given||0)},
 // ---- Рынок
 new_mxmk01:{adv:5},
 new_mxmk11:{acc:3},
 new_mxmk13:{roy:1},
 // ---- Слава
 new_mxfm01:{fanGain:5},
 new_mxfm02:{relFame:10},
 new_mxfm11:{critT:()=>prizeN()}};
// заглушки: чего нет в прототипе (то же — в TODO-derevo.md)
const TSTUB={
 new_mxgsb03:'концовка «Литературная ТЭЦ»: госзаказ, план страниц, счётчик квартир — нужна лейтгейм-механика',
 new_mxdxzwwp:'бонусы коронного жанра берутся из жанровых веток, а они пока заглушки',
 new_mxfcb03:'уровней жанра и подсказок комбо в прототипе нет',
 new_mxgr2og8:'двойного жанра (мультижанр) в прототипе экономики нет',
 new_mxgrk85y:'уровней жанра (лимит 10) в прототипе нет',
 new_mxgrkaxj:'третьего жанра-приправы нет: нужен мультижанр и жанровые ветки',
 new_mxfbav3x:'«Литературная машина»: цепочка книг без остановки, вехи и газетные заголовки — отдельная лейтгейм-механика',
 new_mxgtxqz8:'псевдонимов в прототипе нет (своя известность, фанаты, жанр)',
 new_mxe3oi7r:'нужны псевдонимы',new_mxgub3ag:'нужны псевдонимы',new_mxgucyxh:'нужны псевдонимы',
 new_mxguhwzo:'нужны псевдонимы со своими навыками; переименование вдохновения в «рассудок» ждёт механику рассудка от PV',
 new_mxgv9j1t:'нужны псевдонимы-личности',new_mxgvj5zd:'нужны псевдонимы',new_mxgvp1oi:'нужны псевдонимы',new_mxgvsqaz:'нужны псевдонимы',
 new_mxgvxl4c:'нужны личности и механика рассудка (PV накидает сам)',
 new_mxgvyo0d:'концовка «Бездна посмотрит в тебя»: рекурсия личностей, «Собраться», рассудок — PV накидает механику рассудка',
 new_mxi62jyn:'бонусов профессий по рангам пока нет',
 new_mxfcs01:'сборников рассказов в прототипе нет',
 new_mxlh07:'жилья «Бочка» нет; бонусы за пустые места (Келья) работают',
 new_mxlh19:'«пишешь лёжа»: запрет работы, переезда, прогулок и кружка — не сделано',
 new_mxmk14:'правок издателя (редактура красным карандашом) в прототипе пока нет',
 new_mxmk15:'аукциона за рукопись между издателями нет',
 new_mxmk22:'прогноза волны спроса на полгода во вкладке «Рынок» нет',
 new_mxmk25:'«Законодатель мод»: разгон спроса и мода по твоему жанру — не сделано',
 new_mxmk32:'собраний сочинений (переиздание старых книг) нет',
 new_mxfm04:'в прототипе фанаты и так не уходят после слабой книги (только тают, если 3 года без книг)',
 new_mxfm10:'народной премии с уникальными бонусами нет',
 new_mxfm12:'супер-фанатов, фанфиков и роста фанатов без книг нет',
 new_mxfm13:'высшей премии века нет'};
// частичные: эффект есть, но упрощён (пишется в окне умения)
const TPART={
 new_mxchefo5:'«не тратит доп. вдохновение»: старание и так не тратит вдохновение; работают +20% к зарплате и +4 ч работы',
 new_mxcikj4s:'«финальное повышение» не закрыто: сейчас все ступени открыты всем; работает только +1% к зарплате за каждые 100 недель на работе',
 new_mxckzb78:'сам берёт следующую книгу из библиотеки и сам садится за разбор прочитанного',
 new_mxfbassu:'книга пишется в часы работы и чтения (половина скорости), усердие не выше 30',
 new_mxfm06:'всё, что выше 100, прибавляется вдвое медленнее',
 new_mxfm08:'в номинанты попадают книги с критиками от 65 (было 75)',
 new_mxlh24:'муза приходит с шансом 8% в неделю, гостит 4–10 недель; если вдохновение упало ниже 80% — уходит, месяц −15% скорости',
 new_mxfcb06:'уровень автора делится на 10 (шкала навыка 1–10)',
 new_mxfcb02:'«каждый уровень» понят как уровень автора, ранги +1 / +1,5 / +2%',
 new_mxe2n3p1:'ранги +1 / +1,5 / +2% за уровень автора',
 new_mxlh02:'«ко всем бонусам» = скорость, лимит карточек и предел вдохновения',
 new_mxlh22:'одежда = голова, тело, руки',
 new_mxfjdgub:'доступ в ветку работает; удвоение цены умений перфекциониста не сделано (вопрос открыт)',
 new_mxfjdjws:'доступ в ветку работает; удвоение цены умений конвейера не сделано (вопрос открыт)'};
function treeFx(key,arg){if(!S||!S.tree)return 0;let v=0;for(const id in S.tree){const r=S.tree[id];if(!r)continue;const f=TFX[id];if(!f||f[key]==null)continue;const x=f[key];v+=typeof x==='function'?x(r,arg):x*r}return v}
// ---------- точечные правки механик ----------
const poorK=x=>x<0?x*(1-Math.min(100,pfx('poorNeg'))/100):x;
const dilMax=()=>100+pfx('dilMax');
const acPowK=()=>1+pfx('acPow')/100;
const isCloth=it=>it&&CLOTH.includes(it.sl);
const dandyK=it=>isCloth(it)&&tOn(TN.dandy)?Math.pow(2,tRank(TN.dandy)):1;
const hoardK=()=>tOn(TN.hoard)?1+((S.cab||[]).length+Object.keys(S.eq||{}).length)/100:1;
const resumeLvl=p=>tOn(TN.resume)&&S.lastLvl>0&&PROF[p]&&!PROF[p].odd&&!PROF[p].taxi?Math.min(PROF[p].t.length-1,S.lastLvl-1):0;
const canBurn=()=>tOn(TN.pyro)||perkOn('burner');
const famePut=v=>{if(!tOn(TN.famous))return cl(v,0,100);if(v<=100)return Math.max(0,v);const b=Math.max(100,S.fame);return v>b?b+(v-b)/2:v};
const prizeMul=()=>tOn(TN.merit)?1.45:1.3;
function relStartK(ms,d){let k=1;const m=tRank(TN.metro);if(m)k*=1-[0,.1,.15,.2][m];if(tOn(TN.wave))k*=d>=80?1.5:d<20?.7:1;if(tOn(TN.transl)&&ms.lit>=60)k*=1.4;return k}
const metroKeep=k=>{const m=tRank(TN.metro);return m?1-(1-k)*(1-[0,.25,.5,.75][m]):k};
// книга взята в работу: Разгон, Феникс
function treeBookStart(B){S.razgon=S.lastShip!=null&&S.w-S.lastShip<=2?Math.min(10,(S.razgon||0)+1):0;
 const ph=S.phoenix&&S.phoenix[B.g];if(tOn(TN.phoenix)&&ph){const c=JSON.parse(JSON.stringify(ph));c.src='Феникс';c.done=true;c.prog=1;B.cards[0]=c;delete S.phoenix[B.g];log(`Феникс: книга начинается с карточки сожжённой рукописи «${esc(c.name)}».`,1)}}
// сожгли рукопись
function treeBurn(ms){S.burnG=S.burnG||{};S.burnG[ms.g]=(S.burnG[ms.g]||0)+1;const best=(ms.cards||[]).slice().sort((a,b)=>b.tier-a.tier)[0];if(best){S.phoenix=S.phoenix||{};S.phoenix[ms.g]=best}}
// дочитал книгу (первый раз)
function treeReadDone(b){if(!tOn(TN.readBurn)||S.anDone[b.id])return;S.anDone[b.id]=1;const a=1*(1+pfx('ashK')/100);S.ash=(S.ash||0)+a;addXP(b.k,bkXP(b)*.3);log(`После прочтения — сжечь: «${esc(b.t)}» в печке. Пепел +${String(Math.round(a*10)/10).replace('.',',')}.`)}
// неделя
function treeWeek(){tInit();
 if(tOn(TN.grey)&&S.w%52===0){const o=pick(['spd','cap','dilPos','inspEff',null]);const r=tRank(TN.grey);if(o){S.grey=S.grey||{};S.grey[o]=(S.grey[o]||0)+r;log(`Седые волосы: +${r}% ${{spd:'к скорости письма',cap:'к лимиту карточек',dilPos:'к бонусам усердия',inspEff:'к бонусам вдохновения'}[o]} навсегда.`,1)}else log('Седые волосы: год прошёл, а мудрости не прибавилось.')}
 if(tOn(TN.duck)&&S.w%13===0){S.fame=famePut(S.fame+2);log(pick(['Газеты: «Известный писатель замечен в цирке с крокодилом». +2 известности.','Газеты: «Писатель купил пароход и утопил его в пруду». +2 известности.','Газеты: «Литератор вызвал на дуэль памятник». +2 известности.']))}
 if(tOn(TN.muse)){const hi=S.insp>=.8*inspCap();if(museOn()&&!hi){S.muse=0;S.museSad=S.w+4;log('Муза ушла: вдохновение упало. Месяц всё валится из рук (−15% скорости).',1)}
  else if(!museOn()&&hi&&Math.random()<.08){S.muse=S.w+ri(4,10);log('<b>Пришла муза.</b> Пишется быстрее и лучше, но вдохновение тает сильнее. Не урони его ниже 80%.',1)}}
 if(tOn(TN.habits)){if(!S.read&&S.libB&&S.libB.length&&loanN()<LOAN_MAX)A.libb({v:S.libB[0]});if(!S.an){const b=BOOKS.find(x=>(S.readDone||{})[x.id]>0&&!S.anDone[x.id]&&anOk(x));if(b)A.anb({v:b.id})}}
 if(tOn(TN.yes)&&!S.order&&!S.test&&!ordBlock()){const L=(S.board||[]).filter(o=>ordLv(o.sk)>=(o.req||1)).sort((a,b)=>b.pay[1]-a.pay[1]);if(L.length){const o=L[0];S.board=S.board.filter(x=>x!==o);S.order=Object.assign({},o,{done:0,tw:S.w});log(`Yes Man: взял заказ «${esc(o.n)}».`)}}}
// эффекты на хуках
hook('onBookEval',x=>{const p=pfx('critT');if(p)x.lit+=p;const cp=pfx('comboPow');if(cp)for(const c of bookCombos(x.B)){x.lit+=(c.e.lit||0)*cp/100;x.read+=(c.e.read||0)*cp/100}});
