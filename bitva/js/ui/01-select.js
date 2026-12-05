/* ---------- Экран выбора ---------- */
function chipRow(obj, key, labelFn){
  return `<div class="chips" role="group">` + Object.entries(obj).map(([id, o]) =>
    `<button type="button" class="chip${o.abstract?" abstract":""}" data-k="${key}" data-v="${id}" aria-pressed="${ui[key]===id}">${labelFn(o, id)}</button>`).join("") + `</div>`;
}
function renderSetup(){
  fixCast();
  $("#world").classList.add("calm"); $("#wcenter").textContent = ""; wv.st = {hero:fstate(), villain:fstate()}; hudNames();
  const G = GENRES[ui.genre], C = CC(), P = HC(), A = VC();
  const PB = PROTAGS[P.base], AB = ANTAGS[A.base];
  $("#view").innerHTML = `<section class="setup">
    <div><div class="prompt">Эта книга про <em>${G.name}</em>…</div>${((ui.g1 && comboKey(ui.g1, ui.g2 || "") === ui.genre) || (ui.g1 = gParts(ui.genre)[0], ui.g2 = gParts(ui.genre)[1] || ""), chipRow(Object.fromEntries(BASE_G.filter(k => !ACTIVE_GENRES || ACTIVE_GENRES.includes(k)).map(k => [k, GENRES[k]])), "g1", o => o.label))}
      ${ACTIVE_GENRES ? "" : `<div class="prompt" style="margin-top:10px">И немного… <small>(второй жанр по желанию)</small></div>${chipRow(Object.fromEntries([["", {label:"ничего"}], ...BASE_G.filter(k => k !== ui.g1).map(k => [k, GENRES[k]])]), "g2", o => o.label)}`}${ACTIVE_GENRES && ACTIVE_GENRES.length < Object.keys(GENRES).length ? `<div class="hint">Остальные жанры временно выключены.</div>` : ""}</div>
    <div><div class="prompt">${C.heroQ}: <em>${esc(P.name)}</em>, ${esc(P.role.toLowerCase())}.</div>${chipRow(C.heroes, "protag", o => esc(o.role))}
      <div class="hint">Приём: ${esc(P.sp[0])}.${PB.trait ? " " + PB.trait + "." : ""}</div></div>
    <div><div class="prompt">${C.foeQ}: <em>${esc(A.name)}</em>${A.name !== A.role ? ", " + esc(A.role.toLowerCase()) : ""}.</div>
      ${chipRow(C.foes, "antag", o => esc(o.abstract ? o.name : o.role) + (o.abstract ? " <small>абстр.</small>" : ""))}
      <div class="hint">Приём: ${esc(A.sp[0])}.${AB.trait && A.base !== "narrator" ? " " + AB.trait + "." : A.base === "narrator" ? " Карты на неё или него стоят +1 чернила." : ""}</div></div>
    <div class="hint">Шкалы в этом жанре: у героя «${C.bars[0]}», у противника «${C.bars[1]}».</div>
    <div class="startrow"><button class="btn primary" id="startBtn" type="button">Начать писать</button>
      <span class="hint">История пишется сама. ${PLAYER_HAND ? "Копите чернила и вмешивайтесь картами. " : ""}Пробел ставит паузу.</span></div>
  </section>`;
  document.querySelectorAll(".chip").forEach(b => b.addEventListener("click", () => { ui[b.dataset.k] = b.dataset.v;
    if (b.dataset.k === "g1" || b.dataset.k === "g2"){ if (ui.g1 === ui.g2) ui.g2 = ""; ui.genre = makeCombo(ui.g1, ui.g2);
      if (ui.g2 && HYB[ui.genre]){ ui.protag = HYB[ui.genre].h[0][0]; ui.antag = HYB[ui.genre].v.id; }
      else if (ui.g2){ const [A, B] = gParts(ui.genre), C = CAST[ui.genre]; if (!C.heroes[ui.protag]) ui.protag = Object.keys(CAST[A].heroes)[0];
        const hh = homeOf(ui.genre, "h", ui.protag), other = hh === A ? B : A; if (!C.foes[ui.antag] || homeOf(ui.genre, "v", ui.antag) === hh) ui.antag = Object.keys(CAST[other].foes).find(x => C.foes[x]) || ui.antag; } } fixCast(); saveSetup(); setGenre(); renderSetup(); }));
  $("#startBtn").addEventListener("click", startFight);
}

