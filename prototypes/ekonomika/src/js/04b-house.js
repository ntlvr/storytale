// ===================== ЖИЛЬЁ И МЕБЕЛЬ (v51) =====================
// Места под мебель от жилья; лишнее при переезде уезжает на склад (S.store). Питомцев держат с «Квартиры» (ранг 4+);
// где нельзя — забирает соседка, при возвращении в такое жильё в течение 2 лет питомец возвращается.
const HO=()=>HOUSE[S.house];
const cabDef=id=>CAB.find(x=>x.id===id);
const slotsUsed=()=>(S.cab||[]).reduce((a,id)=>a+((cabDef(id)||{}).sz||1),0);
const slotsMax=()=>HO().sl||0;
const petsOk=()=>HO().r>=4;
const houseOwned=i=>(S.hown||[]).includes(i);
function houseReqTxt(H){const r=H.req||{};const a=[];if(r.st&&S.stage<r.st)a.push('ступень «'+STAGES[r.st]+'»');if(r.fame&&S.fame<r.fame)a.push('известность '+r.fame);if(H.y&&year()<H.y)a.push('с '+H.y+' г.');return a.join(', ')}
function cabReqTxt(c){const a=[];if(c.mr&&HO().r<c.mr)a.push('нужно жильё получше');if(c.pet&&!petsOk())a.push('животных тут нельзя');if(c.sz>=2&&S.house===5)a.push('крупное сюда не влезет');if(c.y&&year()<c.y)a.push('с '+c.y+' г.');return a.join(', ')}
const cabFits=c=>!cabReqTxt(c)&&slotsUsed()+c.sz<=slotsMax();
function moveHouse(i){const H=HOUSE[i];if(i===S.house||houseReqTxt(H))return;
 if(H.buy&&!houseOwned(i)){const c=H.buy*em();if(S.money<c)return;S.money-=c;(S.hown=S.hown||[]).push(i);log(`Купил: ${esc(H.n)} за ${kr(c)}. Теперь это твоё навсегда.`,1)}
 if((S.cab||[]).includes('f_oak')){S.money-=50*em();log(`Грузчики тащили дубовый стол: ${kr(50*em())}.`)}
 S.house=i;S.store=S.store||[];
 // питомцы
 if(!petsOk()){const pets=S.cab.filter(id=>cabDef(id).pet);if(pets.length){S.cab=S.cab.filter(id=>!pets.includes(id));S.petAway={ids:pets,w:S.w};log('Животных сюда нельзя: забрала соседка. Вернёшься в нормальное жильё за 2 года — отдаст.',1)}}
 else if(S.petAway){if(S.w-S.petAway.w<=104){S.cab.push(...S.petAway.ids);log('Соседка вернула твоих животных. Скучали.',1)}else log('Соседка привязалась к твоим животным и не отдала.',1);S.petAway=null}
 // крупная мебель и места
 if(i===5){const big=S.cab.filter(id=>cabDef(id).sz>=2);if(big.length){S.cab=S.cab.filter(id=>!big.includes(id));S.store.push(...big)}}
 for(const id of S.cab.slice())if(cabDef(id).mr&&H.r<cabDef(id).mr){S.cab=S.cab.filter(x=>x!==id);S.store.push(id)}
 while(slotsUsed()>slotsMax()){const id=S.cab.pop();S.store.push(id)}
 if(S.store.length)log(`Не влезло, уехало на склад: ${S.store.map(id=>cabDef(id).n).join(', ')}.`);
 if(i===8&&S.column){S.column=null;log('Из дома у озера колонку не сдашь: «Вечерний курьер» отдал её другому.',1)}
 log(`Переехал: ${esc(H.n)}.`,1)}
function cabPlace(id){const c=cabDef(id);if(!S.store.includes(id)||!cabFits(c))return;S.store.splice(S.store.indexOf(id),1);S.cab.push(id)}
function cabStore(id){if(!S.cab.includes(id))return;S.cab.splice(S.cab.indexOf(id),1);(S.store=S.store||[]).push(id)}
function cabBuy(id){const c=cabDef(id);const p=c.p*em();if(S.money<p||S.cab.includes(id)||(S.store||[]).includes(id))return;if(!cabFits(c))return;S.money-=p;S.cab.push(id);log(`Новое в доме: ${esc(c.n)}.`)}
const cabUp=()=>(S.cab||[]).reduce((a,id)=>a+((cabDef(id)||{}).up||0),0);
const shelfCap=()=>10+(S.cab||[]).reduce((a,id)=>a+((cabDef(id)||{}).e.shelf||0),0)+(S.house===11?2000:0);
// крадут в ночлежке
function houseWeek(){const H=HO();if(H.wk)H.wk();for(const id of S.cab||[]){const c=cabDef(id);if(c&&c.wk)c.wk()}
 if(S.house===3&&Math.random()<.01){const L=S.own.filter(id=>id!=='pen');if(L.length){const id=pick(L);S.own=S.own.filter(x=>x!==id);for(const sl in S.eq)if(S.eq[sl]===id)delete S.eq[sl];const it=ITEMS.find(i=>i.id===id);log(`В ночлежке украли: ${it?esc(it.n):id}.`,1)}}}
HOUSE.forEach((H,i)=>{for(const hn in H.on||{})hook(hn,x=>{if(S.house===i)H.on[hn](x)})});
CAB.forEach(c=>{for(const hn in c.on||{})hook(hn,x=>{if((S.cab||[]).includes(c.id))c.on[hn](x)})});
