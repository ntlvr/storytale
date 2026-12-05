/* ---------- Рассказ ---------- */
function fill(t, extra){ const f = ui.f, v = ui.dispFoe || f.villain; t = genderFill(f, t); return t.replace(/\{h\}/g, f.hero.short).replace(/\{v\}/g, v.name).replace(/\{t\}/g, extra||""); }
// субтитры на сцене: две последние строки рукописи (кроме заголовков этапов)
function subRender(){ const el = $("#evLast"); if (!el) return; el.innerHTML = ""; (ui.sub || []).forEach((x, i, a) => { const p = document.createElement("p"); p.className = x.cls + (i < a.length - 1 ? " old" : ""); p.textContent = x.text; el.appendChild(p); }); }
function logLine(cls, text){ if (text && cls !== "stage" && text !== ($("#evText") || {}).textContent){ ui.sub = (ui.sub || []).concat({cls, text}).slice(-2); subRender(); }
  const L = $("#log"); if (!L) return; const p = document.createElement("p"); p.className = cls; p.textContent = text; L.appendChild(p); L.scrollTop = L.scrollHeight; }
function nm(fi){ return fi.side === "hero" ? fi.short : fi.name; }
function kindOf(fi){ return fi.side === "hero" ? phOf(HC()) : fi.minion ? null : phOf(VC()); }
const MINION_HIT = ["{m} наседает.","{m} бьёт исподтишка.","{m} не даёт пройти.","{m} атакует всем скопом."];
function lowCheck(){
  const f = ui.f; if (!f || !ui.lowSaid) return;
  const h = f.hero; if (!ui.lowSaid.hero && h.hp > 0 && h.hp / h.maxHp < 0.3 && !f.over){ ui.lowSaid.hero = true; logLine("low", upick(phOf(HC()).low)); }
  const v = f.foe; if (v && v.boss && !ui.lowSaid.villain && v.hp > 0 && v.hp / v.maxHp < 0.3){ ui.lowSaid.villain = true; logLine("low", upick(phOf(VC()).low)); }
}
function narrate(e){
  const f = ui.f; bookEvent(e);
  switch (e.t){
    case "act":
      logLine("act", `Акт ${ROMAN[e.act]}. ${ACT_NAMES[e.act]}.`); showOverlay("Акт " + ROMAN[e.act], ACT_NAMES[e.act]);
      if (e.act === 2 && VC().act3) logLine("", VC().act3);
      break;
    case "stage": logLine("stage", `${STAGES[e.si].name}. ${e.title}.`); logLine("", e.text); break;
    case "hit": {
      let t; const k = kindOf(e.a);
      if (e.a === e.d) t = `${nm(e.a)} ошибается и ранит сам себя.`;
      else if (e.sp && ["Клятва","Сокрушительный удар","Годы"].includes(e.sp.name)) t = fill(e.a.kit.sp.text) + ".";
      else if (!k) t = upick(CC().minionHits).replace("{m}", e.a.name);
      else t = upick(k[e.crit ? "crit" : "hit"]);
      logLine(e.crit ? "crit" : e.sp ? "spec" : "", `${t} (−${Math.round(e.dmg)})`); lowCheck(); break;
    }
    case "special": if (!["Клятва","Сокрушительный удар","Годы"].includes(e.sp.name)) logLine("spec", `«${e.sp.name}». ${fill(e.sp.text)}.`); break;
    case "miss": logLine("", `${nm(e.a)} промахивается.`); break;
    case "dodge": logLine("", `${nm(e.d)} уходит от удара.`); break;
    case "block": logLine("", `Удар по ${nm(e.d)} останавливает невероятная случайность.`); break;
    case "stun": logLine("", `${nm(e.a)} медлит и теряет ход.`); break;
    case "dot": logLine("", `Проклятие жжёт ${nm(e.who)} (−${Math.round(e.dmg)}).`); lowCheck(); break;
    case "raw": logLine("crit", `${fill(e.text, nm(e.who))} (−${Math.round(e.dmg)})`); lowCheck(); break;
    case "heal": logLine("heal", `${nm(e.who)} восстанавливает силы (+${Math.round(e.amt)}).`); break;
    case "card": logLine("author", `Автор вмешивается: «${CARDS[e.id].name}»${e.who ? " → " + nm(e.who) : ""}. Живость −${e.loss}%.`); break;
    case "twist": logLine("author", "Всё переворачивается: тот, кто проигрывал, теперь впереди."); break;
    case "skip": logLine("author", `Автор вырезает этап «${STAGES[e.si].name}».`); break;
    case "redraft": logLine("author", "Автор комкает страницу и пишет этап заново."); break;
    case "foeDown": logLine("", e.who.boss ? "" : `${e.who.name}: путь свободен.`); break;
    case "flee": logLine("", e.who.boss ? `${e.who.name} отступает в тень. Ещё встретимся.` : `${e.who.name} отступает.`); break;
    case "compJoin": logLine("heal", `${e.c.name} теперь с героем: ${COMP_RAR[e.c.rar].name} попутчик, ${e.c.role === "fight" ? "бьётся рядом" : "поддерживает"}.`); break;
    case "compHit": logLine("", `${compLine("hit", e.c)} (−${Math.round(e.dmg)})`); break;
    case "compHurt": logLine(e.crit ? "crit" : "", `${compLine("hurt", e.c)} (−${Math.round(e.dmg)})`); break;
    case "compDie": logLine("low", compLine("die", e.c)); showOverlay("Потеря", e.c.name, true); break;
    case "compSupport": logLine("heal", compLine("sup", e.c)); break;
    case "compSave": logLine("heal", compLine("save", e.c)); break;
    case "end": {
      const H = phOf(HC()), V = phOf(VC());
      if (f.end === "win") logLine("act", V.lose + " " + H.win);
      else if (f.end === "lose") logLine("act", H.lose + " " + V.win);
      else if (f.end === "both") logLine("act", "Они падают вместе. " + H.lose);
      else if (f.end === "cut") logLine("act", `${f.hero.short} погибает на этапе «${STAGES[f.cutAt].name}». Злодей так и не узнал о герое.`);
      else logLine("act", "Последняя страница. Оба на ногах, и ничего не решено.");
      const now = performance.now();
      if (f.end === "win" || f.end === "both") wv.st.villain.deadAt = now + 200;
      if (f.end === "lose" || f.end === "both" || f.end === "cut") wv.st.hero.deadAt = now + 200;
      break;
    }
  }
}
const SIDE_COL = {hero:["#ffffff","#9fd0ff","#4f8cff"], villain:["#ffffff","#ff8f8f","#ff4a4a"]};
function fx(e){
  const now = performance.now(), st = wv.st;
  if (e.t.startsWith("comp")) return compFx(e, now);
  if (e.t === "hit"){
    if (e.a !== e.d) st[e.a.side].lunge = now;
    const d = e.d.side; setTimeout(() => { st[d].flash = performance.now() + 320; st[d].knock = performance.now(); wNum(d, "-" + Math.round(e.dmg), e.crit ? "#ffd166" : "#ffffff"); burst(d, e.crit ? ["#ffd166","#ffffff","#ff7b29"] : SIDE_COL[e.a.side], e.crit ? 22 : 9, e.crit ? 1.8 : 1); wv.shake = Math.max(wv.shake, e.crit ? 8 : 3); }, 140);
  } else if (e.t === "raw" || e.t === "dot"){
    const d = e.who.side; st[d].flash = now + 240; st[d].knock = now; wNum(d, "-" + Math.round(e.dmg), e.t === "dot" ? "#c77dff" : "#ffd166"); burst(d, e.t === "dot" ? ["#c77dff","#7a3cff"] : ["#1b1b24","#3a3a4a","#ffd166"], 14, 1.4); if (e.t === "raw") wv.shake = 5;
  } else if (e.t === "heal"){ wNum(e.who.side, "+" + Math.round(e.amt), "#7cfc9a"); for (let i = 0; i < 14; i++) wv.parts.push({x:POS[e.who.side] + (Math.random() - .5)*18, y:GY - Math.random()*30, vx:0, vy:-0.4 - Math.random()*0.4, life:40, c:i % 2 ? "#7cfc9a" : "#e6ffe9", s:1}); }
  else if (e.t === "miss"){ st[e.a.side].lunge = now; }
  else if (e.t === "dodge"){ st[e.a.side].lunge = now; st[e.d.side].knock = now; }
  else if (e.t === "block"){ st[e.a.side].lunge = now; setTimeout(() => burst(e.d.side, ["#ffd166","#fff3c4"], 12, 1.2), 140); }
  else if (e.t === "special"){ st[e.a.side].aura = now + 700; }
  else if (e.t === "card"){ burst(e.side || "hero", ["#1b1b24","#2a4d9e","#f4f1e6"], 26, 2); wv.shake = 3; }
  else if (e.t === "twist"){ wv.shake = 9; burst("hero", ["#ffd166","#ffffff"], 18, 2); burst("villain", ["#ffd166","#ffffff"], 18, 2); }
}
function showOverlay(big, small, minor){
  document.querySelectorAll(".wbanner").forEach(o => o.remove());
  const o = document.createElement("div"); o.className = "wbanner" + (minor ? " minor" : "");
  o.innerHTML = `${esc(big)}<small>${esc(small)}</small>`; $("#world").appendChild(o); setTimeout(() => o.remove(), minor ? 1000 : 1300);
}

