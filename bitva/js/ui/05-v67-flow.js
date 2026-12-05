/* ===== v67: подача PV — выбор в выпадающих списках, карточки героя и злодея, лента структуры истории ===== */
const ARCH_WANT = {innocent:"Чтобы все были живы и счастливы", regular:"Жить спокойно, как все", warrior:"Доказать, чего стоит",
  caregiver:"Защитить тех, кто слабее", seeker:"Найти своё место в мире", rebel:"Сломать то, что давно сломано", lover:"Быть рядом с тем, кого любит",
  creator:"Оставить после себя что-то своё", jester:"Чтобы жизнь не была скучной", sage:"Понять, как всё устроено", magician:"Переделать мир по своей воле", ruler:"Навести порядок"};
const FLAW_CARD = {pride:"Гордость: не умеет просить о помощи", distrust:"Недоверие: не верит даже своим", temper:"Вспыльчивость: сначала бьёт, потом думает", past:"Старая вина: не может простить себе одну историю"};
const simPreKey = () => ui.genre + "/" + ui.protag + "/" + ui.antag;
function rollPre(force){
  if (!SIM_ON(ui.genre)) { ui.pre = null; return; }
  if (!force && ui.pre && ui.pre.key === simPreKey()) return;
  const HD = SIMF_HEROES[ui.protag], VD = SIMF_VILLAINS[ui.antag];
  const wp = (a, k) => { const ws = a.map((x, i) => 3 - i * k), t = ws.reduce((x, y) => x + y, 0); let r = Math.random() * t; for (let i = 0; i < a.length; i++){ r -= ws[i]; if (r <= 0) return a[i]; } return a[a.length - 1]; };
  const fl = Object.keys(FLAW_CARD);
  ui.pre = {key:simPreKey(), ha:wp(HD.arch, 0.4), va:wp(VD.arch, 0.5), startI:Math.floor(Math.random() * HD.start.length), flaw:fl[Math.floor(Math.random() * fl.length)]};
}
const simFillH = (t, HD) => t.replace(/\{HF\}/g, HD.full).replace(/\{H\}/g, HD.f.n).replace(/\{h:([^|}]*)\|([^}]*)\}/g, (m, a, b) => HD.f.gen === "f" ? b : a);
const capS = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;

