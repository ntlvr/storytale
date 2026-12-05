/* ===== v120d: арт Драмы, фоны экрана выбора по жанрам ===== */
Object.assign(PT_IMG, {oscar:"art/pt-oscar.jpg", nora:"art/pt-nora.jpg", glenn:"art/pt-glenn.jpg", self:"art/pt-self.jpg", time:"art/pt-time.jpg", past:"art/pt-past.jpg"});
["wife","husband","son","daughter","mother","father","friend","sister","exwife","exhusband"].forEach(id => { PT_IMG["c-" + id] = "art/cp-dr-" + id + ".jpg"; });
// босс «Сам герой» = тёмное отражение выбранного героя
const _v120MF = makeFight;
makeFight = function(s){ const f = _v120MF(s);
  if (s && s.genre === "drama") setTimeout(() => { try { hudNames(); } catch (e){} }, 0); // подпись профессии в бою = свежий ролл досье
  if (f && f.villain && s && s.genre === "drama" && s.antag === "self") f.villain.kinds = ["drama-self-" + s.protag, ...(f.villain.kinds || [])];
  return f; };
// фоны боя Драмы: акт II по обстоятельству, финал по боссу
const _v120PickBg = pickBg;
pickBg = function(genre, act){
  const f = ui.f;
  if (genre === "drama" && f){
    let key = null;
    if (act === 1 && f.si !== 7){ const foe = ui.dispFoe; key = foe && foe.drCirc ? "@c-" + foe.drCirc : null;
      if (key) ui.bgStageD = {si:f.si, key}; else if (ui.bgStageD && ui.bgStageD.si === f.si) key = ui.bgStageD.key; }
    if (act === 2) key = "@final-" + (f.setup && f.setup.antag || ui.antag);
    const L = key && ART.bgv[genre + key];
    if (L && L[0] && L[0].length){ const w = document.querySelector(".world.rainy"); if (w) w.classList.remove("rainy"); return {im:L[0][0], act}; }
  }
  return _v120PickBg(genre, act);
};
// экран выбора: свой фон под каждый жанр; у Драмы вместо злодея противник
const SETUP_BG = {fantasy:"art/setup-fantasy.jpg", detective:"art/setup-detective.jpg", drama:"art/setup-drama.jpg"};
const _v120Setup = renderSetup;
renderSetup = function(){ _v120Setup.apply(this, arguments);
  const sh = document.getElementById("sheet"); if (!sh) return;
  [...sh.classList].filter(c => c.indexOf("sg-") === 0).forEach(c => sh.classList.remove(c));
  if (SETUP_BG[ui.genre]) sh.classList.add("sg-" + ui.genre);
  if (ui.genre === "drama"){ const t = document.querySelector(".ed-tag.v"); if (t && t.lastChild) t.lastChild.textContent = "Противник";
    const n = document.querySelector(".ed-dv .ed-note"); if (n) n.textContent = "противник покажет себя по ходу истории"; }
};
(function(){ const st = document.createElement("style");
  st.textContent = Object.entries(SETUP_BG).map(([g, u]) => `.sheet.mode-setup.sg-${g}{background:linear-gradient(180deg,#0006,#0000 30%,#0000 70%,#0008),radial-gradient(ellipse 90% 80% at 50% 45%,transparent 55%,#000a),#120c08 url(${u}) center bottom/cover no-repeat!important}`).join("") +
    `.sheet.mode-setup[class*="sg-"]::after{display:none}@media (max-width:760px){.sheet.mode-setup[class*="sg-"]{background-size:auto 100%!important}}`;
  document.head.appendChild(st); })();
// v120d: у противников Драмы нет своего архетипа. «Сам герой» = архетип героя, у Времени и Прошлого характера нет
const _v120Roll = rollPre;
rollPre = function(force){ _v120Roll(force);
  if (ui.genre === "drama" && ui.pre) ui.pre.va = ui.pre.ha; }; // внутри движка ключ должен быть валидным; показывается только у «Сам герой»
const _v120Cast = castFields;
castFields = function(side){ const F = _v120Cast.apply(this, arguments);
  if (ui.genre === "drama" && F && F.rows && side === "v"){ F.k = "Противник"; if (ui.antag !== "self") F.rows = F.rows.filter(r => r[0] !== "Архетип"); }
  return F; };
