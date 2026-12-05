// перки-события → пара навыков, которая за них отвечает
const EVENT_PAIR = {htwist:"invent", vtwist:"invent", falsewin:"invent", cause:"invent", link:"invent", deus:"invent", deus2:"invent", dream:"invent", nouse:"invent", prophecy:"invent",
  arc:"drama", echo:"drama", dumb:"drama", dangle:"drama", flip:"drama", mentor:"drama", forget:"types", chosen:"types", vmono:"subt", revenge:"psych"};
const PERK_MEM = {pin:{}, prev:[]}; // перки, закреплённые за книгой (по сиду), и перки прошлой книги
const GENRE_TROPES = {
  triangle:{gn:["romance","drama","dystopia"], pair:"psych", g:["Любовный треугольник", 2, 3, "Третий лишний не лишний: у каждого своя правда"], b:["Любовный треугольник", -2, -1, "Соперник нужен только для ревности"]},
  bed:{gn:["romance"], pair:"wit", g:["Одна кровать", 1, 3, "Неловкая ночь, после которой всё меняется"], b:["Одна кровать", -2, -1, "Единственная свободная кровать в гостинице, как в сотне других книг"]},
  misund:{gn:["romance","drama"], pair:"subt", g:["Недопонимание", 2, 2, "Ссора из-за подслушанной полуфразы, и обоим есть что терять"], b:["Недопонимание", -3, -2, "Одна фраза всё бы решила, но её не говорят триста страниц"]},
  leave:{gn:["romance","drama","dystopia"], pair:"drama", g:["Уход ради спасения", 3, 2, "Уйти, чтобы уберечь, и заплатить за это"], b:["Уход ради спасения", -2, -2, "Уход, который ничего не спасает"]},
  closed:{gn:["detective","horror","scifi"], pair:"tempo", g:["Закрытая локация", 3, 2, "Отрезаны от мира, и подозревать можно только своих"], b:["Закрытая локация", -2, -1, "Мост смыло, связи нет, как всегда"]},
  amnesia:{gn:["detective","drama","scifi"], pair:"invent", g:["Амнезия", 2, 2, "Герой не помнит, и разгадка в нём самом"], b:["Амнезия", -3, -2, "Удобная потеря памяти ровно до нужной главы"]},
  lastsec:{gn:["adventure","horror","scifi","fantasy"], pair:"tempo", g:["Спасение в последнюю секунду", 1, 3, "Секунда, на которой замирает дыхание"], b:["Спасение в последнюю секунду", -2, -2, "Опять в последнюю секунду"]},
  insider:{gn:["detective"], pair:"invent", g:["Убийца среди своих", 2, 2, "Убийца всё время был на виду"], b:["Убийца среди своих", -3, -1, "Убийца тот, на кого меньше всего думаешь, и это видно сразу"]},
  finalgirl:{gn:["horror"], pair:"psych", g:["Последняя выжившая", 2, 3, "Выживает тот, кто сломался и собрался заново"], b:["Последняя выжившая", -2, -1, "Все глупят и гибнут, чтобы один выжил"]},
  machines:{gn:["scifi"], pair:"invent", g:["Восстание машин", 2, 2, "Машина бунтует, и её можно понять"], b:["Восстание машин", -2, -1, "Компьютер сошёл с ума, потому что компьютеры всегда сходят"]},
  xmap:{gn:["adventure"], pair:"invent", g:["Крестик на карте", 1, 3, "Карта, по которой хочется пойти самому"], b:["Крестик на карте", -2, -1, "Крестик, пещера и сундук, как в детской книжке"]},
  bigbro:{gn:["dystopia"], pair:"image", g:["Большой Брат", 2, 2, "Взгляд власти чувствуется на каждой странице"], b:["Большой Брат", -2, -1, "Камеры, портреты и лозунги как из учебника"]}};
