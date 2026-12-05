/* ===== v55: мультижанр — пара жанров собирается в отдельный «жанр» на лету ===== */
const BASE_G = ["fantasy","detective","adventure","romance","horror","drama","scifi","dystopia"];
const COMBO_NAMES = { // ключ: пара в порядке BASE_G. label — для кнопки, acc — «эта книга про …», noun — для названия черновика
  "fantasy+detective":{label:"Магический детектив", acc:"магический детектив", noun:["магический детектив","m"]},
  "fantasy+adventure":{label:"Героическая сага", acc:"героическую сагу", noun:["героическая сага","f"]},
  "fantasy+romance":{label:"Романтическое фэнтези", acc:"романтическое фэнтези", noun:["романтическое фэнтези","n"]},
  "fantasy+horror":{label:"Тёмное фэнтези", acc:"тёмное фэнтези", noun:["тёмное фэнтези","n"]},
  "fantasy+drama":{label:"Трагическое фэнтези", acc:"трагическое фэнтези", noun:["трагическое фэнтези","n"]},
  "fantasy+scifi":{label:"Звёздное фэнтези", acc:"звёздное фэнтези", noun:["звёздное фэнтези","n"]},
  "fantasy+dystopia":{label:"Чёрная сказка", acc:"чёрную сказку", noun:["чёрная сказка","f"]},
  "detective+adventure":{label:"Авантюрный детектив", acc:"авантюрный детектив", noun:["авантюрный детектив","m"]},
  "detective+romance":{label:"Романтический детектив", acc:"романтический детектив", noun:["романтический детектив","m"]},
  "detective+horror":{label:"Мистический детектив", acc:"мистический детектив", noun:["мистический детектив","m"]},
  "detective+drama":{label:"Нуар", acc:"нуар", noun:["нуар","m"]},
  "detective+scifi":{label:"Космический детектив", acc:"космический детектив", noun:["космический детектив","m"]},
  "detective+dystopia":{label:"Политический триллер", acc:"политический триллер", noun:["политический триллер","m"]},
  "adventure+romance":{label:"Авантюрный роман", acc:"авантюрный роман", noun:["авантюрный роман","m"]},
  "adventure+horror":{label:"Мистическое приключение", acc:"мистическое приключение", noun:["мистическое приключение","n"]},
  "adventure+drama":{label:"Роман странствий", acc:"роман странствий", noun:["роман странствий","m"]},
  "adventure+scifi":{label:"Космическая опера", acc:"космическую оперу", noun:["космическая опера","f"]},
  "adventure+dystopia":{label:"Постапокалипсис", acc:"постапокалипсис", noun:["постапокалипсис","m"]},
  "romance+horror":{label:"Готический роман", acc:"готический роман", noun:["готический роман","m"]},
  "romance+drama":{label:"Мелодрама", acc:"мелодраму", noun:["мелодрама","f"]},
  "romance+scifi":{label:"Звёздный роман", acc:"звёздный роман", noun:["звёздный роман","m"]},
  "romance+dystopia":{label:"Запретная любовь", acc:"запретную любовь", noun:["запретный роман","m"]},
  "horror+drama":{label:"Психологический триллер", acc:"психологический триллер", noun:["психологический триллер","m"]},
  "horror+scifi":{label:"Космический ужас", acc:"космический ужас", noun:["космический ужас","m"]},
  "horror+dystopia":{label:"Тоталитарный кошмар", acc:"тоталитарный кошмар", noun:["тоталитарный кошмар","m"]},
  "drama+scifi":{label:"Социальная фантастика", acc:"социальную фантастику", noun:["социальная фантастика","f"]},
  "drama+dystopia":{label:"Роман-предупреждение", acc:"роман-предупреждение", noun:["роман-предупреждение","m"]},
  "scifi+dystopia":{label:"Киберпанк", acc:"киберпанк", noun:["киберпанк","m"]},
};
const gParts = g => String(g || "fantasy").split("+");
const comboKey = (a, b) => !b || a === b ? a : BASE_G.indexOf(a) < BASE_G.indexOf(b) ? a + "+" + b : b + "+" + a;
const HOME = {}; // HOME[combo][«h:id» | «v:id»] = родной жанр
const homeOf = (g, kind, id) => (HOME[g] && HOME[g][kind + ":" + id]) || gParts(g)[0];
function makeCombo(a, b){
  const k = comboKey(a, b); if (!k.includes("+") || GENRES[k]) return k;
  const [A, B] = gParts(k), CN = COMBO_NAMES[k], uq = arr => [...new Set(arr)], H = HOME[k] = {};
  GENRES[k] = {...GENRES[A], name:CN.acc, label:CN.label, combo:true, parts:[A, B], place:GENRES[A].place};
  const CA = CAST[A], CB = CAST[B], heroes = {}, foes = {};
  for (const [g, C] of [[A, CA], [B, CB]]){ for (const id in C.heroes) if (!heroes[id]){ heroes[id] = C.heroes[id]; H["h:" + id] = g; } for (const id in C.foes) if (!foes[id]){ foes[id] = C.foes[id]; H["v:" + id] = g; } }
  const decks = {}; for (const st of Object.keys(CA.decks)) decks[st] = st === "resurrection" || st === "return" ? CA.decks[st] : [...CA.decks[st], ...(CB.decks[st] || [])];
  CAST[k] = {...CA, heroes, foes, minions:{guard:CA.minions.guard, mob:CB.minions.mob, lt:CA.minions.lt}, minionHits:uq([...CA.minionHits, ...CB.minionHits]), decks, out:CA.out};
  const comps = []; for (const g of [A, B]) for (const c of COMPANIONS[g]) if (!comps.some(x => x[0] === c[0])){ comps.push(c); H["c:" + c[0]] = g; }
  COMPANIONS[k] = comps;
  const N = BOOK_NOUNS.ru;
  for (const id in foes) N[k + "-" + id] = N[H["v:" + id] + "-" + id];
  N[k + "-guard"] = N[A + "-guard"]; N[k + "-mob"] = N[B + "-mob"]; N[k + "-lt"] = N[A + "-lt"];
  for (const c of comps) N["comp-" + k + "-" + c[0]] = N["comp-" + H["c:" + c[0]] + "-" + c[0]];
  if (BOOK_NOUNS.en){ const E = BOOK_NOUNS.en; for (const id in foes) if (E[H["v:" + id] + "-" + id]) E[k + "-" + id] = E[H["v:" + id] + "-" + id];
    ["guard","lt"].forEach(m => { if (E[A + "-" + m]) E[k + "-" + m] = E[A + "-" + m]; }); if (E[B + "-mob"]) E[k + "-mob"] = E[B + "-mob"];
    for (const c of comps) if (E["comp-" + H["c:" + c[0]] + "-" + c[0]]) E["comp-" + k + "-" + c[0]] = E["comp-" + H["c:" + c[0]] + "-" + c[0]]; }
  BOOK_FRAMES[k] = uq([...BOOK_FRAMES[A], ...BOOK_FRAMES[B]]); BOOK_FLAWS[k] = uq([...BOOK_FLAWS[A], ...BOOK_FLAWS[B]]);
  for (const L of Object.keys(BOOK_MOTIFS)) if (BOOK_MOTIFS[L][A] || BOOK_MOTIFS[L][B]) BOOK_MOTIFS[L][k] = [...(BOOK_MOTIFS[L][A] || []), ...(BOOK_MOTIFS[L][B] || [])];
  for (const L of Object.keys(BOOK_EPI)) for (const t of ["foe","thing"]) if (BOOK_EPI[L][t]) BOOK_EPI[L][t][k] = [...(BOOK_EPI[L][t][A] || []), ...(BOOK_EPI[L][t][B] || [])];
  COMP_LINES[k] = COMP_LINES[A] || COMP_LINES[B];
  for (const L of Object.keys(BOOK_RULES)){ const R = BOOK_RULES[L];
    for (const key of Object.keys(R)){ const m = key.match(/^([a-z]+)\.(.+)$/); if (!m || (m[1] !== A && m[1] !== B)) continue; const nk = k + "." + m[2]; R[nk] = uq([...(R[nk] || []), ...R[key]]); } }
  for (const key of Object.keys(HAND)){ const m = key.match(/^([a-z]+)\.(.+)$/); if (!m || (m[1] !== A && m[1] !== B)) continue; const nk = k + "." + m[2], src = HAND[key];
    if (!HAND[nk]) HAND[nk] = {awful:[...(src.awful || [])], bad:[...(src.bad || [])], mid:[...(src.mid || [])], high:[...(src.high || [])]};
    else for (const t of ["awful","bad","mid","high"]) HAND[nk][t] = uq([...(HAND[nk][t] || []), ...(src[t] || [])]); }
  const avg = (X, Y) => Object.fromEntries(Object.keys(X).map(q => [q, Math.round((X[q] + (Y[q] ?? X[q])) / 2 * 100) / 100]));
  GENRE_W[k] = avg(GENRE_W[A], GENRE_W[B]); TALENT_W[k] = avg(TALENT_W[A], TALENT_W[B]);
  GENRE_NOUN[k] = CN.noun;
  for (const g of [A, B]) for (const id in CAST[g].heroes) if (ROLE_ACC[g + "." + id]) ROLE_ACC[k + "." + id] = ROLE_ACC[g + "." + id];
  // библия пары: старты и желания обоих жанров (совпавшие ключи второго жанра получают суффикс), злодеи обоих, лексикон и выбор — по родному жанру злодея
  const GA = SDG[A], GB = SDG[B], starts = {}, wants = {}, R = BOOK_RULES.ru;
  for (const [g, G] of [[A, GA], [B, GB]]){
    const cp = (kind, key, nk, fb) => { const hs = HAND[g + ".bib." + kind + "." + key] || (g === "fantasy" ? HAND["bib." + kind + "." + key] : null), rs = R[g + ".bib." + kind + "." + key] || (g === "fantasy" ? R["bib." + kind + "." + key] : null) || fb;
      if (hs) HAND[k + ".bib." + kind + "." + nk] = hs; else if (rs) HAND[k + ".bib." + kind + "." + nk] = {awful:rs, bad:rs, mid:rs, high:rs}; if (rs) R[k + ".bib." + kind + "." + nk] = rs; };
    for (const s in G.starts){ const nk = starts[s] ? s + "_" + g : s; starts[nk] = G.starts[s]; cp("start", s, nk, ["{h} — " + G.starts[s].s + "."]); }
    for (const w in G.wants){ const nk = wants[w] ? w + "_" + g : w; wants[nk] = {...G.wants[w], home:g}; cp("want", w, nk, G.wants[w].want ? [G.wants[w].want] : null); } }
  SDG[k] = {starts, wants, vill:{...GB.vill, ...GA.vill}, arc:{...GB.arc, ...GA.arc}, lex:{}, combo:true};
  if (SD_DUMB[A] || SD_DUMB[B]) SD_DUMB[k] = {want:[...((SD_DUMB[A] || {}).want || []), ...((SD_DUMB[B] || {}).want || [])], why:[...((SD_DUMB[A] || {}).why || []), ...((SD_DUMB[B] || {}).why || [])]};
  for (const w of ["want","why"]){ const rows = [...(R[A + ".plot.dumb." + w] || R["plot.dumb." + w] || []), ...(R[B + ".plot.dumb." + w] || [])]; R[k + ".plot.dumb." + w] = uq(rows);
    HAND[k + ".plot.dumb." + w] = {awful:uq(rows), bad:uq(rows), mid:uq(rows), high:uq(rows)}; }
  applySeam(k); applyHyb(k);
  return k;
}

if (ui.comboWant && !ACTIVE_GENRES){ const [a, b] = gParts(ui.comboWant); if (GENRES[a] && GENRES[b]){ ui.genre = makeCombo(a, b); fixCast(); } }
loadArt(); renderSkills(); setGenre(); renderSetup(); requestAnimationFrame(worldLoop);
