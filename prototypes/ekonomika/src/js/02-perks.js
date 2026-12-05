// ===================== ПЕРКИ (на реестре хуков) =====================
// D/C — ремесло (из книг), B/A — условные приёмы (из случаев), S — привязываются сами за устойчивый стиль
const TIERS=['D','C','B','A','S'];
const curAct=card=>{const B=S.book;if(!B)return 0;const i=B.cards.indexOf(card);return i<0?0:actOf(i,B.cards.length)};
const lastG=()=>{const h=S.hist||[];return h.length?h[h.length-1].g:null};
const PERKS={
 night:{t:'B',n:'Ночная смена',d:'Когда вдохновение ниже 40, карточки пишутся на 15% быстрее.',ev:'Не спал до рассвета и неожиданно много написал.',
  on:{onCardMod:x=>{if(S.insp<40)x.spd+=15}}},
 deadline:{t:'B',n:'Горящий срок',d:'При усердии 35 и ниже карточки пишутся ещё на 20% быстрее.',ev:'Сдал заметку за час до вёрстки.',
  on:{onCardMod:x=>{if(dilV()<=35)x.spd+=20}}},
 strong1:{t:'B',n:'Сильное начало',d:'Карточки акта I набирают на 25% больше очков.',ev:'Переписал первую страницу двадцать раз.',
  on:{onCardMod:x=>{if(curAct(x.card)===1)x.pts[x.card.skill]=(x.pts[x.card.skill]||0)+25}}},
 finale:{t:'B',n:'Ударный финал',d:'Карточки акта III: шанс поднять тир +10%.',ev:'Подслушал в трамвае идеальную последнюю фразу.',
  on:{onCardMod:x=>{if(curAct(x.card)===3)x.tier+=10}}},
 hop:{t:'B',n:'Смена декораций',d:'Книга не в том жанре, что прошлая: читатели +3.',ev:'Переехал в другой район.',
  on:{onBookEval:x=>{if(lastG()&&lastG()!==x.B.g)x.read+=3}}},
 home:{t:'B',n:'Свой огород',d:'Книга в том же жанре, что прошлая: критики +2.',ev:'Знакомый критик сказал: «Держись своего».',
  on:{onBookEval:x=>{if(lastG()===x.B.g)x.lit+=2}}},
 iron:{t:'A',n:'Железное перо',d:'При усердии 85 и выше карточки пишутся на 25% быстрее.',ev:'Купил на барахолке перо, которым, говорят, писал классик.',
  on:{onCardMod:x=>{if(dilV()>=85)x.spd+=25}}},
 erud:{t:'A',n:'Начитанность',d:'Критики +1 за каждые 10 прочитанных книг (до +5).',ev:'Выиграл спор о Гоголе у профессора.',
  on:{onBookEval:x=>{x.lit+=Math.min(5,Math.floor(readN()/10))}}},
 nose:{t:'A',n:'Чутьё на сочетания',d:'Каждое комбо в книге даёт ещё +3 критикам и читателям.',ev:'Увидел во сне, как складываются главы.',
  on:{onBookEval:x=>{const n=bookCombos(x.B).length;x.lit+=3*n;x.read+=3*n}}},
 press:{t:'A',n:'Любимец прессы',d:'Книга с оценкой критиков 60+ при выходе даёт +2 известности.',ev:'Газетчики запомнили твоё лицо.',
  on:{onRelease:x=>{if(x.ms.lit>=60){S.fame+=2}}}},
 // S: неотказываемые, с плюсом и минусом
 perf:{t:'S',n:'Перфекционист',d:'Шанс поднять тир +8%, но любая карточка пишется на 10% дольше.',why:'три книги подряд с усердием 80+',
  on:{onCardMod:x=>{x.tier+=8;x.spd-=10}}},
 graf:{t:'S',n:'Графоман',d:'Карточки пишутся на 20% быстрее, но критики −3 к каждой книге.',why:'пять книг на скорую руку',
  on:{onCardMod:x=>{x.spd+=20},onBookEval:x=>{x.lit-=3}}},
 mono:{t:'S',n:'Певец одного жанра',d:'В своём жанре читатели +5, в остальных критики −3.',why:'пять книг подряд в одном жанре',
  on:{onBookEval:x=>{const p=perkGet('mono');if(x.B.g===p.g)x.read+=5;else x.lit-=3}}},
 hack:{t:'S',n:'Подёнщик',d:'Заказы пишутся на 25% быстрее, но книги: критики −2.',why:'25 сданных заказов',
  on:{onBookEval:x=>{x.lit-=2}}},
 worm:{t:'S',n:'Книжный червь',d:'Опыт от чтения +25%, но карточки книги пишутся на 5% медленнее: голова в облаках.',why:'30 прочитанных книг',
  on:{onCardMod:x=>{x.spd-=5}}}};
hook('onBookEval',x=>{x.lit+=eduLit()});
const perkGet=id=>(S.perks||[]).find(p=>p.id===id);
const perkOn=id=>{const p=perkGet(id);return !!(p&&p.on)};
for(const id in PERKS)for(const hn in PERKS[id].on)hook(hn,x=>{if(perkOn(id))PERKS[id].on[hn](x)});
const readN=()=>Object.keys(S.readDone||{}).filter(k=>!k.endsWith('_p')&&S.readDone[k]>0).length;
// «Большая голова»: слоты активных перков растут с числом прочитанных книг (S слотов не занимают)
const HEAD=[[0,'обычная голова',1],[3,'лоб мыслителя',2],[8,'голова заметно раздалась',3],[15,'голова-тыква',4],[30,'шляпу шьют на заказ',5],[60,'голова не пролезает в дверь',6]];
const headSt=()=>{let h=HEAD[0];for(const x of HEAD)if(readN()>=x[0])h=x;return h};
const perkSlots=()=>headSt()[2];
const perkUsed=()=>(S.perks||[]).filter(p=>p.on&&p.t!=='S').length;
const perkTxt=p=>p.k?`карточки ${SKN[p.k]} пишутся на ${p.v}% быстрее`:PERKS[p.id]?PERKS[p.id].d:'';
function offerPerk(p,src){if(perkGet(p.id)||S.mail.some(m=>m.kind==='perk'&&m.p.id===p.id))return;
 mail({kind:'perk',act:1,p:Object.assign({src},p),text:`Перк ${p.t} «${p.n}» (${src}): ${perkTxt(p)}. Принять или отказаться?`})}
function bookPerk(b){return {id:'bk_'+b.id,n:b.p.n,k:b.p.k,v:b.p.v,t:b.p.v<=6?'D':'C'}}
function bindS(id,extra){if(perkGet(id))return;const P=PERKS[id];S.perks.push(Object.assign({id,n:P.n,t:'S',on:true,lock:1,src:P.why},extra||{}));
 log(`<b>К тебе прилип перк S «${esc(P.n)}»</b> (${P.why}): ${esc(P.d)}`,1);mail({kind:'info',act:1,text:`Перк S «${P.n}» привязался сам (${P.why}). От него не отказаться.`})}
function checkStyle(){const h=S.hist||[];
 if(h.length>=3&&h.slice(-3).every(x=>x.dil>=80))bindS('perf');
 if(h.filter(x=>x.dil<=35).length>=5)bindS('graf');
 if(h.length>=5&&h.slice(-5).every(x=>x.g===h[h.length-1].g))bindS('mono',{g:h[h.length-1].g,src:'пять книг подряд: '+h[h.length-1].g.toLowerCase()});
 if((S.ordN||0)>=25)bindS('hack');
 if(readN()>=30)bindS('worm')}


