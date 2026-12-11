// ===================== ПЕРКИ (на реестре хуков) =====================
// D/C — ремесло (из книг), B/A — условные приёмы (из случаев), S — привязываются сами за устойчивый стиль
const TIERS=['D','C','B','A','S'];
const curAct=card=>{const B=S.book;if(!B)return 0;const i=B.cards.indexOf(card);return i<0?0:actOf(i,B.cards.length)};
const lastG=()=>{const h=S.hist||[];return h.length?h[h.length-1].g:null};
// v48 (PV, таблица «Чернила — перки»): сильные перки за поступки и стиль. Случайных перков больше нет.
// Предложения идут в почту по одному (очередь S.pq), отказанный перк не предлагается 104 недели (S.pdecl).
const PC=()=>S.pc||(S.pc={});
const pcInc=(k,v=1)=>{const c=PC();c[k]=(c[k]||0)+v;return c[k]};
const H=()=>S.hist||[];
const lastN=n=>H().slice(-n);
const monthI=()=>Math.min(11,Math.floor((S.w%52)/4.34));
const isWinter=()=>[11,0,1].includes(monthI()),isSummer=()=>[5,6,7].includes(monthI());
const inWave=g=>demand(g)>=70;
const epicB=B=>!!B&&B.rar>=5;
const PERKS={
 night:{t:'B',n:'Ночная смена',b:'графоман',d:'Вдохновение ниже 40: карточки пишутся вдвое быстрее. Выше 80: на 30% медленнее (сытый не пишет).',ev:'Не спал до рассвета и неожиданно много написал.',why:'дописал 3 карточки подряд при вдохновении ниже 40',
  cond:()=>(PC().lowCards||0)>=3,on:{onCardMod:x=>{if(S.insp<40)x.spd+=100;else if(S.insp>80)x.spd-=30}}},
 deadline:{t:'B',n:'Горящий срок',b:'графоман',d:'Усердие 35 и ниже: карточки ×2,5 скорость, но каждая выходит на тир ниже.',ev:'Сдал заметку за час до вёрстки.',why:'3 заказа сданы в ту же неделю, что взяты',
  cond:()=>(PC().fastOrd||0)>=3,on:{onCardMod:x=>{if(dilV()<=35)x.spd+=150},onCardDone:x=>{if(x.card.dil<=35)x.d--}}},
 strong1:{t:'B',n:'Сильное начало',b:'перфекционист',d:'Акт I: очки ×2 и +1 тир. Акт III: очки −40%.',ev:'Переписал первую страницу двадцать раз.',why:'3 книги, где акт I вышел на тир выше остальных',
  cond:()=>H().filter(h=>h.a1up).length>=3,on:{onCardMod:x=>{const a=curAct(x.card);if(a===1){x.pm+=100;x.cap+=100}else if(a===3)x.pm-=40},onCardDone:x=>{if(curAct(x.card)===1)x.d++}}},
 finale:{t:'B',n:'Ударный финал',b:'перфекционист',d:'Акт III: каждая карточка гарантированно +1 тир. Акт I: очки −40%.',ev:'Подслушал в трамвае идеальную последнюю фразу.',why:'3 книги с финальной карточкой Редкой и выше',
  cond:()=>H().filter(h=>h.finT>=4).length>=3,on:{onCardMod:x=>{if(curAct(x.card)===1)x.pm-=40},onCardDone:x=>{if(curAct(x.card)===3)x.d++}}},
 hop:{t:'B',n:'Смена декораций',b:'конъюнктурщик',d:'Книга в другом жанре, чем прошлая: читатели +20. В том же: −15.',ev:'Переехал в другой район.',why:'3 книги подряд в разных жанрах',
  cond:()=>{const L=lastN(3);return L.length===3&&new Set(L.map(h=>h.g)).size===3},on:{onBookEval:x=>{const g=prevG(x.B);if(!g)return;if(g!==x.B.g)x.read+=20;else if(!perkOn('multi'))x.read-=15}}},
 home:{t:'B',n:'Свой огород',b:'жанровик',d:'Книга в том же жанре, что прошлая: критики +15. В другом: критики −15 и издатели −20%.',ev:'Знакомый критик сказал: «Держись своего».',why:'3 книги подряд в одном жанре, хотя бы одна с критиками 60+',
  cond:()=>{const L=lastN(3);return L.length===3&&L.every(h=>h.g===L[0].g)&&L.some(h=>h.lit>=60)},
  on:{onBookEval:x=>{const g=prevG(x.B);if(!g)return;if(g===x.B.g)x.lit+=15;else if(!perkOn('multi'))x.lit-=15}},fx:{acc:ms=>{const g=lastG();return g&&ms.g!==g&&!perkOn('multi')?-20:0}}},
 iron:{t:'A',n:'Железное перо',b:'перфекционист',d:'Усердие 85+: скорость ×2 (перфекционист больше не ползёт). Ниже 85: −25%.',ev:'Купил на барахолке перо, которым, говорят, писал классик.',why:'довёл 2 книги до конца с усердием 85+',
  cond:()=>H().filter(h=>h.dil>=85).length>=2,on:{onCardMod:x=>{x.spd+=dilV()>=85?100:-25}}},
 erud:{t:'A',n:'Начитанность',b:'библиофил',d:'Критики +1 за каждые 5 прочитанных книг, без потолка. Читатели −5 («заумно»).',ev:'Выиграл спор о Гоголе у профессора.',why:'20 прочитанных книг, минимум по 3 на каждый навык',
  cond:()=>readN()>=20&&SK.every(k=>readByK(k)>=3),on:{onBookEval:x=>{x.lit+=Math.floor(readN()/5);x.read-=5}}},
 nose:{t:'A',n:'Чутьё на сочетания',b:'жанровик',d:'Каждое комбо: +15 критикам и читателям, комбо до 3 на книгу. Книга без комбо: −15.',ev:'Увидел во сне, как складываются главы.',why:'открыл 5 разных комбо',
  cond:()=>Object.keys(S.combos||{}).length>=5,on:{onBookEval:x=>{const n=bookCombos(x.B).length;if(n){x.lit+=15*n;x.read+=15*n}else{x.lit-=15;x.read-=15}}}},
 press:{t:'A',n:'Любимец прессы',b:'светский лев',d:'Книга с критиками 60+: известность +10. Ниже 40: −10.',ev:'Газетчики запомнили твоё лицо.',why:'2 изданные книги с критиками 60+',
  cond:()=>S.books.filter(b=>b.lit>=60).length>=2,on:{onRelease:x=>{if(x.ms.lit>=60)S.fame+=10;else if(x.ms.lit<40)S.fame=Math.max(0,S.fame-10)}}},
 insomnia:{t:'A',n:'Бессонница',b:'графоман',d:'+25 ч письма в неделю. Вдохновение тает втрое быстрее, 3% в неделю слечь.',ev:'Ночь — это просто день, в котором никто не звонит.',why:'3 месяца подряд с кофейником',
  cond:()=>(PC().coffeeW||0)>=13,fx:{wrH:25,inspDecay:200},wk:()=>{if(!(S.sick>0)&&Math.random()<.03){S.sick=1;log('Бессонница взяла своё: слёг на неделю.',1)}}},
 cliff:{t:'B',n:'Мастер клиффхэнгера',b:'конъюнктурщик',d:'Акт II: каждая карточка с шансом 35% +1 тир. Финальная карточка −2 тира.',ev:'«Продолжение следует» — твои любимые слова.',why:'5 принятых рассказов',
  cond:()=>(S.stories||0)>=5,on:{onCardDone:x=>{const B=S.book;if(!B)return;if(curAct(x.card)===2&&Math.random()<.35)x.d++;if(B.cards.indexOf(x.card)===B.cards.length-1)x.d-=2}}},
 epicsoul:{t:'A',n:'Эпическая душа',b:'перфекционист',d:'Эпическая книга: потолок +60% и одна карточка гарантированно Шедевральная. Обычная: скорость −40%.',ev:'Маленькие истории тебе тесны, как детские ботинки.',why:'издал эпическую книгу',
  cond:()=>S.books.some(b=>b.r>=5),on:{onCardMod:x=>{if(epicB(S.book))x.cap+=60;else x.spd-=40},onBookStart:x=>{if(epicB(x.B)){const c=pick(x.B.cards);c.tier=8;log(`Эпическая душа: карточка «${esc(c.name)}» будет шедевральной.`,1)}}}},
 lucky:{t:'B',n:'Везунчик',b:'богема',d:'Каждая карточка: 25% +1 тир, 25% −1 тир. Раз в книгу 2% шанс +3 тира.',ev:'Монетка всегда падает ребром. Иногда в твою пользу.',why:'3 книги подряд вышли лучше идеи',
  cond:()=>{const L=lastN(3);return L.length===3&&L.every(h=>h.r>h.ideaR)},on:{onCardDone:x=>{const r=Math.random();if(r<.25)x.d++;else if(r<.5)x.d--;const B=S.book;if(B&&!B.lucky3&&Math.random()<.02){B.lucky3=1;x.d+=3;log('Везунчик: карточка подпрыгнула сразу на три тира!',1)}}}},
 insider:{t:'A',n:'Свой человек в редакции',b:'конъюнктурщик',d:'Аванс +20%, торг без риска, что издатель обидится.',ev:'Секретарша шепчет по телефону, что говорили на летучке.',why:'5 книг у одного издателя',
  cond:()=>Object.values(PC().pubN||{}).some(n=>n>=5),fx:{adv:20}},
 darkhorse:{t:'A',n:'Тёмная лошадка',b:'жанровик',d:'Первая книга в новом жанре: потолок +80%, при выходе +5 известности. Вторая в том же жанре: потолок −20%.',ev:'Никто не ждал от тебя ужастика. Тем страшнее.',why:'опробовал 3 жанра',
  cond:()=>new Set(H().map(h=>h.g)).size>=3,on:{onBookStart:x=>{x.B.dh=S.gxp[x.B.g]===0?1:S.gxp[x.B.g]===1?2:0},onCardMod:x=>{const B=S.book;if(B&&B.dh===1)x.cap+=80;else if(B&&B.dh===2)x.cap-=20},onRelease:x=>{if(x.ms.dh===1)S.fame+=5}}},
 nostalgia:{t:'A',n:'Ностальгия',b:'библиофил',d:'Перечитывание даёт 150% опыта и снова шанс на перк книги. Новые книги: опыт −30%.',ev:'Вторая встреча с книгой бывает лучше первой.',why:'перечитал 5 книг',
  cond:()=>(PC().reread||0)>=5},
 waiter:{t:'C',n:'Глаз официанта',b:'подёнщик',d:'На любой работе опыт Персонажей +60%, Диалогов +30%. Зарплата −10% (болтаешь с клиентами).',ev:'Ты по ботинкам угадываешь, кто сколько оставит на чай.',why:'2 года на одной работе',
  cond:()=>S.job.on&&S.job.wk>=104,fx:{xp_char:()=>S.job.on?60:0,xp_dia:()=>S.job.on?30:0,sal:-10}},
 memoir:{t:'A',n:'Мемуарист',b:'подёнщик',d:'Опыт Персонажей +15% за каждые 5 лет работы (до +100%).',ev:'Всё, что с тобой случилось, однажды станет главой.',why:'10 лет стажа на работах',
  cond:()=>(PC().jobW||0)>=520,fx:{xp_char:()=>Math.min(100,15*Math.floor((PC().jobW||0)/260))}},
 tram:{t:'B',n:'Трамвайный блокнот',b:'подёнщик',d:'Неделя с работой 45+ ч: карточки набирают ×1,5 очков.',ev:'Забыл блокнот в трамвае, нашёл чужой — исписанный.',why:'закончил книгу, проработав за неё полгода по 45+ ч в неделю',
  cond:()=>H().some(h=>h.tramW>=26),on:{onCardMod:x=>{if(S.job.on&&jobH()>=45)x.pm+=50}}},
 letters:{t:'B',n:'Чужие письма',b:'база',d:'Раз в сезон случайная карточка автора.',ev:'Почтальон перепутал адрес. Ты не вернул.',why:'3 отказа журналов подряд',
  cond:()=>(PC().stRej||0)>=3,wk:()=>{if(S.w%13===0){const L=AC.cards.filter(c=>!S.acards.includes(c.id));if(L.length){const c=pick(L);grantAC(c.id,'чужие письма')}}}},
 spite:{t:'B',n:'Злость на рецензента',b:'перфекционист',d:'Рецензия ниже 40: вдохновение +40 и следующая книга с шансом тира +15%.',ev:'Прочитал разгромную рецензию и сел писать до утра.',why:'получил 2 рецензии ниже 40',
  cond:()=>(PC().badRev||0)>=2,on:{onBookStart:x=>{if(PC().spite){x.B.spite=1;PC().spite=0}},onCardMod:x=>{if(S.book&&S.book.spite)x.tier+=15}}},
 winter:{t:'B',n:'Сезонный писатель',b:'затворник',d:'Зимой карточки ×1,6 скорость, летом −30%.',ev:'Метель за окном — лучший распорядок.',why:'закончил 2 книги зимой',
  cond:()=>H().filter(h=>h.winter).length>=2,on:{onCardMod:x=>{if(isWinter())x.spd+=60;else if(isSummer())x.spd-=30}}},
 metro:{t:'B',n:'Читатель в метро',b:'база',d:'Хвост продаж тает вдвое медленнее.',ev:'Он проехал свою остановку.',why:'книга продала 5000+ экземпляров',
  cond:()=>S.books.some(b=>b.sale&&b.sale.total>=5000)},
 drafts:{t:'B',n:'Мастер черновиков',b:'графоман',d:'Усердие 35 и ниже не роняет тир и не даёт шва. Потолок карточек −25%.',ev:'Черновик — это не плохая книга, а ранняя.',why:'5 карточек подряд с усердием 35 и ниже, и ни одна не упала',
  cond:()=>(PC().draftOk||0)>=5,on:{onCardMod:x=>{x.cap-=25}}},
 storyteller:{t:'B',n:'Рассказчик',b:'подёнщик',d:'Рассказы в журнал принимают на 40% чаще и платят ×2.',ev:'Редактор журнала узнаёт тебя по конверту.',why:'3 принятых рассказа',
  cond:()=>(S.stories||0)>=3,fx:{storyAcc:40,storyPay:100}},
 nightlib:{t:'B',n:'Ночная библиотека',b:'библиофил',d:'Чтение перед сном 6 ч вместо 3 и без минуса к делу. Вдохновение −1 в день.',ev:'Сторож делает вид, что не видит свет.',why:'взял в библиотеке 15 книг',
  cond:()=>(PC().libN||0)>=15,fx:{inspW:-7}},
 conveyor:{t:'A',n:'Конвейер',b:'графоман',d:'Новая книга начинается с 2 готовыми карточками (Банальные). Критики −5.',ev:'Точку ставишь и сразу пишешь «Глава первая».',why:'3 книги за один год',
  cond:()=>{const L=lastN(3);return L.length===3&&L[2].w-L[0].w<=52},on:{onBookStart:x=>{let n=0;for(const c of x.B.cards){if(n>=2)break;if(!c.done){c.tier=1;c.done=true;c.prog=1;c.dil=dilV();const {sh}=potential(c);const T=SK.reduce((a,k)=>a+sh[k],0);for(const k of SK)c.pts[k]=cap(1)*.8*sh[k]/T;n++}}log('Конвейер: две карточки уже готовы.')},onBookEval:x=>{x.lit-=5}}},
 second:{t:'A',n:'Второе дыхание',b:'база',d:'Раз в год при вдохновении ниже 10: сразу до предела.',ev:'Дно оказалось трамплином.',why:'дважды вышел из хандры, не дойдя до выгорания',
  cond:()=>(PC().handOut||0)>=2,wk:()=>{if(S.insp<10&&S.w-(PC().secW||-999)>=52){PC().secW=S.w;S.insp=inspCap();log('<b>Второе дыхание:</b> вдохновение до предела.',1)}}},
 protege:{t:'A',n:'Протеже критика',b:'перфекционист',d:'Критики +15. Книга ниже 60 у критиков: перк уходит и −25 известности.',ev:'Он поставил на тебя. Не подведи.',why:'3 книги подряд с критиками 70+',
  cond:()=>{const L=lastN(3);return L.length===3&&L.every(h=>h.lit>=70)},on:{onBookEval:x=>{x.lit+=15},onRelease:x=>{if(x.ms.lit<60){S.perks=S.perks.filter(p=>p.id!=='protege');S.fame=Math.max(0,S.fame-25);log('Критик, который ставил на тебя, отвернулся: перк «Протеже критика» ушёл, −25 известности.',1)}}}},
 // ---------- v50: перки из событий и «охоты» (условие = поступки + событие, без чистого рандома) ----------
 tongue:{t:'B',n:'Злой язык',b:'богема',d:'Карточки Диалогов набирают вдвое больше очков. Издатели −30%, каждая третья рецензия разгромная.',ev:'Твои реплики цитируют. Тебя самого не любят.',why:'поругался в баре с критиком после разгромной рецензии',
  cond:()=>!!PC().barFight,fx:{acc:-30},on:{onCardMod:x=>{if(x.card.skill==='dia')x.pm+=100}}},
 public:{t:'B',n:'Публичная персона',b:'светский лев',d:'Известность растёт вдвое быстрее. Критики −12 к каждой книге.',ev:'Твоё лицо в газете чаще, чем твои книги в магазине.',why:'газета взяла интервью (известность 30 и 2 книги)',
  cond:()=>S.fame>=30&&S.books.length>=2,fx:{fameK:100},on:{onBookEval:x=>{x.lit-=12}}},
 hangover:{t:'B',n:'Похмельный гений',b:'богема',d:'Неделя после похмелья: скорость ×2,5 и шанс тира +15%. Похмелье: 10% слечь на неделю.',ev:'Голова раскалывается, но фразы идут ровно.',why:'3 похмелья',
  cond:()=>(PC().hang||0)>=3,on:{onCardMod:x=>{if(S.w-(PC().hangW??-99)<=1){x.spd+=150;x.tier+=15}}}},
 klepto:{t:'B',n:'Клептоман сюжетов',b:'графоман',d:'Каждая впервые прочитанная книга даёт случайную карточку автора. 15% за выход книги — скандал: −30 известности.',ev:'Хорошие писатели заимствуют. Ты — тащишь.',why:'тебя обвинили в заимствовании, и ты понял, что это работает',
  cond:()=>!!PC().plag,on:{onRelease:x=>{if(Math.random()<.15){S.fame=Math.max(0,S.fame-30);log(`Скандал: в «${esc(x.ms.title)}» нашли чужие страницы. −30 известности.`,1)}}}},
 voice:{t:'A',n:'Голос поколения',b:'конъюнктурщик',d:'Пока тебе меньше 35: читатели +20, известность растёт в 1,5 раза быстрее. В 35 перк уходит, −20 известности.',ev:'Ты пишешь про них, и они это знают.',why:'в 20–30 лет студенты читают твою книгу вслух в кафе (книга с читателями 60+)',
  cond:()=>age()<30&&S.books.some(b=>b.read>=60),fx:{fameK:()=>age()<35?50:0},on:{onBookEval:x=>{if(age()<35)x.read+=20}},wk:()=>{if(age()>=35){S.perks=S.perks.filter(p=>p.id!=='voice');S.fame=Math.max(0,S.fame-20);log('Тебе 35. «Голос поколения» перешёл к кому-то помоложе: −20 известности.',1)}}},
 agent:{t:'A',n:'Литагент',b:'конъюнктурщик',d:'Аванс ×1,6, роялти +5%. Агент забирает 15% всех доходов от книг.',ev:'Мистер Грин курит сигары и ни разу не читал твоих книг.',why:'после 2 книг с критиками 60+ позвонил агент',
  cond:()=>S.books.filter(b=>b.lit>=60).length>=2,fx:{adv:60,roy:5}},
 pseudo:{t:'A',n:'Псевдоним',b:'конъюнктурщик',d:'Слабые книги (критики ниже 50) выходят под псевдонимом: провал не трогает твою известность, но и её бонус к продажам не работает.',ev:'Под чужим именем пишется смелее.',why:'издатель предложил «не портить имя» после трёх отказов по одной рукописи',
  cond:()=>S.mss.some(m=>m.rej.length>=3)},
 pulse:{t:'A',n:'Рука на пульсе',b:'конъюнктурщик',d:'Волна спроса видна на полгода вперёд (вкладка «Рынок»).',ev:'Ты знаешь, что будут читать весной, раньше издателей.',why:'год в газете или рекламе и 3 книги в волне спроса',
  cond:()=>(PC().pressW||0)>=52&&(PC().waveN||0)>=3},
 translator:{t:'A',n:'Переводчик',b:'светский лев',d:'Каждая книга с критиками 60+ выходит и за границей: старт продаж +60%.',ev:'Твою фразу перевели так, что она стала лучше.',why:'иностранец купил твою книгу в лавке (книга с критиками 70+)',
  cond:()=>S.books.some(b=>b.lit>=70),on:{onRelease:x=>{if(x.ms.lit>=60)x.ms.sale.start*=1.6}}},
 archive:{t:'A',n:'Пропуск в архив',b:'жанровик',d:'Детектив и Драма: все карточки акта II +1 тир.',ev:'Пыльные папки, и в каждой чужая тайна.',why:'2 года работы в библиотеке (Архива в игре пока нет)',
  cond:()=>(PC().libJobW||0)>=104,on:{onCardDone:x=>{const B=S.book;if(B&&(B.g==='Детектив'||B.g==='Драма')&&curAct(x.card)===2)x.d++}}},
 underground:{t:'A',n:'Подпольный человек',b:'богема',d:'Драма и Хоррор: шанс тира +40%. Читатели −10, вдохновение не растёт выше 50.',ev:'Ты болен, зол и пишешь лучше всех.',why:'3 книги Достоевского, чердак и 4 недели с вдохновением ниже 20',
  cond:()=>['prestup','idiot','karamaz'].every(id=>(S.readDone||{})[id]>0)&&S.house===0&&(PC().low20||0)>=4,on:{onCardMod:x=>{if(S.book&&(S.book.g==='Драма'||S.book.g==='Хоррор'))x.tier+=40},onBookEval:x=>{x.read-=10}}},
 gogol:{t:'A',n:'Наследство Гоголя',b:'перфекционист',d:'Сожжение рукописи: полный опыт разбора, +15 известности, пепел ×2.',ev:'Второй том никто не видел. Все уверены, что он был великим.',why:'прочитал все 3 книги Гоголя и сжёг рукопись',
  cond:()=>['revizor','dushi','shinel'].every(id=>(S.readDone||{})[id]>0)&&(S.ash||0)>=1},
 mentor:{t:'A',n:'Ученик мастера',b:'база',d:'Опыт коронного навыка ×2.',ev:'Он говорит мало, но каждое слово — правка.',why:'трижды угостил старого писателя в баре',
  cond:()=>(PC().mentor||0)>=3,fx:{xp_crown:100}},
 muse:{t:'A',n:'Роман с музой',b:'богема',d:'Год: предел вдохновения ×3, скорость +50%. Потом вдохновение рухнет, 8 недель хандры, а следующая Драма получит +2 тира.',ev:'Она приходила в четыре утра и уходила с рукописью.',why:'вдохновение 300+ в своём доме',
  cond:()=>inspShow()>=300&&S.house===2,fx:{inspCap:200},on:{onCardMod:x=>{x.spd+=50}},
  wk:()=>{const c=PC();if(c.museW==null)c.museW=S.w;if(S.w-c.museW>=52){S.perks=S.perks.filter(p=>p.id!=='muse');S.insp=Math.max(0,S.insp-150);S.lowW=6;c.museDrama=1;log('<b>Муза ушла.</b> Вдохновение рухнуло, хандра. Зато следующая драма будет особенной.',1)}}},
 lion:{t:'S',n:'Светский лев',b:'светский лев',d:'Известность растёт вдвое быстрее, издатели +30%. −20 ч письма в неделю.',why:'10 приёмов и салонов',
  cond:()=>(PC().salon||0)>=10,fx:{fameK:100,acc:30,wrH:-20}},
 nanny:{t:'S',n:'Нянька',b:'нянька',d:'Книга с героем серии: читатели +5 за каждую книгу серии (до +30). Книга без него: −20.',why:'один герой в 4 книгах',
  cond:()=>{const c={};for(const h of H())if(h.hero)c[h.hero]=(c[h.hero]||0)+1;return Object.values(c).some(n=>n>=4)},extra:()=>{const c={};for(const h of H())if(h.hero)c[h.hero]=(c[h.hero]||0)+1;const hero=Object.keys(c).sort((a,b)=>c[b]-c[a])[0];return {hero,src:'герой серии: '+hero}},
  on:{onBookEval:x=>{const p=perkGet('nanny');const hn=heroName(x.B);if(hn===p.hero){const n=H().filter(h=>h.hero===p.hero).length;x.read+=Math.min(30,5*n)}else x.read-=20}}},
 // ---------- S: неотказываемые, за устойчивый стиль ----------
 perf:{t:'S',n:'Перфекционист',b:'перфекционист',d:'Шанс поднять тир +40%, карточек ниже Обычной не бывает. Скорость −50%.',why:'три книги подряд с усердием 80+',
  cond:()=>{const L=lastN(3);return L.length===3&&L.every(h=>h.dil>=80)},on:{onCardMod:x=>{x.tier+=40;x.spd-=50}}},
 graf:{t:'S',n:'Графоман',b:'графоман',d:'Скорость ×2. Критики −15 и потолок карточек −20%.',why:'пять книг с усердием 35 и ниже',
  cond:()=>H().filter(h=>h.dil<=35).length>=5,on:{onCardMod:x=>{x.spd+=100;x.cap-=20},onBookEval:x=>{x.lit-=15}}},
 mono:{t:'S',n:'Певец одного жанра',b:'жанровик',d:'Свой жанр: читатели +30, критики +10. Чужой жанр: оценки вдвое ниже.',why:'пять книг подряд в одном жанре',
  cond:()=>{const L=lastN(5);return !perkGet('multi')&&L.length===5&&L.every(h=>h.g===L[0].g)},extra:()=>({g:lastG(),src:'пять книг подряд: '+lastG().toLowerCase()}),
  on:{onBookEval:x=>{const p=perkGet('mono');if(x.B.g===p.g){x.read+=30;x.lit+=10}else x.mul*=.5}}},
 hack:{t:'S',n:'Подёнщик',b:'подёнщик',d:'Заказы пишутся вдвое быстрее и платят ×1,5. Книги: критики −15.',why:'25 сданных заказов',
  cond:()=>(S.ordN||0)>=25,fx:{ordSpd:100,ordPay:50},on:{onBookEval:x=>{x.lit-=15}}},
 worm:{t:'S',n:'Книжный червь',b:'библиофил',d:'Опыт от чтения ×2, читаешь в 1,5 раза быстрее. Письмо −25% скорость.',why:'30 прочитанных книг',
  cond:()=>readN()>=30,fx:{readXP:100,readSpd:50},on:{onCardMod:x=>{x.spd-=25}}},
 hermit:{t:'S',n:'Затворник',b:'затворник',d:'+30 ч письма в неделю. Опыт Персонажей и Диалогов −60%, известность тает по 2 в месяц.',why:'52 недели без работы',
  cond:()=>(PC().noJobW||0)>=52,fx:{wrH:30,xp_char:-60,xp_dia:-60},wk:()=>{S.fame=Math.max(0,S.fame-.5)}},
 student:{t:'S',n:'Вечный студент',b:'библиофил',d:'Опыт всех навыков +50%. Доход от книг −40% (слишком академично).',why:'6 лет учёбы',
  cond:()=>(PC().studyW||0)>=312,fx:{xp:50}},
 burner:{t:'S',n:'Сжигатель',b:'перфекционист',d:'Пепел даёт +5% шанса тира за рукопись (до +50%). 15% за книгу, что сожжёшь её сам в порыве.',why:'сжёг 5 рукописей',
  cond:()=>(S.ash||0)>=5},
 trendy:{t:'S',n:'Конъюнктурщик',b:'конъюнктурщик',d:'Книги в волне спроса продаются ×2. Критики −20, премии закрыты.',why:'5 книг подряд вышли на пике рынка',
  cond:()=>(PC().waveRun||0)>=5,on:{onBookEval:x=>{x.lit-=20},onRelease:x=>{if(inWave(x.ms.g))x.ms.sale.start*=2}}},
 boheme:{t:'S',n:'Богема',b:'богема',d:'Предел вдохновения ×2. Траты +15 кр в неделю, 5% в неделю запой (неделя пропала). Отлипнет после 20 недель подряд с вдохновением ниже 10 000.',why:'20 недель подряд с вдохновением от 10 000',
  cond:()=>(PC().hiW||0)>=20&&!(S.w-(PC().bohOff??-999)<104),off:()=>(PC().bohLo||0)>=20,offTxt:'20 недель без высокого вдохновения: богемная жизнь кончилась',fx:{inspCap:100,cost:15},wk:()=>{if(!(S.sick>0)&&Math.random()<.05){S.sick=1;hangover();log('Запой. Неделя пропала.',1)}}},
 proud:{t:'S',n:'Бедный, но гордый',b:'богема',d:'Пока денег меньше 100 кр: шанс тира +30%, заказы не берёшь. Издатели −30%. Отлипнет, если съедешь с чердака или возьмёшь подработку.',why:'3 года на чердаке или в ночлежке без подработок',
  cond:()=>(PC().poorW||0)>=156,off:()=>!(PC().poorW>0),offTxt:'съехал с чердака или взял подработку: гордость поутихла',fx:{acc:-30},on:{onCardMod:x=>{if(S.money<100*em())x.tier+=30}}},
 multi:{t:'S',n:'Многостаночник',b:'конъюнктурщик',d:'Смена жанра без штрафов, «Певец одного жанра» не прилипнет никогда.',why:'книги во всех 6 жанрах',
  cond:()=>new Set(H().map(h=>h.g)).size>=6},
 debtor:{t:'S',n:'Должник',b:'подёнщик',d:'В долгу скорость ×1,8. 40% каждого аванса забирает кредитор, навсегда.',why:'26 недель в долгу',
  cond:()=>(PC().debtT||0)>=26,on:{onCardMod:x=>{if(S.money<0)x.spd+=80}}},
 burnt:{t:'S',n:'Выгоревший',b:'база',d:'Хандра наступает только после 20 недель без вдохновения. Предел вдохновения −35%.',why:'дважды дошёл до выгорания',
  cond:()=>(PC().burnouts||0)>=2,fx:{inspCap:-35}},
 star:{t:'S',n:'Звезда',b:'светский лев',d:'Старт продаж ×2,5. Книга ниже 50 у критиков: −25 известности.',why:'известность 100',
  cond:()=>S.fame>=100,on:{onRelease:x=>{x.ms.sale.start*=2.5;if(x.ms.lit<50){S.fame=Math.max(0,S.fame-25);log('Звезду освистали: −25 известности.',1)}}}},
 oldmaster:{t:'S',n:'Старый мастер',b:'лейтгейм',d:'Шанс тира +35%. Опыт навыков больше не растёт. Скорость −40%.',why:'60 лет и 20 изданных книг',
  cond:()=>age()>=60&&S.books.length>=20,fx:{xp:-100},on:{onCardMod:x=>{x.tier+=35;x.spd-=40}}}};