const DR_NOARCH = {time:"Не думает и ничего не хочет. Просто идёт.", past:"Не думает и ничего не хочет. Просто помнит."};
const _v120Folder = ediFolder;
ediFolder = function(side){
  let h = _v120Folder(side);
  if (ui.genre !== "drama" || side !== "v" || !ui.pre) return h;
  const t = document.createElement("template"); t.innerHTML = h;
  const box = t.content.querySelector(".edi-arch"); if (!box) return h;
  if (ui.antag === "self"){
    const lb = box.querySelector(".edi-lb"); if (lb){ lb.textContent = "Архетип:"; lb.removeAttribute("data-etip"); }
    box.querySelectorAll(".edi-fit").forEach(e => e.remove());
    const r = box.querySelector('[data-t="roll"]'); if (r) r.dataset.t = "stamp";
    const m = box.querySelector(".edi-mn.m1"); if (m){ m.textContent = "тот же, что у героя: это его отражение"; m.className = "edi-mn m1 fit-y"; }
  } else {
    const row = document.createElement("div"); row.className = "edi-row";
    const txt = DR_NOARCH[ui.antag] || "Своего характера нет.";
    row.innerHTML = `<span class="edi-lb">Характер:</span><i data-full="${esc(txt)}">${esc(txt)}</i>`;
    box.replaceWith(row);
    const hn = t.content.querySelector(".edi-mn.m3"); // «глубина образа» тоже не про обстоятельства
    if (hn) hn.textContent = "Его не надо раскрывать. Его надо пережить";
    const n2 = t.content.querySelector(".edi-mn.m2"); if (n2) n2.textContent = ui.antag === "time" ? "Ничего не скрывает. Просто ждёт" : "Ничего не скрывает. Просто возвращается";
  }
  return t.innerHTML; };
// фон жанра только на экране выбора: в досье возвращается обычная пробка
const _v120Intro = edIntro;
edIntro = function(step){ const sh = document.getElementById("sheet"); if (sh) [...sh.classList].filter(c => c.indexOf("sg-") === 0).forEach(c => sh.classList.remove(c)); return _v120Intro(step); };
// v120d: у Драмы нет «библии» старого книжного движка, поэтому retell был пустым и итог падал в старую панель.
// Даём книге пересказ из синопсиса Драмы, чтобы итог собирался общим столом редактора.
const DR_TAG = {start:"завязка", close:"близкие", want:"желание", crack:"первая беда", pride:"гордость", shadow:"тень", choice:"выбор", strike:"удар в слабость", mirror:"зеркало", low:"низшая точка",
  leave:"уход близкого", argue:"разговор", alone:"одиночество", turn:"внутренний поворот", back:"возвращение", finale:"финал", epi:"эпилог"};
const _v120Book = buildBook;
buildBook = function(f, type){ const book = _v120Book.apply(this, arguments);
  if (!f || f.setup.genre !== "drama" || book.retell || !ui.pre || !ui.pre.dr) return book;
  const HD = DR.HEROES[f.setup.protag], BD = DR.BOSS[f.setup.antag], FLW = DR.FLAW[ui.pre.flaw] || {}, M = () => (ui.simR && ui.simR.meta) || {};
  const card = {hero:f.hero.short, start:capS(drProfName(ui.pre.dr.prof, HD.f.gen)), want:DR.WANT[ui.pre.want].txt, flaw:FLAW_CARD[ui.pre.flaw] || "",
    villain:BD.full, goal:BD.aim, why:BD.why, weak:"", fromN:"", thread:"",
    comps:ui.pre.dr.close.map(c => ({n:DR.CLOSE[c.id].f.n, dead:false, forgot:false})), fk:ui.pre.flaw, devK:[], fails:[], wantK:"", mono:false, mentorDead:false, dumb:false, cause:false, link:false,
    get good(){ return !!M().outer; }, get needMet(){ return !!M().inner; }, decided:true,
    get shape(){ return (ui.simR && ui.simR.shape) || ""; }, get out(){ return M().outer ? "Герой добивается своего." : "Обстоятельства берут своё."; },
    get choice(){ return M().inner ? (FLW.need ? "учится " + FLW.need : "меняется") : "остаётся прежним"; }};
  book.retell = {key:"drama", card, dev:[], link:false, shape:"Форма: " + (ui.simR ? ui.simR.shape : ""), polti:"Ядро конфликта: Человек против обстоятельств × Борьба с собой",
    get skel(){ const B = (ui.simR && ui.simR.beats) || [], A = [[], [], []]; B.forEach(b => A[b.si <= 4 ? 0 : b.si <= 8 ? 1 : 2].push({t:b.text, tag:DR_TAG[b.kind] || "", kind:"nat"})); return A; },
    text:[]};
  return book; };
// вердикт итога: у Драмы свои формулировки, без злодея
const DR_VERDICT = {"перемена":"Герой изменился и добился своего. Тихая, тёплая книга.", "светлое поражение":"Обстоятельства победили, но герой стал другим. Горькая, взрослая книга.",
  "пустая победа":"Герой добился своего и остался прежним. Победа, после которой пусто.", "трагедия":"Герой не изменился и всё потерял. Книга, после которой молчат.",
  "успел":"Время взяло своё, но главное герой успел. Светлая, грустная книга.", "не успел":"Время взяло своё, а главное так и осталось несказанным."};
const _v120Score = score;
score = function(f){ const r = _v120Score.apply(this, arguments);
  if (f && f.setup.genre === "drama" && r && r.O){ const O = Object.assign({}, r.O); delete O.desc;
    Object.defineProperty(O, "desc", {enumerable:true, get(){ const sh = ui.simR && ui.simR.shape; return DR_VERDICT[sh] || "Горькая, взрослая книга о людях и обстоятельствах."; }}); r.O = O; }
  return r; };

