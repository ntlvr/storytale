/* v140: карточки выдаются разом в конце каждого акта (вступление — сразу, 1–2 шт).
   v136: карточки битов в бою собираются кликом (все жанры).
   Пока на экране есть несобранная карточка, бой стоит на паузе. Мышь: наведение — карточка выезжает вперёд
   и показывает, что случилось; клик — собрать. Палец: первый тап раскрывает, второй собирает.
   Кнопка «Дописать» (промотать) пока работает всегда; в игре её откроет только апгрейд. */
(function(){
  if (typeof bcardShow !== "function" || typeof loop !== "function") return;
  ui.cardWait = 0; ui.cardsGot = 0;
  const NATIVE = Element.prototype.remove, release = () => { ui.cardWait = 0; queue = []; after = []; held = []; actBar(false); clearTimeout(nextT); nextT = null; document.querySelectorAll("#world .bcard.wait").forEach(x => NATIVE.call(x)); };
  function deck(){ const w = $("#world"); if (!w) return null; let d = w.querySelector(".bc-deck");
    if (!d){ d = document.createElement("div"); d.className = "bc-deck"; d.innerHTML = `<span class="bc-dk-n">0</span><small>карточек</small>`; w.appendChild(d); }
    return d; }
  const _show = bcardShow;
  // очередь: на столе всегда одна карточка; следующая — после того, как собрана предыдущая и история чуть продвинулась
  let queue = [], nextT = null;
  const pump = delay => { clearTimeout(nextT); nextT = setTimeout(() => { nextT = null; if (!ui.f || ui.finished || ui.cardWait > 0 || !queue.length) return; showNow(queue.shift()); }, delay); };
  // карточка боя (стычка, финал) показывается, когда бой на экране закончился, а не в его начале
  let after = [];
  window.__cards = () => ({queue:queue.length, nextT:!!nextT, cardWait:ui.cardWait || 0, after:after.length, held:held.length}); // v152: для лога боя
  // v140: карточки копятся за акт и выдаются разом в его конце; в начале истории — 1–2 карточки вступления
  let held = [], curAct = 0, introLeft = 2;
  const ROMAN = ["I", "II", "III", "IV", "V"];
  function actBar(on, title){ const w = $("#world"); if (!w) return; let d = w.querySelector(".bc-actend");
    if (!on){ if (d) d.remove(); const box = w.querySelector(".bcards"); if (box) box.classList.remove("spread"); return; }
    if (!d){ d = document.createElement("div"); d.className = "bc-actend"; w.appendChild(d); }
    d.innerHTML = `<b>${esc(title)}</b><span>Что выбил автор за акт. Наведи, чтобы прочитать, нажми, чтобы собрать.</span><button type="button">Собрать все</button>`;
    d.querySelector("button").onclick = () => [...w.querySelectorAll(".bcards .bcard.wait")].forEach((x, i) => setTimeout(() => x.click(), i * 90)); }
  function flush(title){ if (!held.length || !ui.f || (ui.finished && !ui.bcFinal)) return false;
    const list = held; held = []; const w = $("#world"); if (!w) return false;
    let box = w.querySelector(".bcards"); if (!box){ box = document.createElement("div"); box.className = "bcards"; w.appendChild(box); }
    box.classList.add("spread"); box.style.setProperty("--n", list.length);
    actBar(true, title); list.forEach(showNow); return true; }
  bcardShow = function(b){
    if (!ui.f || ui.finished) return;
    if (introLeft > 0 && curAct === 0 && ui.f.si === 0){ introLeft--; if (ui.cardWait > 0 || nextT || queue.length){ queue.push(b); return; } showNow(b); return; }
    held.push(b);
  };
  function showNow(b){
    if (!ui.f || (ui.finished && !ui.bcFinal)) return;
    const w = $("#world"); if (!w) return;
    _show(b);
    const box = w.querySelector(".bcards"), el = box && box.lastElementChild; if (!el) return;
    // карточку убирает только игрок: снимаем авто-исчезновение, оставляя её на экране
    el.classList.add("wait"); el.setAttribute("role", "button"); el.tabIndex = 0;
    el.remove = function(){ if (this.classList.contains("wait")){ this.classList.remove("off"); return; } NATIVE.call(this); };
    el.title = "Нажми, чтобы собрать карточку";
    const txt = b.text ? String(b.text).replace(/\s+/g, " ").trim() : "";
    if (txt){ const p = document.createElement("p"); p.className = "bc-txt"; p.textContent = txt; el.appendChild(p); }
    const hint = document.createElement("u"); hint.className = "bc-hint"; hint.textContent = "нажми, чтобы собрать"; el.appendChild(hint);
    ui.cardWait++; deck();
    let ptr = "mouse";
    el.addEventListener("pointerdown", e => { ptr = e.pointerType || "mouse"; });
    el.addEventListener("pointerenter", e => { if ((e.pointerType || "mouse") === "mouse") el.classList.add("peek"); });
    el.addEventListener("pointerleave", e => { if ((e.pointerType || "mouse") === "mouse") el.classList.remove("peek"); });
    const take = () => {
      if (el.classList.contains("got")) return;
      const d = deck(), r1 = el.getBoundingClientRect(), r2 = d ? d.getBoundingClientRect() : r1;
      el.style.setProperty("--fx", (r2.left + r2.width / 2 - (r1.left + r1.width / 2)) + "px");
      el.style.setProperty("--fy", (r2.top + r2.height / 2 - (r1.top + r1.height / 2)) + "px");
      el.classList.remove("peek", "wait"); el.classList.add("got");
      ui.cardsGot++; ui.cardWait = Math.max(0, ui.cardWait - 1);
      setTimeout(() => { el.remove(); if (d){ d.querySelector(".bc-dk-n").textContent = ui.cardsGot; d.classList.remove("bump"); void d.offsetWidth; d.classList.add("bump"); } }, 520);
      if (!ui.cardWait) actBar(false);
      if (!ui.cardWait && queue.length) pump(650 / Math.sqrt(ui.speed || 1));
      else if (!ui.cardWait && ui.finishPending){ ui.finishPending = false; setTimeout(finish, 700); }
    };
    // палец: первый тап раскрывает карточку крупно поверх экрана, второй тап (по ней) — собрать
    const openBig = () => { const m = document.createElement("div"); m.className = "bc-modal";
      const c = el.cloneNode(true); c.classList.remove("wait", "off", "got"); c.classList.add("on", "peek", "big"); c.removeAttribute("style"); c.style.setProperty("--bc", el.style.getPropertyValue("--bc"));
      const u = c.querySelector(".bc-hint"); if (u) u.textContent = "нажми ещё раз, чтобы собрать";
      const vv = window.visualViewport, W = vv ? vv.width : innerWidth, H = vv ? vv.height : innerHeight;
      c.style.zoom = Math.max(1, Math.min(W * 0.88 / 340, H * 0.8 / 470)).toFixed(2); // страница без viewport-меты на телефоне ужата — карточку растягиваем до экрана
      m.appendChild(c); document.body.appendChild(m); requestAnimationFrame(() => m.classList.add("on"));
      m.addEventListener("click", () => { m.remove(); take(); }); };
    el.addEventListener("click", () => { if (ptr === "touch" && !el.classList.contains("peek")){ el.classList.add("peek"); openBig(); return; } take(); });
    el.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " "){ e.preventDefault(); take(); } });
  }
  // карточки этапа ставим в очередь сразу при начале этапа (а не по таймерам): история ждёт, пока они не пройдут по порядку
  if (typeof stageUI === "function"){ const _st = stageUI;
    stageUI = function(e){
      if (!(e && e.t === "stage" && ui.preCards && ui.f && !ui.finished && ui.bcShown)) return _st.apply(this, arguments);
      const st = typeof STAGES !== "undefined" && STAGES[e.si], act = st && st.act != null ? st.act : curAct;
      if (act !== curAct){ flush("Конец акта " + (ROMAN[curAct] || curAct + 1)); curAct = act; }
      const mine = []; ui.preCards.forEach((b, i) => { if (b.si === e.si && !ui.bcShown.has(i)){ ui.bcShown.add(i); mine.push(b); } });
      const r = _st.apply(this, arguments);
      mine.forEach(b => bcardShow(b));
      if (queue.length && !ui.cardWait && !nextT) pump(450 / Math.sqrt(ui.speed || 1));
      return r; }; }
  // пауза: пока ждёт хоть одна карточка, такты не идут (картинка и анимации живут)
  const _loop = loop;
  loop = function(now){
    if (after.length && ui.f && !ui.finished){ const f = ui.f, ready = after.filter(x => f.foe !== x.foe || x.foe.hp <= 0 || f.over || (f.e2 && !f.e2.q.length));
      if (ready.length){ after = after.filter(x => !ready.includes(x)); ready.forEach(x => { if (ui.cardWait > 0 || nextT || queue.length) queue.push(x.b); else showNow(x.b); }); } }
    // пока на столе или в очереди есть карточка, история стоит: карточки идут строго по порядку событий на экране
    if ((ui.cardWait > 0 || queue.length || nextT) && ui.f && !ui.finished && !ui.f.over){ const p = ui.paused; ui.paused = true; try { return _loop(now); } finally { ui.paused = p; } }
    return _loop(now);
  };
  // итог не открывается, пока на столе лежат несобранные карточки
  if (typeof finish === "function"){ const _fin = finish;
    finish = function(){ if (!ui.bcSkip && !ui.bcFinal && ui.preCards && ui.bcShown) ui.preCards.forEach((b, i) => { if (!ui.bcShown.has(i)){ ui.bcShown.add(i); held.push(b); } }); // хвост истории (эпилог), до которого бой не дошёл на экране
      if (held.length && !ui.bcSkip){ ui.bcFinal = true; if (flush("Конец акта " + (ROMAN[curAct] || curAct + 1))){ ui.finishPending = true; return; } }
      ui.bcFinal = false; if ((ui.cardWait > 0 || queue.length || nextT || after.length) && !ui.finished){ ui.finishPending = true; return; } return _fin.apply(this, arguments); }; }
  // новый бой и «Дописать» сбрасывают ожидание
  const _sf = startFight; startFight = function(){ release(); ui.bcSkip = false; ui.bcFinal = false; curAct = 0; introLeft = 2; ui.cardsGot = 0; ui.finishPending = false; const r = _sf.apply(this, arguments); const d = document.querySelector("#world .bc-deck"); if (d) d.remove(); return r; };
  document.addEventListener("click", e => { if (e.target && e.target.id === "skipBtn"){ release(); ui.bcSkip = true; } }, true);
})();