// v49 (таблица PV, строки 41–77): перки прочитанных книг. D +25% / C +40% скорости карточек навыка (потолка 20% больше нет) и своё правило.
const nCards=(B,f)=>(B.cards||[]).filter(f).length;
const isLast=c=>{const B=S.book;return !!B&&B.cards.indexOf(c)===B.cards.length-1};
const BKP={
 onegin:{t:'C',d:'Каждая карточка Стиля Редкой и выше: критики +4, без потолка. При Стиле ниже 5 перк молчит.',on:{onBookEval:x=>{if(skI('sty')>=5)x.lit+=4*nCards(x.B,c=>c.skill==='sty'&&c.tier>=4)}}},
 kapdoch:{t:'D',d:'Раз в год заказчик сам приносит заказ с оплатой ×2.',wk:()=>{if(S.w%52===26&&S.board&&S.board.length){const o=Object.assign({},pick(S.board));o.id=++S.uid;o.pay=o.pay.map(v=>v*2);o.n+=' (свой заказчик, ×2)';S.board.push(o);log('Береги честь смолоду: старый заказчик принёс заказ с двойной оплатой.',1)}}},
 geroy:{t:'C',d:'Драма: критики +12, но читатели −8 (герой «скучный»).',on:{onBookEval:x=>{if(x.B.g==='Драма'){x.lit+=12;x.read-=8}}}},
 gore:{t:'D',d:'При выходе книги 20% шанс, что фраза «ушла в народ»: +8 известности.',on:{onRelease:x=>{if(Math.random()<.2){S.fame+=8;log('Фраза из книги ушла в народ: +8 известности.',1)}}}},
 revizor:{t:'D',d:'Финальная карточка книги, если она Диалогов: гарантированно +1 тир.',on:{onCardDone:x=>{if(isLast(x.card)&&x.card.skill==='dia')x.d++}}},
 dushi:{t:'C',d:'Читатели +8. Книга пишется на 25% дольше, зато продажи +15%.',on:{onBookEval:x=>{x.read+=8},onCardMod:x=>{x.spd-=20},onRelease:x=>{x.ms.sale.start*=1.15}}},
 shinel:{t:'D',d:'Пока денег меньше 30 кр: карточки ещё +50% скорости и шанс тира +10%.',on:{onCardMod:x=>{if(S.money<30*em()){x.spd+=50;x.tier+=10}}}},
 otcy:{t:'D',d:'Смена жанра: критики +8. Тот же жанр: критики −8.',on:{onBookEval:x=>{const g=prevG(x.B);if(!g)return;x.lit+=g!==x.B.g?8:-8}}},
 oblomov:{t:'C',d:'Отдых даёт вдвое больше вдохновения. Поиск работы вдвое дольше, «Стараться» недоступно.',fx:{restIns:100}},
 prestup:{t:'C',d:'Вдохновение ниже 40: шанс тира +25%. Выше 150: −15%.',on:{onCardMod:x=>{if(S.insp<40)x.tier+=25;else if(inspShow()>150)x.tier-=15}}},
 idiot:{t:'C',d:'Книга с критиками 70+ почти не тает в хвосте продаж, как классика.'},
 karamaz:{t:'C',d:'Первая карточка Диалогов в акте II всегда на 2 тира выше.',on:{onCardDone:x=>{const B=S.book;if(B&&!B.karam&&x.card.skill==='dia'&&curAct(x.card)===2){B.karam=1;x.d+=2}}}},
 voina:{t:'C',d:'Книги от 12 карточек: шов от усердия не считается, шанс тира +20%.',on:{onCardMod:x=>{if(S.book&&S.book.cards.length>=12)x.tier+=20}}},
 anna:{t:'C',d:'Драма: читатели +15. Любовный роман: критики +8.',on:{onBookEval:x=>{if(x.B.g==='Драма')x.read+=15;if(x.B.g==='Любовный роман')x.lit+=8}}},
 lesk:{t:'D',d:'При Стиле до 3 безграмотность не штраф, а бонус: читатели +10 («народный сказ»).',on:{onBookEval:x=>{if(skI('sty')<=3)x.read+=10}}},
 gorod:{t:'C',d:'Каждая разгромная рецензия (ниже 40) +5 известности. Критики −8.',on:{onBookEval:x=>{x.lit-=8}}},
 chekhov:{t:'C',d:'Рассказ пишется за 8 ч вместо 20, принимают на 20% чаще.',fx:{storyAcc:20}},
 sad:{t:'C',d:'Есть карточки одного навыка в актах I и III: критики +12 и финал +1 тир.',on:{onBookEval:x=>{if(gunOk(x.B))x.lit+=12},onCardDone:x=>{if(isLast(x.card)&&gunOk(S.book))x.d++}}},
 belaya:{t:'C',d:'Каждый год без переезда: предел вдохновения +10% (до +50%). Переезд всё сбрасывает.',fx:{inspCap:()=>Math.min(50,10*Math.floor((S.w-(PC().houseW||0))/52))}},
 dowell:{t:'D',d:'Фантастика: карточки вдвое быстрее.',on:{onCardMod:x=>{if(S.book&&S.book.g==='Фантастика')x.spd+=100}}},
 stulya:{t:'C',d:'Аванс +40%, но 10% шанс, что издатель «передумал» и забирает первую часть назад.',fx:{adv:40}},
 luzhin:{t:'C',d:'Видишь скрытые теги всех карточек автора (жанр и акт) сразу.',wk:()=>{for(const id of S.acards||[]){const k=S.acKnown[id]=S.acKnown[id]||{g:{}};k.act=1;const c=AC.cards.find(x=>x.id===id);if(c)for(const g of GL)k.g[g]=!c.genres.length||c.genres.includes(g)?1:0}}},
 donn:{t:'C',d:'Третья и дальше книга подряд в одном жанре: читатели +15 за каждую (до +45).',on:{onBookEval:x=>{let n=0;for(const h of H().slice().reverse()){if(h.g!==x.B.g)break;n++}if(n>=2)x.read+=Math.min(45,15*(n-1))}}},
 alle:{t:'C',d:'Любовный роман: критики +15, шанс тира +10%.',on:{onBookEval:x=>{if(x.B.g==='Любовный роман')x.lit+=15},onCardMod:x=>{if(S.book&&S.book.g==='Любовный роман')x.tier+=10}}},
 zhivago:{t:'C',d:'Сборник рассказов продаётся ×1,2 (вместо ×0,7).'},
 andromeda:{t:'C',d:'Фантастика: читатели +12.',on:{onBookEval:x=>{if(x.B.g==='Фантастика')x.read+=12}}},
 ivan:{t:'C',d:'Книга, написанная за 6 недель и быстрее: критики +15.',on:{onBookEval:x=>{if(x.B.started!=null&&S.w-x.B.started<=6)x.lit+=15}}},
 master:{t:'C',d:'Раз в 5 лет можно вернуть сожжённую рукопись, пепел остаётся.'},
 piknik:{t:'C',d:'Плохие случайности вдвое реже (болезни), хорошие вдвое чаще (письма от родни, случайные карточки).',fx:{luck:1}},
 hamlet:{t:'C',d:'Торг с издателем без риска, что он отзовёт предложение (редактуры пока нет).'},
 monte:{t:'C',d:'После отказа следующую рукопись тот же издатель берёт гарантированно, аванс ×1,5.'},
 poe:{t:'C',d:'Хоррор: карточки вдвое быстрее, шанс тира +10%.',on:{onCardMod:x=>{if(S.book&&S.book.g==='Хоррор'){x.spd+=100;x.tier+=10}}}},
 holmes:{t:'C',d:'Детектив: критики +12.',on:{onBookEval:x=>{if(x.B.g==='Детектив')x.lit+=12}}},
 hemingway:{t:'C',d:'Короткие книги (до 15 карточек): критики +15.',on:{onBookEval:x=>{if(x.B.cards.length<=15)x.lit+=15}}},
 christie:{t:'C',d:'Детектив: читатели +15.',on:{onBookEval:x=>{if(x.B.g==='Детектив')x.read+=15}}},
 hobbit:{t:'C',d:'Фэнтези: читатели +12.',on:{onBookEval:x=>{if(x.B.g==='Фэнтези')x.read+=12}}},
 bradbury:{t:'C',d:'Сожжение рукописи даёт втрое больше вдохновения и двойной пепел.'}};
