// Новый движок «Герой — Злодей — Автор», ядро v0 (Фэнтези). Без UI: node core.js
const PACKS = {fantasy:require('./fantasy-pack.json'), detective:require('./detective-pack.json')}; // жанр = пакет данных
const INVD = require('./detective-inv.json'); // Детектив: слой расследования (подозреваемые, улики, крот)
const {encounter,makeHero,MINIONS}=require('./battle.js');
const FORMAT = { story:{min:3,max:8,comp:[0,2]}, novella:{min:4,max:14,comp:[1,5]}, novel:{min:5,max:24,comp:[3,10]},
  book:{min:14,max:14,comp:[2,6]} }; // book (план PV 2026-12-01): одна длина, 15 тактов = завязка (такт 0) + 14 тиков, по 5 на акт
const HURDLE={есть_войско:'злодей стягивает к логову всех своих слуг: в одиночку туда не пробиться',
 есть_план_логова:'логово перестроено, старые ходы засыпаны: нужен тот, кто знает его изнутри',
 есть_союзник:'дороги перекрыты, и без чужой помощи до логова не дойти',
 свой_человек_внутри:'ворота больше не открываются чужим: нужен свой человек внутри'};
const COUNTER={знает_логово:'перевозит пленника в другое место',знает_слабость:'прячет свою слабость надёжнее',есть_средство:'крадёт у героя добытое средство',
 есть_войско:'запугивает людей, и войско разбегается',есть_союзник:'перекупает союзника',внутри_логова:'выбрасывает героя из логова',
 есть_выкуп:'поднимает цену',есть_доказательство:'уничтожает улики',свой_человек_внутри:'раскрывает своего человека героя',
 люди_готовы_уйти:'пугает людей, и они остаются',знает_тропу:'обрушивает тропу',знает_план_злодея:'меняет план',наследие_собрано:'сжигает записи старшего'};
const TAGS = ['force','cunning','talk','sacrifice','solo','group'];

function rng(seed){ let s=seed>>>0||1; return ()=>((s=Math.imul(s^s>>>15,1|s)+0x6D2B79F5|0, (s^s>>>7)>>>0)%1e6)/1e6; }

