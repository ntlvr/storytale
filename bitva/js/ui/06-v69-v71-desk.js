/* ===== v69: экран выбора по рефу PV — комната писателя, рамки с золотом, список жанров, галереи портретов ===== */
const GENRE_ICON = {fantasy:"🐉", detective:"🔍", adventure:"⛰️", romance:"❤️", horror:"💀", drama:"🎭", scifi:"🪐", dystopia:"👁️"};
function portraitKind(side, id){ const C = CC(), o = side === "h" ? C.heroes[id] : C.foes[id]; return [ui.genre + "-" + id, o.sprite || o.base]; }
function drawPortrait(cv, side, id, now){
  const g = cv.getContext("2d"), w = cv.width, h = cv.height; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, w, h); g.imageSmoothingEnabled = false;
  const keys = portraitKind(side, id); let kind = keys.find(k => ART.spr[k]);
  const sc = w / 30; g.scale(sc, sc); // в кадре ~30×38 единиц сцены: голова и корпус крупно
  const cx = 15, fy = 44, dir = side === "h" ? 1 : -1;
  if (kind){ const art = ART.spr[kind], idle = art.idle || [0], fr = idle[Math.floor(now / 520) % idle.length];
    g.save(); g.translate(cx, fy); if (dir < 0) g.scale(-1, 1); g.drawImage(art.im, fr * art.fw, 0, art.fw, art.fh, -art.ax / K, -art.ay / K, art.fw / K, art.fh / K); g.restore(); }
  else { kind = keys.map(k => MINION_FALLBACK[k] || k).find(k => SPR[k]) || "common"; const p = painter(g, cx, fy, dir, false); SPR[kind](p, now, "idle", 1); }
}
function setupTick(){
  const cvs = document.querySelectorAll(".cys canvas[data-pid], .ed canvas[data-pid]"); if (!cvs.length){ ui.setupAnim = 0; return; }
  const now = performance.now(); cvs.forEach(c => drawPortrait(c, c.dataset.side, c.dataset.pid, now));
  ui.setupAnim = setTimeout(setupTick, 260);
}
function setupLogline(){
  const P = HC(), A = VC();
  if (SIM_ON(ui.genre) && SIMF_HEROES[ui.protag] && SIMF_VILLAINS[ui.antag]){ const HD = SIMF_HEROES[ui.protag], VD = SIMF_VILLAINS[ui.antag];
    return `${HD.full}, ${P.role.toLowerCase()}, ещё не знает, что ${VD.full} уже ${VD.f.gen === "f" ? "начала" : "начал"} свою игру. Чем она кончится, решит автор.`; }
  return `${P.name} против: ${A.name}. Чем кончится эта история, решит автор.`;
}
function renderSetup(){
  fixCast();
  const sheet = $("#sheet"); sheet.classList.add("mode-setup");
  $("#world").classList.add("calm"); $("#wcenter").textContent = ""; wv.st = {hero:fstate(), villain:fstate()}; hudNames();
  const C = CC(), P = HC(), A = VC(), act = ACTIVE_GENRES || BASE_G;
  const gl = BASE_G.filter(k => GENRES[k]).map(k => { const on = act.includes(k), sel = k === ui.genre;
    return `<li><button type="button" class="gn${sel ? " sel" : ""}" data-g="${k}"${on ? "" : " disabled"} aria-pressed="${sel}"><span class="gi" aria-hidden="true">${GENRE_ICON[k] || "✦"}</span><span>${esc(GENRES[k].label)}</span>${on ? "" : `<small>скоро</small>`}</button></li>`; }).join("");
  const gal = (side, obj, cur) => Object.entries(obj).map(([id, o]) => `<button type="button" class="pt${id === cur ? " sel" : ""}" data-side="${side}" data-id="${id}" aria-pressed="${id === cur}" title="${esc(o.name)}, ${esc(o.role.toLowerCase())}"><canvas width="120" height="150" data-side="${side}" data-pid="${id}"></canvas></button>`).join("");
  $("#view").innerHTML = `<section class="cys">
    <div class="gf cys-title"><h2><span aria-hidden="true">☾</span> Новая книга</h2><p>Выбери жанр, героя и злодея.</p></div>
    <div class="gf cys-genre"><h3><span aria-hidden="true">📖</span> Жанр</h3><ul class="gl">${gl}</ul></div>
    <div class="gf cys-gal"><h3><span aria-hidden="true">🗡️</span> Герой</h3>
      <div class="gal"><button type="button" class="ga" data-side="h" data-d="-1" aria-label="Предыдущий герой">◀</button><div class="gal-in">${gal("h", C.heroes, ui.protag)}</div><button type="button" class="ga" data-side="h" data-d="1" aria-label="Следующий герой">▶</button></div>
      <div class="gal-cap"><b>${esc(P.name)}</b> ${esc(P.role.toLowerCase())}</div></div>
    <div class="gf cys-gal v"><h3><span aria-hidden="true">💀</span> Злодей</h3>
      <div class="gal"><button type="button" class="ga" data-side="v" data-d="-1" aria-label="Предыдущий злодей">◀</button><div class="gal-in">${gal("v", C.foes, ui.antag)}</div><button type="button" class="ga" data-side="v" data-d="1" aria-label="Следующий злодей">▶</button></div>
      <div class="gal-cap"><b>${esc(A.name)}</b> ${esc(A.role.toLowerCase())}</div></div>
    <div class="gf cys-log"><p>${esc(setupLogline())}</p></div>
    <div class="cys-go"><button type="button" class="gbtn" id="startBtn">✦ Начать историю ✦</button><button type="button" class="glink" id="skillsBtn">Навыки автора</button></div>
  </section>`;
  const pickSide = (side, id) => { if (side === "h") ui.protag = id; else ui.antag = id; fixCast(); saveSetup(); setGenre(); renderSetup(); };
  document.querySelectorAll(".cys .gn:not([disabled])").forEach(b => b.addEventListener("click", () => { ui.genre = ui.g1 = b.dataset.g; ui.g2 = ""; fixCast(); saveSetup(); setGenre(); renderSetup(); }));
  document.querySelectorAll(".cys .pt").forEach(b => b.addEventListener("click", () => pickSide(b.dataset.side, b.dataset.id)));
  document.querySelectorAll(".cys .ga").forEach(b => b.addEventListener("click", () => { const side = b.dataset.side, ids = Object.keys(side === "h" ? C.heroes : C.foes), cur = side === "h" ? ui.protag : ui.antag;
    pickSide(side, ids[(ids.indexOf(cur) + +b.dataset.d + ids.length) % ids.length]); }));
  $("#startBtn").addEventListener("click", () => { sheet.classList.remove("mode-setup"); SIM_ON(ui.genre) ? showIntro() : startFight(); });
  $("#skillsBtn").addEventListener("click", () => { const ap = $("#authorPanel"); ap.open = true; ap.scrollIntoView({behavior:"smooth", block:"start"}); });
  clearTimeout(ui.setupAnim); setupTick();
}

