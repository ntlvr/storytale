// ===================== ВРЕМЯ И ЧАСЫ =====================
const holiday=()=>S.job.on&&S.job.p==='school'&&S.w%52>=26&&S.w%52<34;
function jobH(){if(!S.job.on||holiday())return 0;let h=PROF[S.job.p].h;if(S.job.part)h=Math.round(h/2);if(S.job.effort)h+=5;if(S.job.side&&S.job.p!=='odd')h+=SIDE_H;return h}
// v41 (PV): подработка вечерами при основной работе — времени почти не остаётся, зато копейка сверху
const SIDE_H=20,SIDE_PAY=5,SIDE_INS=2;
const sidePay=()=>S.job.on&&S.job.side&&S.job.p!=='odd'&&!holiday()?SIDE_PAY*em():0;
function freeH(){return Math.max(0,168-56-35-jobH()+eqEff().hr+habEff().free+(S.house===2&&S.hab.includes('walk')?3:0)+pfx('freeH')-studyH())}
// Распределения часов нет: одно текущее дело (книга или заказ), туда идут все свободные часы, кроме отдыха.
// Отдых = половина свободного времени (минимум 10 ч). Чтение — перед сном, 3 ч из сна, основному делу −1 ч (засиживаешься).
const restBase=()=>Math.min(freeH(),Math.max(10,Math.round(freeH()*.5)));
const hasOrd=()=>!!(S.order||S.test);
// v58 (PV): чтение — тоже дело на свободные часы (кроме отдыха); без других дел и с книгой в руках читаешь сам
const canRd=()=>!!(S.read||(S.loans&&S.loans.length));
function effFocus(){let f=S.focus||'book';const bk=S.book&&!S.book.paused;const alt=()=>bk?'book':hasOrd()?'ord':S.an?'an':canRd()?'rd':'rest';if(f==='rd'&&!canRd())f=alt();if(f==='book'&&!bk)f=alt();if(f==='ord'&&!hasOrd())f=alt();if(f==='an'&&!S.an)f=alt();return f}
function fixSched(){const fr=freeH();const nl=perkOn('nightlib');const rd=S.read&&!nl?1:0;let act=Math.max(0,fr-restBase()-rd);const col=S.column?Math.min(5,act):0;const ef=effFocus();
 S.sch={read:S.read?(nl?6:3):0,ord:col+(ef==='ord'?act-col:0),write:ef==='book'?act-col:0,an:ef==='an'?act-col:0,rh:ef==='rd'?act-col:0}}
const restH=()=>Math.max(0,freeH()-S.sch.write-S.sch.ord-(S.sch.an||0)-(S.sch.rh||0));
const searchChance=k=>{const P=PROF[k];const s=P.sk?skI(P.sk):1;return Math.round(cl(45+s*8+(k==='lib'?10:0)+(S.house===3?-15:0),10,90))};
// Повышение по кнопке: опыт в профессии = недели работы (×1,5 если стараешься). Порог 60% нормы, шанс растёт с опытом сверх порога.
const promoMin=()=>Math.round(jobNeed()*.6);
const promoTop=()=>S.job.on&&S.job.p&&S.job.lvl<PROF[S.job.p].t.length-1&&!PROF[S.job.p].odd&&!PROF[S.job.p].taxi;
const promoOk=()=>promoTop()&&S.job.prog>=promoMin()&&!(S.job.cd>S.w);
const promoChance=()=>{const m=promoMin(),n=jobNeed();return Math.round(cl(15+70*(S.job.prog-m)/Math.max(1,n-m),15,95))};
function jobNeed(){if(PROF[S.job.p].odd||PROF[S.job.p].taxi)return Infinity;return (S.job.p==='rep'?60:78)*(S.job.lvl+1)}
function salary(){if(!S.job.on||!S.job.p)return 0;let s=PROF[S.job.p].sal[Math.min(S.job.lvl,PROF[S.job.p].sal.length-1)]*em();if(S.job.part)s/=2;if(S.job.effort&&!PROF[S.job.p].odd)s*=1.2;return s*(1+pfx('sal')/100)} // v42 (PV): «Стараться» ещё +20% к зарплате
// «Положение обязывает»: на каждой ступени выше первой +1,5 кр/нед (костюм, обеды, взносы) — карьера не копит денег
const rankCost=()=>S.job.on&&S.job.p&&!PROF[S.job.p].odd?S.job.lvl*1.5:0;
function weekCost(){return (HOUSE[S.house].rent+(staffOn('n_cook')?0:S.house===4?Math.max(0,FOOD[S.food].c-FOOD[1].c):FOOD[S.food].c)+cabEff().food+cabUp()+gearUp()+lateUp()+1+rankCost())*em()+salary()*.15+loanPay()-stipend()+pfx('cost')*em()}
function genresOpen(){if(S.stage>=4)return GL.slice();if(S.stage>=3)return Array.from(new Set([S.startG,...BASEG]));return [S.startG]}