/* --- выбор: выпадающие списки прямо в предложении --- */
function ddHTML(key, opts, cur){
  const o = opts.find(x => x.v === cur) || opts[0];
  return `<span class="dd"><button type="button" class="dd-b" data-dd="${key}" aria-haspopup="listbox" aria-expanded="false">${esc(o.label)}<i aria-hidden="true">▾</i></button>
    <span class="dd-l" role="listbox" hidden>${opts.map(x => `<button type="button" role="option" class="dd-o" data-k="${key}" data-v="${x.v}" aria-selected="${x.v === cur}"><b>${esc(x.label)}</b>${x.sub ? `<small>${esc(x.sub)}</small>` : ""}</button>`).join("")}</span></span>`;
}
function renderSetup(){
  fixCast();
  $("#world").classList.add("calm"); $("#wcenter").textContent = ""; wv.st = {hero:fstate(), villain:fstate()}; hudNames();
  const G = GENRES[ui.genre], C = CC(), P = HC(), A = VC();
  const gl = (ACTIVE_GENRES || BASE_G).filter(k => GENRES[k]).map(k => ({v:k, label:GENRES[k].name, sub:GENRES[k].label}));
  const hl = Object.entries(C.heroes).map(([v, o]) => ({v, label:o.name, sub:o.role}));
  const vl = Object.entries(C.foes).map(([v, o]) => ({v, label:o.name, sub:o.role}));
  $("#view").innerHTML = `<section class="setup setup2">
    <div class="prompt">Эта книга про ${ddHTML("genre", gl, ui.genre)}…</div>
    ${ACTIVE_GENRES && ACTIVE_GENRES.length < Object.keys(GENRES).length ? `<div class="hint">Остальные жанры временно выключены.</div>` : ""}
    <div class="prompt">${C.heroQ}: ${ddHTML("protag", hl, ui.protag)}<span class="dd-sub">, ${esc(P.role.toLowerCase())}.</span></div>
    <div class="prompt">${C.foeQ}: ${ddHTML("antag", vl, ui.antag)}<span class="dd-sub">${A.name !== A.role ? ", " + esc(A.role.toLowerCase()) : ""}.</span></div>
    <div class="startrow"><button class="btn primary" id="startBtn" type="button">Начать писать</button>
      <span class="hint">Сначала автор знакомится с героем и злодеем, потом история пишется сама. Пробел ставит паузу.</span></div>
  </section>`;
  const close = () => document.querySelectorAll(".dd-l").forEach(l => { l.hidden = true; l.previousElementSibling.setAttribute("aria-expanded", "false"); });
  document.querySelectorAll(".dd-b").forEach(b => b.addEventListener("click", e => { e.stopPropagation(); const l = b.nextElementSibling, open = l.hidden; close(); l.hidden = !open; b.setAttribute("aria-expanded", open);
    if (open){ const r = b.getBoundingClientRect(), below = innerHeight - r.bottom - 12, above = r.top - 12, h = l.scrollHeight, w = Math.min(360, innerWidth - 24);
      l.style.left = Math.max(12, Math.min(r.left, innerWidth - w - 12)) + "px"; l.style.width = w + "px";
      if (below >= Math.min(h, 240) || below >= above){ l.style.top = (r.bottom + 6) + "px"; l.style.bottom = "auto"; l.style.maxHeight = below + "px"; }
      else { l.style.top = "auto"; l.style.bottom = (innerHeight - r.top + 6) + "px"; l.style.maxHeight = above + "px"; }
      const s = l.querySelector('[aria-selected="true"]') || l.querySelector(".dd-o"); if (s) s.focus({preventScroll:true}); } }));
  document.querySelectorAll(".dd-o").forEach(o => o.addEventListener("click", () => { const k = o.dataset.k, v = o.dataset.v;
    if (k === "genre"){ ui.genre = v; ui.g1 = v; ui.g2 = ""; } else ui[k] = v;
    fixCast(); saveSetup(); setGenre(); renderSetup(); }));
  if (!ui.ddWired){ ui.ddWired = true; document.addEventListener("click", e => { if (!e.target.closest(".dd")) document.querySelectorAll(".dd-l").forEach(l => { l.hidden = true; }); });
    document.addEventListener("keydown", e => { if (e.key === "Escape") document.querySelectorAll(".dd-l").forEach(l => { l.hidden = true; }); });
    addEventListener("scroll", () => document.querySelectorAll(".dd-l").forEach(l => { l.hidden = true; }), {passive:true}); addEventListener("resize", () => document.querySelectorAll(".dd-l").forEach(l => { l.hidden = true; })); }
  $("#startBtn").addEventListener("click", () => SIM_ON(ui.genre) ? showIntro() : startFight());
}

/* --- карточки героя и злодея --- */
function castFields(side){
  const HD = SIMF_HEROES[ui.protag], VD = SIMF_VILLAINS[ui.antag], pre = ui.pre, P = HC(), A = VC(), hf = HD.f.gen === "f";
  if (side === "h") return {k:"Герой", name:HD.full, role:P.role, rows:[
    [hf ? "Кто она" : "Кто он", simFillH(HD.start[pre.startI], HD)],
    ["Архетип", SIMF_ARCH[pre.ha].name, "arch"],
    ["Чего хочет", ARCH_WANT[pre.ha]],
    ["Слабость", FLAW_CARD[pre.flaw]],
    ["Дорогой человек", capS(HD.close.full.n)]]};
  return {k:"Злодей", name:VD.full, role:A.role, rows:[
    ["Кто он", A.role + ", о котором шепчутся по всей округе"],
    ["Логово", capS(VD.L.n)],
    ["Слуги", capS(VD.M.n)],
    ["Архетип", SIMF_ARCH[pre.va].name, "arch"],
    ["Чего хочет", "???", "secret"]]};
}
function cardHTML(side, compact){
  const F = castFields(side), ch = ui.skills.chars;
  const dots = `<span class="cc-dots" title="Навык Персонажи: ${ch} из 10">${Array.from({length:10}, (_, i) => `<i class="${i < ch ? "on" : ""}"></i>`).join("")}</span>`;
  if (compact) return `<div class="cmini ${side}"><b>${esc(F.name)}</b> <span>${esc(F.rows[side === "h" ? 1 : 3][1])}</span><small>${side === "h" ? "хочет: " + esc(F.rows[2][1].toLowerCase()) : "чего хочет: ???"}</small></div>`;
  return `<article class="ccard ${side}" id="cc-${side}"><div class="cc-k">${F.k}</div><div class="cc-n">${esc(F.name)}</div><div class="cc-r">${esc(F.role)}</div>
    <dl>${F.rows.map(([k, v, t], i) => `<dt>${k}</dt><dd class="cc-v${t ? " cc-" + t : ""}" data-i="${i}" data-full="${esc(v)}"></dd>`).join("")}<dt>Глубина образа</dt><dd>${dots}</dd></dl>
    ${side === "v" ? `<p class="cc-note">Злодей играет в тёмную: его план откроется только в конце.</p>` : ""}</article>`;
}
function showIntro(){
  $("#sheet").classList.remove("mode-setup"); fixCast(); rollPre(true);
  $("#authorPanel").open = false;
  $("#view").innerHTML = `<section class="intro"><div class="ccards">${cardHTML("h")}${cardHTML("v")}</div>
    <div class="startrow"><button class="btn primary" id="goBtn" type="button" disabled>Начать историю</button><button class="btn small" id="skipIntro" type="button">Пропустить анимацию</button></div></section>`;
  const run = {skip:false}; ui.introRun = run;
  const wait = ms => new Promise(r => setTimeout(r, run.skip ? 0 : ms));
  const ARCH_ALL = Object.values(SIMF_ARCH).map(a => a.name);
  const fillCard = async side => {
    const card = $("#cc-" + side); if (!card) return; card.classList.add("live");
    for (const dd of card.querySelectorAll(".cc-v")){
      if (ui.introRun !== run) return;
      const full = dd.dataset.full; dd.classList.add("typing");
      if (dd.classList.contains("cc-arch") && !run.skip){
        let d = 35; for (let i = 0; i < 16 && !run.skip; i++){ dd.textContent = ARCH_ALL[Math.floor(Math.random() * ARCH_ALL.length)]; await wait(d); d *= 1.18; }
        dd.textContent = full; dd.classList.add("landed");
      } else if (!run.skip){ for (let i = 1; i <= full.length && !run.skip; i += 2){ dd.textContent = full.slice(0, i); await wait(14); } dd.textContent = full; }
      else dd.textContent = full;
      dd.classList.remove("typing"); await wait(180);
    }
    card.classList.add("done");
  };
  $("#skipIntro").addEventListener("click", () => { run.skip = true; });
  $("#goBtn").addEventListener("click", () => { ui.introRun = null; startFight(); });
  (async () => { await wait(250); await fillCard("h"); await wait(350); await fillCard("v");
    if (ui.introRun !== run) return; $("#goBtn").disabled = false; $("#skipIntro").remove(); $("#goBtn").focus(); })();
}