/* ===== v70: экран выбора «стол редактора» по рефу PV — пробковая доска, досье, красный карандаш ===== */
(function(){ try { if (!document.getElementById("edFonts")){ const l = document.createElement("link"); l.id = "edFonts"; l.rel = "stylesheet";
  l.href = "https://fonts.googleapis.com/css2?family=Oswald:wght@500;700&family=PT+Mono&display=swap"; document.head.appendChild(l); } } catch(e){} })();
const PT_IMG = {knight:"art/pt-knight.jpg?v2", shepherd:"art/pt-shepherd.jpg?v2", archer:"art/pt-archer.jpg?v2", wizard:"art/pt-wizard.jpg", darkknight:"art/pt-darkknight.jpg?v2", orc:"art/pt-orc.jpg?v2"};
const ED_SK = [["creativity","Креативность","✒️"],["plot","Сюжет","📖"],["chars","Персонажи","💡"],["dialog","Диалоги","💬"],["style","Стиль","🎭"]];
// v77: старые фотокарточки, у каждого свой лёгкий наклон
const OPH_T = {knight:-1.2, shepherd:0.9, archer:-0.6, wizard:1.1, darkknight:-0.9, orc:0.7};
function edPhoto(side, id, big){
  const src = (ui.genre === "fantasy" || ui.genre === "detective" || ui.genre === "drama") && PT_IMG[id];
  return src ? `<span class="oph" style="--t:${OPH_T[id] || 0}deg"><img src="${src}" alt="" loading="lazy"></span>` : `<canvas width="120" height="150" data-side="${side}" data-pid="${id}" class="ed-spr"></canvas>`;
}
function edRows(rows){ return rows.map(([k, v, t]) => `<div class="ed-f"><span>${k}:</span>${t === "stamp" ? `<b class="stamp2">${esc(v)}</b>` : `<i data-full="${esc(v)}">${esc(v)}</i>`}</div>`).join(""); }
function edStrings(){
  const svg = document.querySelector(".ed-str"), box = document.querySelector(".ed"); if (!svg || !box) return;
  const B = box.getBoundingClientRect(), P = sel => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2 - B.left, r.top + 6 - B.top]; };
  const pairs = [[".ed-gen .pin", ".ed-tag.h .pin"], [".ed-tag.h .pin", ".ed-dh .pin"], [".ed-tag.v .pin", ".ed-dv .pin"], [".pt2.h.sel .pin", ".ed-tag.v .pin"]];
  svg.setAttribute("viewBox", `0 0 ${B.width} ${B.height}`);
  svg.innerHTML = pairs.map(([a, b]) => { const p = P(a), q = P(b); if (!p || !q || innerWidth < 760) return "";
    const mx = (p[0] + q[0]) / 2, my = Math.max(p[1], q[1]) + 26; return `<path d="M${p[0]} ${p[1]} Q${mx} ${my} ${q[0]} ${q[1]}"/>`; }).join("");
}
function renderSetup(){
  fixCast();
  const sheet = $("#sheet"); sheet.classList.add("mode-setup", "mode-ed");
  $("#world").classList.add("calm"); wv.st = {hero:fstate(), villain:fstate()}; hudNames();
  const C = CC(), P = HC(), A = VC(), act = ACTIVE_GENRES || BASE_G, S = ui.skills, sim = SIM_ON(ui.genre);
  const HD = sim && SIMF_HEROES[ui.protag], VD = sim && SIMF_VILLAINS[ui.antag];
  const gl = BASE_G.filter(k => GENRES[k]).map(k => { const on = act.includes(k), sel = k === ui.genre;
    return `<li><button type="button" class="gn2${sel ? " sel" : ""}" data-g="${k}"${on ? "" : " disabled"} aria-pressed="${sel}"><span class="gi" aria-hidden="true">${GENRE_ICON[k] || "✦"}</span><span class="gt">${esc(GENRES[k].label)}</span>${on ? "" : `<span class="lk" aria-label="закрыто">🔒</span>`}</button></li>`; }).join("");
  const row = (side, obj, cur) => Object.entries(obj).map(([id, o], i) => `<button type="button" class="pt2 ${side}${id === cur ? " sel" : ""}" data-side="${side}" data-id="${id}" aria-pressed="${id === cur}" style="--r:${[-1.5, 1, -0.5][i % 3]}deg" title="${esc(o.name)}, ${esc(o.role.toLowerCase())}"><span class="pin"></span>${edPhoto(side, id)}<span class="pt-cap">${esc(o.name)}</span></button>`).join("");
  // характер, желание и цель роллятся только после «Начать историю» (окно edIntro перед боем)
  const hRows = [["Имя", HD ? HD.full : P.name], ["Роль", P.role]];
  const vRows = [["Имя", VD ? VD.full : A.name], ["Роль", A.role]];
  $("#view").innerHTML = `<section class="ed"><svg class="ed-str" aria-hidden="true"></svg>
    <div class="pp ed-gen" style="--r:-1deg"><span class="pin"></span><h3>Жанры</h3><ul>${gl}</ul></div>
    <div class="ed-gal">
      <div class="ed-tag h pp"><span class="pin"></span>Герой</div><div class="ed-row">${row("h", C.heroes, ui.protag)}</div>
      <div class="ed-tag v pp"><span class="pin"></span>Злодей</div><div class="ed-row">${row("v", C.foes, ui.antag)}</div></div>
    <div class="ed-dos">
      <div class="pp ed-dh" style="--r:.6deg"><span class="pin"></span><div class="ed-ph">${edPhoto("h", ui.protag, true)}</div><div class="ed-fs">${edRows(hRows)}
        <p class="ed-note">характер определится, когда начнёшь историю</p></div></div>
      <div class="pp ed-dv" style="--r:-.8deg"><span class="pin"></span><div class="ed-ph">${edPhoto("v", ui.antag, true)}</div><div class="ed-fs">${edRows(vRows)}<p class="ed-note">план злодея откроется в самом конце</p></div></div></div>
    <div class="pp ed-skl" style="--r:.4deg"><h3>Навыки автора</h3>${ED_SK.map(([k, n, ic]) => `<div class="sk2"><span class="sk2-i" aria-hidden="true">${ic}</span><span class="sk2-n">${n}</span>
      <span class="sk2-b" role="group" aria-label="${n}: ${S[k]} из 10">${Array.from({length:10}, (_, i) => `<button type="button" data-sk="${k}" data-v="${i + 1}" class="${i < S[k] ? "on" : ""}" aria-label="${n} ${i + 1}"></button>`).join("")}</span><b>${S[k]}</b></div>`).join("")}</div>
    <div class="ed-ms"><span class="clip" aria-hidden="true"></span><p>${esc(setupLogline())}</p><svg class="pencil" viewBox="0 0 300 40" aria-hidden="true"><path d="M8 26 C 80 14, 170 16, 292 22"/></svg></div>
    <div class="ed-go"><button type="button" class="ed-btn" id="startBtn">Начать историю</button></div>
  </section>`;
  // досье печатается на машинке, если выбор поменялся
  const key = simPreKey();
  if (ui.edKey !== key){ ui.edKey = key; const its = [...document.querySelectorAll(".ed-dos i[data-full]")]; its.forEach(x => { x._ty = edGhost(x, x.dataset.full); });
    document.querySelectorAll(".ed-dos .stamp2").forEach((s, i) => { s.style.animationDelay = (0.35 + i * 0.25) + "s"; s.classList.add("slam"); });
    (async () => { for (const x of its){ const t = x.dataset.full; for (let i = 1; i <= t.length; i += 2){ if (!x.isConnected) return; (x._ty || x).textContent = t.slice(0, i); await new Promise(r => setTimeout(r, 9)); } (x._ty || x).textContent = t; } })(); }
  const redo = () => { saveSetup(); setGenre(); renderSetup(); };
  document.querySelectorAll(".ed .gn2:not([disabled])").forEach(b => b.addEventListener("click", () => { ui.genre = ui.g1 = b.dataset.g; ui.g2 = ""; fixCast(); redo(); }));
  document.querySelectorAll(".ed .pt2").forEach(b => b.addEventListener("click", () => { if (b.dataset.side === "h") ui.protag = b.dataset.id; else ui.antag = b.dataset.id; fixCast(); redo(); }));
  document.querySelectorAll(".sk2-b button").forEach(b => b.addEventListener("click", () => { ui.skills[b.dataset.sk] = +b.dataset.v; ui.skills = normSkills(ui.skills); try { renderSkills && renderSkills(); } catch(e){} redo(); }));
  $("#startBtn").addEventListener("click", () => { sheet.classList.remove("mode-setup"); edIntro(); });
  clearTimeout(ui.setupAnim); setupTick(); requestAnimationFrame(edStrings);
  if (!ui.edWired){ ui.edWired = true; addEventListener("resize", () => requestAnimationFrame(edStrings)); }
}