const gunOk=B=>{if(!B)return false;const n=B.cards.length,a=Math.round(n/3);const s1=new Set(B.cards.slice(0,a).map(c=>c.skill));return B.cards.slice(n-a).some(c=>s1.has(c.skill))};
const bkOn=id=>perkOn('bk_'+id);
for(const id in BKP)for(const hn in BKP[id].on||{})hook(hn,x=>{if(bkOn(id))BKP[id].on[hn](x)});
const perkDef=id=>PERKS[id]||(id&&id.startsWith('bk_')?BKP[id.slice(3)]:null);
// число перков из прочитанных книг по навыку
const heroName=B=>(B&&B.hero||'').split(',')[0];
function hangover(){const c=PC();c.hang=(c.hang||0)+1;c.hangW=S.w+1;if(perkOn('hangover')&&!(S.sick>1)&&Math.random()<.1){S.sick=(S.sick||0)+1;log('Похмелье оказалось тяжелее обычного.',1)}}
const fameK=()=>1+pfx('fameK')/100;
const readByK=k=>BOOKS.filter(b=>(S.readDone||{})[b.id]>0&&b.k===k).length;
// жанр прошлой книги (для оценки текущей: hist уже без неё)
const prevG=B=>lastG();
// сумма эффекта по ключу у активных перков
function pfx(key,arg){let v=0;const add=P=>{if(!P||!P.fx||P.fx[key]==null)return;const f=P.fx[key];v+=typeof f==='function'?f(arg):f};
 for(const p of S.perks||[])if(p.on)add(perkDef(p.id));
 add(HOUSE[S.house]);for(const id of S.cab||[])add(CAB.find(c=>c.id===id));
 for(const sl in S.eq||{})add(ITEMS.find(i=>i.id===S.eq[sl]));for(const id of S.staff||[])add(STAFF.find(x=>x.id===id));if(S.veh)add(VEH.find(x=>x.id===S.veh));return v+treeFx(key,arg)}
