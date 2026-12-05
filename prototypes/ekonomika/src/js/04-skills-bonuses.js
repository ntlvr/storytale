// ===================== НАВЫКИ =====================
function sk(k){const x=S.sk[k];let L=1;while(L<10&&x>=LV[L+1])L++;if(L>=10)return 10;return L+(x-LV[L])/(LV[L+1]-LV[L])}
const skI=k=>Math.floor(sk(k));
function addXP(k,v){const before=skI(k);const bf=S.buffs&&S.buffs[k]&&S.buffs[k].until>S.w?1+S.buffs[k].v/100:1;const cm=S.crown?(k===S.crown?CROWN:OTHER):1;S.sk[k]+=v*XPK*bf*cm*eduMul(k);const a=skI(k);if(a>before){log(`Навык <b>${SKN[k]}</b> вырос до ${a}.`,1);if(S.acards)checkSkillAC()}}
const hMult=s=>s<=5?2-(s-1)*.25:1-(s-5)*.1;
const avgSk=()=>SK.reduce((a,k)=>a+sk(k),0)/5;

// ===================== БОНУСЫ (слои) =====================
function eqEff(){const o={sp:0,ch:0,st:0,in:0,hr:0,pub:0,sps:{},gs:{}};
 for(const sl in S.eq){const it=ITEMS.find(i=>i.id===S.eq[sl]);if(!it)continue;const e=it.e;
  for(const k of['sp','ch','st','in','hr','pub'])if(e[k])o[k]+=e[k];
  if(e.sps)o.sps[e.sps.k]=(o.sps[e.sps.k]||0)+e.sps.v;if(e.gs)o.gs[e.gs.g]=(o.gs[e.gs.g]||0)+e.gs.v}
 o.spRaw=o.sp;o.sp=Math.min(30,o.sp);o.ch=Math.min(10,o.ch);return o}
function cabEff(){const o={st:0,in:0,fold:0,food:0};for(const id of S.cab){const c=CAB.find(x=>x.id===id);for(const k in c.e)o[k]+=c.e[k]}return o}
function habEff(){const o={wr:0,st:0,in:0,free:0};for(const id of S.hab){const h=HAB.find(x=>x.id===id);for(const k in h.e)o[k]+=h.e[k]}return o}