function run(o){
  const PACK = PACKS[o.genre] || PACKS.fantasy;
  const R = rng(o.seed), pick=a=>a[Math.floor(R()*a.length)];
  // o.luck (экономика v83, «облако судьбы»): отдельный генератор для ИСХОДОВ — удалась ли попытка героя, допрос,
  //   стычки и финальный бой. Всё остальное (каст, крючок, кто когда ходит, выбор шагов) — по seed. Разные luck при
  //   одном seed = та же завязка, но кубики падают иначе: история ветвится только там, где решает случай.
  //   Без o.luck L — это тот же R, прогон байт в байт прежний. Зовёт: prototypes/ekonomika/src/js/09b-idea-e2.js e2Cloud.
  const L = o.luck!=null ? rng(o.luck) : R;
  const wpick=(a,f)=>{const w=a.map(f),t=w.reduce((x,y)=>x+y,0);if(!t)return null;let r=R()*t;for(let i=0;i<a.length;i++){if((r-=w[i])<=0)return a[i];}return a[a.length-1];};
  const sk=o.skill, F=FORMAT[o.format]||FORMAT.novella, FIX=o.format==='book';
  // FIX: такты 1/5/10/15 = тики 0/4/9/14 — завязка, порог (осложнение Автора), кризис (осложнение Автора), финал; раз в акт развилка из 3 действий
  const talent=(sk.plot*0.5+sk.cre*0.25+sk.chars*0.25)/10;          // 0..1
  const maxT=Math.round(F.min+(F.max-F.min)*talent);
  const targetT=Math.max(F.min,Math.round(F.min+(maxT-F.min)*(0.7+0.3*R())*Math.min(1,talent*1.4)));
  let compBudget=Math.round(F.comp[0]+(F.comp[1]-F.comp[0])*talent);
  const compGap=Math.max(1,Math.floor(targetT/(compBudget+1))); let lastComp=0;
  let coinBudget=talent<0.35?3:1;
  const kK=0.3+sk.chars*0.25;                                        // насколько герой держится характера
  // --- мир: факт -> {ev: номер события-источника}
  const world=new Map(), log=[];
  const lost={};
  // o.flip (экономика v81, дерево решений «развилки судьбы»): номер события в логе, исход которого перевернуть —
  //   попытка героя удалась↔сорвалась, стычка/финал выигран↔проигран. Случайность тратится как обычно, поэтому
  //   прогон до этого события совпадает с исходным, а дальше идёт «что было бы». Без o.flip ничего не меняется.
  //   Зовёт: prototypes/ekonomika/src/js/09b-idea-e2.js e2Fate. flipOk — для удач, flipB — для боёв (b из battle.js encounter).
  const flipOk=ok=>o.flip!=null&&o.flip===log.length?!ok:ok;
  const flipB=b=>{if(o.flip!=null&&o.flip===log.length){b.win=!b.win;b.res=b.win?'win':'lose';}};
  const ev=(e)=>{e.i=log.length;(e.drop||[]).forEach(f=>lost[f]=e.i);log.push(e);(e.give||[]).forEach(f=>world.set(f,{ev:e.i}));(e.drop||[]).forEach(f=>world.delete(f));return e;};
  const has=f=>world.has(f);
  // противники в стычках: по силе акта, сначала те, кого ещё не было, и никогда тот же подряд
  const usedMin=[]; const pickMinion=tier=>{ const all=PACK.minions||Object.keys(MINIONS).filter(k=>MINIONS[k].genre!=='x'), last=usedMin[usedMin.length-1];
    let c=all.filter(k=>MINIONS[k].tier===tier&&!usedMin.includes(k)); if(!c.length) c=all.filter(k=>Math.abs(MINIONS[k].tier-tier)<=1&&!usedMin.includes(k));
    if(!c.length) c=all.filter(k=>MINIONS[k].tier===tier&&k!==last); if(!c.length) c=all.filter(k=>k!==last); const k=pick(c); usedMin.push(k); return k; };
  let compEv=null; const doneOk=new Set();
  const link=()=>R()<0.3+(o.skill?.plot??5)*0.07; // умелый автор чаще превращает провалы и мелочи в причины
  const needSrc=need=>need.map(f=>world.get(f)?.ev).filter(x=>x!=null);
  // --- выбор злодея, цели, желания героя
  const V=o.villain, goals=[...new Set(PACK.vill.filter(x=>x.villain===V).map(x=>x.goal))];
  const vGoal=o.vgoal||pick(goals);
  const vConds=[...new Set(PACK.vill.filter(x=>x.villain===V&&x.goal===vGoal).map(x=>x.cond))];
  const desire=o.desire||pick(Object.keys(PACK.goals)), G=PACK.goals[desire];
  const goalFacts=G.need.map(f=>f==='есть_средство'?'есть_средство':f);
  const weak=pick([...new Set(PACK.means.filter(m=>m.villain===V).map(m=>m.weak))]);
  // --- завязка
  ev({t:0,who:'мир',id:'hook',text:G.hook==='take'?'злодей похищает близкого героя':'набег: гибнет старший, слуги злодея рыщут по округе',
      give:G.hook==='take'?['близкий_похищен']:['набег_был','старший_погиб','слуги_рядом'],need:[],src:[]});
  const compId=o.compId!==undefined?o.compId:pick(PACK.comps||['mentor','raven','elf','bard','dwarf','dragon']);
  if(o.compId!==undefined?!!o.compId:R()<0.6) compEv=log.length; ev({t:0,who:'мир',id:'comp',text:'к герою прибивается попутчик',give:['есть_попутчик'],need:[],src:[]});
  const hw=o.heroW, vw=o.villW;
  // --- Детектив: расследование. Убийство уже случилось, виновный = злодей среди трёх подозреваемых.
  const DET = o.genre==='detective' && G.hook!=='take';
  const INV = DET ? {culprit:V, sus:[], clueEv:{}, lies:[], alibi:[], plant:null, plantEv:null, doubted:false, accused:null, clicked:false, clickEv:null,
    mole:false, mm:false, traces:[], moleRev:false, def:o.format==='novel'||FIX?3:2, wit:0, room:'flat'} : null;
  if(DET){
    const all=Object.keys(INVD.SUS); INV.sus=all.slice().sort(()=>R()-0.5); INV.wit=Math.floor(R()*INVD.WIT.length);
    ev({t:0,who:'мир',id:'suspects',text:'трое подозреваемых: '+INV.sus.join(', '),give:['трое_подозреваемых'],need:[],src:[0],sus:INV.sus});
    const human=compEv!=null&&compId!=='dog';
    if(human && (o.mole!=null?o.mole:R()<0.1+sk.cre*0.012)){ INV.mole=true; INV.mm=o.mm!=null?o.mm:R()<0.25; }
    goalFacts.push('знает_убийцу');
  }
  const fit=(tags,w)=>tags.reduce((a,t)=>a*(w[t]||1),1)**(1/Math.max(1,tags.length));
  const H=makeHero(o.hero,o.ph||0); const actOf=t=>t/targetT<0.25?0:t/targetT<0.75?1:2;
  const rests=new Set(), battles=[], countered=new Set(); let alert=0, wounds=0, tried={}, failRun=0, lastFail=null, failedFor={}, alertSrc=[], noticeOf={}, firstHero=true, woundEv=[], noticed=[], revealed=new Set(), tension=[];
  // какие факты полезны: цель + «нужно» шагов, которые дают цель (обратная цепочка, 2 уровня)
  const heroActs=PACK.hero.filter(x=>(!x.hero||x.hero===o.hero)&&!(G.hook!=='take'&&/\{K/.test((x.ok||'')+(x.failText||'')))).concat(PACK.means.filter(m=>m.villain===V&&m.weak===weak).map(m=>({...m,need:['знает_слабость'],give:['есть_средство']})));
  if(DET){ // шаги, где злодей назван по имени, возможны только когда герой знает, кто убийца
    const NM=/\{V[.}]|\{VF|Кесслер|Хольт|Блэк|вдов|банкир|профессор/; heroActs.forEach((a,i)=>{ if(NM.test((a.ok||'')+(a.failText||''))||a.villain) heroActs[i]={...a,need:[...a.need,'знает_убийцу']}; }); }
  if(DET){
    const CR=INVD.CRIME[V].clue, fail=t=>t.includes('force')?['герой_ранен']:t.includes('talk')?['слух_пошёл']:['злодей_насторожен'];
    for(const cat of ['PHYS','OBJ','WIT']) for(const st of INVD.STEPS[cat])
      heroActs.push({id:'inv.'+cat+'.'+st.id,cond:'CLUE',cat,need:st.need==='comp'?['есть_попутчик']:[],give:['улика:'+cat],tags:st.tags,fail:fail(st.tags),log:'ищет улику',ok:st.ok.replace('{CL}',CR[cat][0]),failText:st.fail});
    (INVD.SIG[o.hero]||[]).forEach((st,i)=>heroActs.push({id:'inv.sig'+i,cond:'CLUE',cat:st.cat,need:[],give:['улика:'+st.cat],tags:st.tags,fail:fail(st.tags),log:'ищет улику по-своему',w:1.3,ok:st.ok.replace('{CL}',CR[st.cat][0]),failText:st.fail}));
    for(const S of Object.keys(INVD.SUS)) if(S!==V) heroActs.push({id:'grill.'+S,cond:'GRILL',sus:S,need:['подозрение:'+S],give:['алиби:'+S],tags:['force','talk'],fail:['злодей_насторожен'],log:'давит на подозреваемого в допросной',ok:'{GRILL}',failText:'{GRILLF}'});
    INVD.HONEST.forEach((h,i)=>heroActs.push({id:'honest.'+i,cond:'HONEST',need:['полиция_куплена'],give:['честный_коп'],tags:h.tags,fail:['время_потеряно'],log:'ищет честного полицейского',ok:h.ok,failText:h.fail}));
    for(const S of Object.keys(INVD.SUS)) if(S!==V) heroActs.push({id:'alibi.'+S,cond:'ALIBI',sus:S,need:['подозрение:'+S],give:['алиби:'+S],tags:['talk','cunning'],fail:['время_потеряно'],log:'проверяет алиби',ok:'{CLEAR}',failText:null});
  }
  const clueN=()=>['PHYS','OBJ','WIT'].filter(c=>has('улика:'+c)).length;
  function useful(){ const u=new Map(goalFacts.filter(f=>!has(f)).map(f=>[f,1]));
    for(let d=0;d<2;d++) for(const a of heroActs) if(a.give.some(g=>u.get(g)===1||u.get(g)===0.6&&d)) a.need.forEach(n=>{if(!has(n)&&!u.has(n))u.set(n,0.6);});
    if(DET&&!has('знает_убийцу')){ ['PHYS','OBJ','WIT'].forEach(c=>{ if(!has('улика:'+c)) u.set('улика:'+c,0.9); });
      INV.lies.forEach(S=>{ if(!has('алиби:'+S)) u.set('алиби:'+S,0.7); }); }
    if(DET&&has('полиция_куплена')&&!has('честный_коп')) u.set('честный_коп',0.85);
    return u; }
  const forks=[], choices=o.choices||[];
  // два заметно разных варианта: лучший по весу и лучший из тех, что ведут к другим фактам и другим путём (теги/условие)
  function forkOpts(cand,wf,u,loose,reuse){ if(cand.length<2) return null;
    const seen=new Set(reuse?[]:forks.flatMap(f=>f.opts.map(q=>q.id)));
    const sc=cand.map(a=>({a,w:wf(a)})).filter(z=>z.w>0&&!seen.has(z.a.id)).sort((p,q)=>q.w-p.w||(p.a.id<q.a.id?-1:1)); if(sc.length<2) return null;
    const A=sc[0], gA=new Set(A.a.give.filter(g=>u.has(g)));
    if(FIX){ // FIX: до трёх вариантов — сначала другие факты/условие, потом хотя бы другой способ (теги)
      const gs=z=>z.a.give.filter(g=>u.has(g)).sort().join(), tg=z=>z.a.tags.slice().sort().join();
      const far=(z,X)=>gs(z)!==gs(X)||z.a.cond!==X.a.cond, near=(z,X)=>far(z,X)||tg(z)!==tg(X);
      const out=[A];
      for(const ok of [far,near]) for(const z of sc){ if(out.length>=3) break; if(!out.includes(z)&&z.w>=A.w*0.05&&out.every(X=>ok(z,X))) out.push(z); }
      return out.length>=2?out:null; }
    const B=sc.slice(1).find(z=>z.a.give.filter(g=>u.has(g)).some(g=>!gA.has(g)) && (z.a.cond!==A.a.cond || z.a.tags.join()!==A.a.tags.join()) && z.w>=A.w*0.1);
    const B2=B||(loose?sc.slice(1).find(z=>z.a.give.filter(g=>u.has(g)).some(g=>!gA.has(g))||z.a.cond!==A.a.cond):null); // если книга до середины так и не дала развилку — хватит разницы в цели шага
    return B2?[A,B2]:null; }
  function heroTurn(t){
    let u=useful();
    let cand=heroActs.filter(a=>!doneOk.has(a.id)&&a.need.every(has)&&a.give.some(g=>u.has(g)&&!has(g)));
    // v81b «подготовка» (PV: «выбираю только 1 развилку» — книга обещает по развилке на акт). Если в последнем такте
    //   окна развилки акта у героя меньше двух полезных шагов (чаще всего в III акте: цели уже добыты, герой ждёт
    //   финала), развилка строится из ЛЮБЫХ доступных шагов, дающих новый факт (союзники, разведка, средство…):
    //   такие факты потом идут в финальный бой как моды (clash: means/army/knowsGoal…). Вес нового факта — 0,5.
    //   Срабатывает только там, где раньше развилки не было; прогоны с развилкой в окне не меняются.
    //   Замер (2000 прогонов): три развилки в Фэнтези было 56% → стало 100%, в Детективе 80% → 100%; исходы и оценка те же.
    const faP=FIX?(t>=1&&t<=3?0:t>=5&&t<=8?1:t>=10&&t<=13?2:-1):-1;
    if(FIX&&faP>=0&&cand.length<2&&t===[3,8,13][faP]&&!forks.some(f=>f.act===faP)){
      const prep=heroActs.filter(a=>!doneOk.has(a.id)&&a.need.every(has)&&a.give.some(g=>!has(g)));
      if(prep.length>=2){ u=new Map(u); prep.forEach(a=>a.give.forEach(g=>{if(!has(g)&&!u.has(g))u.set(g,0.5);})); cand=prep; }
    }
    if(!cand.length) return null;
    const wf=x=>Math.max(...x.give.map(g=>u.get(g)||0))*fit(x.tags,hw)**kK*(x.w||1)*0.35**(tried[x.id]||0);
    // развилка (для карты-колеса): во II акте, не чаще двух на книгу; два разных пути к полезным фактам.
    // Случайность тратится одинаково при любом выборе, поэтому прогон с тем же seed повторяет всё до развилки.
    let a=null; const x=t/targetT;
    const fa=FIX?(t>=1&&t<=3?0:t>=5&&t<=8?1:t>=10&&t<=13?2:-1):-1; // FIX: окно развилки акта (кроме закреплённых тактов)
    if(FIX ? fa>=0&&!forks.some(f=>f.act===fa) : forks.length<2 && t>=2 && x>=0.1 && x<0.8 && (!forks.length || t-forks[forks.length-1].t>=Math.max(2,Math.round(targetT*0.25)))){
      const last=FIX&&t===[3,8,13][fa], fo=forkOpts(cand,wf,u,FIX||!forks.length&&x>=0.3)||(last?forkOpts(cand,wf,u,true,true):null);
      if(fo){ const k=forks.length, rr=R(), c=choices[k], ok=Number.isInteger(c)&&c>=0&&c<fo.length;
        let idx=0; if(ok) idx=c; else { let q=rr*fo.reduce((s,z)=>s+z.w,0); for(idx=0;idx<fo.length-1;idx++){ if((q-=fo[idx].w)<=0) break; } }
        a=fo[idx].a;
        forks.push({t,k,act:fa,chosen:idx,picked:ok,opts:fo.map(z=>({id:z.a.id,text:z.a.log||'',tmpl:z.a.ok||'',tags:z.a.tags,give:z.a.give.filter(g=>u.has(g)&&!has(g)),cond:z.a.cond}))}); }
    }
    if(!a) a=wpick(cand,wf);
    tried[a.id]=(tried[a.id]||0)+1;
    const p=Math.max(0.25,0.7+(1-talent)*0.25-alert*0.08-wounds*0.07+(has('есть_попутчик')&&a.tags.includes('group')?0.1:0));
    const ok=flipOk(L()<p);
    const e=ev({t,who:'герой',id:a.id,cond:a.cond,text:(a.log||a.ok||'').replace(/\{[^}]+\}/g,'…'),tmpl:ok?a.ok:(a.failText||a.fail_t||null),ok,need:a.need,src:[...needSrc(a.need),...a.give.flatMap(g=>[lost[g],world.get('помеха:'+g)?.ev,link()?failedFor[g]:null]).filter(x=>x!=null),...(firstHero&&log[0]&&log[0].id==='hook'?[0]:[]),...(compEv!=null&&has('есть_попутчик')&&a.tags.includes('group')?[compEv]:[])],
      give:ok?a.give.filter(g=>!has(g)):a.fail.filter(f=>f!=='время_потеряно'),tags:a.tags});
    firstHero=false; e.src=[...new Set(e.src)];
    if(ok){failRun=0; doneOk.add(a.id); a.give.forEach(g=>delete failedFor[g]);} else {failRun++; lastFail=a; lastFail.ev=e.i; a.give.forEach(g=>failedFor[g]=e.i); if(a.fail.includes('злодей_насторожен')&&link())alertSrc.push(e.i); if(a.fail.includes('герой_ранен')&&link())woundEv.push(e.i);}
    if(!ok){ if(a.fail.includes('герой_ранен')){wounds++;H.hp=Math.max(1,H.hp-H.maxHp*0.15);} if(a.fail.includes('злодей_насторожен'))alert++; if(a.fail.includes('союзник_потерян')&&has('есть_попутчик'))ev({t,who:'мир',id:'complost',text:'попутчик уходит',drop:['есть_попутчик'],need:[],src:[e.i]}); }
    if(a.trace&&ok&&R()<0.5) alert++;
    if(DET&&ok&&a.cat){ e.cat=a.cat; INV.clueEv[a.cat]=e.i; if(INV.mole) alert++; }   // крот сливает каждую находку
    if(DET&&a.sus){ e.sus=a.sus; if(ok) INV.alibi.push(a.sus); }
    return e;
  }
  let vStep=0;
  function villTurn(t){
    if(vStep>=vConds.length) return null;
    const c=vConds[vStep], last=vStep===vConds.length-1;
    if(last && t<Math.ceil(targetT*0.9)) return null;        // последний шаг плана — к финалу
    if(R()>Math.min(0.9,(vConds.length+0.5)/(targetT*0.8))+alert*0.1) return null;                     // злодей не ходит каждый такт
    const ms=PACK.vill.filter(x=>x.villain===V&&x.goal===vGoal&&x.cond===c&&!x.id.endsWith('.take'));
    const m=wpick(ms,x=>fit(x.tags,vw));
    vStep++;
    const e=ev({t,who:'злодей',id:m.id,text:m.log.replace(/\{[^}]+\}/g,'…'),ok:true,need:[],src:vStep>1?[log.filter(x=>x.who==='злодей').slice(-1)[0].i]:[],give:m.give,trace:m.traceText,reveal:m.reveal});
    // герой замечает след (Сюжет + Мудрость)
    if(m.traceText && R()<0.35+sk.plot*0.04+(o.heroA||0)*0.1){ noticed.push(e.i); noticeOf[e.i]=log.length; ev({t,who:'герой',id:'notice',text:'замечает: '+m.traceText,give:['заметил_след'],need:[],src:[e.i]}); }
    return e;
  }
  function invTurn(t){
    const x=t/targetT, I=INV;
    // крот раскрывается сразу после поворота
    if(I.mole&&I.clicked&&!I.moleRev){ I.moleRev=true;
      return ev({t,who:'автор',id:'molerev',text:'попутчик всё это время работал на злодея',give:['крот_раскрыт'],drop:['есть_попутчик'],need:[],src:[I.clickEv,...I.traces,...(compEv!=null?[compEv]:[])]}); }
    // допрос убийцы: после поворота герой сажает его в допросную и давит
    if(I.clicked&&!I.grill&&R()<0.3){ I.grill=true; const ok=flipOk(L()<0.4+sk.chars*0.04);
      if(!ok) alert++;
      return ev({t,who:'герой',id:'grill',ok,text:ok?'на допросе убийца проговаривается':'убийца молчит на допросе',give:ok?['знает_цель_злодея']:[],need:['знает_убийцу'],src:[I.clickEv]}); }
    // подкуп полиции: убийца покупает участок, и арестовать его будет некому
    if(!I.bribe&&x>=0.3&&x<0.8&&(alert>0||clueN()>=2)&&R()<0.1){ I.bribe=true; const lastV=log.filter(z=>z.who==='злодей').slice(-1).map(z=>z.i);
      return ev({t,who:'злодей',id:'bribe',ok:true,text:'покупает полицию',give:['полиция_куплена'],need:[],src:[...lastV,...alertSrc.splice(0)]}); }
    if(I.clicked||I.accused) return null;
    // поворот: немые улики щёлкают и называют имя (или герой хватает не того по подброшенному следу)
    if(x>=0.4){ const n=clueN();
      if(I.plant&&!I.doubted&&n<3&&(n<2||R()<0.5)){ I.accused=I.plant;
        return ev({t,who:'автор',id:'accuse',sus:I.plant,text:'всё сходится на невиновном, и его арестовывают',give:['знает_убийцу','обвинён:'+I.plant],need:[],src:[I.plantEv,...['PHYS','OBJ','WIT'].map(c=>has('улика:'+c)?world.get('улика:'+c).ev:null).filter(v=>v!=null)]}); }
      if(n>=2){ I.clicked=true; const cats=['PHYS','OBJ','WIT'].filter(c=>has('улика:'+c)), cat=cats[Math.floor(R()*cats.length)];
        const e=ev({t,who:'автор',id:'click',cat,text:'улика щёлкает и называет имя убийцы',give:['знает_убийцу'],need:[],src:cats.map(c=>world.get('улика:'+c).ev)}); I.clickEv=e.i; return e; } }
    // невиновные врут, и подозрение тянется к ним
    if(I.lies.length<2&&x>=0.1&&x<0.6&&R()<0.3){ const S=I.sus.find(k=>k!==V&&!I.lies.includes(k)); if(S){ I.lies.push(S);
      return ev({t,who:'автор',id:'lie',sus:S,text:'подозреваемый лжёт',give:['подозрение:'+S],need:[],src:[1]}); } }
    // странности попутчика-крота, заранее
    if(I.mole&&I.traces.length<2&&x>=0.15&&R()<0.3){ const e=ev({t,who:'автор',id:'moletrace',text:'попутчик ведёт себя странно',give:[],need:[],src:compEv!=null?[compEv]:[]}); I.traces.push(e.i); return e; }
    // люди убийцы давят на героя: громят квартиру, стреляют, бьют — и теперь они рядом
    if(!I.threat&&x>=0.2&&x<0.75&&(alert>0||clueN()>=1)&&!has('слуги_рядом')&&R()<0.3){ I.threat=true; H.hp=Math.max(1,H.hp-H.maxHp*0.1);
      const lastV=log.filter(z=>z.who==='злодей').slice(-1).map(z=>z.i), k=Math.floor(R()*INVD.FORCE.length);
      return ev({t,who:'злодей',id:'threat',k,ok:true,text:'люди убийцы давят на героя',give:['слуги_рядом'],need:[],src:[...lastV,...alertSrc.splice(0)]}); }
    // погоня: герой садится на хвост людям убийцы; пойманный громила рассказывает, что видел
    if(!I.chase&&has('слуги_рядом')&&x>=0.25&&x<0.85&&R()<0.4){ I.chase=true; const kind=pickMinion(actOf(t));
      const b=encounter(L,H,kind,{genre:o.genre,act:actOf(t),mods:{comp:has('есть_попутчик'),bond:has('дружба_крепче'),hardened:has('герой_закалён')}});
      battles.push(b); flipB(b); const win=b.win; if(b.res==='lose') wounds++;
      const tell=win&&!has('улика:WIT')&&!has('знает_убийцу');
      const give=win?(tell?['улика:WIT']:['герой_закалён']):b.res==='draw'?[]:['герой_ранен'], drop=['слуги_рядом'];
      if(b.compDied){ give.push('попутчик_погиб'); drop.push('есть_попутчик'); }
      const e=ev({t,who:'бой',id:'skirmish',chase:true,tell,battle:battles.length-1,ok:win,text:'погоня: '+b.foe+(win?(tell?' — пойманный громила говорит':' — герой догоняет'):b.res==='draw'?' — уходят':' — герой ранен'),
        give,drop,need:['слуги_рядом'],src:[...needSrc(['слуги_рядом'])]});
      if(tell){ e.cat='WIT'; I.clueEv.WIT=e.i; } if(b.res==='lose') woundEv.push(e.i); return e; }
    // убийца защищается: убирает свидетеля, заметает улику, подбрасывает ложный след
    if(I.def>0&&x>=0.15&&R()<(alert>0||I.mole?0.45:0.2)){
      const lastV=log.filter(z=>z.who==='злодей').slice(-1).map(z=>z.i);
      if(!I.plant&&x<0.7&&((vw.cunning||1)>=1.15||R()<0.3)){ I.def--; const S=I.sus.find(k=>k!==V&&!has('алиби:'+k))||I.sus.find(k=>k!==V);
        I.plant=S; const e=ev({t,who:'злодей',id:'plant',sus:S,ok:true,text:'подбрасывает улику на невиновного',give:['ложный_след:'+S],need:[],src:lastV}); I.plantEv=e.i;
        if(R()<0.2+sk.plot*0.06+(o.heroA||0)*0.1){ I.doubted=true; ev({t,who:'герой',id:'doubt',ok:true,text:'не верит слишком удобной улике',give:['подброшено'],need:[],src:[e.i]}); }
        return e; }
      if(has('улика:WIT')){ I.def--; return ev({t,who:'злодей',id:'silence',ok:true,text:'убирает свидетеля',drop:['улика:WIT'],give:['слуги_рядом'],need:[],src:[world.get('улика:WIT').ev,...lastV,...alertSrc.splice(0)]}); }
      const held=['PHYS','OBJ'].filter(c=>has('улика:'+c));
      if(held.length){ I.def--; const c=pick(held); return ev({t,who:'злодей',id:'sweep',cat:c,ok:true,text:'заметает след',drop:['улика:'+c],give:[],need:[],src:[world.get('улика:'+c).ev,...lastV,...alertSrc.splice(0)]}); }
    }
    return null;
  }
  function authorTurn(t){
    if(FIX&&t>=maxT) return null;                   // последний такт — только финал
    const forced=FIX&&(t===4||t===9);              // закреплённые такты 5 и 10: Автор обязательно осложняет историю
    if(DET){ const d=invTurn(t); if(d) return d; }
    const hp=goalFacts.filter(has).length/goalFacts.length, vp=vStep/vConds.length;
    const T=Math.max(0,Math.min(1,0.3+vp-hp*0.6+wounds*0.1+alert*0.05+(noticed.length-revealed.size)*0.05));
    const x=t/targetT, target=x<0.25?0.35:x<0.75?0.35+(x-0.25)*0.9:(x<0.9?0.5:0.9);
    tension.push(+T.toFixed(2));
    const open=noticed.filter(i=>!revealed.has(i)&&log[i].reveal&&log[i].t<t);
    if(open.length && (!DET||INV.clicked) && (T<target||R()<0.3)){ const i=open[0];revealed.add(i); // в Детективе замысел убийцы раскрывается только после поворота
      return ev({t,who:'автор',id:'reveal',text:log[i].reveal,give:['знает_цель_злодея'],need:[],src:[noticeOf[i]??i]}); }
    const early = goalFacts.every(has) && t < targetT*0.9;
    if(forced || (T<target-0.12||early) && compBudget>0 && (t-lastComp>=compGap||early&&t-lastComp>=1)){ compBudget=Math.max(0,compBudget-1); lastComp=t;
      const lastV=log.filter(x=>x.who==='злодей').slice(-1).map(x=>x.i);
      const held=goalFacts.filter(has);
      // 1) ответный удар: злодей знает о герое и отнимает добытое
      const cand2=held.filter(f=>!countered.has(f)&&f!=='знает_слабость'&&f!=='знает_цель_злодея'); // знание не отнять: бить можно только по тому, что можно потерять
      if(cand2.length && alert>0 && R()<0.45){ const f=pick(cand2); countered.add(f);
        return ev({t,who:'автор',id:'counter',text:'злодей узнаёт о герое и бьёт в ответ: '+(COUNTER[f]||f),drop:[f],give:['слуги_рядом'],need:[],src:[world.get(f).ev,...lastV,...alertSrc.splice(0)]}); }
      // 2) помеха: у цели появляется новое условие
      const lairGoal=goalFacts.some(f=>f==='знает_логово'||f==='внутри_логова');
      const extra=Object.keys(HURDLE).filter(f=>!goalFacts.includes(f)&&!has(f)&&(lairGoal||f==='есть_войско'||f==='есть_союзник'));
      const remain=goalFacts.filter(f=>!has(f)).length;
      if(extra.length && remain*2<=maxT-t && (R()<0.6||forced&&!has('слуги_рядом'))){ const f=pick(extra); goalFacts.push(f);
        return ev({t,who:'автор',id:'hurdle',text:HURDLE[f],give:['помеха:'+f],need:[],src:lastV}); }
      // 3) столкнуть со слугами: исход станет фактом
      if(has('слуги_рядом')){ const kind=pickMinion(actOf(t));
        const b=encounter(L,H,kind,{genre:o.genre,act:actOf(t),mods:{comp:has('есть_попутчик'),bond:has('дружба_крепче'),hardened:has('герой_закалён')}});
        battles.push(b); flipB(b); const win=b.win; if(b.res==='lose'){wounds++;}
        const pr=useful().size&&heroActs.some(a=>a.need.includes('есть_пленный')&&a.give.some(g=>useful().has(g)))&&!has('есть_пленный');
        const give=win?[pr?'есть_пленный':'герой_закалён']:b.res==='draw'?[]:['герой_ранен']; const drop=['слуги_рядом'];
        if(b.compDied){give.push('попутчик_погиб');drop.push('есть_попутчик');}
        ev({t,who:'бой',id:'skirmish',battle:battles.length-1,text:'стычка: '+b.foe+(win?(pr?' — герой побеждает и берёт пленного':' — герой побеждает'):b.res==='draw'?' — герой отбивается и уходит':' — герой ранен')+(b.compDied?', попутчик гибнет':''),ok:win,
          give,drop,need:['слуги_рядом'],src:[...needSrc(['слуги_рядом']),...(compEv!=null&&has('есть_попутчик')?[compEv]:[])]}); if(b.res==='lose')woundEv.push(log.length-1); return log[log.length-1]; }
      return ev({t,who:'автор',id:'complicate',text:'на дорогах появляются слуги злодея',give:['слуги_рядом'],need:[],src:lastV}); }
    // передышка: раз за акт, когда напряжение выше кривой
    const act=x<0.25?1:x<0.75?2:3;
    if(T>target+0.2 && has('есть_попутчик') && !rests.has(act) && act<3){ rests.add(act); H.hp=Math.min(H.maxHp,H.hp+H.maxHp*0.25);
      return ev({t,who:'автор',id:'rest',text:'ночь у костра: попутчик рассказывает о себе, и они с героем становятся ближе',give:['дружба_крепче'],need:['есть_попутчик'],src:needSrc(['есть_попутчик'])}); }
    return null;
  }
  function clash(t,final){
    const mods={means:has('есть_средство'),army:has('есть_войско')||has('есть_союзник'),comp:has('есть_попутчик'),bond:has('дружба_крепче'),
      hardened:has('герой_закалён'),knowsGoal:has('знает_цель_злодея')||has('есть_план_логова'),vpower:vStep};
    const b=encounter(L,H,'boss',{act:2,villain:V,pv:o.pv||0,mods}); battles.push(b);
    const fe=o.forceEnd; if(fe){ b.win=fe==='win'; b.res=fe; } else flipB(b); const win=b.win; if(o.compDies) b.compDied=true;
    let fate=null; if(win&&o.fateOf) fate=o.fateOf(has('знает_цель_злодея'),R);
    const used=[...new Set([...goalFacts,'дружба_крепче','герой_закалён','есть_план_логова','знает_цель_злодея','есть_попутчик',...(DET?['улика:PHYS','улика:OBJ','улика:WIT','подброшено','полиция_куплена','честный_коп']:[])])].filter(has);
    return ev({t,who:'бой',id:'finale',battle:battles.length-1,ok:win,text:'финальный бой с '+b.foe+': '+(win?(b.close?'герой побеждает на последнем издыхании':'герой побеждает'):'злодей сильнее')+(b.compDied?', попутчик гибнет':''),
      need:used,src:[...needSrc(used),...(!win||b.close?woundEv.slice(-2):[])],give:[win?'герой_победил':'злодей_победил'],res:fe&&fe!=='cut'?fe:null,fate:fate&&fate.t,fateK:fate&&fate.k,compDied:b.compDied});
  }
  // --- такты
  let end=null, stuck=0; const tickHp=[1];
  for(let t=1;t<=maxT&&!end;t++){
    H.hp=Math.min(H.maxHp,H.hp+H.maxHp*0.04); tickHp[t]=+(H.hp/H.maxHp).toFixed(3);
    const h=heroTurn(t);
    const u=[...useful().keys()].filter(f=>!has(f));
    const lim=talent<0.35?2:3;   // слабый автор спасает героя совпадением быстрее
    if((!h||failRun>=lim)&&coinBudget>0&&u.length){ coinBudget--; failRun=0;
      const f=lastFail&&lastFail.give.find(g=>!has(g))||pick(u);
      ev({t,who:'автор',id:'coincidence',text:'по счастливой случайности: '+f.replace(/_/g,' '),give:[f],need:[],src:lastFail&&lastFail.ev!=null&&failRun===0&&log[lastFail.ev].t>=t-2?[lastFail.ev]:[],coin:true}); }
    villTurn(t); authorTurn(t);
    if(FIX){ if(t<maxT) continue;                    // FIX: развязка ровно в последнем такте
      const hpNow=goalFacts.filter(has).length/goalFacts.length;
      if(goalFacts.every(has)){ const c=clash(t,true); end=c.ok?'победа':c.res==='open'?'ничья':c.res==='both'?'гибнут оба':'поражение'; }
      else if(hpNow<0.34){ ev({t,who:'мир',id:'stall',text:'злодей уже у цели, а герой даже не в пути: рукопись заглохла',give:['не_дописано'],need:[],src:[]}); end='не дописано'; }
      else if(vStep>=vConds.length&&talent>=0.7&&hpNow<0.67&&(!o.forceEnd||o.forceEnd==='lose')){ ev({t,who:'злодей',id:'vwin',text:'злодей завершает замысел раньше, чем герой успевает',give:['злодей_победил'],need:[],src:log.filter(x=>x.who==='злодей').slice(-1).map(x=>x.i)}); end='злодей победил досрочно'; }
      else { const c=clash(t,true); end=c.ok?'победа в последний миг':c.res==='open'?'ничья':c.res==='both'?'гибнут оба':'поражение'; }
      continue; }
    if(goalFacts.every(has) && t>=F.min && (t>=targetT*0.9||compBudget<=0)){ const c=clash(t,true); end=c.ok?'победа':c.res==='open'?'ничья':c.res==='both'?'гибнут оба':'поражение'; }
    else if(vStep>=vConds.length){
      const hpNow=goalFacts.filter(has).length/goalFacts.length;
      if(o.format==='novel'&&talent>=0.7&&hpNow<0.67&&(!o.forceEnd||o.forceEnd==='lose')){ ev({t,who:'злодей',id:'vwin',text:'злодей завершает замысел раньше, чем герой успевает',give:['злодей_победил'],need:[],src:log.filter(x=>x.who==='злодей').slice(-1).map(x=>x.i)}); end='злодей победил досрочно'; }
      else if(hpNow<0.34){ ev({t,who:'мир',id:'stall',text:'злодей уже у цели, а герой даже не в пути: рукопись заглохла',give:['не_дописано'],need:[],src:[]}); end='не дописано'; }
      else { const c=clash(t,true); end=c.ok?'победа в последний миг':c.res==='open'?'ничья':c.res==='both'?'гибнут оба':'поражение'; }
    }
  }
  if(DET){ const fin=log.find(e=>e.id==='finale');
    if(fin){ const n=clueN(); fin.inv=INV.accused?'wrong':fin.ok&&has('полиция_куплена')&&!has('честный_коп')?'bought':!fin.ok?(INV.mm?'mmlose':'lose'):INV.clicked?(INV.mm?'mm':'win'):n>=2?'late':'noproof';
      if(INV.accused) end='не тот'; else if(fin.inv==='noproof'||fin.inv==='bought') end='без доказательств'; } }
  if(!end){ ev({t:maxT,who:'мир',id:'stall',text:'рукопись заглохла: автор так и не дописал',give:['не_дописано'],need:[],src:[]}); end='не дописано'; }
  // --- цепочка «потому что» от финала
  const chain=new Set(), st=[log.length-1];
  while(st.length){ const i=st.pop(); if(chain.has(i))continue; chain.add(i); (log[i].src||[]).forEach(s=>st.push(s));
    if(log[i].who==='бой'||log[i].id==='vwin') log.forEach((e,j)=>{ if(j<i&&e.give&&e.give.some(g=>goalFacts.includes(g)))st.push(j); }); }
  return {genre:o.genre||'fantasy', inv:INV&&{culprit:V,sus:INV.sus,wit:INV.wit,mole:INV.mole,mm:INV.mm,accused:INV.accused,clicked:INV.clicked,plant:INV.plant,doubted:INV.doubted,clues:clueN()}, forks, tickHp, hero:o.hero, villain:V, compId, goalFacts, desire, vGoal, weak, maxT, targetT, battles, heroHp:+(H.hp/H.maxHp).toFixed(2), end, log, chain:[...chain].sort((a,b)=>a-b), coins:log.filter(e=>e.coin).length, tension,
    density: chain.size/log.length};
}
module.exports={run,FORMAT};

