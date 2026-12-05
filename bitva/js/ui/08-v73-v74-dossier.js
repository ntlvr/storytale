/* ===== v73: «Действующие лица» перед боем по шаблону досье PV — раскрытая папка «Дело», закрытая папка второго, «Далее» ===== */
// заметки редактора на полях: от архетипа и от навыка Персонажи
const EDI_NOTE = {innocent:"Слишком чист для этой истории?", regular:"Обычный парень. Справится?", warrior:"Только кулаки?", caregiver:"Себя-то бережёт?",
  seeker:"Куда он вечно рвётся?", rebel:"Против всех. А за что?", lover:"Сердце вместо головы?", creator:"Гений или безумец?", jester:"Под шуткой что-то есть", sage:"Знает много. Сделает мало?",
  magician:"Цена у фокусов будет", ruler:"Порядок любой ценой?"};
const EDI_NOTE_F = {seeker:"Куда она вечно рвётся?", regular:"Обычная девушка. Справится?"};
const ediDepth = ch => ch <= 2 ? "Картон!" : ch <= 4 ? "Плосковат?" : ch <= 6 ? "Живой, но простой" : ch <= 8 ? "Есть глубина" : "Не слишком ли сложно?";
function ediFolder(side){
  const sim = SIM_ON(ui.genre) && ui.pre, P = HC(), A = VC(), ch = ui.skills.chars;
  const HD = sim && SIMF_HEROES[ui.protag], VD = sim && SIMF_VILLAINS[ui.antag], hero = side === "h";
  const nm = hero ? (HD ? HD.full : P.name) : (VD ? VD.full : A.name), role = hero ? P.role : A.role;
  const fem = hero ? HD && HD.f.gen === "f" : VD && VD.f.gen === "f";
  const ak = sim ? (hero ? ui.pre.ha : ui.pre.va) : null, an = ak && SIMF_ARCH[ak] ? SIMF_ARCH[ak].name.toUpperCase() : "?";
  const past = HD ? ((HD.start || [])[ui.pre.startI] || HD.start[0]).replace(/\{HF\}/g, HD.f.n).replace(/\{hP\}/g, fem ? "Она" : "Он").replace(/\{hpp\}/g, fem ? "ней" : "нём") : "";
  const rows = !sim ? [] : hero ? [["Желание", ARCH_WANT[ak]], ["Слабость", FLAW_CARD[ui.pre.flaw]], ["Дорогой человек", capS(HD.close.full.n)], ["Прошлое", past]]
    : [["Логово", capS(VD.L.n)], ["Слуги", capS(VD.M.n)], ["Настоящая цель", "???", "q"]];
  const dots = Math.max(1, Math.round(ch / 2));
  const fa = sim && ak ? ediFitArch(side, ak) : "y", ff = sim && hero && ak ? ediFitFlaw(ak, ui.pre.flaw) : "";
  const n1 = sim ? ediArchNote(side, ak, fem) : ak ? ((fem && EDI_NOTE_F[ak]) || EDI_NOTE[ak] || "") : "", n2 = hero ? (sim && ak ? ediFlawNote(ak, ui.pre.flaw, fem) : "Чего боится?") : (sim && EDI_FIT.vhide[ak]) || (fem ? "Что она скрывает?" : "Что он скрывает?");
  return `<div class="edi-tab">${hero ? "Герой" : "Злодей"}</div>
    <div class="edi-pg l"><div class="edi-photo"><span class="edi-clip" aria-hidden="true"></span>${edPhoto(side, hero ? ui.protag : ui.antag)}</div>
      <div class="edi-nm">${esc(nm)}</div><div class="edi-role">${esc(role)}</div></div>
    <div class="edi-pg r">
      <div class="edi-arch"><span class="edi-lb" data-etip="${esc(ediTip(hero ? "Архетип" : "Характер", side))}">${hero ? "Архетип" : "Характер"}:</span><span class="edi-ring" data-etip="${esc(ediArchTip(ak, side))}"><img class="edi-si" alt="" src="art/st/${ak || "regular"}.png"><b class="edi-st" data-full="${esc(an)}" data-k="${ak || ""}" data-t="roll"></b></span>
        ${n1 ? `<span class="edi-mn m1 fit-${fa}" data-note>${esc(n1)}</span>` : ""}${sim && ak ? `<span class="edi-fit fit-${fa}" data-note title="насколько архетип подходит персонажу">${EDI_FITW[fa]}</span>` : ""}</div>
      ${rows.map(([k, v, t], i) => `<div class="edi-row"><span class="edi-lb" data-etip="${esc(ediTip(k, side))}">${k}:</span>${ff && k === "Слабость" ? `<span class="edi-fit sm fit-${ff}" data-note title="насколько слабость подходит архетипу">${EDI_FITW[ff]}</span>` : ""}${t === "q" ? `<b class="stamp2 edi-q" data-full="${v}" data-t="stamp"></b>` : `<i data-full="${esc(v)}"></i>`}</div>${i === 1 ? `<span class="edi-mn m2${hero && ff ? " fit-" + ff : ""}" data-note>${esc(n2)}</span>` : ""}`).join("")}
      <div class="edi-dep"><span class="edi-mn m3" data-note>${esc(ediDepth(ch))}</span><span class="edi-lb" data-etip="${esc(ediTip("Глубина образа", side))}">Глубина образа:</span><span class="edi-dots" title="навык Персонажи: ${ch} из 10">${Array.from({length:5}, (_, i) => `<i class="${i < dots ? "on" : ""}"></i>`).join("")}</span></div>
      ${hero ? "" : `<p class="edi-hint">план злодея откроется в самом конце</p>`}
    </div>`;
}
function edIntro(step){
  step = step || 0; fixCast(); if (!step) rollPre(true);
  const sheet = $("#sheet"); sheet.classList.add("mode-ed"); $("#authorPanel").open = false;
  const side = step ? "v" : "h", other = step ? "h" : "v", fem = SIM_ON(ui.genre) && SIMF_VILLAINS[ui.antag] && SIMF_VILLAINS[ui.antag].f.gen === "f";
  $("#view").innerHTML = `<section class="ed edi">
    <div class="edi-desk"><div class="edi-folder ${side}">${ediFolder(side)}</div><div class="edi-car" aria-hidden="true"><span></span></div></div>
    <div class="edi-side"><div class="edi-closed ${other}"><div class="edi-lbl">${other === "v" ? "Злодей" : "Герой"}</div><small>${other === "v" ? "ждёт своей очереди" : "дело заполнено"}</small></div>
      <button type="button" class="ed-btn edi-next" id="goBtn" disabled>Далее ▸</button><button type="button" class="glink" id="skipIntro">пропустить анимацию</button></div>
  </section>`;
  document.querySelectorAll(".edi-folder i[data-full]").forEach(el => edGhost(el, el.dataset.full));
  const arch = Object.values(SIMF_ARCH).map(a => a.name.toUpperCase()), akeys = Object.keys(SIMF_ARCH);
  const tok = ui.ediTok = (ui.ediTok || 0) + 1, alive = () => tok === ui.ediTok && document.querySelector(".edi");
  ui.ediFast = false; const wait = ms => new Promise(r => setTimeout(r, ui.ediFast ? 0 : ms));
  (async () => {
    await wait(300);
    for (const el of document.querySelectorAll(".edi-folder [data-full], .edi-folder [data-note]")){ if (!alive()) return;
      if (el.hasAttribute("data-note")){ el.classList.add("on"); await wait(260); continue; }
      const t = el.dataset.full;
      if (el.dataset.t === "roll"){ const ring = el.closest(".edi-ring"), si = ring.querySelector(".edi-si"); ring.classList.add("rolling"); el.classList.add("rolling");
        for (let k = 0; k < 14 && !ui.ediFast; k++){ const j = Math.floor(Math.random() * akeys.length); el.textContent = arch[j]; if (si) si.src = "art/st/" + akeys[j] + ".png"; await wait(55 + k * 9); }
        el.classList.remove("rolling"); ring.classList.remove("rolling"); el.textContent = t; if (si && el.dataset.k) si.src = "art/st/" + el.dataset.k + ".png"; el.classList.add("slam"); ring.classList.add("hit"); await wait(450); }
      else if (el.dataset.t === "stamp"){ el.textContent = t; el.classList.add("slam"); await wait(450); }
      else { const ty = el.querySelector(".ty") || edGhost(el, t); for (let i = 1; i <= t.length && !ui.ediFast; i += 2){ ty.textContent = t.slice(0, i); await wait(14); } ty.textContent = t; await wait(150); } }
    if (!alive()) return; $("#goBtn").disabled = false; $("#skipIntro").hidden = true; $("#goBtn").focus({preventScroll:true});
  })();
  $("#skipIntro").addEventListener("click", () => { ui.ediFast = true; });
  $("#goBtn").addEventListener("click", () => { ui.ediTok++; if (!step){ edIntro(1); return; } sheet.classList.remove("mode-ed"); startFight(); });
  clearTimeout(ui.setupAnim); setupTick(); scrollTo({top:0});
}
// печать без прыжков: невидимый полный текст держит размер поля, видимый набирается поверх
function edGhost(el, t){ el.innerHTML = `<span class="ty"></span><span class="gh">${esc(t)}</span>`; return el.firstChild; }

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
  if (SIMG_CUR === "detective" || SIMG_CUR === "drama"){ const d = dScene(b, R, fin, () => null, null); if (d && d.find(Boolean)) return d.find(Boolean); }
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