// доход от книг: «Вечный студент» −40%, «Должник» забирает 40% аванса
const bookInc=(x,adv)=>x*(perkOn('student')?.6:1)*(adv&&perkOn('debtor')?.6:1)*(perkOn('agent')?.85:1)*((S.staff||[]).includes('n_agent')?.85:1)*(lateOn('l_film')?1.5:1);
hook('onBookEval',x=>{x.lit+=eduLit()});
const perkGet=id=>(S.perks||[]).find(p=>p.id===id);
const perkOn=id=>{const p=perkGet(id);return !!(p&&p.on)};
for(const id in PERKS)for(const hn in PERKS[id].on)hook(hn,x=>{if(perkOn(id))PERKS[id].on[hn](x)});
const readN=()=>Object.keys(S.readDone||{}).filter(k=>!k.endsWith('_p')&&S.readDone[k]>0).length;
// «Большая голова»: слоты активных перков растут с числом прочитанных книг (S слотов не занимают)
const HEAD=[[0,'обычная голова',1],[3,'лоб мыслителя',2],[8,'голова заметно раздалась',3],[15,'голова-тыква',4],[30,'шляпу шьют на заказ',5],[60,'голова не пролезает в дверь',6]];
const headSt=()=>{let h=HEAD[0];for(const x of HEAD)if(readN()>=x[0])h=x;return h};
const perkSlots=()=>headSt()[2]+(S.house===11?1:0)+(eqOn('a_ms')?1:0);
const perkUsed=()=>(S.perks||[]).filter(p=>p.on&&p.t!=='S').length;
const perkTxt=p=>p.k?`Карточки ${SKN[p.k]} пишутся на ${p.v}% быстрее.${BKP[p.id.slice(3)]?' '+BKP[p.id.slice(3)].d:''}`:PERKS[p.id]?PERKS[p.id].d:'';
const PDECL=104;
const perkDeclined=id=>S.pdecl&&S.pdecl[id]!=null&&S.w-S.pdecl[id]<PDECL;
function offerPerk(p,src){S.pq=S.pq||[];if(perkGet(p.id)||perkDeclined(p.id)||S.pq.some(x=>x.id===p.id)||S.mail.some(m=>m.kind==='perk'&&m.p.id===p.id))return;
 S.pq.push(Object.assign({src},p));perkMail()}
