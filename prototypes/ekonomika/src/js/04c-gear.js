// ===================== ЭКИПИРОВКА, ПРИСЛУГА, ТРАНСПОРТ (v52) =====================
const eqOn=id=>!!S.eq&&Object.values(S.eq).includes(id);
const staffOn=id=>(S.staff||[]).includes(id);
const staffMax=()=>STAFF_MAX[S.house]||0;
const talSlots=()=>(S.cab||[]).includes('f_secr')?2:1;
function staffReq(x){const a=[];if(x.mr&&HO().r<x.mr)a.push('нужно жильё получше');if(x.st&&S.stage<x.st)a.push('ступень «'+STAGES[x.st]+'»');if(x.y&&year()<x.y)a.push('с '+x.y+' г.');return a.join(', ')}
function hire(id){const x=STAFF.find(s=>s.id===id);if(staffOn(id)||staffReq(x)||(S.staff||[]).length>=staffMax())return;(S.staff=S.staff||[]).push(id);log(`Нанял: ${esc(x.n)}.`,1)}
function fireStaff(id){S.staff=(S.staff||[]).filter(x=>x!==id)}
function buyVeh(id){const v=VEH.find(x=>x.id===id);const p=v.p*em();if(S.veh===id||S.money<p||staffReq(v))return;S.money-=p;S.veh=id;log(`Купил: ${esc(v.n)}.`,1)}
const gearUp=()=>(S.staff||[]).reduce((a,id)=>a+STAFF.find(s=>s.id===id).up,0)+(S.veh?VEH.find(v=>v.id===S.veh).up:0);
function ghostBook(){const g=pick(genresOpen());const sc=5*8+12+rnd(-8,8);const r=rarIdx(sc);
 const ms={id:++S.uid,title:`${pick(GEN[g].beats)} (гострайтер)`,g,seam:0,ac:[],combos:[],syn:['','',''],lit:Math.round(cl(sc+rnd(-5,5),0,100)),read:Math.round(cl(sc+rnd(-5,5),0,100)),r,P:{cre:1,plot:1,char:1,dia:1,sty:1},match:70,ideaR:r,cards:[{name:'Чужая рука',tier:r,pts:{}}],raw:false,done:S.w,stat:'desk',subs:[],rej:[],pub:null,ghost:1};
 S.mss.push(ms);log(`Гострайтер сдал рукопись «${esc(ms.title)}» под твоим именем.`,1)}
hook('onRelease',x=>{if(x.ms.ghost&&Math.random()<.03){S.fame=Math.max(0,S.fame-40);log(`Разоблачение: «${esc(x.ms.title)}» писал гострайтер. −40 известности.`,1)}
 if(!S.own.includes('t_letter')&&S.books.length>=1){S.own.push('t_letter');log('Пришло письмо читательницы: «Я плакала в трамвае». Новый талисман.',1)}});
function gearWeek(){for(const id of S.staff||[]){const x=STAFF.find(s=>s.id===id);if(x.wk)x.wk()}if(S.veh){const v=VEH.find(x=>x.id===S.veh);if(v.wk)v.wk()}
 if((S.staff||[]).length>staffMax()){const out=S.staff.splice(staffMax());log(`Прислуге негде жить, ушли: ${out.map(id=>STAFF.find(s=>s.id===id).n).join(', ')}.`,1)}
 if(S.house===11&&(S.staff||[]).length<2)S.insp=Math.max(0,S.insp-5);
 if(eqOn('cursed')&&Math.random()<.01){S.own=S.own.filter(x=>x!=='cursed');for(const sl in S.eq)if(S.eq[sl]==='cursed')delete S.eq[sl];log('Мама приехала и постирала счастливый свитер. Он больше не счастливый.',1)}
 if(S.job.on&&S.job.wk>=260&&!S.own.includes('e_watch')){S.own.push('e_watch');log('Пять лет на одном месте: начальство вручило золотые часы «За верную службу».',1)}
 if((PC().rejN||0)>=10&&!S.own.includes('t_rej')){S.own.push('t_rej');log('Десять отказов. Повесил их в рамку. Новый талисман.',1)}}
function wearItem(id,slot){const it=ITEMS.find(i=>i.id===id);if(!S.own.includes(id))return;const sl=slot||it.sl;
 if(S.eq[sl]==='cursed'&&S.books.length<(S.cursedB||0)){log('Счастливый свитер не снимается: ещё рано.');return}
 for(const k in S.eq)if(S.eq[k]===id)delete S.eq[k];S.eq[sl]=id;if(id==='cursed')S.cursedB=S.books.length+3;fixSched()}
ITEMS.forEach(it=>{for(const hn in it.on||{})hook(hn,x=>{if(eqOn(it.id))it.on[hn](x)})});
STAFF.forEach(st=>{for(const hn in st.on||{})hook(hn,x=>{if(staffOn(st.id))st.on[hn](x)})});
VEH.forEach(v=>{for(const hn in v.on||{})hook(hn,x=>{if(S.veh===v.id)v.on[hn](x)})});