if(require.main===module){
  const base={villain:'wizard',hero:'knight',heroW:{force:1.3,group:1.2,sacrifice:1.1,cunning:0.8},villW:{cunning:1.4,talk:1.1},ph:2,pv:2};
  const show=(r)=>{console.log(`\n== ${r.desire} vs ${r.vGoal} · тактов ${r.targetT}/≤${r.maxT} · ${r.end} · совпадений ${r.coins} · связность ${(r.density*100|0)}%`);
    r.log.forEach(e=>console.log(`${r.chain.includes(e.i)?'●':'·'} т${e.t} ${e.who.padEnd(6)} ${e.ok===false?'✗ ':''}${e.text}${e.src&&e.src.length?'  ← '+e.src.join(','):''}  [${e.i}]`));};
  show(run({...base,seed:7,format:'novella',skill:{plot:7,cre:6,chars:6}}));
  show(run({...base,seed:3,format:'story',skill:{plot:1,cre:1,chars:1}}));
  for(const [fmt,sk] of [['story',{plot:2,cre:2,chars:2}],['novella',{plot:6,cre:6,chars:6}],['novel',{plot:9,cre:9,chars:9}]]){
    const c={};let len=0,den=0,coin=0,tk=0;const N=300;
    for(let s=1;s<=N;s++){const r=run({...base,seed:s*101,format:fmt,skill:sk});c[r.end]=(c[r.end]||0)+1;len+=r.log.length;den+=r.density;coin+=r.coins;tk+=r.log.slice(-1)[0].t;}
    console.log(`\n${fmt} навык ${sk.plot}: событий ${(len/N).toFixed(1)}, связность ${(den/N*100).toFixed(0)}%, совпадений ${(coin/N).toFixed(2)}, тактов ${(tk/N).toFixed(1)}`,c);
  }
}
