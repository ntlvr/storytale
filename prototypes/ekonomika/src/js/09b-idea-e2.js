// ===================== ИДЕЯ = ПРОГОН ДВИЖКА e2 (без графики) =====================
// Фэнтези и Детектив: идея рождается моментальным прогоном движка «Герой — Злодей — Автор» (engine2/),
// синопсис и карточки берутся из событий прогона. Остальные жанры — старый генератор (genIdea выше).
// Движок и «каст» жанров вшивает build.py вместо метки ниже (engine2/*.js + *-pack.json + e2-cast.json).
const E2=@@E2@@;
const E2G={'Фэнтези':'fantasy','Детектив':'detective'};
const E2KIND={start:['Завязка','char'],hook:['Крючок','cre'],goal:['Цель героя','char'],hstep:['Шаг героя','plot'],vtrace:['След злодея','cre'],
 strike:['Удар злодея','plot'],twist:['Поворот','cre'],react:['Реакция','dia'],join:['Попутчик','char'],argue:['Спор','dia'],beat:['Сцена','sty'],
 finale:['Финал','plot'],epi:['Эпилог','sty'],coin:['Совпадение','cre']};
const E2END_BAD={'не дописано':-1.2,'не тот':-.5,'без доказательств':-.5,'злодей победил досрочно':-.3};
function e2short(t){t=String(t).replace(/\s+/g,' ').trim();const s=t.split(/(?<=[.!?])\s/)[0].replace(/[.!?]$/,'');if(s.length<=54)return s;const w=s.slice(0,54).split(' ');w.pop();return w.join(' ')+'…'}
function e2wp(R,items,wf){const ws=items.map(wf),t=ws.reduce((a,b)=>a+b,0);if(!t)return items[Math.floor(R()*items.length)];let x=R()*t;for(let i=0;i<items.length;i++){x-=ws[i];if(x<=0)return items[i]}return items[items.length-1]}
// Сам прогон: навыки автора (Сюжет, Креативность, Персонажи) идут в движок, вдохновение их подкрашивает
function e2Run(g){const gk=E2G[g],X=E2.cast[gk];E2.syn.setCast(X.cast);
 const R=Math.random,pk=a=>a[Math.floor(R()*a.length)];
 const iq=.85+.3*Math.min(1,Math.max(0,S.insp)/100);const s2=k=>cl(sk(k)*iq,1,10);
 const skill={plot:s2('plot'),cre:s2('cre'),chars:s2('char')};
 const hero=pk(Object.keys(X.cast.H)),vil=pk(Object.keys(X.cast.V));
 const ha=pk(X.heroArch[hero]),va=pk(X.villArch[vil]);
 const VG=X.villGoals[vil],vg=e2wp(R,Object.keys(VG),k=>VG[k].arch?VG[k].arch[va]||0:.3);
 const hook=gk!=='detective'&&VG[vg].take&&R()<.5?'take':'raid';
 const des=e2wp(R,Object.keys(X.desireHook).filter(k=>X.desireHook[k]===hook),k=>((E2.cast.goalW||{})[ha]||{})[k]??1);
 const fateOf=(motive,RR)=>{const W=X.fate.w[ha]||{kill:1,spare:1,jail:1,yield:1},vy=X.fate.vYield[va]||1;
  const ks=['kill','jail'].concat(motive?['spare','yield']:[]);const k=e2wp(RR,ks,k=>(W[k]||1)*(k==='yield'?vy:1));return {k,t:X.fate.t[k][Math.floor(RR()*X.fate.t[k].length)]}};
 const r=E2.run({genre:gk,seed:1+Math.floor(R()*2e9),villain:vil,hero,vgoal:vg,desire:des,format:'novel',skill,
  heroW:E2.cast.arch[ha].w,villW:E2.cast.arch[va].w,heroA:0,ph:0,pv:0,fateOf,choices:[]});
 return {r,X,hero,vil,ha,va,items:E2.syn.synopsisItems(r),syn:E2.syn.synopsis(r)}}
const genIdeaOld=genIdea;
genIdea=function(g){const I=genIdeaOld(g);if(!E2G[g])return I;
 // уровень идеи берём из старой формулы (навыки, вдохновение, опыт жанра, случай) — средняя её карточек
 const base=I.cards.filter(Boolean).concat(...I.choices.map(c=>c.opts));const it=base.reduce((a,c)=>a+c.tier,0)/Math.max(1,base.length);
 const E=e2Run(g),r=E.r,chain=new Set(r.chain),G=GEN[g];
 const dens=(r.density-.7)*3+(E2END_BAD[r.end]||0);
 const mk=(name,skill,mod,src,txt)=>{const t=cl(Math.round(it+gauss()*.8+mod),0,8);
  return {name,skill,tier:t,tier0:t,prog:0,pts:{cre:0,plot:0,char:0,dia:0,sty:0},done:false,src,rw:null,txt}};
 const cards=E.items.map((x,i)=>{const e=x.e,kk=e&&e.coin?'coin':x.kind,[lab,s0]=E2KIND[kk]||['Сцена','plot'];
  let mod=dens;if(e)mod+=chain.has(e.i)?.4:-.4;if(x.rare)mod+=1;if(kk==='coin')mod-=1;if(kk==='twist')mod+=.4;
  const skill=Math.random()<.7?s0:wpick(G.w);return mk(lab+': '+e2short(x.text),skill,mod,'акт '+['I','II','III'][x.act||0],x.text)});
 // книга не короче 14 сцен: недостающее — сцены-связки (пейзаж, передышка), чуть слабее основных
 const beats=G.beats.slice().sort(()=>Math.random()-.5);let bi=0;
 while(cards.length<14){const at=1+Math.floor(Math.random()*(cards.length-1));cards.splice(at,0,mk('Связка: '+beats[(bi++)%beats.length],wpick(G.w),dens-.5,'связка'))}
 // Креативность по-прежнему даёт бонусные карточки (перк героя, приём автора…)
 const extra=(I.extra||[]).map(c=>Object.assign(c,{tier:cl(Math.round(it+gauss()*.8+dens),0,8)})).map(c=>(c.tier0=c.tier,c));
 const syn=String(E.syn).split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean);while(syn.length<3)syn.push('');
 const H=E.X.cast.H[E.hero],V=E.X.cast.V[E.vil];
 return Object.assign(I,{hero:H.full,vil:V.full,syn,cards,choices:[],extra,
  e2:{end:r.end,dens:Math.round(r.density*100),coins:r.coins||0,acts:r.targetT,ha:E2.cast.arch[E.ha].n,va:E2.cast.arch[E.va].n,
   want:(E.X.cast.D[r.desire]||{}).name||r.desire}})};
