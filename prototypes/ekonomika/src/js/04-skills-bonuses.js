// ===================== НАВЫКИ =====================
function skRaw(k){const x=S.sk[k];let L=1;while(L<10&&x>=LV[L+1])L++;if(L>=10)return 10;return L+(x-LV[L])/(LV[L+1]-LV[L])}
const skFlat=()=>{if(!tOn(TN.flat))return 0;const v=SK.map(skRaw);return Math.max(...v)-Math.min(...v)<=2?1:0};
function sk(k){return Math.min(10,skRaw(k)+skFlat())}
const skI=k=>Math.floor(sk(k));
// v44 (PV): долго без вдохновения — хандра, потом выгорание: опыт режется, растёт шанс слечь
const burnSt=()=>{if(staffOn('l_shrink')||(eqOn('t_letter')&&S.insp<20))return 0;const L=S.lowW||0,b=perkOn('burnt');return L>=(b?34:20)?2:L>=(b?20:6)?1:0};
const burnMul=()=>[1,.5,.25][burnSt()];
function burnWeek(){const was=burnSt();if(S.insp<10)S.lowW=(S.lowW||0)+1;else S.lowW=Math.max(0,(S.lowW||0)-2);const st=burnSt();
 if(st>was)log(st===1?'<b>Хандра.</b> Давно без вдохновения: всё валится из рук, опыт идёт вдвое медленнее, легко слечь. Отдохни, почитай, сходи в кино.':'<b>Выгорание.</b> Опыт вчетверо медленнее, подработку и старания бросил: сил нет. Шанс слечь высокий.',1);
 if(st>was&&st===2)pcInc('burnouts');if(st===2)PC().wasBurn=1;if(st<was&&st===0){log('Хандра прошла: снова хочется писать.',1);if(!PC().wasBurn)pcInc('handOut');PC().wasBurn=0}
 if(st===2){S.job.side=false;S.job.effort=false}
 if(st&&!(S.sick>0)&&Math.random()<(st===2?.12:.06)*(pfx('luck')?.5:1)){S.sick=st===2?ri(2,4):ri(1,2);log(`Слёг: ${st===2?'нервное истощение':'простуда на нервной почве'}, ${S.sick} нед. Зарплата вполовину, письма и чтения нет.`,1)}}
function addXP(k,v){v*=burnMul()*Math.max(0,1+(pfx('xp')+pfx('xp_'+k)+(k===S.crown?pfx('xp_crown'):0))/100);const before=skI(k);const bf=S.buffs&&S.buffs[k]&&S.buffs[k].until>S.w?1+S.buffs[k].v/100:1;const cm=S.crown?(k===S.crown?CROWN:OTHER):1;const dx=v*XPK*bf*cm*eduMul(k);S.sk[k]+=dx;gainAXP(dx);const a=skI(k);if(a>before){log(`Навык <b>${SKN[k]}</b> вырос до ${a}.`,1);if(S.acards)checkSkillAC()}}
const hMult=s=>s<=5?2-(s-1)*.25:1-(s-5)*.1;
const avgSk=()=>SK.reduce((a,k)=>a+sk(k),0)/5;

// ===================== БОНУСЫ (слои) =====================
function eqEff(){const o={sp:0,ch:0,st:0,in:0,hr:0,pub:0,sps:{},gs:{}};
 for(const sl in S.eq){const it=ITEMS.find(i=>i.id===S.eq[sl]);if(!it)continue;const e=it.e;
  for(const k of['sp','ch','st','in','hr','pub'])if(e[k])o[k]+=e[k];
  if(e.sps)o.sps[e.sps.k]=(o.sps[e.sps.k]||0)+e.sps.v;if(e.gs)o.gs[e.gs.g]=(o.gs[e.gs.g]||0)+e.gs.v;
  const dk=isCloth(it)?1+pfx('dandy')/100:1;if(dk!==1)for(const k of['sp','ch','st','in','hr','pub'])if(e[k])o[k]+=e[k]*(dk-1)}
 const hk=hoardK();if(hk!==1)for(const k of['sp','ch','st','in','hr','pub'])o[k]*=hk;
 o.spRaw=o.sp;return o}
function cabEff(){const o={st:0,in:0,fold:0,food:0};for(const id of S.cab){const c=CAB.find(x=>x.id===id);for(const k in c.e)o[k]+=c.e[k]}const hk=hoardK();if(hk!==1){o.st*=hk;if(o.in>0)o.in*=hk}return o}
function habEff(){const o={wr:0,st:0,in:0,free:0};for(const id of S.hab){const h=HAB.find(x=>x.id===id);for(const k in h.e)o[k]+=h.e[k]}return o}

