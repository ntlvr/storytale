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
// ПАСПОРТ ИДЕИ (чистые данные): жанр, seed, герой, злодей, архетипы, цели, навыки автора на момент идеи.
// По паспорту и выбранным развилкам (I.e2ch) движок всегда выдаёт один и тот же прогон — это контракт с боем.
function e2Pass(g){const gk=E2G[g],X=E2.cast[gk],R=Math.random,pk=a=>a[Math.floor(R()*a.length)];
 const iq=.85+.3*Math.min(1,Math.max(0,S.insp)/100),s2=k=>+cl(sk(k)*iq,1,10).toFixed(2); // вдохновение подкрашивает навыки
 const hero=pk(Object.keys(X.cast.H)),vil=pk(Object.keys(X.cast.V)),ha=pk(X.heroArch[hero]),va=pk(X.villArch[vil]);
 const VG=X.villGoals[vil],vg=e2wp(R,Object.keys(VG),k=>VG[k].arch?VG[k].arch[va]||0:.3);
 const hook=gk!=='detective'&&VG[vg].take&&R()<.5?'take':'raid';
 const des=e2wp(R,Object.keys(X.desireHook).filter(k=>X.desireHook[k]===hook),k=>((E2.cast.goalW||{})[ha]||{})[k]??1);
 return {g,gk,seed:1+Math.floor(R()*2e9),hero,vil,ha,va,vg,des,sk:{plot:s2('plot'),cre:s2('cre'),char:s2('char'),dia:s2('dia'),sty:s2('sty')}}}
// прогон по паспорту: format 'book' — 15 тактов и до 3 развилок, как в бою
function e2RunP(P,choices){const X=E2.cast[P.gk];E2.syn.setCast(X.cast);
 const fateOf=(motive,RR)=>{const W=X.fate.w[P.ha]||{kill:1,spare:1,jail:1,yield:1},vy=X.fate.vYield[P.va]||1;
  const ks=['kill','jail'].concat(motive?['spare','yield']:[]);const k=e2wp(RR,ks,k=>(W[k]||1)*(k==='yield'?vy:1));return {k,t:X.fate.t[k][Math.floor(RR()*X.fate.t[k].length)]}};
 const r=E2.run({genre:P.gk,seed:P.seed,villain:P.vil,hero:P.hero,vgoal:P.vg,desire:P.des,format:'book',skill:{plot:P.sk.plot,cre:P.sk.cre,chars:P.sk.char},
  heroW:E2.cast.arch[P.ha].w,villW:E2.cast.arch[P.va].w,heroA:0,ph:0,pv:0,fateOf,choices:choices||[]});
 return {r,X,items:E2.syn.synopsisItems(r)}}
// оценка истории (engine2/score.js, та же, что у битвы): 6 составляющих, критики и читатели
const e2Score=(P,E)=>E2.score.score(E.r,E.items,{plot:P.sk.plot,chars:P.sk.char,dialog:P.sk.dia,style:P.sk.sty,creativity:P.sk.cre});
// «обычная история» автора с такими навыками: среднее по 10 случайным паспортам жанра
function e2Expect(P){let l=0,r=0;const n=10;for(let i=0;i<n;i++){const Q=Object.assign(e2Pass(P.g),{sk:P.sk});const sc=e2Score(Q,e2RunP(Q,[]));l+=sc.lit;r+=sc.read}return {lit:Math.round(l/n),read:Math.round(r/n)}}
// бонус истории к оценке книги: насколько история лучше обычной (развилки и удача боя), ×2, не больше ±15
function e2Bonus(B){if(!B||!B.story||!B.e2exp)return null;return {lit:cl(Math.round(2*(B.story.lit-B.e2exp.lit)),-15,15),read:cl(Math.round(2*(B.story.read-B.e2exp.read)),-15,15)}}
// идея из прогона: карточки из событий, синопсис, оценка истории и следующая развилка (I.fork) для окна идеи
function e2Build(I){const P=I.e2p,E=e2RunP(P,I.e2ch),r=E.r,chain=new Set(r.chain),G=GEN[I.g],it=I.e2it;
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
 const extra=(I.e2xb||[]).map(c=>Object.assign({},c,{tier:cl(Math.round(it+gauss()*.8+dens),0,8)})).map(c=>(c.tier0=c.tier,c));
 const syn=String(E2.syn.synopsis(r)).split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean);while(syn.length<3)syn.push('');
 const H=E.X.cast.H[P.hero],V=E.X.cast.V[P.vil],sc=e2Score(P,E);
 const fk=r.forks[I.e2ch.length],F=fk&&E2.syn.filler(r);
 I.fork=fk?{k:fk.k,act:fk.act==null?0:fk.act,auto:fk.chosen,opts:fk.opts.map(o=>{let l=o.tmpl?F(o.tmpl):o.text;if(/\{/.test(l))l=o.text;return l.charAt(0).toUpperCase()+l.slice(1)})}:null;
 return Object.assign(I,{hero:H.full,vil:V.full,syn,cards,choices:[],extra,story:{lit:sc.lit,read:sc.read,type:sc.type,P:sc.P,end:r.end},
  e2:{end:r.end,dens:Math.round(r.density*100),coins:r.coins||0,acts:r.targetT,ha:E2.cast.arch[P.ha].n,va:E2.cast.arch[P.va].n,
   want:(E.X.cast.D[r.desire]||{}).name||r.desire,forks:r.forks.length}})}
const genIdeaOld=genIdea;
genIdea=function(g){const I=genIdeaOld(g);if(!E2G[g])return I;
 // уровень идеи берём из старой формулы (навыки, вдохновение, опыт жанра, случай) — средняя её карточек
 const base=I.cards.filter(Boolean).concat(...I.choices.map(c=>c.opts));I.e2it=base.reduce((a,c)=>a+c.tier,0)/Math.max(1,base.length);
 I.e2xb=I.extra||[];I.e2p=e2Pass(g);I.e2ch=[];I.e2exp=e2Expect(I.e2p);
 return e2Build(I)};
// выбор на развилке в окне идеи: движок перепрогоняется с тем же паспортом
function e2Pick(I,i){I.e2ch.push(i);return e2Build(I)}
// остальные развилки — как решит сам герой (выбор движка по умолчанию)
function e2Auto(I){while(I.fork){I.e2ch.push(I.fork.auto);e2Build(I)}return I}