function perksOf(C, f){ if (!C) return [];
  const S = f.setup.skills, seedK = (f.seed || 1) + "|" + S.creativity + S.plot + S.chars + S.dialog + S.style;
  if (PERK_MEM.pin[seedK]) return PERK_MEM.pin[seedK];
  const N = perkSlots(S.creativity), rng = mulberry((f.seed || 1) * 7 + 13), PR = pairsOf(S), PS = Object.fromEntries(PR.map(P => [P.id, P])), prev = new Set(PERK_MEM.prev);
  const pn = id => PS[id].name;
  const mk = k => ({k, name:PERKS[k][0], lit:PERKS[k][1], read:PERKS[k][2], hint:PERKS[k][3], sk:"pair", pair:pn(EVENT_PAIR[k] || "invent"), ev:true, bad:PERKS[k][1] < 0});
  const plot = [...(C.devK || []), ...(C.link ? ["link"] : []), ...(C.cause ? ["cause"] : []), ...(C.dumb ? ["dumb"] : []), ...(C.fails || []).map(k => k === "deus" && C.good ? "deus2" : k)].filter(k => PERKS[k]).map(mk);
  const tr = [...(C.wantK === "prophecy" ? ["chosen", "prophecy"] : []), ...(C.mentorDead ? ["mentor"] : []), ...(C.mono ? ["vmono"] : []), ...(C.wantK === "revenge" ? ["revenge"] : [])]
    .map(k => { const T = TROPES[k], P = PS[EVENT_PAIR[k]], g = rng() < P.s / 10, v = g ? T.g : T.b; return {k, name:v[0], lit:v[1], read:v[2], hint:v[3], sk:"pair", pair:P.name, bad:!g, trope:true, ev:true}; });
  plot.push(...tr);
  if (C.simEv){ plot.length = 0; C.simEv.forEach(k => { if (TROPES[k]){ const T = TROPES[k], P = PS[EVENT_PAIR[k]], g = rng() < P.s / 10, v = g ? T.g : T.b; plot.push({k, name:v[0], lit:v[1], read:v[2], hint:v[3], sk:"pair", pair:P.name, bad:!g, trope:true, ev:true}); } else if (PERKS[k]) plot.push(mk(k)); }); plot.forEach(p => { if (SIM_STAGE[p.k]){ p.stage = SIM_STAGE[p.k];  } }); }
  { const gn = f.setup.genre, GW = (SDG[gn] || SDG.fantasy).wants[C.wantK];
    if (!C.simEv && GW && GW.frame === "revenge" && !tr.some(t => t.k === "revenge")){ const T = TROPES.revenge, P = PS[EVENT_PAIR.revenge], g = rng() < P.s / 10, v = g ? T.g : T.b; plot.push({k:"revenge", name:v[0], lit:v[1], read:v[2], hint:v[3], sk:"pair", pair:P.name, bad:!g, trope:true, ev:true}); }
    const GT = Object.keys(GENRE_TROPES).filter(k => gParts(gn).some(x => GENRE_TROPES[k].gn.includes(x)) && !prev.has("gt_" + k));
    if (GT.length && rng() < 0.45 * Math.min(1, GT.length / 2)){ const k = GT[Math.floor(rng() * GT.length)], T = GENRE_TROPES[k], P = PS[T.pair], g = rng() < P.s / 10, v = g ? T.g : T.b;
      plot.push({k:"gt_" + k, name:v[0], lit:v[1], read:v[2], hint:v[3], sk:"pair", pair:P.name, bad:!g, trope:true, ev:true}); } }
  const ri = (lo, hi) => lo + Math.floor(rng() * (hi - lo + 1));
  let nW = 0, nR = 0; // не больше одного шизового и двух редких перков пар на книгу
  [...PR].sort((x, y) => y.diff - x.diff || y.s - x.s).forEach(P => {
    if (P.diff >= 5 && !nW && rng() < 0.6 && ++nW){ const art = ["creativity","style"].includes(P.hiA ? P.a : P.b), lit = art ? ri(-3, 7) : ri(-5, 1), read = art ? ri(-6, 1) : ri(-2, 4);
      plot.push({k:"w_" + P.id, name:P.wild[P.hiA ? 0 : 2], hint:P.wild[P.hiA ? 1 : 3], lit, read, sk:"pair", pair:P.name, trope:true, wild:true, bad:lit + read < 0}); }
    else if (P.s >= 7 && nR < 2 && rng() < (P.s - 6) * 0.2 && ++nR) plot.push({k:"p_" + P.id, name:P.rare[0], lit:P.rare[1], read:P.rare[2], hint:P.rare[3], sk:"pair", pair:P.name, bad:false, rare:true});
  });
  // Слоты Креативности — только под хорошие перки и тропы; ошибки и плохие перки ложатся сверху, без лимита
  const isBad = p => p.bad && !p.trope, slot = [...plot.filter(p => p.trope), ...plot.filter(p => p.rare), ...plot.filter(p => !p.trope && !p.bad && !p.rare)].slice(0, N), out = [...slot, ...plot.filter(isBad)];
  const have = new Set(out.map(p => p.name));
  const draw = (P, t) => { const L = PAIR_POOL[P.id][t].map((x, i) => [x, P.id + "." + t + i]).filter(([x, k]) => !have.has(x[0]) && !prev.has(k) && (!x[4] || x[4].split(",").some(t => gParts(f.setup.genre).includes(t)))); if (!L.length) return null;
    const [x, k] = L[Math.floor(rng() * L.length)]; have.add(x[0]); return {k, name:x[0], hint:x[1], lit:x[2], read:x[3], sk:"pair", pair:P.name, bad:t === "b"}; };
  const wsum = PR.reduce((a, P) => a + P.s * P.s, 0);
  for (let i = slot.length; i < N; i++){ // слот: пара выбирается с весом сила², хороший перк выпадает с шансом 0.085 × сила (сила 10 — 85%), иначе слот пуст
    let x = rng() * wsum, P = PR[0]; for (const Q of PR){ x -= Q.s * Q.s; if (x <= 0){ P = Q; break; } }
    if (rng() >= 0.085 * P.s) continue;
    const p = draw(P, "g"); if (p) out.push(p);
  }
  PR.forEach(P => { if (rng() < 0.035 * (11 - P.s)){ const p = draw(P, "b"); if (p) out.push(p); } }); // плохие: бросок на каждую пару, сила 1 — 35%, сила 10 — 3.5%
  out.N = N; PERK_MEM.pin[seedK] = out; PERK_MEM.prev = out.map(p => p.k); return out; }
function applyPerks(r, C, f){ const pk = perksOf(C, f); r.base = {lit:r.lit, read:r.read}; r.perks = pk; r.slots = pk.N;
  const sum = (fl, cap) => Math.min(cap, pk.reduce((a, p) => a + Math.max(0, p[fl]), 0)) + pk.reduce((a, p) => a + Math.min(0, p[fl]), 0);
  r.perkCap = pk.reduce((a, p) => a + Math.max(0, p.lit), 0) > PERK_CAP.lit || pk.reduce((a, p) => a + Math.max(0, p.read), 0) > PERK_CAP.read;
  r.lit = clamp(r.lit + sum("lit", PERK_CAP.lit), 0, 100); r.read = clamp(r.read + sum("read", PERK_CAP.read), 0, 100); return r; }
const PERK_CAP = {lit:8, read:6};
const RAR_C = {trash:"#8a5a2b", banal:"#80878d", common:"#5d6470", uncommon:"#2e9d3e", rare:"#2f6fd6", epic:"#8e44d6", legend:"#c98a06", unique:"#d0342a", great:"#c98a06"};
const SHOW_BOOK = false; // PV, 2026-11-26: полный текст книги в игре пока лишний; включить — true
const PERK_HTML = p => `<div class="perk ${p.trope ? "trope " + (p.bad ? "neg" : "pos") : p.bad ? "bad" : "good"}${p.rare ? " rare" : ""}" title="${esc(p.hint)}"><div class="perk-sk skd-${p.sk}">${p.sk === "pair" ? (p.wild ? "⚡ " : "★ ") + p.pair : SK_NAME[p.sk]}${p.wild ? " · перекос" : p.trope ? " · троп" : ""}${p.stage ? " · " + p.stage : ""}</div><div class="perk-n">${esc(p.name)}</div><div class="perk-h">${esc(p.hint)}</div><div class="perk-d">${fmtD(p.lit)} крит · ${fmtD(p.read)} чит</div></div>`;
const fmtD = n => (n > 0 ? "+" : n < 0 ? "−" : "±") + Math.abs(n);
const SHAPE_TIP = {"чистая победа":"Герой побеждает, и никто из близких не гибнет.", "победа ценой":"Герой побеждает, но платит за это жизнью попутчика.",
  "горькая победа":"Герой побеждает, но слабость так и осталась при нём.", "пощада":"Герой побеждает и отпускает злодея.",
  "падение":"Герой проигрывает: слабость оказалась сильнее.", "светлое поражение":"Герой проигрывает бой, но побеждает себя.",
  "ничья":"Ни победы, ни поражения: история остаётся открытой.", "оборванная книга":"Автор не дописал историю до конца."};
