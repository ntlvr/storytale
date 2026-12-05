/* ---------- Подсказка режиссёра ---------- */
function syncHand(){ if (ui.f) ui.f.handIds = ui.hand.filter(h => h).map(h => h.id); }
function chanceText(x, T){ // точность оценки растёт с талантом автора
  if (T < 4) return x < 0.34 ? "низкий" : x < 0.67 ? "средний" : "высокий";
  const st = T < 7 ? 10 : 5; return "~" + clamp(Math.round(x * 100 / st) * st, 5, 95) + "%";
}
function hintCheck(){
  const f = ui.f; if (!f || f.over || !f.hints) return false;
  const h = f.hints.find(h => !h.done && h.beat === f.beat && h.dirN === f.dirN); if (!h) return false;
  h.done = true;
  const i = ui.hand.findIndex(x => x && x.id === h.id && !(x.ready > 0)); if (i < 0 || !cardUsable(f, h.id) || f.ink < cardCost(f, h.id, h.side)) return false;
  f.hintAct = f.hintAct || {}; f.hintAct[f.act] = (f.hintAct[f.act] || 0) + 1;
  ui.hint = {...h, i};
  const T = talentOf(f.setup), c = CARDS[h.id], on = h.side === "hero" ? fill("{h.a}") : h.side ? (f.foe.boss ? fill("{v.a}") : f.foe.name) : "";
  const why = {brink:`${f.hero.short} на грани.`, boss:"Финальная битва только началась.", meet:`Первая встреча с ${f.villain.name === f.foe.name ? "главным противником" : f.foe.name}.`}[h.why] || "";
  const el = $("#dirHint"); el.hidden = false;
  el.innerHTML = `<div class="dh-t">Режиссёр</div><div class="dh-x">${esc(why)} Сыграть «${c.name}»${on ? " на " + esc(on) : ""}? Шанс сильного финала ${T < 4 ? "" : "с картой "}<b>${chanceText(h.ch, T)}</b>, без неё ${chanceText(h.base, T)}.</div>
    <div class="dh-b"><button class="btn small primary" id="dhYes" type="button">Разыграть</button><button class="btn small" id="dhNo" type="button">Не сейчас</button></div>`;
  $("#dhYes").addEventListener("click", () => hintClose(true)); $("#dhNo").addEventListener("click", () => hintClose(false));
  document.querySelectorAll("#hand .card").forEach(b => b.classList.toggle("advised", +b.dataset.i === i));
  return true;
}
function hintClose(play){
  const h = ui.hint; if (!h) return; ui.hint = null; $("#dirHint").hidden = true; ui.last = performance.now(); ui.acc = 0;
  document.querySelectorAll("#hand .card.advised").forEach(b => b.classList.remove("advised"));
  if (play){ ui.sel = h.i; targetClick(h.side); }
}
function selectCard(i){
  const f = ui.f, h = ui.hand[i]; if (!h || h.ready > 0 || !cardUsable(f, h.id)) return;
  if (CARDS[h.id].noTarget){ ui.sel = i; targetClick(null); return; }
  ui.sel = ui.sel === i ? null : i; renderHand();
}
function targetClick(side){
  if (ui.sel == null) return;
  const h = ui.hand[ui.sel], ev = playCard(ui.f, h.id, side);
  if (!ev){ $("#handHint").textContent = "Сейчас эту карту не сыграть."; return; }
  ui.hand[ui.sel] = {...drawCard(), ready:3}; ui.sel = null; syncHand();
  handle(ev); renderHand(); refresh();
  if (ui.f.over && !ui.finished){ ui.finished = true; setTimeout(finish, 1300); }
}

