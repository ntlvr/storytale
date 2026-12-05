// Синопсис по цепочке «потому что»: от финала назад, 2–4 события на акт, связки по типу причины.
let CAST=require('./fantasy-cast.json');
const COUNTER_V={знает_логово:'перевозит {K.a} в другое место',знает_слабость:'прячет свою слабость надёжнее',есть_средство:'крадёт у {H.g} добытое',
 есть_войско:'запугивает людей, и войско {H.g} разбегается',есть_союзник:'перекупает союзника {H.g}',внутри_логова:'вышвыривает {H.a} из {L.g}',
 есть_выкуп:'поднимает цену',есть_доказательство:'уничтожает улики',свой_человек_внутри:'раскрывает человека {H.g} в {L.p}',
 люди_готовы_уйти:'запугивает людей, и они остаются',знает_тропу:'обрушивает тропу',знает_план_злодея:'меняет свой план',наследие_собрано:'сжигает записи {E.g}'};
const HURDLE_T={есть_войско:'{V} стягивает к {L.d} всех своих слуг, и в одиночку туда уже не пробиться',
 есть_план_логова:'{V} перестраивает {L.a}, и старые ходы засыпаны',
 есть_союзник:'{V} перекрывает дороги, и без чужой помощи не дойти',
 свой_человек_внутри:'ворота {L.g} больше не открываются чужим'};

const MIN_I={guard:'стражем моста',mob:'гоблинами',lt:'троллем-палачом',drowned:'болотными утопцами',xbow:'наёмным арбалетчиком',warg:'стаей варгов',skel:'костяным стражем',golem:'каменным големом'};
const ROLE={wizard:{g:'колдуньи'},darkknight:{g:''},orc:{g:'орочьего вождя'}};
// Детектив: свои слова для тех же ходов Автора (жанр = пакет данных)
const TX={detective:{
 COUNTER_V:{знает_логово:'перевозит {K.a} в другое место',знает_слабость:'прячет концы надёжнее',есть_средство:'через своих людей в полиции изымает у {H.g} добытое',
  есть_войско:'запугивает людей, и подмога {H.g} расходится по домам',есть_союзник:'перекупает союзника {H.g}',внутри_логова:'вышвыривает {H.a} из {L.g}',
  есть_выкуп:'поднимает цену',есть_доказательство:'уничтожает улики',свой_человек_внутри:'раскрывает человека {H.g} в {L.p}',
  люди_готовы_уйти:'запугивает свидетелей, и они остаются в городе',знает_тропу:'перекрывает дорогу из города',знает_план_злодея:'меняет свой план',наследие_собрано:'сжигает записи {E.g}'},
 HURDLE_T:{есть_войско:'{V} собирает у {L.g} всех своих громил, и в одиночку туда уже не сунуться',есть_план_логова:'{V} меняет в {L.p} замки и охрану, и старые ходы больше не годятся',
  есть_союзник:'{V} покупает половину участка, и без чужой помощи дальше не пройти',свой_человек_внутри:'двери {L.g} больше не открываются чужим'},
 MIN_I:{guard:'вышибалой клуба',mob:'портовыми громилами',lt:'наёмным стрелком'},
 moveOut:'съезжает из {L.g}, и по старому адресу теперь пусто',
 rest:'Ночью в забегаловке у вокзала {C} рассказывает {H.d} о себе, и они становятся ближе',
 raid:(F,HD)=>F((HD.elder.full&&HD.elder.full.gen==='f'?'Убита ':'Убит ')+'{EF}'+(HD.elder.rel?', '+HD.elder.rel:'')+'. В ту ночь у '+(HD.elder.full&&HD.elder.full.gen==='f'?'её':'его')+' дома видели {M.a}.')}};
