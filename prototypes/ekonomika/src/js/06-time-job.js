// ===================== ВРЕМЯ И ЧАСЫ =====================
const holiday=()=>S.job.on&&S.job.p==='school'&&S.w%52>=26&&S.w%52<34;
function jobH(){if(!S.job.on||holiday())return 0;let h=PROF[S.job.p].h;if(S.job.part)h=Math.round(h/2);if(S.job.effort)h+=5;if(tOn(TN.workah))h+=4;if(tOn(TN.idler))h=Math.max(0,h-4);if(S.job.side&&S.job.p!=='odd')h+=SIDE_H;return h}
// v41 (PV): подработка вечерами при основной работе — времени почти не остаётся, зато копейка сверху
const SIDE_H=20,SIDE_PAY=5,SIDE_INS=2;
const sidePay=()=>S.job.on&&S.job.side&&S.job.p!=='odd'&&!holiday()?SIDE_PAY*em():0;
function freeH(){return Math.max(0,168-56-35-jobH()+eqEff().hr+habEff().free+(S.house===2&&S.hab.includes('walk')?3:0)+pfx('freeH')-studyH())}
// Распределения часов нет: одно текущее дело (книга или заказ), туда идут все свободные часы, кроме отдыха.
// Отдых = половина свободного времени (минимум 10 ч). Чтение — перед сном, 3 ч из сна, основному делу −1 ч (засиживаешься).
const restBase=()=>Math.min(freeH(),Math.max(10,Math.round(freeH()*.5)));
const hasOrd=()=>!!(S.order||S.test);
const canRd=()=>!!(S.read||(S.loans&&S.loans.length));
function effFocus(){let f=S.focus||'book';const bk=(S.book&&!S.book.paused)||edWork();const alt=()=>bk?'book':hasOrd()?'ord':S.an?'an':'rest';if(f==='rd')f=alt();if(f==='book'&&!bk)f=alt();if(f==='ord'&&!hasOrd())f=alt();if(f==='an'&&!S.an)f=alt();return f}
function fixSched(){const fr=freeH();const nl=perkOn('nightlib');const rd=S.read&&!nl?1:0;let act=Math.max(0,fr-restBase()-rd);const col=S.column?Math.min(5,act):0;const ef=effFocus();
 S.sch={read:S.read?(nl?6:3):0,ord:col+(ef==='ord'?act-col:0),write:ef==='book'?act-col:0,an:ef==='an'?act-col:0}}
const restH=()=>Math.max(0,freeH()-S.sch.write-S.sch.ord-(S.sch.an||0));
// v59 (PV): СВОБОДНОЕ ВРЕМЯ — часы отдыха (половина свободного, без дела — все) тратятся на выбранное занятие.
// ins — вдохновение за час; cost — кр за час (×эпоха). Чтение книг до LEIS_RD ч/нед, дальше и без книги — газеты и бульварщина.
const LEIS={rest:{n:'Отдых',ins:.1,cost:0,d:'ничего не делаешь: бесплатно, немного вдохновения'},
 read:{n:'Чтение',ins:.1,cost:0,d:'книги до 15 ч в неделю, остальное — газеты и бульварщина (немного опыта, 0,02 кр/ч)'},
 walk:{n:'Прогулки и кафе',ins:.3,cost:.03,d:'втрое больше вдохновения, чем отдых; 0,03 кр/ч'},
 watch:{n:'Наблюдать за людьми',ins:.05,cost:0,d:'записная книжка: следующая идея выходит лучше (до +8 к очкам), вдохновения почти нет'},
 club:{n:'Литкружок',ins:.1,cost:.05,d:'знакомства: отношения с издателями и капля известности; 0,05 кр/ч'}};
const LEIS_RD=15,PULP_COST=.02,PULP_XP=.4,NOTE_MAX=8;
const leis=()=>LEIS[S.leis]?S.leis:'rest';
const noteBonus=()=>Math.min(NOTE_MAX,(S.note||0)/8);
// день: H — часы свободного времени за день; возвращает вдохновение
function leisDay(H){const k=leis(),L=LEIS[k];if(H<=0)return 0;const wk=k==='walk'?1+pfx('walk')/100:1;let cost=L.cost*H*wk;
 if(k==='read'){const bh=canRd()?Math.min(H,Math.max(0,LEIS_RD-(S.lrd||0))):0;if(bh>0){readTick(bh);S.lrd=(S.lrd||0)+bh}
  const ph=H-bh;if(ph>0){addXP(pick(SK),ph*PULP_XP);cost+=ph*PULP_COST;S.pulpW=(S.pulpW||0)+ph}}
 if(k==='watch')S.note=Math.min(NOTE_MAX*8,(S.note||0)+H);
 if(k==='club'){S.clubH=(S.clubH||0)+H;if(S.clubH>=25){S.clubH-=25;const P=PUBS.map((p,i)=>i).filter(i=>!PUBS[i].own);if(P.length)relAdd(pick(P),1);S.fame+=.1}}
 if(cost>0)S.money-=cost*em();return H*L.ins*wk}
const searchChance=k=>{const P=PROF[k];const s=P.sk?skI(P.sk):1;return Math.round(cl(45+s*8+(k==='lib'?10:0)+(S.house===3?-15:0),10,90))};
// Повышение по кнопке: опыт в профессии = недели работы (×1,5 если стараешься). Порог 60% нормы, шанс растёт с опытом сверх порога.
const promoMin=()=>Math.round(jobNeed()*.6);
const promoTop=()=>S.job.on&&S.job.p&&S.job.lvl<PROF[S.job.p].t.length-1&&!PROF[S.job.p].odd&&!PROF[S.job.p].taxi;
const promoOk=()=>promoTop()&&S.job.prog>=promoMin()&&!(S.job.cd>S.w);
const promoChance=()=>{const m=promoMin(),n=jobNeed();return Math.round(cl(15+70*(S.job.prog-m)/Math.max(1,n-m),15,95))};
function jobNeed(){if(PROF[S.job.p].odd||PROF[S.job.p].taxi)return Infinity;return (S.job.p==='rep'?60:78)*(S.job.lvl+1)}
function salary(){if(!S.job.on||!S.job.p)return 0;let s=PROF[S.job.p].sal[Math.min(S.job.lvl,PROF[S.job.p].sal.length-1)]*em();if(S.job.part&&!tOn(TN.soul))s/=2;if(S.job.effort&&!PROF[S.job.p].odd)s*=1.2;return s*(1+pfx('sal')/100)} // v42 (PV): «Стараться» ещё +20% к зарплате
// «Положение обязывает»: на каждой ступени выше первой +1,5 кр/нед (костюм, обеды, взносы) — карьера не копит денег
const rankCost=()=>S.job.on&&S.job.p&&!PROF[S.job.p].odd?S.job.lvl*1.5:0;
function weekCost(){return (HOUSE[S.house].rent+(staffOn('n_cook')?0:S.house===4?Math.max(0,FOOD[S.food].c-FOOD[1].c):FOOD[S.food].c)+cabEff().food+cabUp()+gearUp()+lateUp()+1+rankCost())*em()+salary()*.15+loanPay()-stipend()+pfx('cost')*em()}
function genresOpen(){if(S.stage>=4)return GL.slice();if(S.stage>=3)return Array.from(new Set([S.startG,...BASEG]));return [S.startG]}

