/* ---------- Книга 2.0: план -> отбор -> текст ----------
   1) План до боя: каркас (frame), желание, слабость, ставки, мотив-предмет.
   2) После боя из фактов выбираются 3–5 ключевых моментов, тихие этапы сжимаются в связки.
   3) Память истории (кто введён, кто погиб, был ли герой на грани) выбирает связки «поэтому / но».
   4) Финал возвращает мотив и слабость (ружьё Чехова). Всё в настоящем времени, один голос.
   Шаблоны: #rule# (с подстановкой $F = слабость, $R = каркас), {x.form}, {x?м|ж|ср|мн}, {@raw}.
   Сущности: h герой, v противник, c попутчик, m миньон, o мотив. Местоимения: {h.p} он, {h.pg} его, {h.pd} ему, {h.pa} его, {h.pi} им, {h.po} (о) нём. */
const BOOK_FRAMES = {
  fantasy:["revenge","home","redemption","fall"], detective:["investigation","revenge","redemption","fall"],
  adventure:["home","revenge","redemption","fall"], romance:["love","love","redemption","fall"],
  horror:["investigation","home","redemption","fall"], drama:["redemption","fall","home","revenge"],
};
const BOOK_FLAWS = {
  fantasy:["pride","distrust","temper","past"], detective:["distrust","past","temper","lonely"], adventure:["pride","temper","distrust","past"],
  romance:["pride","fear","distrust","past"], horror:["fear","distrust","past","lonely"], drama:["pride","temper","fear","lonely"],
};
const BOOK_PRON = {
  ru:{m:{p:"он",pg:"его",pd:"ему",pa:"его",pi:"им",po:"нём",pni:"ним",png:"него"}, f:{p:"она",pg:"её",pd:"ей",pa:"её",pi:"ей",po:"ней",pni:"ней",png:"неё"}, n:{p:"оно",pg:"его",pd:"ему",pa:"его",pi:"им",po:"нём",pni:"ним",png:"него"}, pl:{p:"они",pg:"их",pd:"им",pa:"их",pi:"ими",po:"них",pni:"ними",png:"них"}},
  en:{m:{p:"he",pa:"him",pg:"his"}, f:{p:"she",pa:"her",pg:"her"}, n:{p:"it",pa:"it",pg:"its"}, pl:{p:"they",pa:"them",pg:"their"}},
};
// мотивы: формы как в словаре имён
const BOOK_MOTIFS = {
  ru:{
    fantasy:["медальон матери|медальона матери|медальону матери|медальон матери|медальоном матери|m","сломанный меч отца|сломанного меча отца|сломанному мечу отца|сломанный меч отца|сломанным мечом отца|m","старая карта королевства|старой карты королевства|старой карте королевства|старую карту королевства|старой картой королевства|f"],
    detective:["старые карманные часы|старых карманных часов|старым карманным часам|старые карманные часы|старыми карманными часами|pl","фотография без подписи|фотографии без подписи|фотографии без подписи|фотографию без подписи|фотографией без подписи|f","билет к морю|билета к морю|билету к морю|билет к морю|билетом к морю|m"],
    adventure:["компас деда|компаса деда|компасу деда|компас деда|компасом деда|m","карта с пятном крови|карты с пятном крови|карте с пятном крови|карту с пятном крови|картой с пятном крови|f","золотая монета|золотой монеты|золотой монете|золотую монету|золотой монетой|f"],
    romance:["засушенная сирень|засушенной сирени|засушенной сирени|засушенную сирень|засушенной сиренью|f","недописанное письмо|недописанного письма|недописанному письму|недописанное письмо|недописанным письмом|n","кольцо матери|кольца матери|кольцу матери|кольцо матери|кольцом матери|n"],
    horror:["дневник прошлого жильца|дневника прошлого жильца|дневнику прошлого жильца|дневник прошлого жильца|дневником прошлого жильца|m","ключ без замка|ключа без замка|ключу без замка|ключ без замка|ключом без замка|m","детский рисунок|детского рисунка|детскому рисунку|детский рисунок|детским рисунком|m"],
    drama:["часы отца|часов отца|часам отца|часы отца|часами отца|pl","письмо из дома|письма из дома|письму из дома|письмо из дома|письмом из дома|n","старая семейная фотография|старой семейной фотографии|старой семейной фотографии|старую семейную фотографию|старой семейной фотографией|f"],
  },
  en:{ any:["an old pocket watch|the watch's|n","a faded photograph|the photograph's|n","an unfinished letter|the letter's|n"] },
};
Object.assign(BOOK_RULES.ru, {
  // ---- желание по каркасу (жанр уточняет) ----
  "want.revenge":["отомстить за тех, кого уже не вернуть","свести старые счёты"],
  "want.home":["вернуться домой живым","вернуться туда, где ждут"],
  "want.redemption":["искупить старую ошибку","доказать, что {h.p} больше не тот, кем был{h?|а}"],
  "want.fall":["получить всё и сразу","наконец стать кем-то"],
  "want.investigation":["докопаться до правды","узнать, что на самом деле случилось"],
  "want.love":["чтобы {v} хоть раз посмотрел{v?|а} на {h.a} иначе","услышать от {v.g} одно-единственное «да»"],
  "fantasy.want.revenge":["отомстить за сожжённую деревню","свести счёты с тем, кто убил учителя"],
  "fantasy.want.home":["вернуться в родную долину до зимы"], "fantasy.want.fall":["получить корону, которую никто не предлагал"],
  "detective.want.fall":["стать начальником отдела любой ценой"], "romance.want.fall":["войти в высший свет через выгодный брак"], "romance.want.redemption":["вернуть доверие той, кого когда-то обидел{h?|а}"],
  "horror.want.fall":["разбогатеть на проклятом наследстве"], "horror.want.redemption":["искупить то, что случилось с сестрой в детстве"],
  "adventure.want.redemption":["вернуть доброе имя после провальной экспедиции"], "fantasy.want.redemption":["искупить бегство с поля боя"],
  "detective.want.investigation":["закрыть это дело до пенсии","узнать, кто убил судовладельца Блэка"],
  "detective.want.revenge":["найти того, кто подставил напарника"], "detective.want.redemption":["искупить дело, которое {h.p} когда-то провалил{h?|а}"],
  "adventure.want.home":["найти храм и вернуться, пока не кончились деньги"], "adventure.want.revenge":["найти того, кто бросил экспедицию отца в джунглях"],
  "adventure.want.fall":["найти сокровище первым, любой ценой"],
  "horror.want.investigation":["узнать, что случилось с прошлым жильцом"], "horror.want.home":["дожить до утра в собственном доме"],
  "drama.want.redemption":["вернуть уважение семьи"], "drama.want.fall":["вырваться из нищеты любой ценой"], "drama.want.home":["сохранить дом, в котором вырос{h?|ла}"],
  "drama.want.revenge":["заставить фабрику заплатить за смерть мастера"],
  // ---- слабость ----
  "flaw.distrust":["никому не доверяет","привык{h?|ла} рассчитывать только на себя"],
  "flaw.pride":["слишком горд{h?|а}, чтобы просить о помощи","не умеет проигрывать"],
  "flaw.temper":["сначала бьёт, потом думает","вспыхивает от одного слова"],
  "flaw.past":["живёт прошлым","не может забыть одну старую ошибку"],
  "flaw.fear":["трусит и сам{h?|а} это знает","с детства боится темноты"],
  "flaw.lonely":["давно ни с кем не говорит по душам","привык{h?|ла} к одиночеству"],
  "flaw.distrust.test":["одному не выстоять","придётся кому-то поверить"], "flaw.pride.test":["гордость тут не поможет","придётся попросить о помощи"],
  "flaw.temper.test":["злость ведёт прямо в ловушку","ярость только мешает"], "flaw.past.test":["прошлое тянет на дно","пора отпустить то, что было"],
  "flaw.fear.test":["страх сильнее, чем казалось","бежать больше некуда"], "flaw.lonely.test":["одиночество тоже может убить","без людей не справиться"],
  "flaw.distrust.win":["И впервые за много лет {h.p} доверяет кому-то, кроме себя."], "flaw.distrust.lose":["{h.p} так и не научил{h?ся|ась} доверять. Это и погубило {h.pa}."],
  "flaw.pride.win":["Гордость больше не управляет {h.pi}."], "flaw.pride.lose":["Гордость {h.g} оказалась сильнее {h.pg} сам{h?ого|ой}."],
  "flaw.temper.win":["Впервые {h.p} побеждает не злостью, а холодной головой."], "flaw.temper.lose":["Один вспыльчивый шаг стоил {h.d} всего."],
  "flaw.past.win":["Прошлое наконец отпускает {h.pa}."], "flaw.past.lose":["Прошлое догнало {h.pa} и на этот раз не отпустило."],
  "flaw.fear.win":["Страх никуда не делся. Просто {h.p} научил{h?ся|ась} идти сквозь него."], "flaw.fear.lose":["Страх оказался прав."],
  "flaw.lonely.win":["И впервые за долгое время {h.p} не {h?один|одна}."], "flaw.lonely.lose":["{h} уходит так же, как жил{h?|а}: в одиночестве."],
  // ---- ставки ----
  "stakes":["Если {h} отступит, #stakes.g#."],
  "flawintro":["Беда в том, что {h.p} #flaw.$F#.","Одна проблема: {h.p} #flaw.$F#.","{h.p} из тех, кто #flaw.$F#. Так было всегда.","Только вот {h.p} #flaw.$F#, и это ещё аукнется."],
  "fantasy.stakes.g":["королевство погрузится во тьму","от долины останется пепел"], "detective.stakes.g":["убийца останется на свободе","дело закроют как самоубийство"],
  "adventure.stakes.g":["артефакт попадёт не в те руки","экспедиция не вернётся"], "romance.stakes.g":["{h.p} так и останется {h?один|одна}","другой шанс уже не представится"],
  "horror.stakes.g":["дом заберёт ещё одну душу","следующей ночи может не быть"], "drama.stakes.g":["семья останется на улице","город проглотит ещё одного"],
  "stakes.g":["всё будет потеряно"],
  // ---- начала (12 общих + жанровые) ----
  "open":["{h} хочет только одного: #want.$R#.","Всё, чего хочет {h}, это #want.$R#. Остальное неважно.","У {h.g} одна цель: #want.$R#.",
    "История {h.g} начинается с простого желания: #want.$R#.","{h} никому не говорит, что хочет #want.$R#.","Спросите {h.a}, чего {h.p} хочет, и {h.p} ответит: #want.$R#. И соврёт только наполовину.",
    "{o} — вот и всё, что осталось у {h.g} от прошлой жизни. Это и желание #want.$R#.","Каждое утро {h} смотрит на {o.a} и напоминает себе: #want.$R#.",
    "Когда-то {h} и не думал{h?|а}, что придётся #want.$R#. Теперь думает только об этом.","Никто не верит, что {h.d} удастся #want.$R#. Даже {h?сам|сама} {h}.",
    "Всё начинается с {o.g}. И с желания #want.$R#.","Есть вещи, которые нельзя отложить. Для {h.g} это одна: #want.$R#."],
  "detective.open":["В этом городе всё продаётся, кроме одного: {h} хочет #want.$R#.","Дождь идёт третью неделю, а {h} всё ещё хочет #want.$R#."],
  "romance.open":["{h} давно перестал{h?|а} ждать чудес. И всё-таки втайне хочет одного: #want.$R#."],
  "horror.open":["Говорят, дом на холме никого не отпускает. {h} об этом не знает. {h.p} просто хочет #want.$R#."],
  "fantasy.open":["В песнях о героях не поют про страх. А {h} просто хочет #want.$R#."],
  "drama.open":["Город дождя и фабрик не любит мечтателей. {h} всё равно хочет #want.$R#."],
  "adventure.open":["На картах этого места нет. {h} хочет #want.$R#."],
  // ---- связки между моментами (по «валентности») ----
  "link.bad_good":["И всё же {h} не сдаётся.","Но даже после этого {h} поднимается.","Казалось бы, всё кончено. Но нет."],
  "link.good_bad":["Но удача недолговечна.","Радоваться рано.","А потом всё идёт наперекосяк."],
  "link.bad_bad":["Беда не приходит одна.","Дальше становится только хуже.","И это ещё не самое страшное."],
  "link.good_good":["Похоже, судьба наконец на стороне {h.g}.","Дела налаживаются."],
  "link.neutral":["Тем временем","Вскоре"], "link.dead":["Без {c.g} всё даётся тяжелее.","Место рядом с {h.i} теперь пустое."],
  // ---- сжатие тихих этапов ----
  "bridge":["Несколько дней проходят без событий.","Дни тянутся один за другим.","Какое-то время ничего не происходит."],
  "fantasy.bridge":["Дорога петляет через холмы и болота.","Несколько дней пути проходят в тишине."],
  "detective.bridge":["Следующие недели проходят в пустых допросах.","Дело буксует, дождь не прекращается."],
  "adventure.bridge":["Джунгли смыкаются за спиной, дни сливаются в один.","Экспедиция идёт дальше, теряя припасы."],
  "romance.bridge":["Проходят недели случайных встреч и неслучайных взглядов.","Лето тянется медленно."],
  "horror.bridge":["Ночи становятся длиннее. В доме что-то меняется.","Несколько ночей подряд в доме тихо. Слишком тихо."],
  "drama.bridge":["Смена сменяет смену.","Проходит ещё один серый месяц."],
  // ---- последствия моментов ----
  "cons.meet":["С этого момента всё становится личным.","Так {h} впервые видит {v.a} вблизи."],
  "detective.cons.meet":["С этого момента {h} уверен{h?|а}: это {v}. Осталось доказать."],
  "romance.cons.meet":["С этого вечера {h} думает только о {v.po}."],
  "cons.join":["Так рядом с {h.pni} {c?появляется|появляется|появляется|появляются} {c}.","{c} {c?остаётся|остаётся|остаётся|остаются} рядом. Для {h?того|той}, кто #flaw.$F#, это много.","Теперь их двое: {h} и {c}.","С этого дня {c} всегда где-то рядом."],
  "cons.death":["{c} {c?гибнет|гибнет|гибнет|гибнут}, закрыв {h.a} собой.","В этот день {h} теряет {c.a}."],
  "romance.cons.death":["{c} {c?уходит|уходит|уходит|уходят} из этой истории навсегда."], "horror.cons.death":["Дом забирает {c.a}."],
  "cons.brink":["{h.p} едва держится на ногах и впервые понимает: #flaw.$F.test#.","Ещё немного, и всё кончилось бы здесь. Тогда {h.p} и понимает: #flaw.$F.test#.","В ту ночь {h.p} впервые признаётся себе: #flaw.$F.test#."],
  "cons.save":["Если бы не {c}, на этом всё бы и кончилось.","{c} {c?вытаскивает|вытаскивает|вытаскивает|вытаскивают} {h.a} в последний миг."],
  "cons.hard":["Победа даётся дорогой ценой.","{h} выходит из этой передряги, но чего это стоит."],
  "cons.fight_down":["#minion.down#"], "cons.fight_flee":["#minion.flee#"],
  "echo":["{h.p} снова и снова достаёт {o.a}, будто ищет ответ.","По ночам {h.p} вертит в руках {o.a}.","{o} {o?напоминает|напоминает|напоминает|напоминают} {h.pd}, зачем всё это.","Иногда {h.p} достаёт {o.a} и долго молчит."],
  // ---- финал ----
  "boss.met":["Теперь они снова лицом к лицу, и на этот раз уйти не получится.","Встреча, к которой всё шло с самого начала."],
  "boss.first":["Впервые {h} сходится с {v.i} лицом к лицу.","До этой минуты {h} знал{h?|а} противника только по слухам."],
  "boss.deadc":["Перед глазами всё ещё {c}.","{h} помнит, ради кого {h.p} здесь."],
  "boss.motif":["В последний миг {h.p} сжимает {o.a} и делает шаг вперёд.","{h.p} вспоминает про {o.a}, и это придаёт сил.","{o} в кармане вдруг {o?кажется|кажется|кажется|кажутся} очень тяжёл{o?ым|ой|ым|ыми}."],
  "frame.revenge.win":["Месть свершилась. Легче не стало, но долг уплачен."], "frame.revenge.lose":["Месть так и осталась несвершённой."],
  "horror.frame.home.lose":["Утро для {h.g} так и не наступило."], "horror.frame.home.win":["Утро наступает. {h} встречает его живым."],
  "frame.home.win":["Дорога домой оказалась длиннее, чем казалось. Но {h} дома."], "frame.home.lose":["Дома {h.pa} так и не дождались."],
  "frame.redemption.win":["Старая ошибка больше не висит над {h.i}."], "frame.redemption.lose":["Искупления не случилось. Но {h} хотя бы попытал{h?ся|ась}."],
  "frame.fall.win":["{h} получает всё, о чём мечтал{h?|а}. И почти не узнаёт себя в зеркале."], "frame.fall.lose":["Высоко взлетел{h?|а} {h}. Больно падать."],
  "frame.investigation.win":["Правда выходит наружу, какой бы горькой она ни была."], "frame.investigation.lose":["Правда так и осталась в темноте."],
  "frame.love.win":["Иногда «да» звучит тише, чем ожидаешь. Но {h} его слышит."], "frame.love.lose":["Некоторые письма так и остаются недописанными."],
  "frame.open":["Но что-то в {h.po} изменилось навсегда.","Точка не поставлена, и {h} это знает.","Они ещё встретятся. Оба это понимают."],
  "motif.win":["{o} {o?остаётся|остаётся|остаётся|остаются} у {h.png}. Теперь это просто вещь, а не груз.","{h.p} убирает {o.a} в ящик стола. Больше не нужно.","{o} больше не {o?жжёт|жжёт|жжёт|жгут} руку."],
  "motif.lose":["Потом рядом с местом, где всё кончилось, находят {o.a}.","От {h.g} остаётся только {o}.","{o} так и {o?остаётся|остаётся|остаётся|остаются} лежать там, где всё кончилось."],
  "motif.open":["{o} всё ещё с {h.pni}. На всякий случай.","{h.p} так и носит с собой {o.a}. Мало ли."],
  "last.good":["Так заканчивается эта история.","А город ещё долго будет пересказывать эту историю по-своему.","Конец. Или почти конец.","Иногда хорошие истории заканчиваются хорошо.","И это, пожалуй, главное."],
  "last.bad":["Так заканчивается эта история.","Никто не напишет об этом песен.","Конец, которого никто не хотел.","Иногда истории заканчиваются вот так.","Последняя страница остаётся пустой."],
  "last.open":["Продолжение следует. Наверное.","Последняя точка так и не поставлена.","История ждёт следующей книги."],
  // Подводки между этапами колеса: tr.<этап> (общие и жанровые) и lead.<этап>.<номер события> (под конкретное событие, важнее общих)
  "tr.ordinary":["Но сначала о том, как {h} живёт.","Начнём с самого обычного дня."],
  "tr.call":["Однажды всё меняется.","Так продолжалось бы и дальше, если бы не один день.","А потом приходит день, после которого назад дороги нет."],
  "tr.refusal":["Но решиться не так-то просто.","{h} не спешит с ответом.","Первое желание — сделать вид, что ничего не случилось."],
  "tr.mentor":["Вскоре случается встреча, которая многое меняет.","В такой истории никто не остаётся один надолго."],
  "tr.threshold":["Наконец {h} отправляется в путь.","Первый же шаг за порог даётся нелегко.","Дальше начинаются чужие земли."],
  "tr.trials":["Дорога оказывается длиннее, чем думалось.","Чем дальше, тем меньше всё это похоже на сказку."],
  "tr.approach":["Цель уже близко.","Чем ближе цель, тем тише вокруг."],
  "tr.ordeal":["А потом наступает самое трудное.","Впереди главное испытание."],
  "tr.reward":["После бури наступает затишье.","И всё же испытание не проходит даром."],
  "tr.road":["Пора возвращаться, но враг не дремлет.","Обратный путь лёгким не бывает."],
  "tr.resurrection":["И вот настаёт день, которого все ждали и боялись.","Всё, что было до этого, вело сюда."],
  "fantasy.tr.call":["Но в один осенний день привычная жизнь кончается."], "fantasy.tr.threshold":["Впереди граница Тёмных земель."],
  "fantasy.tr.trials":["Чем дальше от дома, тем гуще лес."], "fantasy.tr.road":["Пора возвращаться к цитадели, но враг не дремлет."],
  "detective.tr.call":["В Портсити опять дождь, и вдруг появляется дело, от которого не отмахнёшься."], "detective.tr.threshold":["Дальше придётся идти туда, куда полиции хода нет."],
  "detective.tr.trials":["Город не любит, когда задают вопросы."], "detective.tr.road":["Чем ближе разгадка, тем опаснее на улицах."], "detective.tr.resurrection":["Все нити сходятся в одной комнате."],
  "adventure.tr.call":["Приключения всегда начинаются с мелочи."], "adventure.tr.threshold":["Цивилизация остаётся за спиной."],
  "adventure.tr.trials":["Джунгли проверяют каждого."], "adventure.tr.road":["Пора уносить ноги."], "adventure.tr.resurrection":["Последний зал храма ждёт."],
  "romance.tr.call":["А потом случается вечер, который всё меняет."], "romance.tr.threshold":["Дальше придётся рискнуть репутацией."],
  "romance.tr.trials":["Общество ничего не прощает."], "romance.tr.road":["Чем ближе признание, тем громче сплетни."], "romance.tr.resurrection":["И вот наступает вечер, когда нужно сказать главное."],
  "horror.tr.call":["Первые недели в доме проходят спокойно. Потом начинается."], "horror.tr.threshold":["Дальше придётся спуститься туда, куда спускаться не стоит."],
  "horror.tr.trials":["Ночи становятся всё длиннее."], "horror.tr.road":["Дом не хочет отпускать."], "horror.tr.resurrection":["Полночь приходит, как бы {h} ни молил{h?|а} об утре."],
  "drama.tr.call":["Но однажды терпение кончается."], "drama.tr.threshold":["Дальше придётся идти против всех."],
  "drama.tr.trials":["Город давит со всех сторон."], "drama.tr.road":["Те, кого задели, не прощают."], "drama.tr.resurrection":["Наступает день, когда молчать больше нельзя."],
  "fantasy.lead.ordinary.1":["Каждое утро у {h.g} начинается с работы."], "fantasy.lead.ordinary.2":["О войне {h} вспоминать не любит."],
  "fantasy.lead.call.0":["Однажды вечером {h} возвращается домой и видит толпу у ворот."], "fantasy.lead.call.1":["Однажды утром с востока тянет гарью."],
  "fantasy.lead.call.2":["Однажды {h} идёт к колодцу за водой. На этот раз там кто-то ждёт."],
  "fantasy.lead.refusal.0":["Все ждут от {h.g} ответа."], "fantasy.lead.refusal.1":["Собраться в дорогу оказывается труднее, чем казалось."],
  "fantasy.lead.mentor.0":["В соседнем селе живёт старик, о котором ходят странные слухи."], "fantasy.lead.mentor.1":["На ветке над дорогой сидит большая чёрная птица и разглядывает {h.a}."],
  "fantasy.lead.mentor.2":["На дороге поднимается пыль: кто-то скачет навстречу."], "fantasy.lead.mentor.3":["Учитель всегда рядом, даже когда {h} этого не замечает."],
  "fantasy.lead.threshold.0":["Дорога упирается в старый мост над чёрной рекой."], "fantasy.lead.threshold.1":["Моста здесь нет, а река широкая и холодная."],
  "fantasy.lead.trials.0":["Лес становится всё гуще, и в нём слишком тихо."], "fantasy.lead.trials.1":["Из чащи доносится стон."],
  "fantasy.lead.approach.0":["Вечером {p} {p?разбивает|разбивает|разбивает|разбивают} лагерь."], "fantasy.lead.approach.1":["В развалинах старой сторожки что-то блестит под камнями."],
  "fantasy.lead.approach.2":["Ночью костёр догорает, и часовой засыпает."],
  "fantasy.lead.ordeal.0":["Наконец за деревьями показываются стены цитадели."], "fantasy.lead.ordeal.1":["Тропа вдоль обрыва узкая и скользкая."],
  "fantasy.lead.reward.0":["В склепе под цитаделью темно и пахнет пылью."], "fantasy.lead.reward.1":["На поляне, залитой лунным светом, звенят тонкие голоса."],
  "fantasy.lead.reward.2":["Пленный слуга злодея готов говорить за глоток воды."],
  "fantasy.lead.road.0":["Обратно {h} идёт другой дорогой, но за спиной уже слышен вой."], "fantasy.lead.road.1":["Силы на исходе, и тут на холме загораются огни."],
  "fantasy.lead.road.2":["Все коридоры цитадели ведут к одной двери."], "fantasy.lead.resurrection.0":["Двери тронного зала открываются сами."],
  "cut.end":["На этом рукопись обрывается. До главного противника {h} так и не дош{h?ёл|ла}."],
  // слабый Стиль: штампы и лишние слова, которые редактор вычеркнул бы
  "cliche":["Это было очень-очень страшно.","Сердце {h.g} билось как бешеное.","Кровь застыла в жилах.","{h} был{h?|а} очень храбр{h?ым|ой}, и все это знали.","Время как будто остановилось.",
    "Это был самый важный момент в жизни {h.g}.","Тишина была такой тихой, что было слышно тишину.","Глаза {h.g} горели огнём решимости.","Всё это было не просто так.","И тут случилось неожиданное.",
    "{h} понял{h?|а}, что теперь всё будет по-другому.","Ветер дул ветрено."],
});
Object.assign(BOOK_RULES.en, {
  "want.revenge":["to settle an old score"], "want.home":["to get home alive"], "want.redemption":["to make up for an old mistake"], "want.fall":["to have it all"],
  "want.investigation":["to find out the truth"], "want.love":["to hear {v} say yes"],
  "flaw.distrust":["trusts no one"], "flaw.pride":["is too proud to ask for help"], "flaw.temper":["strikes first and thinks later"], "flaw.past":["lives in the past"],
  "flaw.fear":["is more afraid than {h.p} admits"], "flaw.lonely":["has been alone too long"],
  "flaw.distrust.test":["no one survives alone"], "flaw.pride.test":["pride won't help here"], "flaw.temper.test":["anger is a trap"], "flaw.past.test":["it is time to let go"],
  "flaw.fear.test":["there is nowhere left to run"], "flaw.lonely.test":["loneliness can kill too"],
  "flaw.distrust.win":["For the first time in years, {h} trusts someone."], "flaw.distrust.lose":["{h} never learned to trust, and it cost everything."],
  "flaw.pride.win":["Pride no longer rules {h}."], "flaw.pride.lose":["Pride proved stronger than {h}."], "flaw.temper.win":["This time {h} wins with a cool head."], "flaw.temper.lose":["One rash step cost {h} everything."],
  "flaw.past.win":["The past finally lets go."], "flaw.past.lose":["The past caught up with {h}."], "flaw.fear.win":["The fear is still there. {h} simply walks through it."], "flaw.fear.lose":["The fear was right."],
  "flaw.lonely.win":["For the first time in a long while, {h} is not alone."], "flaw.lonely.lose":["{h} leaves the way {h.p} lived: alone."],
  "stakes":["If {h} backs down, everything will be lost."],
  "open":["{h} wants only one thing: #want.$R#.","All {h} wants is #want.$R#.","Everything starts with {o}.","{h} #flaw.$F#. But now {h.p} has to #want.$R#."],
  "link.bad_good":["And still {h} does not give up."], "link.good_bad":["But luck never lasts."], "link.bad_bad":["Then it gets worse."], "link.good_good":["Things are looking up."], "link.neutral":["Meanwhile"], "link.dead":["Without {c} everything is harder."],
  "bridge":["A few quiet days pass."],
  "cons.meet":["From that moment on, it is personal."], "cons.join":["And so {c} joins {h}."], "cons.death":["{c} dies shielding {h}."], "cons.brink":["{h} barely stands and understands: #flaw.$F.test#."],
  "cons.save":["Without {c}, it would have ended there."], "cons.hard":["The victory comes at a price."], "cons.fight_down":["{h} handles it."], "cons.fight_flee":["No victory, but the way is open."],
  "echo":["{h} keeps turning {o} over in {h.pg} hands."], "boss.met":["Now they are face to face again."], "boss.first":["{h} sees {v} up close for the first time."], "boss.deadc":["{h} remembers {c}."], "boss.motif":["At the last moment {h} grips {o}."],
  "frame.revenge.win":["Revenge is done."], "frame.revenge.lose":["Revenge was never taken."], "frame.home.win":["{h} is home."], "frame.home.lose":["No one waited at home in vain."],
  "frame.redemption.win":["The old mistake is paid for."], "frame.redemption.lose":["There was no redemption."], "frame.fall.win":["{h} has it all and barely recognizes the face in the mirror."], "frame.fall.lose":["The higher you fly, the harder you fall."],
  "frame.investigation.win":["The truth comes out."], "frame.investigation.lose":["The truth stays in the dark."], "frame.love.win":["{h} hears the yes."], "frame.love.lose":["Some letters stay unfinished."], "frame.open":["Nothing is settled."],
  "motif.win":["{o} is just a thing now."], "motif.lose":["Only {o} is left."], "motif.open":["{o} stays with {h}, just in case."],
  "last.good":["And that is how the story ends."], "last.bad":["No one will sing about this."], "last.open":["To be continued."], "cut.end":["Here the manuscript breaks off."],
  "cliche":["It was very, very scary.","Time seemed to stand still.","Blood froze in the veins.","And then the unexpected happened.","It was the most important moment of all."],
});

