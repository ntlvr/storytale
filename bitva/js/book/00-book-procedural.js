/* ---------- Книга: процедурный текст по итогам боя ----------
   Без LLM. Структура языконезависима: бой -> список «битов» (ключи), язык -> шаблоны и словарь форм.
   Синтаксис шаблонов (одинаков для ru и en):
     #rule#            подставить случайный вариант правила (рекурсивно). Сначала ищется «жанр.rule», потом «rule».
     {h} {v} {m} {t}   герой, главный противник, текущий противник, цель карты (именительный)
     {h.g} {h.d} ...   падеж/форма из словаря: ru n g d a i, en n pos
     {m?a|b|c|d}       согласование по роду/числу сущности: м | ж | ср | мн (en: ед | мн, можно 2 варианта)
     {@key}            готовая строка из контекста (реплики персонажа, текст события)
*/
const BOOK_LANG = (() => { try { return new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ru"; } catch(e){ return "ru"; } })();

// Словарь форм. ru: «им|род|дат|вин|твор|род(m,f,n,pl)». en: «name|possessive|gender».
const BOOK_NOUNS = {
  ru:{
    "Эдвин":"Эдвин|Эдвина|Эдвину|Эдвина|Эдвином|m", "Томас":"Томас|Томаса|Томасу|Томаса|Томасом|m", "Оскар":"Оскар|Оскара|Оскару|Оскара|Оскаром|m", "Нора":"Нора|Норы|Норе|Нору|Норой|f", "Гленн":"Гленн|Гленна|Гленну|Гленна|Гленном|m", "drama-self":"сам герой|самого героя|самому герою|самого героя|самим героем|m", "drama-past":"прошлое|прошлого|прошлому|прошлое|прошлым|n", "Мара":"Мара|Мары|Маре|Мару|Марой|f",
    "Корд":"Корд|Корда|Корду|Корда|Кордом|m", "Ирма":"Ирма|Ирмы|Ирме|Ирму|Ирмой|f",
    "fantasy-wizard":"Морвен|Морвен|Морвен|Морвен|Морвен|f", "fantasy-darkknight":"Чёрный Ульрих|Чёрного Ульриха|Чёрному Ульриху|Чёрного Ульриха|Чёрным Ульрихом|m",
    "fantasy-orc":"Гроннак|Гроннака|Гроннаку|Гроннака|Гроннаком|m",
    "detective-widow":"вдова Эленор Блэк|вдовы Эленор Блэк|вдове Эленор Блэк|вдову Эленор Блэк|вдовой Эленор Блэк|f",
    "detective-banker":"банкир Хольт|банкира Хольта|банкиру Хольту|банкира Хольта|банкиром Хольтом|m",
    "detective-professor":"профессор Кесслер|профессора Кесслера|профессору Кесслеру|профессора Кесслера|профессором Кесслером|m",
    "adventure-baron":"барон фон Кесслер|барона фон Кесслера|барону фон Кесслеру|барона фон Кесслера|бароном фон Кесслером|m",
    "adventure-captain":"капитан Ульрих|капитана Ульриха|капитану Ульриху|капитана Ульриха|капитаном Ульрихом|m",
    "adventure-curse":"проклятие храма|проклятия храма|проклятию храма|проклятие храма|проклятием храма|n",
    "romance-heiress":"Эленор|Эленор|Эленор|Эленор|Эленор|f", "romance-singer":"Изабель|Изабель|Изабель|Изабель|Изабель|f",
    "romance-doctor":"Адриан|Адриана|Адриану|Адриана|Адрианом|m",
    "horror-shadow":"Тень|Тени|Тени|Тень|Тенью|f", "horror-cultist":"Морвен|Морвена|Морвену|Морвена|Морвеном|m",
    "horror-voice":"голос в стенах|голоса в стенах|голосу в стенах|голос в стенах|голосом в стенах|m",
    "drama-society":"общество|общества|обществу|общество|обществом|n", "drama-time":"время|времени|времени|время|временем|n",
    "drama-father":"отец|отца|отцу|отца|отцом|m",
    "fantasy-guard":"страж моста|стража моста|стражу моста|стража моста|стражем моста|m", "fantasy-mob":"гоблины|гоблинов|гоблинам|гоблинов|гоблинами|pl",
    "fantasy-lt":"тролль-палач|тролля-палача|троллю-палачу|тролля-палача|троллем-палачом|m",
    "detective-guard":"вышибала клуба|вышибалы клуба|вышибале клуба|вышибалу клуба|вышибалой клуба|m", "detective-mob":"портовые громилы|портовых громил|портовым громилам|портовых громил|портовыми громилами|pl",
    "detective-lt":"наёмный стрелок|наёмного стрелка|наёмному стрелку|наёмного стрелка|наёмным стрелком|m",
    "adventure-guard":"каменный идол|каменного идола|каменному идолу|каменного идола|каменным идолом|m", "adventure-mob":"стая ягуаров|стаи ягуаров|стае ягуаров|стаю ягуаров|стаей ягуаров|f",
    "adventure-lt":"главарь наёмников|главаря наёмников|главарю наёмников|главаря наёмников|главарём наёмников|m",
    "romance-guard":"строгая тётушка|строгой тётушки|строгой тётушке|строгую тётушку|строгой тётушкой|f", "romance-mob":"сплетницы|сплетниц|сплетницам|сплетниц|сплетницами|pl",
    "romance-lt":"соперник|соперника|сопернику|соперника|соперником|m",
    "horror-guard":"кладбищенский сторож|кладбищенского сторожа|кладбищенскому сторожу|кладбищенского сторожа|кладбищенским сторожем|m", "horror-mob":"мертвецы|мертвецов|мертвецам|мертвецов|мертвецами|pl",
    "horror-lt":"одержимый|одержимого|одержимому|одержимого|одержимым|m",
    "drama-guard":"беда|беды|беде|беду|бедой|f", "drama-mob":"беда|беды|беде|беду|бедой|f",
    "drama-lt":"беда|беды|беде|беду|бедой|f",
  },
  en:{
    "Эдвин":"Edwin|Edwin's|m", "Томас":"Thomas|Thomas's|m", "Мара":"Mara|Mara's|f", "Корд":"Cord|Cord's|m", "Ирма":"Irma|Irma's|f",
    "fantasy-wizard":"Morven|Morven's|m", "fantasy-darkknight":"Ulrich the Black|Ulrich the Black's|m", "fantasy-orc":"Gronnak|Gronnak's|m",
    "detective-widow":"the widow Eleanor Black|the widow's|f", "detective-banker":"the banker Holt|Holt's|m", "detective-professor":"Professor Kessler|Kessler's|m",
    "adventure-baron":"Baron von Kessler|the Baron's|m", "adventure-captain":"Captain Ulrich|the Captain's|m", "adventure-curse":"the temple curse|the curse's|n",
    "romance-heiress":"Eleanor|Eleanor's|f", "romance-singer":"Isabel|Isabel's|f", "romance-doctor":"Adrian|Adrian's|m",
    "horror-shadow":"the Shadow|the Shadow's|n", "horror-cultist":"Morven|Morven's|m", "horror-voice":"the voice in the walls|the voice's|n",
    "drama-society":"the town|the town's|n", "drama-time":"time|time's|n", "drama-father":"Father|Father's|m",
    "fantasy-guard":"the bridge guard|the guard's|m", "fantasy-mob":"the goblins|the goblins'|pl", "fantasy-lt":"the troll executioner|the troll's|m",
    "detective-guard":"the club bouncer|the bouncer's|m", "detective-mob":"the dock thugs|the thugs'|pl", "detective-lt":"the hired gunman|the gunman's|m",
    "adventure-guard":"the stone idol|the idol's|n", "adventure-mob":"the jaguars|the jaguars'|pl", "adventure-lt":"the mercenary chief|the chief's|m",
    "romance-guard":"the strict aunt|the aunt's|f", "romance-mob":"the gossips|the gossips'|pl", "romance-lt":"the rival|the rival's|m",
    "horror-guard":"the gravekeeper|the gravekeeper's|m", "horror-mob":"the dead|the dead's|pl", "horror-lt":"the possessed man|his|m",
    "drama-guard":"the official|the official's|m", "drama-mob":"the creditors|the creditors'|pl", "drama-lt":"the bailiff|the bailiff's|m",
  }
};
const BOOK_CASES = {ru:["n","g","d","a","i"], en:["n","pos"]};
const BOOK_GI = {m:0, f:1, n:2, pl:3};

// Шаблоны. Ключи одинаковы в обоих языках, переводчик переводит только значения.
const BOOK_RULES = {
ru:{
  ui:{book:"Книга", act:["Акт I. Завязка","Акт II. Испытания","Акт III. Развязка"], cut:"На этом рукопись обрывается."},
  "time":["Прошло несколько дней.","Наступило утро.","Время шло.","Ночь выдалась бессонной.","Неделя пролетела незаметно."],
  "fantasy.time":["Дорога вела дальше.","Наступил рассвет.","Шли дни, менялись земли."],
  "detective.time":["Дождь не прекращался.","Прошла ещё одна бессонная ночь.","Утро пахло мокрым асфальтом."],
  "adventure.time":["Экспедиция шла дальше.","Джунгли смыкались за спиной.","К вечеру хлынул ливень."],
  "romance.time":["Прошла неделя.","Лето шло к концу.","Вечера становились длиннее."],
  "horror.time":["Ночью дом снова скрипел.","Часы в холле остановились.","Темнело всё раньше."],
  "drama.time":["Смена сменяла смену.","Прошёл ещё месяц.","К городу подступала зима."],

  "minion.start":["Впереди новая преграда: {m}.","На пути {m?встаёт|встаёт|встаёт|встают} {m}."],
  "detective.minion.start":["Следующий в списке: {m}.","Разговор придётся начать с другого: {m}."],
  "romance.minion.start":["Но между ними {m?встаёт|встаёт|встаёт|встают} {m}.","Всё портит {m}."],
  "horror.minion.start":["Из темноты {m?выходит|выходит|выходит|выходят} {m}.","В коридоре {h} {h?слышит|слышит|слышит|слышат} шаги. Это {m}."],
  "minion.easy":["{h} справляется почти играючи.","Это даже не схватка, а разминка."],
  "minion.mid":["Приходится повозиться.","Схватка выходит упрямой и долгой."],
  "minion.hard":["Ещё немного, и всё кончилось бы прямо здесь.","{h} выходит из этой передряги едва {h?живым|живой|живым|живыми}."],
  "detective.minion.easy":["Хватает пары вопросов.","{h} даже не достаёт блокнот."],
  "detective.minion.mid":["Разговор идёт по кругу, но {h} не отступает.","Каждый ответ приходится вытягивать клещами."],
  "detective.minion.hard":["К концу разговора у {h.g} дрожат руки.","Ещё немного, и {h} {h?сорвался|сорвалась|сорвалось|сорвались} бы на крик."],
  "romance.minion.easy":["{h} отвечает улыбкой, и этого хватает.","Всё решает одна удачная шутка."],
  "romance.minion.mid":["Приходится объясняться долго и неловко.","Вечер испорчен, но не безнадёжно."],
  "romance.minion.hard":["{h} уходит домой с горящими щеками и разбитой гордостью.","Это унижение {h} запомнит надолго."],
  "horror.minion.easy":["{h} не даёт страху взять верх.","Свет фонаря, и всё кончено."],
  "horror.minion.mid":["Ночь тянется бесконечно.","{h} не помнит, как дожил до рассвета."],
  "horror.minion.hard":["Рассудок {h.g} трещит по швам.","Утром {h} не узнаёт себя в зеркале."],
  "drama.minion.easy":["{h} справляется и с этим.","Хоть что-то в этой жизни даётся легко."],
  "drama.minion.mid":["Приходится стиснуть зубы.","Ещё один день выигран, но какой ценой."],
  "drama.minion.hard":["Надежда {h.g} тает на глазах.","Вечером {h} долго сидит в темноте, не включая свет."],

  "minion.down":["{m} больше не {m?стоит|стоит|стоит|стоят} на пути.","С этим покончено.","{h} справляется, хоть и не без труда.","Одной преградой меньше."],
  "minion.flee":["{m} {m?отступает|отступает|отступает|отступают}, но ещё {m?вернётся|вернётся|вернётся|вернутся}.","Победы нет, но путь открыт.","Схватка заканчивается ничем.","Никто не уступает, но {h} проходит дальше."],
  "fantasy.minion.down":["Клинок {h.g} решает дело.","{m} {m?остаётся|остаётся|остаётся|остаются} лежать в пыли."], "fantasy.minion.flee":["{m} {m?уходит|уходит|уходит|уходят} в туман, огрызаясь."],
  "adventure.minion.down":["Путь свободен, можно идти дальше.","{m} больше не помеха."], "adventure.minion.flee":["{m} {m?скрывается|скрывается|скрывается|скрываются} в зарослях."],
  "drama.minion.down":["{h} выдерживает и это.","Маленькая победа. Но победа."], "drama.minion.flee":["{m} {m?уходит|уходит|уходит|уходят}, оставив счёт на столе.","Ничего не решено, только отсрочено."],
  "detective.minion.down":["{m} {m?ломается|ломается|ломается|ломаются} и {m?выкладывает|выкладывает|выкладывает|выкладывают} всё.","Показания ложатся в папку с делом."],
  "detective.minion.flee":["{m} {m?уходит|уходит|уходит|уходят} от ответа. Пока.","Ответа нет, но {h} запоминает каждую заминку."],
  "romance.minion.down":["{m} больше не {m?стоит|стоит|стоит|стоят} между ними.","Путь к сердцу свободен. Почти."],
  "romance.minion.flee":["{m} {m?отступает|отступает|отступает|отступают}, но последнее слово ещё не сказано."],
  "horror.minion.down":["{m} {m?затихает|затихает|затихает|затихают}. В доме слишком тихо.","Тьма отступает. Ненадолго."],
  "horror.minion.flee":["{m} {m?растворяется|растворяется|растворяется|растворяются} во тьме коридора."],

  "meet.start":["Впервые {h} видит противника вблизи: {v}.","И тут на сцену {v?выходит|выходит|выходит|выходят} {v}."],
  "detective.meet.start":["Первый допрос. {v} {v?отвечает|отвечает|отвечает|отвечают} вежливо и не {v?говорит|говорит|говорит|говорят} ничего."],
  "romance.meet.start":["Первая встреча. {v} даже не {v?смотрит|смотрит|смотрит|смотрят} в сторону {h.g}. Почти."],
  "horror.meet.start":["Впервые {h} чувствует: {v} рядом.","Свечи гаснут разом. Так {v?даёт|даёт|даёт|дают} о себе знать {v}."],
  "drama.meet.start":["{v} впервые {v?показывает|показывает|показывает|показывают} свою силу."],
  "meet.hold":["Они расходятся, но оба знают: это не последняя встреча.","{v} {v?уходит|уходит|уходит|уходят}, бросив: «Ещё увидимся»."],
  "romance.meet.hold":["{v?Он уходит|Она уходит|Оно уходит|Они уходят}, не обернувшись. {h?Он|Она} смотрит {v?ему|ей|ему|им} вслед дольше, чем следовало бы."],

  "boss.start":["Наконец {h} и {v} лицом к лицу."],
  "fantasy.boss.start":["Тронный зал. {h} обнажает оружие.","Последняя битва начинается без слов."],
  "detective.boss.start":["Последний допрос. {h} кладёт на стол все улики.","Комната для допросов. Лампа, два стула и правда, которую больше нельзя прятать."],
  "adventure.boss.start":["В сокровищнице {h} и {v} сходятся лицом к лицу.","Храм рушится, и бежать уже некуда."],
  "romance.boss.start":["Последний разговор. Всё, что копилось, наконец сказано вслух."],
  "horror.boss.start":["В самом сердце дома {h} встречает того, кто здесь живёт.","Подвал. Свеча. И {v}."],
  "drama.boss.start":["Всё решается здесь и сейчас.","Отступать больше некуда."],
  "boss.easy":["{v} не {v?успевает|успевает|успевает|успевают} даже понять, что происходит.","Всё кончается быстрее, чем ожидал читатель."],
  "boss.mid":["Это долгий и честный бой.","Ни один не уступает без борьбы."],
  "boss.hard":["Это было на грани. Ещё одна ошибка, и всё кончилось бы иначе.","Силы на исходе у обоих."],
  "detective.boss.hard":["Алиби трещит, но и нервы {h.g} на исходе."],
  "romance.boss.hard":["Оба говорят то, чего уже нельзя забрать обратно."],

  "crit":["{h} в ударе.","Удача на стороне {h.g}."],
  "detective.crit":["Каждый вопрос {h.g} бьёт точно в цель."],
  "romance.crit":["Каждое слово {h.g} попадает в сердце."],
  "detective.vcrit":["{v} {v?держится|держится|держится|держатся} так уверенно, что {h} начинает сомневаться в себе."],
  "romance.vcrit":["{v} не {v?щадит|щадит|щадит|щадят} {h?его|её} гордости.","Одна холодная фраза, и {h} теряет почву под ногами."],
  "horror.vcrit":["Холод пробирает {h.a} до костей."],
  "drama.vcrit":["Удар за ударом, и все они попадают в цель."],
  "vcrit":["{v} бьёт без жалости.","{v} не {v?оставляет|оставляет|оставляет|оставляют} шанса."],
  "low":["{h} держится из последних сил."],

  "card.fate":["Беда приходит, откуда не ждали. Больше всех достаётся {t.d}.","Судьба бьёт по самому больному: {t} {t?теряет|теряет|теряет|теряют} опору."],
  "card.flash":["{t} вдруг {t?вспоминает|вспоминает|вспоминает|вспоминают}, ради чего всё началось.","Старое воспоминание придаёт {t.d} сил."],
  "card.rage":["{t} больше не {t?сдерживается|сдерживается|сдерживается|сдерживаются}.","Ярость захлёстывает {t.a}."],
  "card.doubt":["В душе {t.g} поселяется сомнение.","{t} впервые {t?колеблется|колеблется|колеблется|колеблются}."],
  "card.monologue":["{t} {t?пускается|пускается|пускается|пускаются} в долгую речь, и момент упущен."],
  "card.betrayal":["Кто-то из своих предаёт {t.a}.","Самый близкий союзник {t.g} оказывается предателем."],
  "card.piano":["Невероятное везение спасает {t.a}.","Как по заказу, спасение приходит в последний миг."],
  "card.mistake":["{t} {t?совершает|совершает|совершает|совершают} роковую ошибку.","Одна неверная мысль, и {t} {t?подставляется|подставляется|подставляется|подставляются} под удар."],
  "card.twist":["И тут всё переворачивается.","Никто не ожидал такого поворота."],

  "end.win":["{@vlose} {@hwin}"], "end.lose":["{@hlose} {@vwin}"], "end.both":["Они падают вместе. {@hlose}"],
  "end.open":["Последняя страница. Оба на ногах, и ничего не решено."],
  "epi.epic":["Об этом ещё долго будут рассказывать. Мало кто знает, как близко всё было к концу."],
  "epi.saga":["Путь был тяжёлым, но {h} {h?прошёл|прошла|прошло|прошли} его до конца."],
  "epi.solid":["Жизнь возвращается в привычное русло."],
  "epi.cardboard":["Всё закончилось слишком легко. Даже подозрительно легко."],
  "epi.pyrrhic":["Победителей не осталось. Осталась только история."],
  "epi.tragedy":["{h} не {h?дожил|дожила|дожило|дожили} до рассвета. Но то, что {h?он начал|она начала|начато|они начали}, кто-нибудь закончит."],
  "epi.drama":["{h} {h?проиграл|проиграла|проиграло|проиграли}, но мир уже не будет прежним."],
  "epi.rout":["Об этой истории предпочтут забыть."],
  "epi.open":["Чем всё кончится, решит следующая книга."],
  "epi.cut":["На этом рукопись обрывается."],
},
en:{
  ui:{book:"The Book", act:["Act I. Setup","Act II. Trials","Act III. Resolution"], cut:"Here the manuscript breaks off."},
  "time":["A few days passed.","Morning came.","Time went on.","It was a sleepless night."],
  "detective.time":["The rain never stopped.","Another sleepless night went by."],
  "horror.time":["At night the house creaked again.","The hall clock stopped."],
  "minion.start":["A new obstacle stood in the way: {m}."],
  "minion.easy":["{h} handled it almost playfully."], "minion.mid":["It took real effort."], "minion.hard":["A little more, and it would all have ended right there."],
  "minion.down":["{m} {m?is|are} no longer in the way."], "minion.flee":["{m} {m?retreats|retreat}, but will be back."],
  "meet.start":["For the first time {h} saw the enemy up close: {v}."], "meet.hold":["They parted, both knowing it was not their last meeting."],
  "boss.start":["At last {h} and {v} stood face to face."],
  "boss.easy":["{v} barely understood what happened."], "boss.mid":["It was a long, honest fight."], "boss.hard":["It came down to the wire."],
  "crit":["{h} was on fire."], "vcrit":["{v} showed no mercy."], "low":["{h} held on by a thread."],
  "card.fate":["Fate struck {t} out of nowhere."], "card.flash":["{t} suddenly remembered what it was all for."], "card.rage":["{t} stopped holding back."],
  "card.doubt":["Doubt crept into {t.pos} mind."], "card.monologue":["{t} launched into a long speech, and the moment was lost."],
  "card.betrayal":["Someone close betrayed {t}."], "card.piano":["Sheer luck saved {t}."], "card.mistake":["{t} made a fatal mistake."], "card.twist":["And then everything turned upside down."],
  "end.win":["{v} fell. {h} had won."], "end.lose":["{h} fell. {v} had won."], "end.both":["They fell together."], "end.open":["The last page. Both still standing, nothing settled."],
  "epi.epic":["People would tell this story for years."], "epi.saga":["The road was hard, but {h} walked it to the end."], "epi.solid":["Life went back to normal."],
  "epi.cardboard":["It was all too easy. Suspiciously easy."], "epi.pyrrhic":["No winners were left. Only the story."], "epi.tragedy":["{h} did not live to see the dawn."],
  "epi.drama":["{h} lost, but the world would never be the same."], "epi.rout":["A story best forgotten."], "epi.open":["The next book will decide how it ends."], "epi.cut":["Here the manuscript breaks off."],
}};

function bookEntity(lang, key, fallback){
  const raw = (BOOK_NOUNS[lang] || {})[key];
  if (!raw) return {f:{n:fallback, g:fallback, d:fallback, a:fallback, i:fallback, pos:fallback}, gen:"m"};
  const p = raw.split("|"), cases = BOOK_CASES[lang], f = {};
  cases.forEach((c, i) => f[c] = p[i]); return {f, gen:p[p.length - 1]};
}
function bookExpander(lang, genre, ctx, rng){
  const R = BOOK_RULES[lang];
  const pickR = k => { const list = R[genre + "." + k] || R[k]; return list ? list[Math.floor(rng()*list.length)] : ""; };
  const ex = (s, d = 0) => s
    .replace(/#([\w.]+)#/g, (_, k) => d > 6 ? "" : ex(pickR(k), d + 1))
    .replace(/\{@(\w+)\}/g, (_, k) => ctx.raw[k] || "")
    .replace(/\{(\w)\?([^}]*)\}/g, (_, e, opts) => { const o = opts.split("|"), en = ctx.ent[e]; if (!en) return o[0]; const gi = BOOK_GI[en.gen] || 0; return o.length === 2 && lang === "en" ? o[gi === 3 ? 1 : 0] : o[Math.min(gi, o.length - 1)]; })
    .replace(/\{(\w)(?:\.(\w+))?\}/g, (_, e, c) => { const en = ctx.ent[e]; return en ? (en.f[c || "n"] || en.f.n) : ""; });
  const capS = s => s.replace(/(^\u2063?|[.!?…]»?\u2063?\s+\u2063?)([a-zа-яё«])/g, (m, a, b) => a + b.toUpperCase()).replace(/^(\u2063?«?)([a-zа-яё])/, (m, a, b) => a + b.toUpperCase());
  return k => capS(ex("#" + k + "#").trim());
}

// Факты боя собираются из тех же событий, что и лог (работает и для «Дописать»).
function bookStart(f){ const seed = ui.bookSeedNext != null ? ui.bookSeedNext : Math.floor(Math.random()*1e9); ui.book = {stages:[], hp:f.hero.maxHp, max:f.hero.maxHp, cur:null, seed, plan:bookPlan(f.setup.genre, seed)}; if (SIM_ON(f.setup.genre)){ const M = {reckless:"temper", stubborn:"pride", greed:"distrust", naive:"past"}; if (M[ui.book.plan.flaw]) ui.book.plan.flaw = M[ui.book.plan.flaw]; } }
function bookEvent(e){
  const B = ui.book, f = ui.f; if (!B) return;
  const st = B.cur, hpMove = (who, dv) => { if (who === f.hero){ B.hp = Math.max(0, B.hp + dv); if (st) st.hmin = Math.min(st.hmin, B.hp); } };
  const seeFoe = x => { if (st && x && x !== f.hero && !st.foe){ st.foe = x; st.type = x.boss ? (STAGES[st.si].boss ? "boss" : "meet") : "minion"; } };
  switch (e.t){
    case "stage": B.cur = {si:e.si, act:STAGES[e.si].act, text:e.text, hkey:e.hkey, h0:B.hp, hmin:B.hp, cards:[], crit:0, vcrit:0}; B.stages.push(B.cur); break;
    case "redraft": if (st) st.dropped = true; break;
    case "skip": if (st) st.cut = true; break;
    case "hit": seeFoe(e.a); seeFoe(e.d); hpMove(e.d, -e.dmg); if (st && e.crit){ if (e.a === f.hero) st.crit++; else st.vcrit++; } break;
    case "raw": case "dot": seeFoe(e.who); hpMove(e.who, -e.dmg); break;
    case "heal": hpMove(e.who, e.amt); break;
    case "card": if (st && !["cut","redraft"].includes(e.id)) st.cards.push({id:e.id, who:e.who}); break;
    case "twist": if (st) st.cards.push({id:"twist"}); break;
    case "foeDown": seeFoe(e.who); if (st && !e.who.boss) st.res = "down"; break;
    case "flee": seeFoe(e.who); if (st) st.res = e.who.boss ? "hold" : "flee"; break;
    case "compJoin": if (st) (st.ex = st.ex || []).push({k:"join", c:e.c}); break;
    case "compDie": if (st) (st.ex = st.ex || []).push({k:"die", c:e.c}); break;
    case "compSave": if (st) (st.ex = st.ex || []).push({k:"save", c:e.c}); break;
  }
}
