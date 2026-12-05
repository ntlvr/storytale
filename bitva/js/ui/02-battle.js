/* ---------- Бой ---------- */
function drawCard(){
  const pool = []; Object.entries(DECK_WEIGHTS).forEach(([id, w]) => { for (let i = 0; i < w; i++) pool.push(id); });
  const inHand = ui.hand.filter(Boolean).map(h => h.id);
  let id; let tries = 0; do { id = upick(pool); tries++; } while (inHand.includes(id) && tries < 20);
  return {id, ready:0};
}
const ROMAN = ["I","II","III"];
function wheelSVG(){
  const R1 = 92, R0 = 50, cx = 100, cy = 100, n = STAGES.length;
  const seg = (i) => { const a0 = (i / n) * Math.PI*2 - Math.PI/2, a1 = ((i + 1) / n) * Math.PI*2 - Math.PI/2;
    const p = (r, a) => `${(cx + r*Math.cos(a)).toFixed(1)},${(cy + r*Math.sin(a)).toFixed(1)}`;
    return `M${p(R0,a0)} L${p(R1,a0)} A${R1},${R1} 0 0 1 ${p(R1,a1)} L${p(R0,a1)} A${R0},${R0} 0 0 0 ${p(R0,a0)} Z`; };
  // крутится сам круг: текущий этап подъезжает наверх, под жёлтую метку
  return `<svg viewBox="0 -2 200 104" class="wheel" aria-label="Колесо пути героя">
    <g id="wspin" class="spin" style="transform:rotate(-15deg)">${STAGES.map((S, i) => { const am = ((i + .5) / n) * Math.PI*2 - Math.PI/2, tx = cx + 71*Math.cos(am), ty = cy + 71*Math.sin(am);
      const rot = am * 180/Math.PI + 90;
      return `<path d="${seg(i)}" class="seg a${S.act}" id="seg${i}"/><text x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" transform="rotate(${rot.toFixed(1)} ${tx.toFixed(1)} ${ty.toFixed(1)})" class="segt">${S.short}</text>`; }).join("")}</g>
    <circle cx="100" cy="100" r="46" class="hub"/>
    <path d="M94 -1 L106 -1 L100 9 Z" class="mark"/>
    <text x="100" y="78" class="hubt" id="hubAct">АКТ I</text><text x="100" y="94" class="hubs" id="hubStage"></text>
  </svg>`;
}
function startFight(){
  $("#sheet").classList.remove("mode-setup", "mode-ed"); rollPre(false); ui.f = makeFight(setup()); bookStart(ui.f); ui.finished = false; ui.handSig = null; ui.paused = false; ui.sel = null; ui.holdUntil = 0; ui.acc = 0;
  ui.spin = -15; ui.sub = []; ui.curSi = null; ui.dispFoe = null; ui.bgPick = [0,1,2].map(() => Math.floor(Math.random()*5));
  ui.hand = [drawCard()]; for (let i = 1; i < 4; i++) ui.hand.push(drawCard());
  syncHand(); ui.hint = null;
  const G = GENRES[ui.genre];
  $("#authorPanel").open = false;
  $("#view").innerHTML = `<section class="battle">
    <div>
      <div class="bar-top"><div class="acttitle" id="actTitle"></div>
        <div class="ctrl"><button class="btn small" id="pauseBtn" type="button">Пауза</button>
          ${[1,2,4].map(s => `<button class="btn small spd" data-s="${s}" type="button" aria-pressed="${ui.speed===s}">×${s}</button>`).join("")}
          <button class="btn small" id="skipBtn" type="button" title="Досчитать без вмешательства">Дописать</button></div></div>
      ${SIM_ON(ui.genre) && ui.pre ? `<div class="cmini-row">${cardHTML("h", true)}${cardHTML("v", true)}</div>` : ""}<div class="beats-wrap"><div class="label">Структура истории</div><div class="beats" id="beats"></div></div>
      <div class="journey">
        <div class="evbox">
          <div class="meters">
            ${PLAYER_HAND ? `<div class="meter"><div class="row"><span class="label">Чернила</span><b id="inkNum"></b></div><div class="drops" id="inkDrops">${"<i></i>".repeat(10)}</div></div>` : ""}
            ${PLAYER_HAND ? `<div class="meter"><div class="row"><span class="label">Живость истории</span><b id="liveNum"></b></div><div class="liveline"><b id="liveBar"></b></div></div>` : ""}
          </div></div>
      </div>
      ${PLAYER_HAND ? `<div class="dirhint" id="dirHint" hidden></div>
      <div class="hand" id="hand"></div>
      <div class="handhint" id="handHint"></div>` : ""}
    </div>
    <div class="ms"><div class="label">Рукопись</div><div class="log" id="log" aria-live="polite"></div></div>
  </section>`;
  $("#pauseBtn").addEventListener("click", togglePause);
  document.querySelectorAll(".spd").forEach(b => b.addEventListener("click", () => { ui.speed = +b.dataset.s; document.querySelectorAll(".spd").forEach(x => x.setAttribute("aria-pressed", x===b)); }));
  $("#skipBtn").addEventListener("click", () => { if (ui.finished) return; ui.finished = true; if (ui.hint) hintClose(false); ui.f.noHints = true; const all = []; let g = 0; while (!ui.f.over && g++ < 600) all.push(...step(ui.f)); all.forEach(narrate); all.forEach(e => { if (e.t === "stage" || e.t === "foeDown") stageUI(e); }); refresh(); finish(); });
  wv.cst = {}; wv.st = {hero:fstate(), villain:fstate()}; ui.lowSaid = {hero:false, villain:false};
  const wd = $("#world"); wd.querySelectorAll(".wheelov").forEach(x => x.remove()); wd.insertAdjacentHTML("beforeend", `<div class="wheelov">${wheelSVG()}</div>`); wd.classList.remove("calm", "enter"); void wd.offsetWidth; wd.classList.add("enter");
  logLine("act", `Глава первая. ${cap(G.place)}.`);
  logLine("", bookOpening(ui.f));
  showOverlay("Акт I", ACT_NAMES[0]);
  ui.holdUntil = performance.now() + 1300;
  renderHand(); refresh();
  ui.last = performance.now(); requestAnimationFrame(loop);
}
const cap = s => s[0].toUpperCase() + s.slice(1);
function introLine(){ const h = HC(); return `${h.name}, ${h.role.toLowerCase()}. Пока ещё никто не знает, чем всё кончится.`; }

function loop(now){
  if (!ui.f) return;
  const dt = now - ui.last; ui.last = now;
  if (!ui.paused && !ui.hint && now > ui.holdUntil && !ui.f.over){
    ui.acc += dt * ui.speed;
    const BEAT = 620;
    while (ui.acc >= BEAT && !ui.f.over && performance.now() > ui.holdUntil){
      ui.acc -= BEAT;
      syncHand();
      const ev = step(ui.f);
      handle(ev);
      ui.hand.forEach(h => { if (h && h.ready > 0) h.ready--; });
      if (hintCheck()) break;
      if (ev.some(e => e.t === "act")){ ui.acc = 0; ui.holdUntil = performance.now() + 1400 / Math.sqrt(ui.speed); }
      else if (ev.some(e => e.t === "stage")){ ui.acc = 0; ui.holdUntil = performance.now() + 900 / Math.sqrt(ui.speed); }
      renderHand(); refresh();
    }
  }
  if (ui.f.over && !ui.finished){ ui.finished = true; setTimeout(finish, 1300); }
  if (!ui.f.over) requestAnimationFrame(loop);
}
function handle(ev){ ev.forEach(narrate); ev.forEach(fx); ev.forEach(e => { if (e.t === "stage" || e.t === "foeDown" || e.t === "skip") stageUI(e); }); }
function stageUI(e){
  const f = ui.f;
  if (e.t === "stage"){
    const S = STAGES[e.si]; ui.curSi = e.si;
    // круг крутится только вперёд (против часовой), текущий этап встаёт наверх
    const target = -(e.si + .5) / STAGES.length * 360;
    let cur = ui.spin == null ? 0 : ui.spin; let next = target; while (next > cur + 0.1) next -= 360; ui.spin = next;
    const sp = $("#wspin"); if (sp) sp.style.transform = `rotate(${next}deg)`;
    document.querySelectorAll(".seg").forEach((s, i) => { s.classList.toggle("cur", i === e.si); });
    const sg = $("#seg" + e.si); if (sg) sg.classList.add("done");
    beatLive(e);
    if ($("#evTitle")){ $("#evTitle").textContent = e.title; $("#evText").textContent = e.text; ui.sub = []; subRender(); }
    if ($("#hubStage")) { $("#hubAct").textContent = "АКТ " + ROMAN[S.act]; $("#hubStage").textContent = S.short; }
    if (!f.foe || f.foe !== ui.dispFoe){ wv.st.villain = fstate(); }
    ui.dispFoe = f.foe; ui.lowSaid.villain = false;
    showOverlay(S.name, e.title, true);
  } else if (e.t === "foeDown"){
    wv.st.villain.deadAt = performance.now() + 150;
  } else if (e.t === "skip"){
    const sg = $("#seg" + e.si); if (sg) sg.classList.add("skipped");
  }
}
function togglePause(){ if (!ui.f || ui.f.over) return; ui.paused = !ui.paused; $("#pauseBtn").textContent = ui.paused ? "Дальше" : "Пауза"; $("#pauseBtn").setAttribute("aria-pressed", ui.paused); }
document.addEventListener("keydown", e => {
  if (e.code === "Space" && ui.f && !ui.f.over && document.querySelector(".battle")){ e.preventDefault(); togglePause(); }
  if (e.key === "Escape"){ ui.sel = null; renderHand(); }
  if (PLAYER_HAND && /^[1-4]$/.test(e.key) && document.querySelector(".battle")){ selectCard(+e.key - 1); }
});

function statusTags(fi){
  const st = fi.st, tags = [];
  if (st.shield) tags.push(`щит ×${st.shield}`); if (st.stun) tags.push(`пропуск ×${st.stun}`); if (st.miss) tags.push(`промах ×${st.miss}`);
  if (st.dodge) tags.push(`уклон ×${st.dodge}`); if (st.mirror) tags.push("ошибка"); if (st.dot.length) tags.push("проклят");
  if (st.buff.length) tags.push("ярость"); if (st.actMul > 1.01) tags.push("точность"); if (st.actMul < 0.99) tags.push("предан");
  if (fi.side === "hero" && st.mul > 1.01) tags.push(`решимость +${Math.round((st.mul-1)*100)}%`);
  if (st.mul < 0.99) tags.push(`подавлен −${Math.round((1-st.mul)*100)}%`);
  tags.push(...compTags(fi));
  return tags.map(t => `<span>${t}</span>`).join("");
}
function refresh(){
  const f = ui.f; if (!$("#actTitle")) return;
  const S = STAGES[Math.min(ui.curSi != null && !f.over ? ui.curSi : f.si, STAGES.length - 1)];
  $("#actTitle").innerHTML = `Акт ${ROMAN[S.act]}. <span>${ACT_NAMES[S.act]}</span>`;
  $("#wcenter").textContent = `АКТ ${ROMAN[S.act]} · ${S.name.toUpperCase()}`;
  const h = f.hero, hp = clamp(h.hp / h.maxHp, 0, 1) * 100;
  $("#hp-hero").style.width = hp + "%"; $("#hpg-hero").style.width = hp + "%";
  $("#hpn-hero").textContent = `${CC().bars[0]} ${Math.max(0, Math.ceil(h.hp))} / ${h.maxHp}`; $("#st-hero").innerHTML = statusTags(h);
  const v = ui.dispFoe, side = $("#world .side.v");
  side.style.visibility = v ? "visible" : "hidden";
  if (v){
    $("#nm-villain").textContent = v.name; $("#rl-villain").textContent = v.role;
    const vp = clamp(v.hp / v.maxHp, 0, 1) * 100;
    $("#hp-villain").style.width = vp + "%"; $("#hpg-villain").style.width = vp + "%";
    $("#hpn-villain").textContent = v.kit.id === "time" ? `осталось ${Math.max(0, Math.ceil(v.hp))}%` : `${CC().bars[1]} ${Math.max(0, Math.ceil(v.hp))} / ${v.maxHp}`;
    $("#st-villain").innerHTML = statusTags(v);
  }
  if ($("#inkNum")) $("#inkNum").textContent = f.ink;
  document.querySelectorAll("#inkDrops i").forEach((d, i) => d.classList.toggle("on", i < f.ink));
  if ($("#liveNum")){ $("#liveNum").textContent = f.live + "%";
  $("#liveBar").style.width = f.live + "%";
  $("#liveBar").style.background = f.live > 66 ? "var(--ok)" : f.live > 33 ? "var(--gold)" : "var(--red)"; }
}

function renderHand(){
  const f = ui.f; if (!$("#hand")) return;
  const sig = JSON.stringify([ui.sel, f.over, ui.hand.map(h => h && [h.id, h.ready > 0, cardUsable(f, h.id), liveCost(f, h.id)])]);
  if (sig !== ui.handSig){ ui.handSig = sig;
  $("#hand").innerHTML = ui.hand.map((h, i) => {
    if (!h || h.ready > 0) return `<div class="card empty">пишется…</div>`;
    const c = CARDS[h.id], ok = cardUsable(f, h.id);
    return `<button type="button" class="card${c.noTarget ? " meta" : ""}" data-i="${i}" aria-pressed="${ui.sel===i}" ${ok?"":"disabled"}>
      <span class="cost">${c.ink}</span><span class="cname">${c.name}</span><span class="cdesc">${c.desc}</span>
      <span class="clive">−${liveCost(f, h.id)}% живости</span></button>`;
  }).join("");
  document.querySelectorAll("#hand .card[data-i]").forEach(b => b.addEventListener("click", () => selectCard(+b.dataset.i)));
  }
  const sel = ui.sel != null && ui.hand[ui.sel];
  if (ui.sel != null && (!sel || sel.ready > 0 || !cardUsable(f, sel.id))) ui.sel = null;
  const tgt = ui.sel != null && !f.over;
  $("#f-hero").classList.toggle("targetable", !!tgt);
  $("#f-villain").classList.toggle("targetable", !!tgt && !!f.foe);
  const narr = f.foe && f.foe.kit.id === "narrator";
  $("#handHint").textContent = tgt ? `«${CARDS[ui.hand[ui.sel].id].name}»: выберите, на кого бросить${f.foe ? "" : " (противника на этом этапе нет, только на героя)"}${narr?" (на Рассказчика +1 чернила)":""}. Esc — отмена.` : "";
}