function bookPlan(genre, seed){
  const r = mulberry(seed ^ 0x5bd1e995), pk = a => a[Math.floor(r()*a.length)];
  const lang = BOOK_LANG, mot = (BOOK_MOTIFS[lang][genre] || BOOK_MOTIFS[lang].any || BOOK_MOTIFS.ru[genre]);
  // слабость не повторяет три последние книги
  const FL = BOOK_FLAWS[genre].filter(x => !FLAW_MEM.prev.includes(x)), flaw = pk(FL.length ? FL : BOOK_FLAWS[genre]);
  FLAW_MEM.prev = [flaw, ...FLAW_MEM.prev.filter(x => x !== flaw)].slice(0, 3);
  return {frame:pk(BOOK_FRAMES[genre]), flaw, motif:pk(mot)};
}
function bookEnt(lang, key, fallback, rawForms){
  const e = rawForms ? (() => { const p = rawForms.split("|"), f = {}; BOOK_CASES[lang].forEach((c, i) => f[c] = p[i]); return {f, gen:p[p.length - 1]}; })() : bookEntity(lang, key, fallback);
  Object.assign(e.f, BOOK_PRON[lang][e.gen] || BOOK_PRON[lang].m); return e;
}
function bookCtx(f, plan){
  const lang = BOOK_LANG, g = f.setup.genre, hc = HC(), bb = ui.book && ui.book.seed != null ? bookBible(f, plan, ui.book.seed) : null;
  return {dumb:!!(bb && bb.dumb), bwant:bb && !bb.dumb ? bb.want : null, ent:{h:bookEnt(lang, hc.short, f.hero.short), v:bookEnt(lang, g + "-" + f.setup.antag, f.villain.name), o:bookEnt(lang, null, "", plan.motif)}, raw:{}, flaw:plan.flaw, frame:plan.frame,
    // ручные варианты таблицы есть только по-русски; уровень строки выбирает её навык (handSkill)
    tiers:lang !== "ru" ? null : Object.fromEntries(["style","plot","chars","dialog"].map(s => [s, handTier(f.setup.skills[s])]))};
}
const BOOK_RECENT = {pin:{}, last:{}, prev:{}}; // варианты реплик: закреплённые за книгой (pin), в этой книге (last) и в прошлой (prev)
function bookX(lang, genre, ctx, rng){ // расширенный экспандер: $F/$R и местоимения
  const R = BOOK_RULES[lang];
  const pickR = k => { k = k.replace("$F", ctx.flaw).replace("$R", ctx.frame);
    if (ctx.dumb && /^want\./.test(k)) k = "plot.dumb.want"; // слабый Сюжет: картонное желание героя
    else if (ctx.bwant && /^want\./.test(k)) k = "bib.want." + ctx.bwant; // библия: конкретное желание героя
    const hk = HAND[genre + "." + k] ? genre + "." + k : k; let t = ctx.tiers && ctx.tiers[handSkill(hk)]; const list = R[genre + "." + k] || R[k];
    // Стиль как бюджет: высокий уровень у строк Стиля — не больше ctx.hiLeft на абзац, остальные берут средний
    if (t === "high" && handSkill(hk) === "style" && ctx.hiLeft != null){ if (ctx.hiLeft > 0) ctx.hiLeft--; else t = "mid"; }
    let H = t && HAND[hk] && HAND[hk][t];
    // у новых строк (реплики, вставки, ружья) нет генерированного запаса: пустой уровень берёт ближайший заполненный
    if ((!H || !H.length) && !list && t && HAND[hk]){ const n = HAND_NEAR[t].find(x => HAND[hk][x].length); H = n ? HAND[hk][n] : null; }
    if (H && H.length > 1 && /^(\w+\.)?(dlg|chr)\./.test(hk)){ // реплики: в книге без повторов, и не тот вариант, что в прошлой книге
      ctx.dlgU = ctx.dlgU || {}; const lk = hk, used = ctx.dlgU[lk] = ctx.dlgU[lk] || [], all = [...Array(H.length).keys()];
      const sk = ctx.seed != null ? ctx.seed + "|" + lk + "|" + t + "|" + used.length : null; let i = sk ? BOOK_RECENT.pin[sk] : null;
      const RB = BOOK_RECENT; if (!used.length){ const L0 = RB.last[lk]; RB.prev[lk] = L0 && L0.c !== ctx ? L0.s : (RB.prev[lk] || []); RB.last[lk] = {c:ctx, s:[]}; }
      if (i == null || i >= H.length){ const fr = all.filter(j => !used.includes(j)), f2 = fr.filter(j => !RB.prev[lk].includes(j)), pool = f2.length ? f2 : fr.length ? fr : all;
        i = pool[Math.floor(rng() * pool.length)]; if (sk) RB.pin[sk] = i; }
      used.push(i); RB.last[lk].s.push(i); return handMark(H[i]); }
    if (H && H.length && (!list || rng() < 0.7)) return handMark(H[Math.floor(rng() * H.length)]); // ручной вариант автора таблицы
    return list ? list[Math.floor(rng()*list.length)] : ""; };
  const ex = (s, d = 0) => s
    .replace(/#([\w.$@]+)#/g, (_, k) => d > 6 ? "" : /@v$/.test(k) ? ex(pickR(k.slice(0, -2)).replace(/\{h([?.])/g, "{v$1"), d + 1) : ex(pickR(k), d + 1))
    .replace(/\{@(\w+)\}/g, (_, k) => ctx.raw[k] || "")
    .replace(/\{(\w)\?([^}]*)\}/g, (_, e, opts) => { const o = opts.split("|"), en = ctx.ent[e]; if (!en) return o[0]; const gi = BOOK_GI[en.gen] || 0; return o.length === 2 && lang === "en" ? o[gi === 3 ? 1 : 0] : o[Math.min(gi, o.length - 1)]; })
    .replace(/\{(\w)(?:\.(\w+))?\}/g, (_, e, c) => { const en = ctx.ent[e]; return en ? (en.f[c || "n"] ?? en.f.n) : ""; });
  const capS = s => s.replace(/(^\u2063?|[.!?…]»?\u2063?\s+\u2063?)([a-zа-яё«])/g, (m, a, b) => a + b.toUpperCase()).replace(/^(\u2063?«?)([a-zа-яё])/, (m, a, b) => a + b.toUpperCase());
  const used = new Set();
  const X = k => { let t = ""; for (let i = 0; i < 5; i++){ t = capS(ex("#" + k + "#").trim()); if (!used.has(t)) break; } used.add(t); return t; };
  X.raw = s => capS(ex(s).trim()); return X;
}
function bookOpening(f){ // строка для начала боя и первой страницы книги (тот же текст)
  const plan = ui.book.plan, ctx = bookCtx(f, plan);
  return bookX(BOOK_LANG, f.setup.genre, ctx, mulberry(ui.book.seed + 7))("open").split(HAND_MARK).join("");
}