function perkMail(){if(!S.pq||!S.pq.length||S.mail.some(m=>m.kind==='perk'))return;const p=S.pq.shift();
 if(perkGet(p.id)||perkDeclined(p.id))return perkMail();
 mail({kind:'perk',act:1,p,text:`Перк ${p.t} «${p.n}» (${p.src}): ${perkTxt(p)} Принять или отказаться?${S.pq.length?` В очереди ещё ${S.pq.length}.`:''}`})}
function bookPerk(b){const t=(BKP[b.id]||{}).t||(b.p.v<=6?'D':'C');return {id:'bk_'+b.id,n:b.p.n,k:b.p.k,v:t==='D'?25:40,t}}
function bindS(id,extra){if(perkGet(id))return;const P=PERKS[id];S.perks.push(Object.assign({id,n:P.n,t:'S',on:true,lock:1,src:P.why},extra||{}));
 log(`<b>К тебе прилип перк S «${esc(P.n)}»</b> (${P.why}): ${esc(P.d)}`,1);mail({kind:'info',act:1,text:`Перк S «${P.n}» привязался сам (${P.why}). От него не отказаться.`})}
function checkStyle(){if(!S.perks)return;
 for(const id in PERKS){const P=PERKS[id];if(!P.cond||perkGet(id))continue;let ok=false;try{ok=P.cond()}catch(e){ok=false}if(!ok)continue;
  if(P.t==='S')bindS(id,P.extra?P.extra():null);else offerPerk({id,n:P.n,t:P.t},P.why)}}
