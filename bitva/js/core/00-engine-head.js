<script>
/*ENGINE-START*/
const ACT_MULT = [1, 1.25, 1.6];
const ACT_NAMES = ["Завязка", "Испытания", "Развязка"];
// Движок на своём сидируемом генераторе: «режиссёр» перебирает дубли и потом воспроизводит выбранный точь-в-точь.
const ENG = {r:Math.random};
const rnd = () => ENG.r();
const mulberryE = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const hashI = (...n) => n.reduce((h, x) => Math.imul(h ^ (x | 0), 0x9E3779B1) ^ (h >>> 15), 0x811C9DC5) >>> 0;
/* Ручные варианты из таблицы шаблонов: HAND[ключ] = {awful:[…], bad:[…], mid:[…], high:[…]} (Стиль 1–2 / 3–4 / 5–7 / 8–10).
   Пометка HAND_MARK не даёт автоматическому «голосу» портить текст человека. */
const HAND = {}, HAND_MARK = "\u2063";
const HAND_TIERS = ["awful", "bad", "mid", "high"];
const handTier = st => st <= 2 ? "awful" : st <= 4 ? "bad" : st <= 7 ? "mid" : "high";
// Какой навык выбирает уровень строки «Книги»: реплики — Диалоги, вставки о характерах — Персонажи, ружья — Сюжет, остальное — Стиль
// (у старых строк уровни написаны как качество прозы, поэтому они остаются за Стилем). То же правило в редакторе шаблонов (поле sk в rows.json).
const HAND_SKILL = [[/^dlg\./, "dialog"], [/^chr\./, "chars"], [/^(gun|plot)\./, "plot"]];
const handSkill = k => { k = k.replace(/^(fantasy|detective|adventure|romance|horror|drama|scifi|dystopia)(\+(fantasy|detective|adventure|romance|horror|drama|scifi|dystopia))?\./, ""); for (const [re, s] of HAND_SKILL) if (re.test(k)) return s; return "style"; };
const HAND_NEAR = {awful:["bad","mid","high"], bad:["awful","mid","high"], mid:["high","bad","awful"], high:["mid","bad","awful"]};
const handMark = t => HAND_MARK + t.replace(/([.!?…]»?)(\s+)/g, "$1" + HAND_MARK + "$2" + HAND_MARK) + HAND_MARK;
function handPick(f, key, orig){ // детерминировано и не трогает генератор движка
  const L = HAND[key] && HAND[key][handTier(f.setup.skills.style)]; if (!L || !L.length) return orig;
  const h = hashI(f.seed, f.si, key.length, L.length); return h % 10 < 7 ? handMark(L[(h >>> 4) % L.length]) : orig;
}
const upick = a => a[Math.floor(Math.random() * a.length)]; // для интерфейса: не трогает генератор движка
const pick = a => a[Math.floor(rnd() * a.length)];
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

// Навыки автора не делают героя сильнее. Они решают, какую историю автор способен написать (см. «режиссёр»),
// плюс сила карт и чернила в бою.
const SKILLS = [
  {id:"creativity", name:"Креативность", what:"оригинальность и риск: разброс от провала до шедевра"},
  {id:"plot", name:"Сюжет", what:"интрига, напряжение и темп"},
  {id:"chars", name:"Персонажи", what:"арки героя, злодея и попутчиков"},
  {id:"dialog", name:"Диалоги", what:"живость сцен, медленнее падает «Живость»"},
  {id:"style", name:"Стиль", what:"качество прозы в книге"},
];
const SKILL_DEF = {creativity:5, plot:5, chars:5, dialog:5, style:5};
const normSkills = s => { const o = {}; for (const k in SKILL_DEF) o[k] = clamp(Math.round(+(s && s[k]) || SKILL_DEF[k]), 1, 10); return o; };
const skillAvg = s => (s.creativity + s.plot + s.chars + s.dialog + s.style) / 5;

const GENRES = {
  fantasy:{over:"цитаделью", name:"фэнтези", label:"Фэнтези", tint:"#d9c79a22", place:"у стен Серой цитадели", ground:112, fb:"fantasy", favP:["knight","common"], favA:["wizard","orc","darkknight"]},
  detective:{over:"Портсити", name:"детектив", label:"Детектив", tint:"#7c869433", place:"в мокрых переулках Портсити", ground:119, rain:true, fb:"detective", favP:["detective","common"], favA:["madsci","narrator","shadow"]},
  adventure:{over:"джунглями", name:"приключения", label:"Приключения", tint:"#9ac98a22", place:"в затерянном храме посреди джунглей", ground:112, fb:"fantasy", favP:["scientist","rebel"], favA:["orc","madsci","darkknight"]},
  romance:{over:"заливом", name:"любовь", label:"Любовный роман", tint:"#e3a08a26", place:"на террасе над вечерним заливом", ground:113, fb:"history", favP:["common","rebel"], favA:["society","time","narrator"]},
  horror:{over:"холмом", name:"ужасы", label:"Хоррор", tint:"#5e6b5a26", place:"в доме на Вересковом холме", ground:118, fb:"horror", favP:["common","scientist"], favA:["shadow","wizard","narrator"]},
  drama:{over:"Вальмором", name:"драму", label:"Драма", tint:"#7c869426", place:"на мокрой площади старого Вальмора", ground:114, rain:true, fb:"detective", favP:["common","rebel"], favA:["society","time","shadow"]},
};