let SYN_TIPS = {};
const SHOW_CHART = false;
function synHTML(book, title, r){
  const R = book.retell, C = R.card, f = ui.f, S = f.setup.skills, cap = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s, T = {}; let n = 0;
  const row = (k, v) => v ? `<dt>${k}</dt><dd>${esc(cap(v))}</dd>` : "";
  const term = (label, cls, html) => { const id = "t" + (n++); T[id] = html; return `<button type="button" class="term ${cls}" data-tip="${id}">${label}</button>`; };
  T.hero = `<div class="tip-h nm-h">${esc(C.hero)}</div><div class="tip-k">Герой</div><dl>${row("Кто", C.start)}${row("Хочет", C.want)}${row("Слабость", C.flaw)}</dl>`;
  T.villain = `<div class="tip-h nm-v">${esc(C.villain)}</div><div class="tip-k">Злодей</div><dl>${row("Хочет", C.goal)}${row("Почему", C.why)}${row("Уязвимость", C.weak)}${C.weak ? row("Средство", C.thread) : ""}</dl>`;
  const link = html => nameHL(html, f).replace(/<b class="nm-h">/g, '<b class="nm-h term" data-tip="hero" role="button" tabindex="0">').replace(/<b class="nm-v">/g, '<b class="nm-v term" data-tip="villain" role="button" tabindex="0">');
  const rk = rarityOf(r.lit, r.read), skl = p => p.sk === "pair" ? (p.wild ? "⚡ перекос пары «" : p.rare ? "★ редкий перк пары «" : p.trope ? "троп · пара «" : p.ev ? "событие · пара «" : "пара «") + p.pair + "»" : (p.trope ? "троп · знак от навыка «" + SK_NAME[p.sk] + "»" : "навык «" + SK_NAME[p.sk] + "»");
  const pk = p => term(`${p.stage ? `<em class="pk-st">${p.stage}</em>` : ""}${esc(p.name)} <i>${fmtD(p.lit)}/${fmtD(p.read)}</i>`, "pk " + (p.trope ? "trope" : p.bad ? "bad" : p.rare ? "good rare" : "good"),
    `<div class="tip-h">${esc(p.name)}</div><div class="tip-k">${esc(skl(p))}${p.stage ? " · этап конвейера: " + p.stage : ""}</div><p>${esc(p.hint)}</p><p class="tip-d">${fmtD(p.lit)} критики · ${fmtD(p.read)} читатели</p>`);
  const good = r.perks.filter(p => !p.bad || p.trope), bad = r.perks.filter(p => p.bad && !p.trope);
  const pairs = pairsOf(S).map(P => term(`${P.diff >= 5 ? "⚡" : P.s >= 7 ? "★" : ""}${P.name} <b>${P.s}</b>`, "pr" + (P.diff >= 5 ? " wild" : P.s >= 7 ? " strong" : ""),
    `<div class="tip-h">${P.name}</div><div class="tip-k">Навык второго уровня</div><p>${SK_FULL[P.a]} ${S[P.a]} + ${SK_FULL[P.b]} ${S[P.b]} → сила ${P.s} (слабый × 0.7 + сильный × 0.3).</p><p>${P.diff >= 5 ? "Перекос в паре: может выдать шизовый перк «" + P.wild[P.hiA ? 0 : 2] + "» с большим разбросом." : P.s >= 7 ? "Сильная пара: может открыть редкий перк «" + P.rare[0] + "»." : "Пока слабовата: редкий перк «" + P.rare[0] + "» откроется с силы 7."}</p>`)).join("");
  const shape = C.shape, polti = R.polti.replace(/^Ядро конфликта: /, "");
  const comps = C.comps.length ? C.comps.map((c, i) => `<button type="button" class="term nm-c" data-tip="c${i}">${esc(cap(c.n))}</button>` + (c.dead ? " †" : c.forgot ? " (пропал)" : "")).join(", ") : "шёл один";
  C.comps.forEach((c, i) => { T["c" + i] = `<div class="tip-h">${esc(cap(c.n))}</div><div class="tip-k">Попутчик</div><p>${c.dead ? "Погиб в этой истории." : c.forgot ? "Пропал из книги на полпути: ошибка сюжета «забытый попутчик»." : "Дошёл до финала."}</p>`; });
  const linkC = html => C.comps.reduce((h, c, i) => { const nm = esc(c.n), rx = new RegExp("(^|[^А-Яа-яЁё])(" + nm.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "|" + esc(cap(c.n)).replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")(?![А-Яа-яЁё])", "g");
    return h.split(/(<[^>]*>)/).map(x => x.startsWith("<") ? x : x.replace(rx, `$1<b class="nm-c term" data-tip="c${i}" role="button" tabindex="0">$2</b>`)).join(""); }, html);
  const TAG_SK = t => /^(старт|желание|цель злодея|попутчики|выбор|жертва|арка)/.test(t) ? "chars" : /монолог/.test(t) ? "dialog" : "plot";
  const TAG_TIP = {"старт":"С чего начинается герой: кто он до истории.", "желание и слабость":"Чего герой хочет и что ему мешает изнутри. Отвечают Персонажи.",
    "цель злодея":"Чего хочет злодей и почему. Чем выше Персонажи, тем живее причина.", "завязка нити":"Сюжет закладывает средство против злодея, которое должно выстрелить в финале.",
    "попутчики":"Кто присоединился к герою в пути.", "находка":"Герой добывает средство против злодея.", "находка и потеря":"Средство найдено и тут же потеряно.",
    "нить без находки":"Средство так и не нашлось.", "развязка нити":"Заложенное средство срабатывает в финале.", "развязка без средства":"Герой знает, куда бить, но бить нечем.",
    "арка":"Слабость героя проходит проверку по ходу книги. Приём Сюжета, но про характер.", "выбор":"Главный выбор героя в финале: победил ли он свою слабость.",
    "жертва":"Победа или поражение стоили жизни попутчику.", "исход":"Чем кончился финальный бой.", "отголосок старта":"Начало книги отзывается в финале.",
    "ложная победа":"Герой будто бы побеждает раньше времени.", "поворот героя":"Цель героя оказывается не тем, чем казалась.", "поворот злодея":"У злодея открывается второе дно.",
    "герой и есть причина":"Беда началась из-за самого героя.", "злодейский монолог":"Злодей объясняет себя перед боем. Звучит при хороших Диалогах."};
  const stepTip = x => { const key = x.tag.replace(/[:→].*$/, "").trim(), pk = r.perks.find(p => p.name.toLowerCase().replace(/[«»]/g, "") === key.toLowerCase().replace(/[«»]/g, ""));
    return pk ? `<div class="tip-h">${esc(pk.name)}</div><div class="tip-k">${x.kind === "err" ? "Ошибка сюжета" : "Приём"}</div><p>${esc(pk.hint)}</p><p class="tip-d">${fmtD(pk.lit)} критики · ${fmtD(pk.read)} читатели</p>`
      : `<div class="tip-h">${esc(cap(x.tag))}</div><div class="tip-k">${x.kind === "err" ? "Ошибка сюжета" : "Шаг истории · " + SK_NAME[TAG_SK(key)]}</div><p>${esc(TAG_TIP[key] || "")}</p>`; };
  const skel = R.skel.map(a => a.slice());
  if (C.mono) skel[2].splice(Math.max(0, skel[2].length - 2), 0, {t:C.villain + " перед боем объясняет, зачем всё это делает.", tag:"злодейский монолог", kind:"nat"});
  const acts = skel.map((a, i) => `<div class="syn-act"><h4>${["Акт I · Завязка","Акт II · Испытания","Акт III · Развязка"][i]}</h4><ul>${a.map((x, j) => { const sk = x.kind === "err" ? "err" : TAG_SK(x.tag || "");
    return `<li class="st st-${sk}${i === 2 && j === a.length - 1 ? " last" : ""}"><span class="st-t">${linkC(link(esc(x.t)))}</span>${x.tag ? term(esc(x.tag), "sk-t " + (x.kind || ""), stepTip(x)) : ""}</li>`; }).join("")}</ul></div>`).join("");
  // v61: «очеловеченный» синопсис — те же факты, но без анкетной формулы «кто, хочет, но»: старт, желание и слабость отдельными фразами, разные стыки, ответ на желание в финале
  const BS = (() => { const H = C.hero, V = C.villain, all = [].concat(...skel), by = t => all.find(x => (x.tag || "").startsWith(t)), lc = t => t ? t.charAt(0).toLowerCase() + t.slice(1) : t,
      esR = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), strip = t => (t || "").replace(new RegExp("^(В финале )?" + esR(H) + "\\s+"), "").replace(/\.\s*$/, ""), dot = t => (t || "").replace(/\.\s*$/, ""),
      sp = (sk, t) => `<span class="bf bf-${sk}">${t}</span>`, out = [], rnd = mulberry((ui.book && ui.book.seed || 1) + 4242), pick = a => a[Math.floor(rnd() * a.length)], up = cap;
    const hf = genderOf(f.hero.short) === "f", vg0 = fillT(f, "{v?m|f|n}");
    const G = {p:hf ? "она" : "он", d:hf ? "ей" : "ему", g:hf ? "её" : "его", i:hf ? "ней" : "ним", a:hf ? "а" : "", sam:hf ? "сама" : "сам", ng:hf ? "неё" : "него", sja:hf ? "ась" : "ся"};
    const VN = fillT(f, "{v}"), VP = vg0 === "f" ? "она" : vg0 === "n" ? "оно" : "он", VGEN = fillT(f, "{v.g}");
    const fill = t => t.replace(/\{p\}/g, G.p).replace(/\{P\}/g, up(G.p)).replace(/\{d\}/g, G.d).replace(/\{D\}/g, up(G.d)).replace(/\{g\}/g, G.g).replace(/\{i\}/g, G.i).replace(/\{a\}/g, G.a).replace(/\{sam\}/g, G.sam).replace(/\{ng\}/g, G.ng).replace(/\{sja\}/g, G.sja).replace(/\{H\}/g, H).replace(/\{V\}/g, V).replace(/\{vg\}/g, VGEN).replace(/\{vp\}/g, VP);
    // повторы: временные обороты из старта не повторяем в желании («год назад … год назад»)
    const TIME = ["год назад", "двадцать лет назад", "десять лет назад", "пять лет назад", "сто лет назад"];
    const dedupe = (prev, t) => TIME.reduce((s, x) => prev.includes(x) && s.includes(x) ? s.replace(new RegExp("\\s*" + x), "") : s, t);
    const st = by("старт"), w = by("желание") || by("картонный мотив");
    const stT = st ? dot(st.t) : H;
    out.push(sp("chars", stT + "."));
    const FRAME = (SD.wants[C.wantK] || {}).frame || "home";
    const WS = {investigation:["{P} берётся {W}.", "{P} решает {W}.", "Теперь {p} хочет одного: {W}."], revenge:["{P} клянётся {W}.", "У {ng} теперь одна цель: {W}.", "{P} не успокоится, пока не сможет {W}."],
      redemption:["Больше всего {d} нужно {W}.", "{P} решается {W}.", "{P} давно собирается {W}."], home:["Больше всего на свете {d} нужно {W}.", "{P} хочет только одного: {W}.", "{P} решает {W}."],
      love:["{P} мечтает {W}.", "{P} решается {W}.", "Больше всего {d} хочется {W}."], fall:["{P} хочет {W} и не собирается ждать.", "Цель у {ng} простая: {W}.", "{P} намерен{a} {W}, чего бы это ни стоило."]};
    const FS = ["Беда в том, что {p} {F}.", "Только вот {p} {F}.", "Но {p} {F}.", "Мешает одно: {p} {F}."];
    const m = w && !C.dumb ? dot(w.t).match(/^(.*?) хочет,? (.*?), но (он|она|оно) (.*)$/) : null;
    if (m){ let W = dedupe(stT, m[2]); const NEED = /^(чтобы|снова|наконец|впервые)/.test(W);
      let ws = pick((WS[FRAME] || WS.home).filter(x => !(NEED && /(давно собирается|не успокоится)/.test(x))));
      if (/^чтобы/.test(W)) ws = "{P} хочет, {W}.";
      const wantS = fill(ws).replace("{W}", W), flawS = fill(pick(FS)).replace("{F}", m[4]);
      if (rnd() < 0.25 && !/,/.test(m[4]) && wantS.length < 80 && !/(стоило|ждать)\./.test(wantS)) out.push(sp("chars", dot(wantS) + ", хотя " + G.p + " " + m[4] + "."));
      else { out.push(sp("chars", wantS)); out.push(sp("chars", flawS)); } }
    else if (w) out.push(sp("chars", dot(w.t) + "."));
    const vg = by("цель злодея") || by("картонный злодей"), cs = by("герой и есть причина");
    const vm = vg && !C.dumb ? dot(vg.t).match(/^(.*?) хочет (.*?), потому что (.*)$/) : null;
    if (vm){ const r0 = rnd();
      if (r0 < 0.4) out.push(sp("chars", vm[1] + " хочет " + vm[2] + ". " + up(vm[3]) + "."));
      else if (r0 < 0.7) out.push(sp("chars", vm[1] + " тем временем хочет " + vm[2] + ": " + vm[3] + "."));
      else if (/(^|\s)(его|её|их|им|ему|ей|него|неё)(\s|$)/.test(vm[3]) || /^(иначе|за это|так |тогда|это |без |там |после |ради |потом )/.test(vm[3])) out.push(sp("chars", vm[1] + " хочет " + vm[2] + ". " + up(vm[3]) + "."));
      else out.push(sp("chars", "У " + VGEN + " свои причины: " + vm[3] + ". Поэтому " + VP + " хочет " + vm[2] + ".")); }
    else if (vg) out.push(sp("chars", dot(vg.t) + "."));
    if (cs){ const X = dot(cs.t).replace(/^Всё началось с того, что /, "");
      out.push(sp("plot", pick(["А началось всё с того, что ", "И началось всё с того, что "]) + X + ".")); }
    const tz = by("завязка нити"), fd = by("находка") || by("нить без находки"), dg = by("повисшая нить");
    if (tz){ const WH = dot(tz.t).replace(SD.lex.rumor, "").replace(/^Ходит слух, что /, "").replace(/^Всплывает зацепка: /, ""), vHere = V.split(/[\s-]+/).filter(x => x.length >= 3 && /^[А-ЯЁ]/.test(x)).some(x => WH.includes(x.slice(0, x.length > 5 ? -2 : -1)));
      const clue = vHere ? pick(["{H} узнаёт главное: " + WH + ".", "Скоро {H} понимает: " + WH + ".", "Выясняется, что " + WH + "."]) : pick(["У {vg} есть слабое место: " + WH + ".", "Слабое место у {vg} всё-таки есть: " + WH + "."]);
      out.push(sp("plot", fill(clue)));
      if (dg) out.push(sp("err", dot(dg.t) + "."));
      else if (fd && fd.tag.startsWith("нить без")) out.push(sp("plot", dot(fd.t) + "."));
      else if (fd){ const MS = dot(fd.t).replace(new RegExp("^" + esR(H) + " (получает от попутчика|добывает) "), "").replace(/ и тут же теряет$/, ""), FC = fill(clue), who = FC.startsWith(H) || FC.startsWith("Скоро") ? up(G.p) : H;
        if (fd.tag === "находка и потеря") out.push(sp("plot", who + " добывает " + MS + ", но тут же теряет."));
        else if (C.fromN) out.push(sp("plot", up(C.fromN) + (/^(соседи|люди)/.test(C.fromN) ? " приносят " : " приносит ") + (FC.startsWith(H) || FC.startsWith("Скоро") ? G.d : fillT(f, "{h.d}")) + " " + MS + "."));
        else out.push(sp("plot", pick([who + " добывает " + MS + ".", who + " достаёт " + MS + ".", "Остаётся раздобыть " + MS + ", и " + G.p + " справляется."]))); } }
    const ht = by("поворот героя"), vt = by("поворот злодея"), fw = by("ложная победа");
    if (ht){ const [a, ...rest] = dot(ht.t).split(/\.\s+(?=[А-ЯЁ])/), T = a.replace(/^Выясняется, что /, "");
      out.push(sp("plot", pick(["По дороге выясняется, что " + T + ".", "Вскоре оказывается, что " + T + "."].concat(/:/.test(T) ? [] : ["Но всё сложнее: " + T + "."])) + (rest.length ? " " + rest.join(". ") + "." : ""))); }
    if (vt){ const [a, ...rest] = dot(vt.t).split(/\.\s+(?=[А-ЯЁ])/), T = a.replace(/^Перед последним боем выясняется, что /, "");
      out.push(sp("plot", pick((out.some(x => /[Вв]ыясняется/.test(x)) ? [] : ["Перед последним боем выясняется, что " + T + "."]).concat([].concat(/:/.test(T) ? ["А накануне решающего боя всплывает правда. " + up(T) + "."] : ["А накануне решающего боя открывается главное: " + T + ".", "Главное становится ясно только в конце: " + T + "."]))) + (rest.length ? " " + rest.join(". ") + "." : ""))); }
    if (!ht && !vt && fw) out.push(sp("plot", dot(fw.t) + "."));
    const ch = by("выбор"), rz = by("развязка нити") || by("развязка без средства"), ex = by("исход") || by("жертва"), de = by("бог из машины"), dr = by("«это был сон»");
    const okW = C.needMet === C.good || !C.decided;
    if (C.mono) out.push(sp("dialog", pick([V + " перед боем наконец объясняет, зачем всё это.", V + " говорит перед схваткой долго и откровенно.", "Перед боем звучит монолог злодея."])));
    const chT = strip(ch ? ch.t : "").replace(/впервые просит (ворона|дракончика|ягуара|обезьянку|бродячего пса|пса-ищейку|её собаку|чёрного кота|робопса|дрона-разведчика) о помощи/, "впервые соглашается принять помощь"), CHO = /^в решающий миг/.test(chT) ? ["{P} " + chT + ".", "В финале {H} " + chT + "."] : ["В решающий миг {p} " + chT + ".", "В финале {H} " + chT + ".", "Когда доходит до главного, {p} " + chT + "."];
    if (chT) out.push(sp("chars", up(fill(pick(CHO)))));
    let exS = ex ? strip(ex.t).replace("побеждает и отпускает", "побеждает, но отпускает") : "", deadG = "";
    exS = exS.replace(/, и платит за это жизнью ([^,—.]+)/, (s, x) => { deadG = x; return ""; });
    const deadN = (C.comps.find(c => c.dead) || {}).n || "";
    if (de) out.push(sp("plot", (rz ? up(G.p) + " " + strip(rz.t) + ", " : "") ) + sp("err", (rz ? "но всё решает случай" : "Всё решает случай")) + (ex ? ": " + H + " " + exS : "") + ".");
    else if (rz){ const lead = okW ? up(G.p) + " " : C.good ? "Но " + G.p + " всё равно " : up(G.p) + " ", RZ = strip(rz.t);
      out.push(sp("plot", lead + RZ) + (ex ? (!okW && C.good && rz.tag !== "развязка нити" ? " — и всё же " : " — и ") + exS : "") + "."); }
    else if (ex) out.push((okW ? up(G.p) + " " : C.good ? "Но " + G.p + " всё равно " : up(G.p) + " ") + exS + ".");
    if (deadG){ const pl = /^(соседи|люди)/.test(deadN), DV = pl ? "не доживают" : "не доживает"; out.push(sp("chars", C.good ? (deadN ? pick(["Только " + deadN + " до конца " + DV + ".", "Цена — жизнь " + deadG + "."]) : "Цена — жизнь " + deadG + ".") : deadN ? "А " + deadN + " до конца " + DV + "." : "Погибает и " + deadG + ".")); }
    // ответ на желание: чем кончилось то, чего герой хотел с первой строки
    const END = {investigation:{good:["Правда выходит наружу.", "Теперь все знают, как было на самом деле."], bad:["Правды так никто и не узнаёт.", "Дело так и остаётся нераскрытым."], open:["Правда остаётся сказанной наполовину."]},
      revenge:{good:["Счёт закрыт.", "Старый счёт наконец оплачен."], bad:["Счёт так и остаётся открытым."], open:["Месть так и не приносит облегчения."]},
      redemption:{good:["То, что мучило {g} столько лет, наконец отпускает.", "Впервые за долгое время {p} может спокойно спать."], bad:["Старая вина так и остаётся с {i}."], open:["Прощения {p} так и не получает, но и искать его не перестаёт."]},
      home:{good:["То, за что {p} держал{sja}, уцелело.", "Всё, что {d} дорого, удаётся сберечь."], bad:["Того, за что {p} держал{sja}, больше нет."], open:["Всё вроде бы на месте, но жить по-старому уже нельзя."]},
      love:{good:["На этот раз {p} не отпускает того, кого любит."], bad:["Того, кого {p} любит, {p} всё-таки теряет."], open:["Чем кончится эта любовь, не знает никто, даже {p}."]},
      fall:{good:["Своего {p} добивается, но радости в этом меньше, чем думалось."], bad:["До того, о чём {p} мечтал{a}, {p} так и не дотягивается."], open:["То, чего {p} хотел{a}, так и остаётся в шаге от {ng}."]}};
    if (!C.dumb && !dr && !de && END[FRAME] && !(ht && /Теперь/.test(ht.t))) out.push(fill(pick(END[FRAME][C.decided ? (C.good ? "good" : "bad") : "open"])));
    if (dr) out.push(sp("err", "А потом " + G.p + " просыпается: всё это было сном."));
    return out.map(x => linkC(link(x))).join(" ").replace(/(пытается: [^,<]*), и [^,<]*((?:<\/span>)?,\s*но )/g, "$1$2"); })();
  const SIMR = SIM_ON(f.setup.genre) ? (ui.simR || simRun(f)) : null;
  const html = `<section class="syn syn-${rk[0]}${SIMR ? " sim" : ""}" style="--rc:${RAR_C[rk[0]]}"><div class="label">Синопсис</div><h2 class="booktitle">«${esc(title)}»</h2>
    <div class="syn-banner rar-${rk[0]}"><div class="syn-bn">${rk[1]}</div><div class="syn-bs"><b>Критики ${r.lit}</b> · <b>Читатели ${r.read}</b>${r.base ? `<br><span>основа ${r.base.lit} / ${r.base.read} (бой и навыки), перки ${fmtD(r.lit - r.base.lit)} / ${fmtD(r.read - r.base.read)}${r.perkCap ? " (плюс не больше +" + PERK_CAP.lit + " / +" + PERK_CAP.read + ")" : ""}</span>` : ""}</div></div>
    <div class="syn-row"><span class="syn-rl">Перки · слотов ${r.slots}</span>${good.map(pk).join("")}${Array(Math.max(0, r.slots - good.length)).fill('<span class="pk-empty" title="Пустой слот: ничего примечательного"></span>').join("")}${bad.map(pk).join("")}</div>
    ${SIMR && SIMR.beats ? simBeatsHTML(SIMR, r, f, pk) + simRevealHTML(SIMR, f) + `<details class="syn-read"><summary>Прочитать синопсис</summary><p class="syn-brief">${linkC(link(esc(SIMR.syn)))}</p></details>` : `<p class="syn-brief">${SIMR ? linkC(link(esc(SIMR.syn))) : BS}</p>
    <div class="syn-legend">Цвет — навык, который сработал: <span class="lg skd-plot">Сюжет</span><span class="lg skd-chars">Персонажи</span><span class="lg skd-dialog">Диалоги</span><span class="lg bf-err">ошибка</span></div>`}
    <details class="syn-more"><summary>Подробнее: форма, пары навыков, история по актам</summary>
    <p class="syn-who"><button type="button" class="term nm-h" data-tip="hero">${esc(C.hero)}</button> против <button type="button" class="term nm-v" data-tip="villain">${esc(C.villain)}</button>
      <span class="syn-dim">· попутчики: ${comps} ·</span> ${term(esc(cap(shape)), "chip", `<div class="tip-h">${esc(cap(shape))}</div><div class="tip-k">Форма истории</div><p>${SHAPE_TIP[shape] || ""}</p><p>${esc(cap(C.choice))}. ${esc(C.out)}</p>`)}
      ${term(esc(polti), "chip", `<div class="tip-h">Ядро конфликта</div><p>${esc(polti)}</p><p>Пара драматических ситуаций Польти: первая про героя, вторая про злодея.</p>`)}</p>
    <div class="syn-row"><span class="syn-rl">Пары навыков</span>${pairs}</div>
    ${SIMR && SIMR.meta.pipe ? `<div class="sim-pipe"><b>Конвейер навыков</b><ol>${SIMR.meta.pipe.map(x => `<li>${esc(x)}</li>`).join("")}</ol></div>` : ""}
    ${SIMR ? `<details class="sim-log"><summary>Лог симуляции: оба трека (игроку не показываем)</summary><ol>${SIMR.log.map(x => `<li>${esc(x)}</li>`).join("")}</ol></details>` : acts}
    </details></section>`;
  SYN_TIPS = Object.assign(T, SYN_TIPS_PENDING); SYN_TIPS_PENDING = {}; return html;
}
function synWire(){
  const s = document.querySelector(".syn"); if (!s) return;
  let tip = document.getElementById("synTip");
  if (!tip){ tip = document.createElement("div"); tip.id = "synTip"; tip.className = "syn-tip"; tip.setAttribute("role", "dialog"); document.body.appendChild(tip);
    document.addEventListener("click", e => { if (!e.target.closest("#synTip") || e.target.closest(".syn-tip-x")) tip.hidden = true; });
    document.addEventListener("keydown", e => { if (e.key === "Escape") tip.hidden = true; }); }
  tip.hidden = true;
  s.addEventListener("click", e => { const t = e.target.closest("[data-tip]"), h = t && SYN_TIPS[t.dataset.tip]; if (!h) return; e.stopPropagation();
    tip.innerHTML = `<button type="button" class="syn-tip-x" aria-label="Закрыть">×</button>` + h; tip.hidden = false;
    if (innerWidth < 600){ tip.classList.add("sheet"); tip.style.left = tip.style.top = tip.style.width = ""; }
    else { tip.classList.remove("sheet"); const b = t.getBoundingClientRect(), w = Math.min(330, innerWidth - 32); tip.style.width = w + "px";
      tip.style.left = Math.max(16, Math.min(b.left, innerWidth - w - 16)) + scrollX + "px"; tip.style.top = b.bottom + scrollY + 6 + "px"; } });
  s.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("b[data-tip], li[data-tip]")){ e.preventDefault(); e.target.click(); } });
}
function finish(){
  const f = ui.f, r = score(f), G = GENRES[f.setup.genre];
  let title = upick(TITLE_PARTS[r.type]).replace("{h}", f.hero.short).replace("{g}", G.over);
  const avg = (r.lit + r.read) / 2, tier = avg >= 62 ? "high" : avg >= 42 ? "mid" : "low";
  const stampColor = ["epic","saga","tragedy","pyrrhic"].includes(r.type) ? "var(--hero)" : ["cardboard","rout","cut"].includes(r.type) ? "var(--red)" : "var(--ink)";
  ui.biblio.unshift({key:f.setup.genre + "/" + f.setup.protag + "/" + f.setup.antag, no:ui.draft, title, type:r.O.name, lit:r.lit, read:r.read, live:f.live, cards:f.cards, who:`${f.hero.role} / ${f.villain.name}`});
  const fmt = n => (n > 0 ? "+" : n < 0 ? "−" : "±") + Math.abs(Math.round(n));
  const book = buildBook(f, r.type);
  ui.simR = SIM_ON(f.setup.genre) ? simRun(f) : null;
  if (ui.simR && book.retell && book.retell.card){ simPerkDefs(); const Cd = book.retell.card; Cd.simEv = ui.simR.ev; Cd.shape = ui.simR.shape; Object.assign(Cd, ui.simR.card); }
  if (book.retell && book.retell.card){ applyPerks(r, book.retell.card, f); title = synTitle(f, r, book.retell.card.fk); Object.assign(ui.biblio[0], {title, lit:r.lit, read:r.read}); }
  const byStage = {}; f.story.forEach(s => { byStage[s.si] = s; });
  const synopsis = STAGES.map((S, i) => {
    const s = byStage[i];
    if (!s) return f.end === "cut" && i > f.cutAt ? "" : `<li class="miss"><b>${S.name}.</b> Не случилось.</li>`;
    if (s.skipped) return `<li class="miss"><b>${S.name}.</b> <s>${esc(s.text)}</s> Вырезано автором.</li>`;
    return `<li class="a${S.act}"><b>${S.name}.</b> ${esc(s.text)}</li>`;
  }).join("");
  $("#view").innerHTML = `<section class="result">
    <div>
      <div class="label">Черновик №${ui.draft} · ${G.label} · ${esc(f.hero.role)} — ${esc(f.villain.name)}</div>
      <div class="booktitle">«${esc(title)}»</div>
      <div class="stamp" style="color:${stampColor}">${r.O.name}</div>
      <p class="typedesc">${r.O.desc}</p>
      <div class="review">${upick(REVIEWS[tier])}</div>
      <div class="scores">
        <div class="score"><div class="row"><span class="label">Литературность · критики</span><b>${r.lit}</b></div><div class="track"><i id="trL"></i></div></div>
        <div class="score"><div class="row"><span class="label">Читабельность · читатели</span><b>${r.read}</b></div><div class="track"><i id="trR"></i></div></div>
      </div>
      <div class="resbtns"><button class="btn primary" id="againBtn" type="button">Переписать этот сюжет</button><button class="btn" id="newBtn" type="button">Новая книга</button></div>
    </div>
    <div>
      ${SHOW_CHART ? `<div class="label">Кардиограмма сюжета</div>
      <div class="chartbox"><canvas id="chart" width="600" height="220" aria-label="График здоровья героя по ходу книги и злодея в финальной битве"></canvas>
        <div class="legend"><span><i style="background:var(--hero)"></i>${esc(f.hero.short)}</span><span><i style="background:var(--red)"></i>${esc(f.villain.name)} в финале</span><span>вертикали — границы актов</span></div></div>` : ""}
      <div class="label" style="margin-top:12px">Из чего сложилась оценка <span style="text-transform:none;letter-spacing:0">(каждая составляющая 0–100)</span></div>
      <ul class="notes">${r.notes.map(([n, a]) => `<li><span>${esc(n)}</span><span>${esc(a)}</span></li>`).join("")}</ul>
    </div>
  </section>
  ${SHOW_BOOK || !book.retell ? "" : synHTML(book, title, r)}<section class="book"${SHOW_BOOK || !book.retell ? "" : ' style="display:none"'}><div class="label">${esc(book.title)}</div><h2 class="booktitle">«${esc(title)}»</h2>
    <div class="skbar"><button type="button" class="btn small" id="skBtn" aria-pressed="${skOn()}">Подсветка навыков</button>
      <span class="sklegend">${SK_HL.map(([k, n]) => `<span><i class="skd-${k}"></i>${n}</span>`).join("")}</span></div>
    ${book.acts.map(a => `<h3>${esc(a.head)}</h3>${a.ps.map(p => `<p><span class="skf sk-style">${nameHL(skHTML(p), f)}</span></p>`).join("")}`).join("")}
    ${book.retell ? `<details class="retell"><summary>Пересказ: как движок понял историю</summary><p class="polti">${esc(book.retell.shape)}<br>${esc(book.retell.polti)}</p><p>${esc(book.retell.text)}</p>
      <details class="skel"><summary>Скелет: ${book.retell.dev.length ? "приёмы: " + esc(book.retell.dev.join(", ")) + (book.retell.link ? " (связаны)" : "") : "приёмов нет"}</summary>${book.retell.skel.map((a, i) => `<h4>${["Акт I","Акт II","Акт III"][i]}</h4><ol>${a.map(x => `<li>${esc(x.t)}${x.tag ? ` <em class="sk-t ${x.kind}">${esc(x.tag)}</em>` : ""}</li>`).join("")}</ol>`).join("")}</details></details>` : ""}</section>
  ${ui.biblio.length > 1 ? `<section class="biblio"><div class="label">Библиография за сессию</div><div class="tablewrap"><table>
    <tr><th>№</th><th>Название</th><th>Тип</th><th>Лит.</th><th>Чит.</th><th>Живость</th><th>Карт</th><th>Герой / злодей</th></tr>
    ${ui.biblio.slice(0, 12).map(b => `<tr><td>${b.no}</td><td>«${esc(b.title)}»</td><td>${b.type}</td><td>${b.lit}</td><td>${b.read}</td><td>${b.live}%</td><td>${b.cards}</td><td>${esc(b.who)}</td></tr>`).join("")}
  </table></div></section>` : ""}`;
  requestAnimationFrame(() => { $("#trL").style.width = r.lit + "%"; $("#trR").style.width = r.read + "%"; });
  if (SHOW_CHART) drawChart(f); synWire(); simLayout(f, r, title);
  ui.draft++; $("#draftNo").textContent = ui.draft;
  $("#againBtn").addEventListener("click", startFight);
  const bk = document.querySelector(".book"); bk.classList.toggle("sk-on", skOn());
  $("#skBtn").addEventListener("click", e => { const on = !bk.classList.contains("sk-on"); bk.classList.toggle("sk-on", on); e.currentTarget.setAttribute("aria-pressed", on); try { localStorage.setItem("bitva-skhl", on ? "1" : "0"); } catch(x){} });
  $("#newBtn").addEventListener("click", () => { ui.f = null; ui.dispFoe = null; $("#authorPanel").open = true; renderSetup(); });
}
function drawChart(f){
  const c = $("#chart"), dpr = window.devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
  c.width = w * dpr; c.height = h * dpr; const x = c.getContext("2d"); x.scale(dpr, dpr);
  const cs = getComputedStyle(document.documentElement), col = n => cs.getPropertyValue(n).trim();
  const total = Math.max(1, f.hist[f.hist.length - 1][2]), px = b => 6 + (w - 12) * b / total, py = v => 8 + (h - 22) * (1 - v);
  x.strokeStyle = col("--ink-faint"); x.lineWidth = 1; x.setLineDash([3, 4]);
  const actStart = [0, null, null];
  f.hist.forEach(p => { const a = STAGES[p[3]].act; if (a > 0 && actStart[a] == null) actStart[a] = p[2]; });
  actStart.forEach((b, a) => { if (a && b != null){ x.beginPath(); x.moveTo(px(b), 4); x.lineTo(px(b), h - 14); x.stroke(); } });
  [0.12, 0.35].forEach(v => { x.beginPath(); x.moveTo(6, py(v)); x.lineTo(w - 6, py(v)); x.stroke(); });
  x.setLineDash([]);
  x.fillStyle = col("--ink-soft"); x.font = "11px Literata, Georgia, serif";
  actStart.forEach((b, a) => { if (b != null) x.fillText("Акт " + ROMAN[a], px(b) + 4, h - 2); });
  [[0, "--hero"], [1, "--red"]].forEach(([k, cv]) => {
    x.strokeStyle = col(cv); x.lineWidth = 2.5; x.lineJoin = "round"; x.beginPath(); let on = false, lp = null;
    f.hist.forEach(p => { if (p[k] == null){ on = false; return; } const X = px(p[2]), Y = py(p[k]); on ? x.lineTo(X, Y) : x.moveTo(X, Y); on = true; lp = p; }); x.stroke();
    if (lp){ x.fillStyle = col(cv); x.beginPath(); x.arc(px(lp[2]), py(lp[k]), 4, 0, 7); x.fill(); }
  });
}

["hero","villain"].forEach(side => $("#f-"+side).addEventListener("click", () => targetClick(side)));