// недельные счётчики и эффекты перков
const BOH_TH=10000; // v63 (PV): «Богема» — лейтгейм, шкала вдохновения до 99 999
function perkWeek(){const c=PC();
 if(S.job.on){c.jobW=(c.jobW||0)+1;c.noJobW=0}else c.noJobW=(c.noJobW||0)+1;
 if((S.house===0||S.house===3)&&!S.job.side)c.poorW=(c.poorW||0)+1;else c.poorW=0;
 if(S.money<0)c.debtT=(c.debtT||0)+1;
 if(inspShow()>=BOH_TH){c.hiW=(c.hiW||0)+1;c.bohLo=0}else{c.hiW=0;c.bohLo=(c.bohLo||0)+1}
 if(S.edu&&S.edu.cur&&!S.edu.cur.paused)c.studyW=(c.studyW||0)+1;
 if(S.eq&&S.eq['Кружка']==='mug3')c.coffeeW=(c.coffeeW||0)+1;else c.coffeeW=0;
 if(S.book&&S.job.on&&jobH()>=45)S.book.tramW=(S.book.tramW||0)+1;
 if(S.job.on&&(S.job.p==='rep'||S.job.p==='adv'))c.pressW=(c.pressW||0)+1;
 if(S.job.on&&S.job.p==='lib')c.libJobW=(c.libJobW||0)+1;
 if(S.insp<20)c.low20=(c.low20||0)+1;else c.low20=0;
 if(age()>=30&&S.shelfB.length&&(c.mentor||0)<3&&!S.mail.some(m=>m.kind==='mentor')&&Math.random()<.01)mail({kind:'mentor',act:1,text:'В лавке старый писатель листал твою книгу и проворчал: «Неплохо. Но вот тут...» Предложить ему выпить в баре?'});
 if(S.house!==PC().house){PC().house=S.house;PC().houseW=S.w}
 for(const p of S.perks){const P=p.on&&perkDef(p.id);if(P&&P.wk)P.wk()}
 // v61: S-перки с условием off отлипают, когда стиль игры сменился
 for(const p of S.perks.slice()){const P=perkDef(p.id);if(p.t!=='S'||!P||!P.off)continue;let o=false;try{o=P.off()}catch(e){}if(!o)continue;S.perks=S.perks.filter(x=>x!==p);if(p.id==='boheme'){c.hiW=0;c.bohOff=S.w}log(`<b>Отлип перк S «${esc(P.n)}»</b>: ${P.offTxt}.`,1);mail({kind:'info',text:`Перк S «${P.n}» отлип: ${P.offTxt}.`})}
 checkStyle();perkMail()}
