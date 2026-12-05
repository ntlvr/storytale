/* ===== v74: предметы из UI-кита PV на столе (кофейное кольцо, клякса, карандаш) ===== */
function edDeco(sel, cls, css){ const p = document.querySelector(sel); if (!p || p.querySelector(".ed-deco." + cls)) return; const d = document.createElement("span"); d.className = "ed-deco " + cls; d.setAttribute("aria-hidden", "true"); d.style.cssText = css; p.appendChild(d); }
const _kitRenderSetup = renderSetup;
renderSetup = function(){ _kitRenderSetup(); edDeco(".ed-ms", "pencil", "right:-46px;bottom:-54px;transform:rotate(8deg)"); edDeco(".ed-skl", "coffee", "right:-30px;bottom:-40px;transform:rotate(20deg)"); };
const _kitSimLayout = simLayout;
simLayout = function(f, r, title){ _kitSimLayout(f, r, title); const sec = document.querySelector(".edr"); if (sec) edrAnimate(sec); edDeco(".edr-page", "blot", "left:14px;bottom:18px;transform:rotate(-12deg)"); edDeco(".edr-note", "pencil", "right:-84px;bottom:-70px;transform:rotate(-14deg) scale(.8)"); edDeco(".edr-l", "coffee", "left:-40px;bottom:-30px;transform:rotate(40deg) scale(.8)"); };
const _kitEdIntro = edIntro;
edIntro = function(step){ _kitEdIntro(step); edDeco(".edi-pg.r", "coffee", "right:-10px;bottom:-14px;transform:rotate(-25deg)"); };
// фото сцен PV для типов битов
function sceneOfBeat(b, R){
  const fin = (ui.edBeats || []).find(x => x.kind === "finale");
  switch (b.kind){
    case "start": case "refuse": return b.kind === "start" ? "village" : "book";
    case "hook": case "death": return "fire";
    case "goal": return "oath";
    case "vtrace": return "shadow";
    case "react": return "army";
    case "hstep": return b.cond === "MEANS" ? "sword" : b.cond === "WEAK" ? "book" : b.cond === "ENTER" ? "gates" : "camp";
    case "join": case "argue": case "beat": return "camp";
    case "strike": return "betray";
    case "twist": return "book";
    case "mono": return "speech";
    case "finale": return R && R.meta && R.meta.deus ? "storm" : "duel";
    case "epi": return fin && fin.ok === false ? "throne" : "dawn";
    case "cut": return "thread";
  }
  return "camp";
}
/* ===== v75: синопсис с подсветкой навыков и мини-карточками персонажей ===== */
// v77: портреты попутчиков Фэнтези (лист PV): эльфийка, бард, гном, старый мастер = одноглазый ветеран; ворон и дракончик без фото
Object.assign(PT_IMG, {"c-elf":"art/cp-elf.jpg", "c-bard":"art/cp-bard.jpg", "c-dwarf":"art/cp-dwarf.jpg", "c-mentor":"art/cp-deserter.jpg", "c-raven":"art/cp-raven.jpg", "c-dragon":"art/cp-dragon.jpg"});
const CP_ROLE = {elf:"лучница", bard:"поёт и привирает", dwarf:"кузнец с топором", mentor:"старый вояка", raven:"птица", dragon:"детёныш дракона"};
function synPeople(f, R){
  const sim = SIM_ON(f.setup.genre) && ui.pre, HD = sim && SIMF_HEROES[f.setup.protag], VD = sim && SIMF_VILLAINS[f.setup.antag], P = HC(), A = VC(), L = [];
  if (HD){ L.push({k:"h", stem:HD.f.n, name:HD.full, role:P.role, arch:SIMF_ARCH[ui.pre.ha] && SIMF_ARCH[ui.pre.ha].name, line:"Хочет: " + ARCH_WANT[ui.pre.ha], photo:["h", f.setup.protag]});
    L.push({k:"c", stem:HD.close.f.n, name:capS(HD.close.full.n), role:"Дорогой человек героя"}); L.push({k:"c", stem:HD.elder.f.n, name:capS(HD.elder.full.n), role:"Наставник"}); }
  if (VD) L.push({k:"v", stem:VD.f.n, name:VD.full, role:A.role, arch:SIMF_ARCH[ui.pre.va] && SIMF_ARCH[ui.pre.va].name, line:"Настоящая цель: " + (R && R.meta && R.meta.aim ? R.meta.aim : "???"), photo:["v", f.setup.antag]});
  const seen = new Set(L.map(x => x.stem));
  (R && R.beats || []).forEach(b => { if (b.comp && !seen.has(b.comp)){ seen.add(b.comp);
    const g = f.setup.genre, cd = (COMPANIONS[g] || []).find(a => String(BOOK_NOUNS.ru["comp-" + g + "-" + a[0]] || a[1]).split("|")[0] === b.comp), id = cd ? cd[0] : "";
    const forms = cd ? String(BOOK_NOUNS.ru["comp-" + g + "-" + id] || "").split("|").slice(0, 5).filter(Boolean) : [b.comp], al = [...new Set(forms.flatMap(w => [w, capS(w)]))];
    L.push({k:"c", stem:b.comp, alias:al, name:capS(b.comp), role:"Попутчик" + (CP_ROLE[id] ? " · " + CP_ROLE[id] : ""), photo:PT_IMG["c-" + id] ? ["c", "c-" + id] : null}); } });
  return L;
}
function synHL(R, f){
  const PP = synPeople(f, R); ui.synPeople = PP;
  const stems = PP.flatMap(p => p.alias || [p.stem]).filter(Boolean).sort((a, b) => b.length - a.length).map(s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const re = stems.length ? new RegExp(`(?<![А-Яа-яЁё])((?:Сэр |сэр )?(?:${stems.join("|")})[а-яё]{0,3})(?![А-Яа-яЁё])`, "g") : null;
  const nameUp = t => re ? t.replace(re, m => { const mm = m.replace(/^[Сс]эр /, ""), p = PP.find(x => (x.alias || []).some(a => mm === a)) || PP.find(x => mm.startsWith(x.stem)); return p ? `<b class="nm ${p.k}" data-nm="${PP.indexOf(p)}" tabindex="0">${m}</b>` : m; }) : t;
  const bs = (R.beats || []).filter(b => b.text);
  if (!bs.length) return nameUp(esc(R.syn));
  return bs.map(b => `<span class="skt sk-${BEAT_SK[b.kind] || "plot"}">${nameUp(esc(b.text.replace(/\.\./g, ".")))}</span>`).join(" ");
}
function synPeek(root){
  let pk = document.getElementById("edPeek");
  if (!pk){ pk = document.createElement("div"); pk.id = "edPeek"; pk.className = "ed-peek"; pk.hidden = true; document.body.appendChild(pk); }
  const show = el => { const p = (ui.synPeople || [])[+el.dataset.nm]; if (!p) return;
    pk.innerHTML = `${p.photo ? `<div class="pk-ph">${edPhoto(p.photo[0], p.photo[1])}</div>` : `<div class="pk-ph none">${esc(p.name[0])}</div>`}<div class="pk-t"><b>${esc(p.name)}</b><small>${esc(p.role || "")}</small>${p.arch ? `<span class="pk-a">${esc(p.arch.toUpperCase())}</span>` : ""}${p.line ? `<p>${esc(p.line)}</p>` : ""}</div>`;
    pk.className = "ed-peek " + p.k; pk.hidden = false; const r = el.getBoundingClientRect(), w = 280;
    pk.style.left = Math.max(10, Math.min(r.left + scrollX - 20, scrollX + innerWidth - w - 10)) + "px"; pk.style.top = (r.bottom + scrollY + 8) + "px"; };
  root.addEventListener("mouseover", e => { const n = e.target.closest(".nm"); if (n) show(n); });
  root.addEventListener("mouseout", e => { if (e.target.closest(".nm")) pk.hidden = true; });
  root.addEventListener("focusin", e => { const n = e.target.closest(".nm"); if (n) show(n); });
  root.addEventListener("focusout", () => { pk.hidden = true; });
  root.addEventListener("click", e => { const n = e.target.closest(".nm"); if (n){ e.stopPropagation(); if (pk.hidden) show(n); else pk.hidden = true; } });
}
/* ===== v75: сочный финал — Web Animations ===== */
function edrAnimate(sec){
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const A = [], T = [], EO = "cubic-bezier(.2,.9,.25,1.15)", ES = "cubic-bezier(.16,1,.3,1)";
  const an = (el, kf, o) => { if (!el) return null; const a = el.animate(kf, Object.assign({fill:"both", easing:ES}, o)); A.push(a); return a; };
  const later = (ms, fn) => T.push(setTimeout(fn, ms));
  const cards = [...sec.querySelectorAll(".ebt")], step = Math.max(90, Math.min(170, 2200 / Math.max(1, cards.length)));
  sec.classList.add("anim");
  // заголовки актов и нити
  sec.querySelectorAll(".eact-h, .edr-bh .ed-tag").forEach((h, i) => an(h, [{opacity:0, transform:"translateY(-30px) rotate(-6deg)"}, {opacity:1, transform:"translateY(0) rotate(var(--r,0deg))"}], {duration:450, delay:i * 120, easing:EO}));
  sec.querySelectorAll(".ebts").forEach((o, i) => an(o, [{"--line":"0"}, {"--line":"1"}], {duration:10, delay:0}));
  // карточки вылетают по одной и прикалываются
  cards.forEach((c, i) => { const rot = ((i * 37) % 7 - 3) * 0.5, d = 300 + i * step;
    an(c, [{opacity:0, transform:`translate(${160 + (i % 3) * 40}px,-120px) rotate(${14 - (i % 5) * 6}deg) scale(1.25)`, filter:"drop-shadow(0 30px 24px #0009)"},
           {opacity:1, offset:.7, transform:`translate(0,4px) rotate(${rot - 1}deg) scale(1.02)`, filter:"drop-shadow(0 10px 10px #000a)"},
           {opacity:1, transform:`translate(0,0) rotate(${rot}deg) scale(1)`, filter:"drop-shadow(0 5px 6px #000a)"}], {duration:620, delay:d, easing:EO});
    an(c.querySelector(".ebt-pin"), [{transform:"translateY(-26px) scale(1.6)", opacity:0}, {transform:"translateY(0) scale(1)", opacity:1}], {duration:260, delay:d + 430, easing:EO});
    const p = c.querySelector(".ebt-p"); if (p) an(p, [{clipPath:"inset(0 100% 0 0)"}, {clipPath:"inset(0 0 0 0)"}], {duration:650, delay:d + 600, easing:"linear"});
    const tier = RARITY.findIndex(r => c.style.getPropertyValue("--bc") && r && RAR_C[r[0]] === c.style.getPropertyValue("--bc").trim());
    if (tier >= 4) later(d + 650, () => c.classList.add("glow"));
  });
  const tEnd = 300 + cards.length * step + 650;
  // нитки между актами натягиваются
  later(tEnd - 300, () => sec.querySelectorAll(".edr-str path").forEach(p => { const L = p.getTotalLength ? p.getTotalLength() : 400; p.style.strokeDasharray = L; an(p, [{strokeDashoffset:L}, {strokeDashoffset:0}], {duration:700, easing:ES}); }));
  // рукопись, стикеры, досье, записка
  an(sec.querySelector(".edr-ms"), [{opacity:0, transform:"translateY(60px) rotate(2deg)"}, {opacity:1, transform:"none"}], {duration:700, delay:tEnd - 200});
  sec.querySelectorAll(".edr-sc").forEach((s, i) => { an(s, [{opacity:0, transform:"translateY(-40px) rotate(8deg) scale(1.2)"}, {opacity:1, transform:"rotate(var(--r,0deg))"}], {duration:520, delay:tEnd + i * 160, easing:EO});
    const b = s.querySelector("b"), small = b && b.querySelector("small"), to = b ? parseInt(b.textContent) : 0;
    if (b){ const t0 = tEnd + 300 + i * 160; b.firstChild.nodeValue = "0"; later(t0, () => { const st = performance.now(), dur = 1300;
      const tick = now => { const k = Math.min(1, (now - st) / dur), e = 1 - Math.pow(1 - k, 3); if (b.firstChild) b.firstChild.nodeValue = String(Math.round(to * e)); if (k < 1 && !sec._skip) requestAnimationFrame(tick); else if (b.firstChild) b.firstChild.nodeValue = String(to); }; requestAnimationFrame(tick); }); b._to = to; } });
  an(sec.querySelector(".edr-dos"), [{opacity:0, transform:"translateX(80px) rotate(6deg)"}, {opacity:1, transform:"none"}], {duration:650, delay:tEnd + 350});
  an(sec.querySelector(".edr-note"), [{opacity:0, transform:"translateX(-80px) rotate(-6deg)"}, {opacity:1, transform:"none"}], {duration:650, delay:tEnd + 200});
  sec.querySelectorAll(".edr-note li").forEach((li, i) => an(li, [{clipPath:"inset(0 100% 0 0)"}, {clipPath:"inset(0 0 0 0)"}], {duration:420, delay:tEnd + 700 + i * 260, easing:"linear"}));
  // штамп падает с ударом и тряской
  const stp = sec.querySelector(".edr-stamp"), tStamp = tEnd + 1700;
  an(stp, [{opacity:0, transform:"rotate(-30deg) scale(3.2)"}, {opacity:1, offset:.75, transform:"rotate(-10deg) scale(.92)"}, {opacity:.9, transform:"rotate(-12deg) scale(1)"}], {duration:420, delay:tStamp, easing:"cubic-bezier(.5,0,.75,0)"});
  later(tStamp + 330, () => an(sec.querySelector(".edr-page"), [{transform:"translate(0,0)"}, {transform:"translate(-5px,3px) rotate(-.4deg)"}, {transform:"translate(4px,-2px) rotate(.3deg)"}, {transform:"translate(-2px,1px)"}, {transform:"translate(0,0)"}], {duration:320, easing:"ease-out", fill:"none"}));
  an(sec.querySelector(".edr-btns"), [{opacity:0, transform:"translateY(20px)"}, {opacity:1, transform:"none"}], {duration:500, delay:tStamp + 500});
  // «Пропустить»
  const sk = document.createElement("button"); sk.type = "button"; sk.className = "ed-btn sm edr-skip"; sk.textContent = "Пропустить ▸▸"; document.body.appendChild(sk);
  const done = () => { sec._skip = true; T.forEach(clearTimeout); A.forEach(a => { try { a.finish(); } catch(e){} });
    sec.querySelectorAll(".edr-sc b").forEach(b => { if (b._to != null && b.firstChild) b.firstChild.nodeValue = String(b._to); });
    cards.forEach(c => { const bc = c.style.getPropertyValue("--bc").trim(), tier = RARITY.findIndex(r => r && RAR_C[r[0]] === bc); if (tier >= 4) c.classList.add("glow"); });
    sec.querySelectorAll(".edr-str path").forEach(p => { p.style.strokeDasharray = ""; }); sk.remove(); };
  sk.addEventListener("click", done); later(tStamp + 900, () => sk.remove());
  const obs = new MutationObserver(() => { if (!sec.isConnected){ sk.remove(); obs.disconnect(); } }); obs.observe(document.getElementById("view"), {childList:true});
}
/* ===== v76: красный карандаш обводит выбор от руки ===== */
function penPath(seed, W, H){
  let s = seed; const r = () => (s = (s * 9301 + 49297) % 233280) / 233280;
  const a0 = -2.2 + r() * 0.8, turn = Math.PI * 2 + 0.35 + r() * 0.25, n = 46, pts = [], cx = W / 2, cy = H / 2;
  const wob = [r() * 6.28, r() * 6.28], amp = [0.012 + r() * 0.014, 0.008 + r() * 0.01];
  for (let i = 0; i <= n; i++){ const t = i / n, a = a0 + turn * t, shrink = 1 - t * 0.06;
    const rx = cx * (0.94 + amp[0] * 2 * Math.sin(a * 2 + wob[0])) * shrink, ry = cy * (0.9 + amp[1] * 2 * Math.sin(a * 3 + wob[1])) * shrink;
    pts.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); }
  return "M" + pts.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L");
}
function penAdd(el, animate){
  if (!el || el.querySelector(".pen")) return;
  el.insertAdjacentHTML("beforeend", `<svg class="pen" aria-hidden="true"></svg>`);
  const sv = el.querySelector(".pen"), W = Math.max(20, sv.clientWidth || sv.getBoundingClientRect().width), H = Math.max(20, sv.clientHeight || sv.getBoundingClientRect().height);
  const seed = Math.floor(Math.random() * 99999), d = penPath(seed, W, H), rot = (Math.random() * 10 - 5).toFixed(1), id = "pf" + seed;
  sv.setAttribute("viewBox", `0 0 ${W.toFixed(0)} ${H.toFixed(0)}`); sv.style.transform = `rotate(${rot}deg)`;
  sv.innerHTML = `<defs><filter id="${id}" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="${seed % 97}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2.2" xChannelSelector="R" yChannelSelector="G" result="d"/><feComposite in="d" in2="n" operator="arithmetic" k1="0" k2="1" k3="-0.35" k4="0.1"/></filter></defs>
    <g filter="url(#${id})"><path class="pen-a" d="${d}"/><path class="pen-b" d="${d}" transform="translate(1 1.4)"/></g>`;
  sv.querySelectorAll("path").forEach((p, i) => { const L = Math.ceil(p.getTotalLength()) + 2; p.style.strokeDasharray = L; p.style.strokeDashoffset = 0;
    if (animate) p.animate([{strokeDashoffset:L}, {strokeDashoffset:0}], {duration:460 + i * 60, delay:i * 30, easing:"cubic-bezier(.25,.8,.3,1)", fill:"backwards"}); });
}
function penErase(el){ const sv = el && el.querySelector(".pen"); if (!sv) return Promise.resolve();
  const a = sv.animate([{opacity:1, filter:"blur(0)"}, {opacity:0, filter:"blur(1.5px)", transform:sv.style.transform + " scale(1.04)"}], {duration:150, easing:"ease-in", fill:"forwards"});
  return a.finished.catch(() => {}); }