const tx=r=>TX[r.genre]||{};
// --- Детектив: расследование (подозреваемые, улики, крот). До поворота убийца в тексте без имени.
const INVD=require('./detective-inv.json');
const SWEEP=['Кто-то узнаёт, что {H} копает, и улика бесследно пропадает из хранилища участка','Ночью в {R.a} {E.g} случается пожар, и то, что {H} там наш{h:ёл|ла}, сгорает','Протокол с находкой {H.g} теряется где-то между участком и прокуратурой'];
const pkI=(a,e,r)=>Array.isArray(a)?a[((e&&e.i||0)*7+(r.log.length||0))%a.length]:a;
const invRevealAt=r=>{ const c=r.log.find(e=>e.id==='click'); if(c) return c.i; const f=r.log.find(e=>e.id==='finale'); return f?f.i:1e9; };
function invF(r,F,S){
  const I=r.inv, X=INVD, V=r.villain, SD=S&&X.CRIME[S]?X.CRIME[S].full:null, VFd=X.CRIME[V].full, room=X.ROOM[(CAST.H[r.hero].elder||{}).room||'flat']||X.ROOM.flat;
  const W=(X.WIT[I.wit]||X.WIT[0]).f, names=I.sus.map(k=>X.CRIME[k].full.n), SL=names.slice(0,-1).join(', ')+' и '+names[names.length-1];
  const fm=(o,c)=>o?(o[c||'n']||o.n):'';
  return t=>{ if(!t) return ''; t=t.replace(/\{(S|VS|WIT|R)(?:\.(\w+))?\}|\{(SN|SEC|RADJ|RPR|WITC|VF|SL|CLEAR)\}|\{([sw]):([^|}]*)\|([^}]*)\}/g,(m,k,c,k2,g,a,b)=>{
      if(g) return ((g==='s'?SD&&SD.gen:W.gen)==='f')?b:a;
      if(k==='S') return fm(SD,c); if(k==='VS') return fm(VFd,c); if(k==='WIT') return fm(W,c); if(k==='R') return fm(room,c);
      switch(k2){ case 'SN': return SD?SD.n:''; case 'SEC': return S&&X.SUS[S]?X.SUS[S].secret:''; case 'RADJ': return room.adj==='ый'?'ый':'ую'; case 'RPR': return room.adj==='ый'?'его':'её';
        case 'WITC': return W.n[0].toUpperCase()+W.n.slice(1); case 'VF': return VFd.n; case 'SL': return SL; }
      return m; });
    return F(t); };
}
const anonize=G=>t=>G(String(t||'').replace(/\{VF\}/g,'{V}').replace(/\{V(?:\.(\w+))?\}/g,(m,c)=>INVD.ANON[c||'n']||INVD.ANON.n).replace(/\{v:([^|}]*)\|([^}]*)\}/g,'$1').replace(/\{M(?:\.(\w+))?\}/g,(m,c)=>INVD.ANON_M[c||'n']||INVD.ANON_M.n));
function sentD(e,r,F){
  const X=INVD, M0=X.MEET, V=r.villain, I=r.inv, pk=a=>pkI(a,e,r), G=invF(r,F,e.sus), A=e.i<invRevealAt(r)?anonize(G):G;
  switch(e.id){
    case 'suspects': return null;
    case 'lie': return G(X.SUS[e.sus].lie);
    case 'plant': return G(pk(X.SUS[e.sus].plant));
    case 'doubt': return G(pk(X.DOUBT));
    case 'accuse': return G(pk(X.ACCUSE));
    case 'click': { const c=X.CRIME[V].clue[e.cat][1]; return G(pk(X.TWIST_O))+c[0].toLowerCase()+c.slice(1); }
    case 'coincidence': { const f=(e.give||[])[0]||'';
      if(f.startsWith('улика:')) return G('По счастливой случайности выясняется, что '+X.CRIME[V].clue[f.slice(6)][0]);
      if(f==='знает_убийцу') return G(pk(M0.deus)); return undefined; }
    case 'silence': { const w=r.log[(e.src||[])[0]]; return w&&w.chase?A('Через день пойманного громилу вылавливают из залива: {M} не прощают болтливых'):A(pk(X.BODY2)); }
    case 'sweep': return A(pk(SWEEP));
    case 'bribe': return A(pk(X.BRIBE));
    case 'grill': return G(e.ok?X.GRILL.ok:X.GRILL.fail);
    case 'threat': return A(X.FORCE[e.k||0]);
    case 'skirmish': if(!e.chase) return undefined; { const C=X.CHASE, b=r.battles&&r.battles[e.battle], res=e.ok?'win':b&&b.res==='draw'?'draw':'lose';
      return A(pk(C[res]))+(e.tell?'. '+G(C.tell.replace('{CL}',X.CRIME[V].clue.WIT[0])):''); }
    case 'moletrace': return G(pk(X.MOLE_TR));
    case 'molerev': return G(pk(X.MOLE_REV));
    case 'finale': { const k=e.inv||'win', M=X.MEET, R=X.RES, out=[];
      if(I.mole&&!r.log.some(x=>x.id==='molerev')&&k!=='wrong'&&(I.clicked||e.ok)) out.push(G(pk(X.MOLE_SIDE)));
      if(k==='wrong') out.push(invF(r,F,I.accused)(R.wrongV));
      else if(k==='mm'||k==='mmlose') out.push(G(pk(M.mm)),G(pk(X.MOLE_MM_B)),k==='mm'?G(pk(R.win)):G('{C} уходит по пожарной лестнице, и доказать ничего нельзя'));
      else if(k==='lose') out.push(G(pk(I.clicked?M.rev:M.dark)),I.clicked?G(pk(R.lose)):'');
      else if(k==='noproof') out.push(G(pk(M.late)),G(X.NOPROOF),G(pk(R.open)));
      else if(k==='bought') out.push(G(pk(I.clicked?M.rev:M.late)),G(X.BOUGHT));
      else out.push(G(pk(k==='late'?M.late:M.rev)),G(pk(R.win)));
      if(e.ok&&e.fate&&k!=='wrong'&&k!=='noproof'&&k!=='bought') out.push(cap(G(e.fate)));
      return out.filter(Boolean).map(x=>cap(/[.!?»]$/.test(x)?x:x+'.')).join(' '); }
  }
  if(e.who==='герой'&&e.sus&&/^grill\./.test(e.id)) return G(e.ok?X.GRILL.sus:X.GRILL.susF);
  if(e.who==='герой'&&e.sus) return e.ok?G(pk(X.CLEAR)+(I.accused===e.sus?X.CLEAR_FREE:'')):null;
  if(e.who==='герой'&&e.cat) return e.tmpl?G(e.tmpl):null;
  return undefined;
}
function filler(r){
  const HD=CAST.H[r.hero], VD=CAST.V[r.villain], W=VD.weak[r.weak], VG=VD.goals[r.vGoal];
  const cw=String(CAST.C[r.compId]||'попутчик').split('|'), C={f:{n:cw[0],g:cw[1],d:cw[2],a:cw[3],i:cw[4]},gen:cw[5]||'m'};
  const st={vNamed:false}, forms=(o,c)=>o?(c?o[c]:o.n):'';
  return t=>{ if(!t) return '';
    t=t.replace(/\{(\w+)\}/g,(m,k)=>k==='AIM'?VG.aim:k==='PAST'?HD.past:m);
    return t.replace(/\{([A-Za-z]+1?)(?:\.(\w+))?\}|\{([hkcev]):([^|}]*)\|([^}]*)\}/g,(m,k,c,g2,a,b)=>{
      if(g2){const g=g2==='h'?HD.f.gen:g2==='k'?HD.close.f.gen:g2==='e'?HD.elder.f.gen:g2==='v'?VD.f.gen:C.gen;return g==='f'?b:a;}
      const hf=HD.f.gen==='f';
      switch(k){case 'HF':return HD.full;case 'H':return forms(HD.f,c);
        case 'V':if(!st.vNamed&&(!c||c==='n')){st.vNamed=true;return VD.full;}st.vNamed=true;return forms(VD.f,c);
        case 'K':return forms(HD.close.f,c);case 'KF':return forms(HD.close.full,c);case 'E':return forms(HD.elder.f,c);case 'EF':return forms(HD.elder.full,c);
        case 'M':return forms(VD.M,c);case 'M1':return VD.M1[c||'a'];case 'L':return forms(VD.L,c);
        case 'W':return W.secret;case 'Wcap':return W.secret[0].toUpperCase()+W.secret.slice(1);case 'C':return forms(C.f,c);
        case 'hp':return hf?'она':'он';case 'hP':return hf?'Она':'Он';case 'hpp':return hf?'ней':'нём';case 'vp':return VD.f.gen==='f'?'она':'он';case 'ha':case 'hg':return hf?'её':'его';case 'hd':return hf?'ей':'ему';case 'hi':return hf?'ней':'ним';case 'hgn':return hf?'неё':'него';case 'hdn':return hf?'ней':'нему';}
      return m;});};
}
const cap=s=>s?s[0].toUpperCase()+s.slice(1):s, dot=s=>/[.!?»]$/.test(s)?s:s+'.';

