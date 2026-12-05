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
  if ((genre === "fantasy" || genre === "detective") && act === 1 && L && L.length > 1 && f){
    const h = f.hero, low = f.si === 7 || (h && h.maxHp && h.hp / h.maxHp < 0.35) || (f.compDeaths || 0) > 0;
    const w = document.querySelector(".edb-photo .world, .world"); if (w) w.classList.toggle("rainy", !!low);
    return {im:L[low ? 1 : 0], act};
  }
  const w = document.querySelector(".world.rainy"); if (w) w.classList.remove("rainy");
  return _bgPickBg(genre, act);
};