/* ===== v71: экран итога «стол редактора» по рефу PV ===== */
function edWireTips(root){
  let tip = document.getElementById("synTip");
  if (!tip){ tip = document.createElement("div"); tip.id = "synTip"; tip.className = "syn-tip"; tip.setAttribute("role", "dialog"); tip.hidden = true; document.body.appendChild(tip);
    document.addEventListener("click", e => { if (!e.target.closest("#synTip") || e.target.closest(".syn-tip-x")) tip.hidden = true; });
    document.addEventListener("keydown", e => { if (e.key === "Escape") tip.hidden = true; }); }
  root.addEventListener("click", e => { const t = e.target.closest("[data-tip]"), h = t && SYN_TIPS[t.dataset.tip]; if (!h) return; e.stopPropagation();
    tip.innerHTML = `<button type="button" class="syn-tip-x" aria-label="Закрыть">×</button>` + h; tip.hidden = false; tip.classList.toggle("ed-tip", !!root.closest(".ed")); tip.style.setProperty("--rc", t.style.getPropertyValue("--bc") || "#b3302a");
    if (innerWidth < 600){ tip.classList.add("sheet"); tip.style.left = tip.style.top = tip.style.width = ""; }
    else { tip.classList.remove("sheet"); const b = t.getBoundingClientRect(), w = Math.min(340, innerWidth - 32); tip.style.width = w + "px";
      tip.style.left = Math.max(16, Math.min(b.right + 10, innerWidth - w - 16)) + scrollX + "px"; tip.style.top = Math.max(scrollY + 10, b.top + scrollY - 4) + "px"; } });
  root.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("[data-tip]:not(button)")){ e.preventDefault(); e.target.click(); } });
}
function simLayout(f, r, title){
  const old = document.querySelector(".syn.sim"); if (!old || !f || !r || !ui.simR) return;
  const R = ui.simR, rk = rarityOf(r.lit, r.read), col = RAR_C[rk[0]], VD = SIMF_VILLAINS[f.setup.antag], S = f.setup.skills;
  $("#sheet").classList.add("mode-ed");
  const res = document.querySelector(".result"); if (res) res.style.display = "none"; old.style.display = "none";
  const oldBtns = document.querySelector(".resbtns"); if (oldBtns) oldBtns.style.display = "none";
  const perks = r.perks.slice().sort((a, b) => (a.bad ? 1 : 0) - (b.bad ? 1 : 0));
  perks.forEach((p, i) => { SYN_TIPS["en" + i] = `<div class="tip-h">${esc(p.name)}</div><div class="tip-k">${p.stage ? "этап: " + esc(p.stage) + " · " : ""}пара «${esc(p.pair || "")}»</div><p>${esc(p.hint)}</p><p class="tip-d">${fmtD(p.lit)} критики · ${fmtD(p.read)} читатели</p>`; });
  const ACTS = [["Акт I", "Завязка", 0, 4], ["Акт II", ACT_NAMES[1], 5, 8], ["Акт III", "Развязка", 9, 99]];
  let k = 0;
  const card = b => `<li class="ebt" data-tip="${b.id}" role="button" tabindex="0" style="--bc:${b.col};--d:${(k++ * 0.09).toFixed(2)}s"><span class="ebt-pin"></span>
      <span class="ebt-band"></span><span class="ebt-ph" style="background-image:url(${b.ph || SC_DIR() + sceneOfBeat(b, R) + ".jpg"})"></span><span class="ebt-t"><b>${esc(b.lab)}</b></span>${b.perks.length ? `<span class="ebt-p">${b.perks.map(p => esc(p.name)).join("<br>")}</span>` : ""}</li>`;
  const EB = ui.edBeats || []; edrPhotos(EB, R, f);
  const beats = ACTS.map(([n, t, a, z]) => { const L = EB.filter(b => (b.si || 0) >= a && (b.si || 0) <= z); return L.length ? `<div class="eact"><div class="eact-h pp"><span class="pin"></span><b>${n}</b> ${t}</div><ol class="ebts">${L.map(card).join("")}</ol></div>` : ""; }).join("");
  const synTxt = synHL(R, f);
  const why = S.chars >= 4 ? `<p class="ed-why">${esc(capS(R.meta.why))}.</p>` : "";
  const sec = document.createElement("section"); sec.className = "ed edr";
  sec.innerHTML = `
    <div class="edr-beats"><svg class="edr-str" aria-hidden="true"></svg><div class="edr-bh"><div class="ed-tag pp h"><span class="pin"></span>Структура</div><p class="edr-hint">нажми на карточку, чтобы узнать, что она значит</p>${edrQual(R, r, f)}</div><div class="eacts">${beats}</div></div>
    <div class="edr-ms"><span class="bclip" aria-hidden="true"></span><div class="edr-page">
      <label class="edr-hl"><input type="checkbox" id="skHl" checked> подсветка навыков</label><div class="edr-meta">Черновик №${ui.draft} · ${esc(GENRES[f.setup.genre].label)}${ui.edbWordsEnd ? " · " + ui.edbWordsEnd + " слов" : ""}</div>
      <h2>«${esc(title)}»</h2><p class="edr-body sk-on" id="synBody">${synTxt}</p><div class="sk-leg">${["style","plot","chars","dialog","creativity"].map(k => `<span class="skt sk-${k}">${SK_FULL[k]}</span>`).join("")}</div>
      <div class="edr-stamp r-${rk[0]}" style="--sc:${col}">${esc(rk[1])}</div></div>
      <button type="button" class="edr-tab" id="synTab" aria-expanded="false">Синопсис</button></div>
    <div class="edr-scores"><div class="pp edr-sc" style="--r:-1.5deg"><span class="pin"></span><span>Критики</span><b>${r.lit}<small>/100</small></b></div>
      <div class="pp edr-sc" style="--r:1.2deg"><span class="pin"></span><span>Читатели</span><b>${r.read}<small>/100</small></b></div></div>
    <div class="edr-dos"><div class="edr-book"><div class="edr-l"><h4>Досье злодея</h4><b class="stamp2 x">???</b><div class="ed-ph">${edPhoto("v", f.setup.antag)}</div><p class="edr-vn">${esc(VD ? VD.full : f.villain.name)}</p></div>
      <div class="edr-r"><h4>Настоящая цель:</h4><p class="ed-goal">${esc(capS(R.meta.aim))}</p>${why}</div></div></div>
    <div class="pp edr-note" style="--r:-.8deg"><span class="pin"></span><h4>Записка редактора</h4><ul>${perks.map((p, i) => `<li data-tip="en${i}" role="button" tabindex="0" class="${p.bad ? "x" : "ok"}">${p.bad ? "✗" : "✓"} ${esc(p.name)} <i>${fmtD(p.lit)}/${fmtD(p.read)}</i></li>`).join("") || "<li>Ничего примечательного.</li>"}</ul></div>
    <div class="edr-btns"><button type="button" class="ed-btn sm" id="edNew">Новый черновик</button><button type="button" class="ed-btn sm alt" id="edAgain">Переписать сюжет</button>
      <button type="button" class="glink" id="edDev">для разработчика: конвейер и лог</button></div>`;
  $("#view").prepend(sec);
  sec.querySelectorAll(".edr-ms .ed-spr, .edr-dos canvas").forEach(c => drawPortrait(c, "v", f.setup.antag, 0));
  synPeek(sec); const hl = sec.querySelector("#skHl"); if (hl) hl.addEventListener("change", () => { sec.querySelector("#synBody").classList.toggle("sk-on", hl.checked); sec.querySelector(".sk-leg").hidden = !hl.checked; });
  edWireTips(sec); requestAnimationFrame(edrStrings); if (!ui.edrWired){ ui.edrWired = true; addEventListener("resize", () => requestAnimationFrame(edrStrings)); }
  $("#synTab").addEventListener("click", e => { const ms = sec.querySelector(".edr-ms"), on = !ms.classList.contains("open"); ms.classList.toggle("open", on); e.currentTarget.setAttribute("aria-expanded", on); e.currentTarget.textContent = on ? "Свернуть" : "Синопсис"; });
  $("#edNew").addEventListener("click", () => { ui.f = null; ui.dispFoe = null; renderSetup(); scrollTo({top:0, behavior:"smooth"}); });
  $("#edAgain").addEventListener("click", () => { $("#sheet").classList.remove("mode-ed"); startFight(); });
  $("#edDev").addEventListener("click", () => { old.style.display = old.style.display === "none" ? "" : "none"; if (old.style.display === "") old.scrollIntoView({behavior:"smooth"}); });
  setTimeout(() => sec.scrollIntoView({behavior:"smooth", block:"start"}), 50);
}
function edrStrings(){
  const box = document.querySelector(".edr-beats"), svg = box && box.querySelector(".edr-str"); if (!svg) return;
  const B = box.getBoundingClientRect(), acts = [...box.querySelectorAll(".eact")];
  svg.setAttribute("viewBox", `0 0 ${B.width} ${B.height}`);
  if (innerWidth < 760){ svg.innerHTML = ""; return; }
  const pt = (e, side) => { const r = e.getBoundingClientRect(); return [side ? r.right - B.left - 6 : r.left - B.left + 6, r.top - B.top + 8]; };
  let d = "";
  for (let i = 0; i < acts.length - 1; i++){ const a = acts[i].querySelector(".eact-h .pin"), b = acts[i + 1].querySelector(".eact-h .pin"); if (!a || !b) continue;
    const p = pt(a, 0), q = pt(b, 0), mx = (p[0] + q[0]) / 2; d += `<path d="M${p[0]} ${p[1]} Q${mx} ${p[1] + 34} ${q[0]} ${q[1]}"/>`; }
  svg.innerHTML = d;
}