document.addEventListener("click", e => {
  const b = e.target.closest(".ed .pt2, .ed .gn2:not([disabled])"); if (!b || b._pass || b.classList.contains("sel")) return;
  ui.penNew = b.classList.contains("gn2") ? "g:" + b.dataset.g : b.dataset.side + ":" + b.dataset.id;
  const old = document.querySelector(b.classList.contains("gn2") ? ".ed .gn2.sel" : `.ed .pt2.${b.dataset.side}.sel`); if (!old || !old.querySelector(".pen")) return;
  e.stopImmediatePropagation(); e.preventDefault(); penErase(old).then(() => { b._pass = true; b.click(); });
}, true);
const _penRenderSetup = renderSetup;
renderSetup = function(){ _penRenderSetup();
  const first = !ui.penDone; ui.penDone = true;
  document.querySelectorAll(".ed .gn2.sel, .ed .pt2.sel").forEach(el => { const k = el.classList.contains("gn2") ? "g:" + el.dataset.g : el.dataset.side + ":" + el.dataset.id; penAdd(el, first || k === ui.penNew); });
  ui.penNew = null; };
// v77: фоны Фэнтези по актам (лист PV); во 2 акте «низшая точка» = ливень 2-2: Главное испытание, герой ниже 35% или погиб попутчик
const _bgPickBg = pickBg;
pickBg = function(genre, act){
  const L = ART.bgv[genre] && ART.bgv[genre][act], f = ui.f;
  if (genre === "fantasy" && act === 1 && L && L.length > 1 && f){
    const h = f.hero, low = f.si === 7 || (h && h.maxHp && h.hp / h.maxHp < 0.35) || (f.compDeaths || 0) > 0;
    const w = document.querySelector(".edb-photo .world, .world"); if (w) w.classList.toggle("rainy", !!low);
    return {im:L[low ? 1 : 0], act};
  }
  const w = document.querySelector(".world.rainy"); if (w) w.classList.remove("rainy");
  return _bgPickBg(genre, act);
};
/* ===== v79: уникальные карточки битов, фото без повторов, три оценки качества ===== */
const bHash = t => { let h = 7; for (const c of String(t || "")) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h; };
function compIdByName(g, name){ const cd = (COMPANIONS[g] || []).find(a => String(BOOK_NOUNS.ru["comp-" + g + "-" + a[0]] || a[1]).split("|")[0] === name); return cd ? cd[0] : ""; }
const BT_POOL = {
  "start.g":["Сильное начало","Яркий пролог","Мир на ладони"], "start.b":["Вялое начало","Скучный пролог"], "start":["Начало","Тихая жизнь","Пока всё спокойно"],
  hook:["Беда на пороге","Гром среди ясного неба","Конец спокойной жизни","Ночь, когда всё началось"],
  "goal.avenge":["Клятва мести","Кровь за кровь","Счёт к злодею"], "goal.ransom":["Выкуп","Цена за близкого","Торг"], "goal.swap":["Обмен","Последняя цена","Жизнь за жизнь"], "goal.free_all":["Свободу всем","Ни одного пленника","Открытые клетки"], "goal.steal":["Тихая кража","Из-под носа","Ночной вор"], "goal.expose":["Правда наружу","Долина должна знать","Улики"], "goal.unite":["Одно знамя","Вся долина","Союз хуторов"], "goal.lead_out":["Исход","Через перевал","Дорога прочь"], "goal.stop_plan":["Разгадать замысел","Пока не поздно","Чужой план"], "goal.legacy":["Дело наставника","Наследство","Недописанное"], goal:["Герой решается","Путь выбран","Дело чести"],
  refuse:["Герой медлит","Не моя война","Шаг назад"],
  FIND:["По следу","Карта и слухи","Где он прячется"], WEAK:["Слабое место врага","Ахиллесова пята","Тайна злодея"], ARMY:["Плечом к плечу","Знамя поднято","Союзники"],
  ENTER:["В логово","За стену","Чёрный ход"], PRICE:["Выкуп собран","Последние деньги","Цена свободы"], INSIDE:["Свой человек","Весточка изнутри","Ключи от решётки"], ALLY:["Новый союзник","Рука помощи","Не в одиночку"], PROOF:["Улика","Свидетель","Доказательство"], ROAD:["Тропа найдена","Через горы","Путь открыт"], PEOPLE:["Люди согласны","Узлы собраны","Пора уходить"], PLAN:["Замысел раскрыт","Картина сложилась","Вот что он задумал"], LEGACY:["Дело наставника","Записи старика","Наследство"], MEANS:["Оружие найдено","Клинок для врага","Ключ к победе"],
  rare:["Неожиданный ход","Ход конём","Никто не ждал"], fail:["Осечка","Мимо цели","Тупик","Не вышло"],
  vtrace:["Тень злодея","Чужая игра","Шёпот в темноте","Следы на снегу"], "vtrace.last":["Злодей у цели","Часы тикают"],
  "strike.c":["Удар в больное","По старой ране","Яд сомнения"], "strike.res":["Не поддался","Выстоял"], strike:["Натиск злодея","Набег","Осада","Засада"],
  twist:["Сюжетный поворот","Маски сброшены","Всё было иначе"], beat:["Победа над собой","Перелом","Другой человек"],
  "argue.g":["Отличный диалог","Слово в лоб","Правда у костра"], argue:["Разговор у костра","Спор в пути"],
  join:["Встреча компаньона","Новый попутчик","Нас стало больше"], death:["Потеря друга","Цена победы","Пустое место у костра"],
  react:["Злодей огрызается","Ответный удар","Злодей замечает"], finale:["Решающий бой","Лицом к лицу","Последняя схватка"], "finale.x":["Проигранный бой","Тьма побеждает"],
  epi:["Что было потом","Новый рассвет","Тихий эпилог"], "epi.x":["Что осталось","Пепел"]};