function sentence(e,r,F){
  if(r.inv){ const d=sentD(e,r,F); if(d!==undefined) return d; const G=invF(r,F,e.sus); F=e.i<invRevealAt(r)?anonize(G):G; }
  const VD=CAST.V[r.villain];
  switch(e.who){
    case 'герой': if(e.id==='notice') return null; return e.tmpl?F(e.tmpl):null;
    case 'злодей': if(e.hidden) return e.trace?e.trace:null; if(e.id==='vwin') return F('{V} успевает раньше: '+CAST.V[r.villain].goals[r.vGoal].done); return F('{V} '+e.text);
    case 'бой': if(e.id==='finale'){const D=CAST.D[r.desire];return F(D.res[e.res||(e.ok?'win':'lose')]||D.res[e.ok?'win':'lose'])+(e.fate?' '+cap(F(e.fate)):'')+(e.compDied?F(' В этом бою гибнет {C}.'):'')+(e.ok&&/издыхании/.test(e.text)?' Победа даётся на последнем издыхании.':'');}
      const bk=r.battles&&r.battles[e.battle]&&r.battles[e.battle].kind, mi=(tx(r).MIN_I||MIN_I)[bk]; return F('{H} сталкивается '+(mi?(/^с[тбвкпмн]/.test(mi)?'со ':'с ')+mi:'с {M.i}')+(/пленного/.test(e.text)?' и берёт одного живым':e.ok?' и выходит победителем':/уходит/.test(e.text)?', но едва уносит ноги':' и уходит раненым'));
    case 'автор':
      if(e.id==='reveal') return cap(e.text.replace(/^Оказывается,\s*/,''));
      if(e.id==='counter'){const CV=tx(r).COUNTER_V||COUNTER_V, f=Object.keys(CV).find(k=>e.drop&&e.drop.includes(k));let ct=CV[f]||'наносит удар'; if(f==='знает_логово'&&!r.log[0].give.includes('близкий_похищен')) ct=tx(r).moveOut||'уводит своих из {L.g} в другое место'; if(f==='свой_человек_внутри'&&r.log[(e.src||[])[0]]&&r.log[e.src[0]].id==='mason') ct='находит старого каменщика, и ходы с его плана замуровывают'; return F('{V} узнаёт про {H.a} и '+ct);}
      if(e.id==='hurdle'){const f=e.give[0].split(':')[1];return F((tx(r).HURDLE_T||HURDLE_T)[f]||e.text);}
      if(e.id==='rest') return F(tx(r).rest||'У костра {C} рассказывает {H.d} о себе, и они становятся ближе');
      if(e.id==='coincidence') return F('По счастливой случайности '+e.text.replace('по счастливой случайности: ','').replace(/^есть /,'у {H.g} появляется ').replace(/^знает /,'{H} узнаёт ').replace(/^внутри логова/,'{H} оказывается {L.p}'));
      return null;
    case 'мир': if(e.id==='hook') return null; if(e.id==='stall') return 'На этом рукопись обрывается. Автор так и не дописал, чем всё кончилось.'; if(e.id==='comp') return F('К {H.d} прибивается {C}'); if(e.id==='complost') return F('{C} уходит'); return null;
  }
  return null;
}
const LINK=(e,prev)=>{ if(!prev) return '';
  if(e.id==='reveal') return 'И тут выясняется: ';
  if(e.id==='finale'||e.id==='click'||e.id==='accuse'||e.id==='molerev') return '';
  if(e.id==='counter'||e.id==='hurdle'||e.ok===false) return pick2(['Но ','Однако ','А тут ещё ']);
  if(e.src&&e.src.includes(prev.i)) return pick2(['Из-за этого ','Поэтому ','Тогда ']);
  return ''; };