const PROTAGS = {
  knight:{name:"Сэр Эдвин", short:"Эдвин", role:"Рыцарь", hp:1.1, atk:1.0,
    sp:{name:"Клятва", text:"{h} вспоминает клятву и бьёт со всей силой"}, special(f,a,d,dmg){return dmg*2.2}},
  scientist:{name:"Доктор Ирма Валь", short:"Ирма", role:"Учёный", hp:0.9, atk:1.05, crit:0.05,
    sp:{name:"Предвидение", text:"{h} просчитывает следующие ходы противника"}, special(f,a,d,dmg){a.st.dodge+=2; return dmg*0.6}},
  common:{name:"Томас Грей", short:"Томас", role:"Обычный человек", hp:1.0, atk:0.95,
    trait:"В отчаянии (HP < 30%) бьёт на 25% сильнее",
    atkMod(f,a){return a.hp/a.maxHp<0.3?1.25:1},
    sp:{name:"Неожиданная смелость", text:"{h} {h?сам|сама} не знает, откуда взялись силы"}, special(f,a,d,dmg){heal(a,a.maxHp*0.08); return dmg}},
  detective:{name:"Инспектор Корд", short:"Корд", role:"Сыщик", hp:0.95, atk:1.0,
    sp:{name:"Дедукция", text:"{h} замечает слабое место и до конца этапа бьёт точнее"}, special(f,a,d,dmg){a.st.actMul=Math.min(a.st.actMul*1.35,2); return dmg}},
  rebel:{name:"Мара Сойер", short:"Мара", role:"Бунтарь", hp:0.95, atk:1.1,
    sp:{name:"Пламенная речь", text:"{h} произносит речь, и {v} теряется"}, special(f,a,d,dmg){d.st.stun+=1; return dmg}},
};

const ANTAGS = {
  wizard:{name:"Морвен", role:"Королева-колдунья", hp:1.0, atk:1.15,
    sp:{name:"Проклятие", text:"{v} насылает проклятие: {h} слабеет три хода"}, special(f,a,d,dmg){d.st.dot.push({n:3,dmg:a.atk*0.8}); return dmg*0.5}},
  darkknight:{name:"Чёрный Ульрих", role:"Тёмный рыцарь", hp:1.1, atk:1.0,
    sp:{name:"Сокрушительный удар", text:"{v} обрушивает двуручный меч"}, special(f,a,d,dmg){return dmg*2.4}},
  orc:{name:"Гроннак", role:"Орк-вождь", hp:1.15, atk:0.95, crit:0.08,
    sp:{name:"Боевой клич", text:"{v} ревёт, и его удары тяжелеют"}, special(f,a,d,dmg){a.st.buff.push({m:1.35,n:4}); return dmg}},
  madsci:{name:"Профессор Кесслер", role:"Безумный учёный", hp:1.0, atk:1.2,
    sp:{name:"Эксперимент", text:"{v} запускает непроверенную машину"},
    special(f,a,d,dmg,ev){ if(rnd()<0.6) return dmg*3; dealRaw(f,a,dmg*1.5,ev,a.kit.spFail || "Машина взрывается в руках у {v.g}"); return 0}},
  narrator:{name:"Рассказчик", role:"Ненадёжный рассказчик", hp:1.0, atk:0.95, abstract:true,
    trait:"Карты, брошенные на него, стоят +1 чернила",
    sp:{name:"Переписать главу", text:"{v} переписывает главу: залечивает раны и крадёт 2 чернила у автора"},
    special(f,a,d,dmg){heal(a,a.maxHp*0.08); f.ink=Math.max(0,f.ink-2); return dmg*0.5}},
  shadow:{name:"Тень", role:"Абстрактное зло", hp:1.05, atk:0.95, abstract:true,
    trait:"Крепнет с каждым актом",
    atkMod(f){return 1+0.14*f.act},
    sp:{name:"Шёпот", text:"{v} шепчет, и {h} теряет уверенность"}, special(f,a,d,dmg){d.st.miss+=1; return dmg*0.6}},
  society:{name:"Общество", role:"Абстрактное зло", hp:1.15, atk:0.8, abstract:true,
    trait:"Много здоровья, давление растёт с каждым актом",
    atkMod(f){return 1+0.2*f.act},
    sp:{name:"Осуждение", text:"{v} осуждает: {h} слабеет до конца книги"}, special(f,a,d,dmg){d.st.mul*=0.92; return dmg*0.7}},
  time:{name:"Время", role:"Абстрактное зло", hp:1.0, atk:0.78, abstract:true, noCrit:true, fixedHp:100,
    trait:"Его нельзя убить, только пережить: в финальной битве шкала тает сама. Удары по нему слабее втрое",
    atkMod(f){return 1+f.bossBeat*0.015},
    sp:{name:"Годы", text:"{v} берёт своё: годы ложатся на плечи {h.g}"}, special(f,a,d,dmg){return dmg*1.6}},
};