hook('onBookStart',x=>{if(PC().museDrama&&x.B.g==='Драма'){x.B.museD=1;PC().museDrama=0}});
hook('onCardDone',x=>{if(S.book&&S.book.museD)x.d+=2});
// тир карточки после завершения: сдвиги от перков, пол «Перфекциониста»
// v53: итог сдвигов тира — после всех хуков onCardDone (иначе хуки предметов, зарегистрированные позже, терялись); x.min — пол тира
function cardDoneFinal(x){const c=x.card;const c0=c.tier;c.tier=cl(c.tier+(x.d||0),0,8);if(perkOn('perf'))c.tier=Math.max(2,c.tier);if(x.min)c.tier=Math.max(c.tier,Math.min(8,x.min));
 if(c.tier<c0){const k=cap(c.tier)/Math.max(1,ptsSum(c));if(k<1)for(const s of SK)c.pts[s]*=k}
 if(c.tier!==c0)log(`Перки: карточка «${esc(c.name)}» ${c.tier>c0?'поднялась':'опустилась'} до ${RAR[c.tier][0].toLowerCase()}.`);
 const C=PC();if(S.insp<40)C.lowCards=(C.lowCards||0)+1;else C.lowCards=0;
 if(c.dil<=35){if(!c.dropped)C.draftOk=(C.draftOk||0)+1;else C.draftOk=0}else C.draftOk=0;
 checkStyle()}