let _k=0; const pick2=a=>a[(_k++)%a.length];

const KIND=e=>e.who==='герой'?'hstep':e.who==='злодей'?(e.id==='vwin'?'finale':'vtrace'):e.who==='бой'?(e.id==='finale'?'finale':'react'):
  e.id==='reveal'||e.id==='click'||e.id==='accuse'||e.id==='molerev'?'twist':e.id==='plant'||e.id==='silence'||e.id==='sweep'||e.id==='threat'||e.id==='bribe'?'strike':e.id==='counter'||e.id==='hurdle'?'strike':e.id==='rest'?'argue':e.id==='coincidence'?'beat':e.id==='comp'?'join':e.id==='stall'?'finale':'beat';
function synopsisItems(r){
  let F=filler(r); const D=CAST.D[r.desire], HD=CAST.H[r.hero], L=r.log, T=r.targetT||r.maxT;
  const VDn=CAST.V[r.villain], NAMES=[VDn.f.n,VDn.full,HD.f.n,HD.close.f.n,HD.elder.f.n,HD.full,'Чёрн',...(r.inv?[]:['Старый враг'])];
  const vOf=i=>{ const x=L[i]; return x&&x.id==='notice'?(x.src||[])[0]:i; }; // раскрытие ссылается на замеченный след, а тот на ход злодея
  const revealedSrc=new Set(L.filter(e=>e.id==='reveal').flatMap(e=>(e.src||[]).map(vOf)));
  L.forEach(e=>{ if(e.who==='злодей') e.hidden=revealedSrc.has(e.i); });
  const stalled=r.end==='не дописано';
  const inChain=new Set(stalled?L.filter(e=>e.ok!==false&&e.id!=='notice').map(e=>e.i):r.chain);
  const load=L.map(()=>0); L.forEach(e=>{ if(inChain.has(e.i)) (e.src||[]).forEach(s=>load[s]++); });
  const actOf=e=>e.t/T<0.25?0:e.t/T<0.75?1:2;
  const last=L[L.length-1];
  // отбор: сначала обязательное (финал и шаги, давшие цель), потом пары «причина — ответ», потом остальное по нагрузке
  const S=new Set(), budget=({story:7,novella:9,novel:11}[r.format]||9)+(r.inv?3:0), txt={};
  const ok=e=>{ if(!(e.i in txt)) txt[e.i]=sentence(e,r,F); return !!txt[e.i]; };
  const add=(...es)=>{ if(es.some(e=>!e||!ok(e))) return false; if(S.size+es.filter(e=>!S.has(e.i)).length>budget) return false; es.forEach(e=>S.add(e.i)); return true; };
  ok(last); S.add(last.i);
  // ответ героя на помеху или ответный удар показываем только вместе с причиной
  const causeOf={};
  L.forEach(e=>{ if(e.id!=='hurdle'&&e.id!=='counter') return; const f=e.id==='hurdle'?e.give[0].split(':')[1]:(e.drop||[])[0];
    const res=L.find(x=>x.i>e.i&&x.who==='герой'&&x.ok&&(x.give||[]).includes(f)); if(res&&!causeOf[res.i]) causeOf[res.i]=e; });
  const addE=e=>{ const c=causeOf[e.i]; if(!c) return add(e); if(!add(c,e)) return false;
    if(c.id==='counter'){ const o=L[(c.src||[])[0]]; if(o&&o.who==='герой'&&inChain.has(o.i)) addE(o); } return true; };
  const goalF=r.goalFacts||[];
  if(r.inv) L.filter(e=>e.id==='click'||e.id==='accuse').forEach(c=>{ const src=(c.src||[]).map(i=>L[i]).filter(Boolean); if(!add(...src.slice(0,2),c)&&!add(src[0],c)) add(c); });
  goalF.forEach(f=>{ const g=[...L].reverse().find(e=>e.who==='герой'&&e.ok&&(e.give||[]).includes(f)&&inChain.has(e.i)); if(g&&!addE(g)&&!causeOf[g.i]) add(g); });
  const pairs=[];
  L.forEach(e=>{ if(!inChain.has(e.i)) return;
    if(e.id==='reveal'){ const h=L[vOf((e.src||[])[0])]; if(h) pairs.push({w:2.5,es:[h,e]}); }
    if(e.id==='hurdle'||e.id==='counter'){ const f=e.id==='hurdle'?e.give[0].split(':')[1]:(e.drop||[])[0]; const res=L.find(x=>x.i>e.i&&x.who==='герой'&&x.ok&&(x.give||[]).includes(f)); if(res) pairs.push({w:2+load[e.i],es:[e,res]}); }
    if(e.id==='skirmish'){ const res=L.find(x=>x.i>e.i&&(x.src||[]).includes(e.i)&&x.who!=='мир'); pairs.push({w:1+load[e.i],es:res?[e,res]:[e]}); } });
  if(r.inv){ const by=id=>L.filter(e=>e.id===id);
    by('click').forEach(c=>pairs.push({w:4,es:[...(c.src||[]).map(i=>L[i]).slice(0,2),c]}));
    by('accuse').forEach(c=>pairs.push({w:4,es:[L[(c.src||[])[0]],c].filter(Boolean)}));
    by('plant').forEach(p=>{ const d=L.find(x=>x.id==='doubt'&&(x.src||[]).includes(p.i)); pairs.push({w:3,es:d?[p,d]:[p]}); });
    by('lie').forEach(l=>{ const a=L.find(x=>x.who==='герой'&&x.ok&&x.sus===l.sus); pairs.push({w:a?2:1.2,es:a?[l,a]:[l]}); });
    by('skirmish').filter(x=>x.chase).forEach(x=>pairs.push({w:x.tell?3:2,es:[...L.filter(y=>y.id==='threat'&&y.i<x.i).slice(-1),x]}));
    by('bribe').forEach(b=>{ const h=L.find(x=>x.who==='герой'&&x.ok&&(x.give||[]).includes('честный_коп')); pairs.push({w:h?2.6:2,es:h?[b,h]:[b]}); });
    by('grill').forEach(g=>pairs.push({w:g.ok?2.4:1.2,es:[g]}));
    by('silence').forEach(x=>pairs.push({w:2.2,es:[L[(x.src||[])[0]],x].filter(Boolean)}));
    by('molerev').forEach(x=>pairs.push({w:3,es:[...L.filter(y=>y.id==='moletrace').slice(0,1),x]})); }
  pairs.sort((x,y)=>y.w-x.w).forEach(p=>add(...p.es));
  L.filter(e=>inChain.has(e.i)&&!S.has(e.i)&&!(e.who==='злодей'&&e.hidden)&&!['hurdle','counter','reveal'].includes(e.id))
   .sort((x,y)=>(load[y.i]+(y.who==='герой'?1.5:0))-(load[x.i]+(x.who==='герой'?1.5:0))).forEach(e=>addE(e));
  const acts=[[],[],[]];
  L.forEach(e=>{ if(S.has(e.i)) acts[e===last?2:actOf(e)].push({e,s:txt[e.i],w:0}); });
  // Детектив (PV: абзац на акт, 2–4 предложения): в каждом акте оставляем только главное
  if(r.inv){ const clueSrc=new Set(L.filter(e=>e.id==='click'||e.id==='accuse').flatMap(e=>e.src||[]));
    const ck=L.find(e=>e.id==='click'), key=ck&&(ck.src||[]).map(i=>L[i]).find(x=>x&&x.cat===ck.cat);
    const pr=e=>e===last?99:['click','accuse','molerev'].includes(e.id)?20:key&&e===key?15:clueSrc.has(e.i)?12:['plant','silence','bribe'].includes(e.id)?9:e.chase&&e.tell?8:e.id==='grill'&&e.ok?8:e.id==='doubt'?7:
      e.who==='герой'&&e.ok&&(e.give||[]).some(g=>goalF.includes(g))?6:e.id==='lie'||e.id==='threat'||e.id==='skirmish'?4:e.id==='comp'||e.id==='rest'||e.ok===false?0:2;
    const CAP=[1,3,2];
    for(let a=0;a<3;a++){ const keep=new Set(acts[a].slice().sort((x,y)=>pr(y.e)-pr(x.e)||x.e.i-y.e.i).filter(x=>pr(x.e)>0&&x.e!==last).slice(0,CAP[a]).map(x=>x.e.i)); keep.add(last.i);
      acts[a]=acts[a].filter(x=>keep.has(x.e.i)); } }
  const out=[];
  const take=L[0].give.includes('близкий_похищен');
  const F0=r.inv?anonize(invF(r,F)):F, Fbase=F; if(r.inv) F=F0;
  out.push({act:0,kind:'start',text:cap(F(r.startT||pick2(HD.start)))});
  const RO=ROLE[r.villain]||{g:''}, inM=F('{M}').includes(CAST.V[r.villain].f.n), who=RO.g&&!inM?F('{M}, слуги '+RO.g+' {V.g},'):F('{M}');
  if(r.inv){ const X=INVD, b=pkI(X.CRIME[r.villain].body,L[0],r); out.push({act:0,kind:'hook',text:cap(F(b))+' '+cap(F(pkI(X.SUSLIST,L[1],r)))}); }
  else out.push({act:0,kind:'hook',text:take?F('Ночью '+who+' уводят {KF.a}.'+(HD.close.rel?' '+HD.close.rel:'')):tx(r).raid?tx(r).raid(F,HD):F('В набеге '+(RO.g&&!inM?F('{M.g} '+RO.g+' {V.g}'):F('{M.g}'))+' гибнет {EF}'+(HD.elder.rel?', '+HD.elder.rel:'')+'.')});
  if(!r.inv) out.push({act:0,kind:'goal',text:cap(F((D.intro&&(D.intro[r.ha]||D.intro._))||''))}); if(r.inv) F=Fbase;
  const seenId=new Set(), seenQ=new Set(); let seenAll=''; const SEC=((CAST.V[r.villain].weak[r.weak]||{}).secret||'').toLowerCase(); // тайна злодея звучит в синопсисе один раз
  for(let a=0;a<3;a++){
    const items=acts[a];
    let prev=null;
    items.forEach(x=>{ const l=LINK(x.e,prev); let s=dot(x.s);
      if(x.e.who==='герой'&&seenId.has(x.e.id)){ if(x.e.ok===false) return; if(!NAMES.some(n=>s.startsWith(n.split(' ')[0]))) s=s[0].toLowerCase()+s.slice(1); s='Со второй попытки '+s; }
      s=s.split(/(?<=[.!?…])\s+/).filter(q=>{ const k=q.replace(/^(Поэтому|Тогда|Из-за этого|Но|Однако|А тут ещё|И тут выясняется:)\s*/i,'').toLowerCase(); const kk=k.replace(/[.!?…]+$/,''); if(seenQ.has(k)||kk.length>25&&seenAll.includes(kk)) return false; if(SEC&&q.toLowerCase().includes(SEC)&&seenAll.includes(SEC)) return false; seenQ.add(k); seenAll+=' '+q.toLowerCase(); return true; }).join(' '); if(!s) return;
      seenId.add(x.e.id); s=s.replace(/(^|\s)(в|во|на|к|с|у|о|по) \2 /g,'$1$2 '); const l2=/^(Но|Однако)\s/.test(l)&&/,\s+но\s/.test(s)?'':l; if(l2){ if(!NAMES.some(n=>s.startsWith(n.split(' ')[0]))) s=s[0].toLowerCase()+s.slice(1); s=l2+s; }
      out.push({act:a,kind:KIND(x.e),ok:x.e.ok,text:cap(s),e:x.e,rare:!!(x.e.id&&/\.sig\d/.test(x.e.id))}); prev=x.e; });
  }
  if(r.inv&&r.inv.accused&&!stalled){ out.push({act:2,kind:'epi',text:cap(invF(r,F,r.inv.accused)(INVD.EPI_WRONG))}); }
  else if(D.epi&&!stalled){ const k=/победа/.test(r.end)?'win':/ничья|open|без доказательств/.test(r.end)?'open':'lose'; const EP=(D.epi[k]||[]).concat(HD.end&&HD.end[k]?[HD.end[k]]:[]); if(EP.length) out.push({act:2,kind:'epi',text:cap(F(pick2(EP)))}); }
  return out.filter(x=>x.text);
}
function synopsis(r){ const it=synopsisItems(r); return [0,1,2].map(a=>it.filter(x=>x.act===a).map(x=>x.text).join(' ')).filter(Boolean).join('\n\n'); }
module.exports={synopsis,synopsisItems,filler,sentence,setCast:c=>{CAST=c;}};
if(require.main===module){
  const {run}=require('./core.js');
  const base={villain:'wizard',hero:'knight',heroW:{force:1.3,group:1.2,sacrifice:1.1,cunning:0.8},villW:{cunning:1.4,talk:1.1},ph:2,pv:2};
  for(const [seed,fmt,sk,hero] of [[44,'novella',7,'archer'],[11,'novel',9,'knight'],[3,'story',2,'shepherd'],[21,'novella',6,'knight']]){
    const r=run({...base,hero,seed,format:fmt,skill:{plot:sk,cre:sk,chars:sk}});
    console.log(`\n### ${fmt}, навык ${sk}, ${r.desire}, ${r.end}, связность ${(r.density*100|0)}%\n`+synopsis(r)); }
}