/* --- лента структуры: в бою этапы, в итоге — события показанной истории с перками --- */
function beatLive(e){
  const box = $("#beats"); if (!box || e.t !== "stage") return;
  const S = STAGES[e.si]; if (!S) return;
  box.insertAdjacentHTML("beforeend", `<span class="bl a${S.act}"><small>${esc(S.short)}</small>${esc(e.title || S.name)}</span>`);
  box.scrollLeft = box.scrollWidth;
}
// v68: живые названия блоков, пояснение во всплывающем окне, цвет по редкости
const BEAT_SK = {start:"style", hook:"plot", goal:"chars", refuse:"chars", hstep:"plot", vtrace:"plot", strike:"chars", twist:"plot", beat:"chars", argue:"dialog", join:"creativity", death:"chars", react:"plot", mono:"dialog", finale:"plot", epi:"style", cut:"plot"};
function beatInfo(b, R, S){
  const C = {FIND:["По следу", "Герой выясняет, где прячется злодей."], WEAK:["Слабое место врага", "Герой узнаёт, куда бить злодея."], ARMY:["Плечом к плечу", "Герой собирает людей, которые встанут рядом."],
    ENTER:["В логово", "Герой пробирается туда, где прячется злодей."], MEANS:["Оружие найдено", "Герой добывает то, чем можно ударить злодея в слабое место."], PRICE:["Выкуп собран", "Герой добывает то, чем можно заплатить за близкого."], INSIDE:["Свой человек", "Герой находит того, кто поможет изнутри логова."], ALLY:["Новый союзник", "Герой находит тех, кто встанет на его сторону."], PROOF:["Доказательство", "Герой добывает то, что убедит людей."], ROAD:["Тропа найдена", "Герой находит дорогу, по которой можно уйти."], PEOPLE:["Люди согласны", "Герой уговаривает людей сняться с места."], PLAN:["Замысел раскрыт", "Герой понимает, чего на самом деле хочет злодей."], LEGACY:["Дело наставника", "Герой разбирается, что начал и не закончил старший."]};
  switch (b.kind){
    case "start": return [S.style >= 7 ? "Сильное начало" : S.style <= 3 ? "Вялое начало" : "Начало", S.style >= 7 ? "g" : S.style <= 3 ? "b" : "", "С чего начинается герой: кто он и как живёт до беды. Чем выше Стиль, тем ярче первая сцена."];
    case "hook": return ["Беда на пороге", S.plot >= 7 ? "g" : "", "Событие, которое ломает обычную жизнь героя и запускает историю. Насколько оно цепляет, решает Сюжет."];
    case "goal": return R.meta.goal === "avenge" ? ["Клятва мести", "", "Герой клянётся рассчитаться со злодеем. Все его дальнейшие шаги подчинены этой клятве."] : ["Герой решается", "", "Герой решает, чего добивается. От этой цели зависят все его следующие шаги."];
    case "refuse": return ["Герой медлит", "", "Сначала герой не хочет ввязываться. Так ведут себя Невинные и Славные малые."];
    case "hstep": return b.ok ? (b.rare ? ["Неожиданный ход", "g", "Ход, которого от жанра не ждёшь: из прошлого героя, с помощью спутника или ценой жертвы. Такие ходы открывает Креативность."] : [C[b.cond][0], "", C[b.cond][1]]) : ["Осечка", "b", "Шаг к цели не удался. Герою придётся искать другой путь."];
    case "vtrace": return b.dangle ? ["Оборванная нить", "b", "Читатель видел след злодея, но он так ничем и не кончился. Так ошибается слабый Сюжет."] : b.last ? ["Злодей у цели", "", "Злодей делает последний шаг своего плана. Времени почти не осталось."] : ["Тень злодея", "", "Читатель замечает след тайного плана злодея. Хороший Сюжет потом объяснит его поворотом."];
    case "strike": return R.meta.vCun ? (b.res ? ["Не поддался", "g", "Хитрый злодей бил в слабость героя, но герой выдержал. Это заслуга Персонажей."] : ["Удар в больное", "", "Хитрый злодей бьёт точно в слабость героя, и герой поддаётся."]) : ["Натиск злодея", "", "Прямой злодей давит силой: засады, набеги, осада."];
    case "twist": return ["Сюжетный поворот", "g", "Скрытый ход злодея выходит наружу. Если его след был показан раньше, выстреливает Чеховское ружьё."];
    case "beat": return ["Победа над собой", "g", "Герой справляется со своей слабостью. Это его внутренняя арка."];
    case "argue": return [S.dialog >= 7 ? "Отличный диалог" : "Разговор у костра", "g", "Спутник говорит герою в лицо о его слабости. После такого разговора герою легче победить себя. Отвечают Диалоги."];
    case "join": return ["Встреча компаньона", "", "К герою присоединяется спутник. Чем выше Креативность, тем чаще спутник делает в истории что-то своё."];
    case "death": return ["Потеря друга", "", "Спутник погибает. Теперь у победы или поражения есть цена."];
    case "react": return ["Злодей огрызается", "", "Злодей замечает успехи героя и отвечает."];
    case "mono": return R.ev.includes("mono") ? ["Монолог по бумажке", "b", "Злодей зачитывает свой план, как доклад. Так звучит злодей при слабых Диалогах."] : [S.dialog >= 7 ? "Голос злодея" : "Злодей объясняется", S.dialog >= 7 ? "g" : "", "Перед боем злодей говорит, зачем ему всё это. Чем выше Диалоги, тем живее звучит реплика."];
    case "finale": return R.meta.deus ? ["Бог из машины", "b", "Победа свалилась с неба: стража, молния или случайность, о которых раньше не было ни слова. Так ошибается слабый Сюжет."] : ["Решающий бой", "", "Герой и злодей сходятся лицом к лицу. Исход зависит от того, что герой успел подготовить."];
    case "epi": return ["Что было потом", "", "Что стало с героем после истории."];
    case "cut": return ["Рукопись обрывается", "b", "Книга обрывается, не дойдя до финала."];
  }
  return [b.kind, "", ""];
}
function beatTier(b, q, perks, S){
  // v96: редкость карточки = качество события (хорошее/обычное/ошибка) + уровень навыка, который за него отвечает, + перки на карточке.
  // Навык теперь тянет вверх сильнее: при 10 обычное событие = Редкая/Эпическая, хорошее = Легендарная, с перком = Уникальная.
  const sk = S[BEAT_SK[b.kind] || "plot"], h = ((b.si || 0) * 7 + String(b.kind).length * 13 + (b.text || "").length) % 11 / 10 - 0.5;
  let x = (q === "g" ? 1.3 : q === "b" ? -2.5 : 0) + (sk - 5) * 0.4 + h * 0.9;
  perks.forEach(p => { x += p.bad ? -1 : 1; });
  return RARITY[Math.max(0, Math.min(7, Math.round(x + 2.5)))];
}
function simBeatsHTML(R, r, f, pk, term){
  const S = f.setup.skills, bs = R.beats.slice();
  const fi = bs.findIndex(b => b.kind === "finale");
  if (fi >= 0 && (R.ev.includes("vmono") || R.ev.includes("mono"))) bs.splice(fi, 0, {kind:"mono", si:10, text:""});
  const at = {};
  const put = (k, pred) => { const p = r.perks.find(x => x.k === k); if (!p || Object.values(at).some(a => a.includes(p))) return; const i = bs.findIndex(pred); if (i < 0) return; (at[i] = at[i] || []).push(p); };
  put("gun", b => b.kind === "twist"); put("sore", b => b.kind === "strike"); put("argue", b => b.kind === "argue");
  put("arc", b => b.kind === "beat"); put("arc", b => b.kind === "finale");
  put("vmono", b => b.kind === "mono"); put("mono", b => b.kind === "mono");
  put("payoff", b => b.kind === "finale"); put("deus", b => b.kind === "finale"); put("nouse", b => b.kind === "finale");
  put("dangle", b => b.dangle); put("fresh", b => b.kind === "hstep" && b.rare); put("mentor", b => b.kind === "death");
  put("revenge", b => b.kind === "goal"); put("herring", b => b.kind === "cleared" || b.kind === "doubt" || b.kind === "false"); put("mole", b => b.kind === "twist"); put("cheat", b => b.kind === "twist"); put("wrongman", b => b.kind === "finale"); put("compmem", b => b.comp && (b.kind === "hstep" || b.kind === "beat" || b.kind === "join"));
  const fin = bs.find(b => b.kind === "finale"), finTxt = fin ? fin.text : "";
  ui.edBeats = [];
  const cards = bs.map((b, i) => { const [lab, q, why] = beatInfo(b, R, S), P = at[i] || [], T = beatTier(b, q, P, S), col = RAR_C[T[0]], st = SIMF_STAGE_NAMES[b.si] || "";
    const quote = b.kind === "mono" ? (finTxt.match(/«[^»]*»[^.]*\.|Перед боем[^.]*\.[^.]*\.|Только перед самым боем[^.]*\.[^.]*\./) || [""])[0] : b.text;
    const tip = `<div class="tip-h" style="color:${col}">${esc(lab)}</div><div class="tip-k">${esc(st)} · <span style="color:${col}">редкость: ${T[1].toLowerCase()}</span> · навык: ${SK_FULL[BEAT_SK[b.kind]] || "Сюжет"}</div><p>${esc(why)}</p>${quote ? `<p class="tip-q">«${esc(quote.replace(/^«|»$/g, ""))}»</p>` : ""}${P.length ? `<p class="tip-d">Перки: ${P.map(p => esc(p.name) + " " + fmtD(p.lit) + "/" + fmtD(p.read)).join(", ")}</p>` : ""}`;
    const id = "bt" + i; SYN_TIPS_PENDING[id] = tip; ui.edBeats.push({id, lab, st, col, tier:T, perks:P, q, si:b.si, kind:b.kind, cond:b.cond, ok:b.ok, comp:b.comp, rare:b.rare, text:b.text || ""});
    return `<li class="bt" data-tip="${id}" role="button" tabindex="0" style="--d:${(i * 0.16).toFixed(2)}s;--bc:${col}"><small>${esc(st)}</small><b>${esc(lab)}</b>${P.length ? `<span class="bt-pk">${P.map(pk).join("")}</span>` : ""}</li>`; }).join("");
  ui.beatsDur = bs.length * 0.16 + 0.5;
  return `<div class="story-beats"><div class="label">Структура истории <span class="bts-h">нажми на блок, чтобы узнать, что он значит</span></div><ol class="bts">${cards}</ol></div>`;
}
let SYN_TIPS_PENDING = {};
function simRevealHTML(R, f){
  const VD = SIMF_VILLAINS[f.setup.antag]; if (!VD) return "";
  return `<p class="syn-reveal" style="--d:${(ui.beatsDur || 1).toFixed(2)}s"><b>Чего на самом деле хотел ${esc(VD.full)}:</b> ${esc(R.meta.aim)}.${f.setup.skills.chars >= 4 ? ` <span>${esc(capS(R.meta.why))}.</span>` : ""}</p>`;
}
function simLayout(){
  const s = document.querySelector(".syn.sim"); if (!s) return;
  s.style.setProperty("--bd", (ui.beatsDur || 1).toFixed(2) + "s");
  const res = document.querySelector(".result"), b = document.querySelector(".resbtns");
  if (res && b){ s.after(b); b.classList.add("sim-btns"); res.style.display = "none"; }
}

