// ===================== НАВЫКИ =====================
// v72 (PV): навыки 1–100 (внутри формулы видят value/10, т.е. 70 = старые 7,0). Растут не сами: опыт за дела копится в кошельке
// «свободный опыт» S.fxp (×10 к сырому опыту), за него игрок сам покупает пункты. Уровень автора считается по всему опыту (S.axp) и не падает.
// Цена пункта плавно растёт: SKK × значение × штраф за перекос (навык далеко впереди среднего по остальным). Потолок 99; жанровая ульта поднимает 2 навыка до 120 (S.skUn), формулы видят до 12,0.
// v73 (PV): калибровка — к 70 годам коронный 90+, два жанровых 80+, остальные ~75+.
const SKK=1.8,SKCAP=99,SKMAX=120,FXK=10;
function skOldLv(k){const x=(S.sk&&S.sk[k])||0;let L=1;while(L<10&&x>=LV[L+1])L++;if(L>=10)return 10;return L+(x-LV[L])/(LV[L+1]-LV[L])}
function skInit(){if(S.sv)return S.sv;S.sv={};for(const k of SK)S.sv[k]=Math.max(10,Math.min(SKMAX,Math.round(skOldLv(k)*10)));if(S.fxp==null)S.fxp=0;return S.sv}
function skRaw(k){return Math.max(1,(S.sv||skInit())[k]||10)/10}
const skCap=k=>(S.skUn||[]).includes(k)?SKMAX:SKCAP;
function skPen(k){const sv=S.sv||skInit(),o=SK.filter(x=>x!==k),m=o.reduce((a,x)=>a+sv[x],0)/o.length,g=sv[k]-m;return {gap:Math.round(g),k:1+Math.pow(Math.max(0,g-10)/30,2)}}
function skPrice(k){const sv=S.sv||skInit();return Math.round(SKK*sv[k]*skPen(k).k)}
function skWhyNot(k){const sv=S.sv||skInit();if(sv[k]>=skCap(k))return sv[k]>=SKMAX?'максимум':'потолок '+SKCAP+' (выше пускает ульта жанровой ветки)';if((S.fxp||0)<skPrice(k))return 'не хватает опыта';return ''}
function skBuy(k,n){let got=0;const before=skI(k);while(got<(n||1)&&!skWhyNot(k)){S.fxp-=skPrice(k);S.sv[k]++;got++}
 if(got){const a=skI(k);if(a>before&&S.acards)checkSkillAC();if(Math.floor(S.sv[k]/10)>Math.floor((S.sv[k]-got)/10))log(`Навык <b>${SKN[k]}</b>: ${S.sv[k]}.`,1)}return got}
const skCanAny=()=>SK.some(k=>!skWhyNot(k));
const skFlat=()=>{if(!tOn(TN.flat))return 0;const v=SK.map(skRaw);return Math.max(...v)-Math.min(...v)<=2?1:0};
function sk(k){return Math.min(SKMAX/10,skRaw(k)+skFlat())}
const skI=k=>Math.floor(sk(k));
// v44 (PV): долго без вдохновения — хандра, потом выгорание: опыт режется, растёт шанс слечь
const burnSt=()=>{if(staffOn('l_shrink')||(eqOn('t_letter')&&S.insp<20))return 0;const L=S.lowW||0,b=perkOn('burnt');return L>=(b?34:20)?2:L>=(b?20:6)?1:0};
const burnMul=()=>[1,.5,.25][burnSt()];
function burnWeek(){const was=burnSt();if(S.insp<10)S.lowW=(S.lowW||0)+1;else S.lowW=Math.max(0,(S.lowW||0)-2);const st=burnSt();
 if(st>was)log(st===1?'<b>Хандра.</b> Давно без вдохновения: всё валится из рук, опыт идёт вдвое медленнее, легко слечь. Отдохни, почитай, сходи в кино.':'<b>Выгорание.</b> Опыт вчетверо медленнее, подработку и старания бросил: сил нет. Шанс слечь высокий.',1);
 if(st>was&&st===2)pcInc('burnouts');if(st===2)PC().wasBurn=1;if(st<was&&st===0){log('Хандра прошла: снова хочется писать.',1);if(!PC().wasBurn)pcInc('handOut');PC().wasBurn=0}
 if(st===2){S.job.side=false;S.job.effort=false}
 if(st&&!(S.sick>0)&&Math.random()<(st===2?.12:.06)*(pfx('luck')?.5:1)){S.sick=st===2?ri(2,4):ri(1,2);log(`Слёг: ${st===2?'нервное истощение':'простуда на нервной почве'}, ${S.sick} нед. Зарплата вполовину, письма и чтения нет.`,1)}}
function addXP(k,v){v*=burnMul()*Math.max(0,1+(pfx('xp')+pfx('xp_'+k)+(k===S.crown?pfx('xp_crown'):0))/100);const bf=S.buffs&&S.buffs[k]&&S.buffs[k].until>S.w?1+S.buffs[k].v/100:1;const cm=S.crown?(k===S.crown?CROWN:OTHER):1;const dx=v*XPK*bf*cm*eduMul(k);S.sk[k]+=dx;skInit();S.fxp=(S.fxp||0)+dx*FXK;gainAXP(dx)}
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