// v96: запасные названия для «@»-карточек, чтобы в одной книге не было трёх «Спутник выручает»
const BT_ALT = {"Спутник выручает":["Плечо друга", "Не в одиночку", "Помощь в пути", "Вовремя рядом"], "Тень прошлого":["Старый долг", "Эхо прошлого", "Из глубины лет"], "Цена хода":["Дорогая цена", "Чем заплачено", "Жертва ради цели"]};
function beatPoolKey(b, R, S, lab){
  switch (b.kind){
    case "start": return S.style >= 7 ? "start.g" : S.style <= 3 ? "start.b" : "start";
    case "goal": return BT_POOL["goal." + R.meta.goal] ? "goal." + R.meta.goal : "goal";
    case "hstep": if (!b.ok) return "fail"; if (b.rare) return /прошл|отц|мат|детств|юност/i.test(b.text) ? "@Тень прошлого" : /жертв|цен[аоуы]/i.test(b.text) ? "@Цена хода" : b.comp ? "@Спутник выручает" : "rare"; return b.cond;
    case "vtrace": return b.dangle ? null : b.last ? "vtrace.last" : "vtrace";
    case "strike": return R.meta.vCun ? (b.res ? "strike.res" : "strike.c") : "strike";
    case "argue": return S.dialog >= 7 ? "argue.g" : "argue";
    case "join": return b.comp ? "@" + capS(b.comp) + " в отряде" : "join";
    case "finale": return R.meta.deus ? null : b.ok === false ? "finale.x" : "finale";
    case "epi": { const fin = R.beats.find(x => x.kind === "finale"); return fin && fin.ok === false ? "epi.x" : "epi"; }
    case "hook": case "refuse": case "twist": case "beat": case "death": case "react": return b.kind;
  }
  return null;
}
const _v79BeatInfo = beatInfo;
beatInfo = function(b, R, S){
  const x = _v79BeatInfo(b, R, S); if (!R || !S) return x;
  if (b._lab){ x[0] = b._lab; return x; }
  if (ui._btR !== R){ ui._btR = R; ui._btUsed = new Set(); ui._btSalt = Math.floor(Math.random() * 997); }
  const key = beatPoolKey(b, R, S, x[0]); let lab = x[0];
  if (key && key[0] === "@"){ lab = key.slice(1); const A = BT_ALT[lab]; if (A && ui._btUsed.has(lab)){ const h = bHash(b.text + b.si) + (ui._btSalt || 0); for (let i = 0; i < A.length; i++){ const c = A[(h + i) % A.length]; if (!ui._btUsed.has(c)){ lab = c; break; } } } }
  else if (key && BT_POOL[key]){ const P = BT_POOL[key], h = bHash(b.text + b.si + b.kind) + (ui._btSalt || 0); lab = P[h % P.length];
    for (let i = 0; i < P.length && ui._btUsed.has(lab); i++) lab = P[(h + i + 1) % P.length]; }
  ui._btUsed.add(lab); b._lab = lab; x[0] = lab; return x;
};
// фото на карточках: кандидаты по типу бита, без повторов в одной книге; попутчики и злодей своими портретами
const SC_ALL = ["village","fire","oath","shadow","army","book","sword","camp","gates","betray","speech","duel","storm","thread","dawn","throne"];
function edrPhotos(EB, R, f){
  const used = new Set(), g = f.setup.genre, fin = EB.find(x => x.kind === "finale");
  const cp = b => { const id = b.comp && compIdByName(g, b.comp); return id && PT_IMG["c-" + id] ? "@" + PT_IMG["c-" + id] : null; };
  const vp = PT_IMG[f.setup.antag] ? "@" + PT_IMG[f.setup.antag].replace(/\?.*$/, "") : null;
  const C = b => { switch (b.kind){
    case "start": return ["village","dawn"]; case "hook": return ["fire","storm"]; case "goal": return ["oath","sword"]; case "refuse": return ["thread","book","village"];
    case "vtrace": return ["shadow","thread","speech"]; case "react": return ["army","betray"];
    case "hstep": if (!b.ok) return ["storm","thread"]; if (b.rare) return [cp(b),"book","speech"];
      return ({MEANS:["sword","gates"], WEAK:["book","shadow"], ENTER:["gates","throne"], FIND:["thread","shadow","camp"], ARMY:["army","camp"], PRICE:["camp","village"], INSIDE:["gates","speech"], ALLY:["speech","army","camp"], PROOF:["book","thread"], ROAD:["dawn","camp","thread"], PEOPLE:["speech","village"], PLAN:["book","shadow","thread"], LEGACY:["book","oath"]})[b.cond] || ["camp"];
    case "join": return [cp(b),"camp"]; case "argue": return ["camp",cp(b)]; case "beat": return ["dawn","oath","camp"]; case "death": return [cp(b),"fire","storm"];
    case "strike": return ["betray","army","fire"]; case "twist": return ["shadow","book","betray"]; case "mono": return [vp,"speech"];
    case "finale": return R && R.meta && R.meta.deus ? ["storm","duel"] : ["duel","throne"]; case "epi": return fin && fin.ok === false ? ["throne","village"] : ["dawn","village"];
    case "cut": return ["thread"]; } return []; };
  EB.forEach(b => { const L = C(b).filter(Boolean); let pick = L.find(x => !used.has(x)) || SC_ALL.find(x => !used.has(x)) || L[0] || "book"; used.add(pick);
    b.ph = pick[0] === "@" ? pick.slice(1) : "art/sc/" + pick + ".jpg"; b.phPortrait = pick[0] === "@"; });
}
// три оценки качества: производные от навыков и уже посчитанных перков, движок не трогаем
function edrQual(R, r, f){
  const S = f.setup.skills, P = k => r.perks.find(p => p.k === k), good = k => P(k) && !P(k).bad, bad = k => P(k) && P(k).bad, EB = ui.edBeats || [];
  const n = k => EB.filter(b => b.kind === k).length, rare = EB.filter(b => b.kind === "hstep" && b.rare && b.ok).length, dangles = EB.filter(b => b.kind === "vtrace" && /Оборванная/.test(b.lab)).length;
  const cl = x => Math.max(1, Math.min(10, Math.round(x * 10) / 10));
  const Q = [
    ["Мир", cl(S.creativity * 0.6 + S.style * 0.4 + Math.min(2, rare) * 0.4 + (good("fresh") ? 0.5 : 0) + (good("compmem") ? 0.3 : 0) - (R.meta.deus ? 1 : 0)),
      "Лор и вселенная: насколько мир живой и свой. Считается от Креативности (60%) и Стиля (40%), плюс неожиданные ходы и памятные спутники, минус «бог из машины»."],
    ["Персонажи", cl(S.chars * 0.6 + S.dialog * 0.4 + (n("beat") ? 0.7 : 0) + (good("argue") ? 0.4 : 0) + (good("vmono") ? 0.4 : 0) + (n("death") ? 0.3 : 0) - (bad("mono") || R.ev.includes("mono") ? 0.7 : 0)),
      "Живые ли герой и злодей. От Персонажей (60%) и Диалогов (40%), плюс внутренняя арка героя, спор у костра, голос злодея и цена потерь, минус монолог по бумажке."],
    ["Интрига", cl(S.plot * 0.6 + S.creativity * 0.4 + (good("gun") ? 0.8 : 0) + (good("payoff") ? 0.5 : 0) + (n("twist") ? 0.3 : 0) - dangles * 0.8 - (R.meta.deus ? 1.2 : 0) - (bad("nouse") ? 0.5 : 0) - (n("cut") ? 2 : 0)),
      "Связность, повороты и напряжение. От Сюжета (60%) и Креативности (40%), плюс выстрелившее ружьё и поворот, минус оборванные нити, «бог из машины» и обрыв рукописи."]];
  const word = v => v < 4 ? "слабо" : v < 6 ? "сносно" : v < 8 ? "крепко" : "блестяще";
  Q.forEach(([t, v, d], i) => { SYN_TIPS["q" + i] = `<div class="tip-h">${t}: ${v.toFixed(1)} из 10</div><p>${esc(d)}</p>`; });
  return `<div class="edr-q">${Q.map(([t, v], i) => `<div class="pp edr-qi" data-tip="q${i}" role="button" tabindex="0" style="--r:${[-1.2, .8, -.5][i]}deg;--v:${v * 10}%"><span class="pin"></span><span class="q-t">${t}</span><b>${v.toFixed(1)}</b><em><i></i></em><small>${word(v)}</small></div>`).join("")}</div>`;
}
// v84: стартовый фон акта I по герою (manifest bg "fantasy@<protag>"), рыцарь остаётся в замке
const _v84PickBg = pickBg;
pickBg = function(genre, act){
  if (act === 0 && ui.protag){ const L = ART.bgv[genre + "@" + ui.protag]; if (L && L[0] && L[0].length) return {im:L[0][0], act:0}; }
  return _v84PickBg(genre, act);
};
// v86: фон акта II по событию этапа: миньон → его место, встреча со злодеем → подступы к логову, новый попутчик → таверна; низшая точка = ливень (как было)
const _v86PickBg = pickBg;
pickBg = function(genre, act){
  const f = ui.f;
  if (act === 1 && f && genre === "fantasy"){
    const h = f.hero, low = f.si === 7 || (h && h.maxHp && h.hp / h.maxHp < 0.35) || (f.compDeaths || 0) > 0;
    if (!low){
      const foe = ui.dispFoe, B = ui.book, cur = B && B.cur;
      let key = foe && foe.minion ? "@" + foe.minion : foe && foe.boss ? "@lair-" + ui.antag : cur && (cur.ex || []).some(x => x.k === "join") ? "@tavern" : null;
      if (key) ui.bgStage = {si:f.si, key}; else if (ui.bgStage && ui.bgStage.si === f.si) key = ui.bgStage.key;
      const L = key && ART.bgv[genre + key];
      if (L && L[0] && L[0].length){ const w = document.querySelector(".world.rainy"); if (w) w.classList.remove("rainy"); return {im:L[0][0], act:1, ground:({"@guard":107})[key]}; }
    }
  }
  return _v86PickBg(genre, act);
};
