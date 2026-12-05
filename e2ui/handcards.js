/* v144 (PV): карточки персонажа — «рука карт». Слоты остаются на листе «Карточки», а все доступные
   карточки лежат веером внизу экрана. Карточку тянешь в слот (или просто нажимаешь), при наведении она
   поднимается с описанием. Закрытые не показываются, только счётчик «ещё N откроются». */
(function(){
  const TN = {tr:"черта", neg:"минус", pk:"перк"};
  function layout(root){
    const list = root.querySelector(".cc-list"); if (!list) return;
    let hand = root.querySelector(".cc-hand");
    if (!hand){ hand = document.createElement("div"); hand.className = "cc-hand";
      hand.innerHTML = `<div class="cc-hand-h"><b>Рука</b><span>тяни карточку в слот или просто нажми · наведи, чтобы прочитать</span></div><div class="cc-fan"></div><p class="cc-more"></p>`;
      const grid = root.querySelector(".cc-grid"); grid.after(hand); hand.querySelector(".cc-fan").appendChild(list); }
    fan(root, list, hand);
    if (!list._mo){ list._mo = new MutationObserver(() => fan(root, list, hand)); list._mo.observe(list, {childList:true}); }
  }
  function fan(root, list, hand){
    const all = [...list.querySelectorAll(".cc-card")], locked = all.filter(b => b.classList.contains("lock")), cards = all.filter(b => !b.classList.contains("lock") && b.getAttribute("aria-pressed") !== "true");
    const n = cards.length, mid = (n - 1) / 2;
    cards.forEach((b, i) => { const d = i - mid; b.style.setProperty("--rot", (d * Math.min(5, 26 / Math.max(1, n))).toFixed(1) + "deg"); b.style.setProperty("--dy", (Math.abs(d) ** 1.6 * 2.2).toFixed(1) + "px"); b.style.setProperty("--z", 10 + i);
      if (!b.querySelector(".cc-ty")){ const t = [...b.classList].find(c => c.startsWith("t-")); const s = document.createElement("i"); s.className = "cc-ty"; s.textContent = TN[t && t.slice(2)] || ""; b.prepend(s); }
      if (b.dataset.etip){ b.setAttribute("aria-description", b.dataset.etip); b.removeAttribute("data-etip"); } // описание теперь на самой карточке
      if (!b._drag) drag(root, b); });
    const free = !root.querySelector(".cc-slots .cc-card.empty");
    hand.classList.toggle("full", free);
    hand.querySelector(".cc-more").textContent = (n ? "" : "Все доступные карточки уже на листе. ") + (locked.length ? `Ещё ${locked.length} ${locked.length === 1 ? "карточка откроется" : locked.length < 5 ? "карточки откроются" : "карточек откроются"} с опытом в жанре.` : "") + (free && n ? " Слоты заняты: убери карточку со слота, чтобы положить другую." : "");
  }
  // перетаскивание в слоты; короткое нажатие работает как раньше (клик)
  function drag(root, b){ b._drag = true; let sx, sy, on = false, moved = false;
    b.addEventListener("pointerdown", e => { if (b.disabled || e.button > 0) return; sx = e.clientX; sy = e.clientY; on = true; moved = false; b.setPointerCapture(e.pointerId); });
    b.addEventListener("pointermove", e => { if (!on) return; const dx = e.clientX - sx, dy = e.clientY - sy;
      if (!moved && Math.hypot(dx, dy) > 8){ moved = true; b.classList.add("drag"); }
      if (moved){ b.style.setProperty("--mx", dx + "px"); b.style.setProperty("--my", dy + "px");
        const sl = root.querySelector(".cc-slots"), r = sl.getBoundingClientRect(); sl.classList.toggle("drop", e.clientX > r.left && e.clientX < r.right && e.clientY > r.top - 20 && e.clientY < r.bottom + 20); } });
    const end = e => { if (!on) return; on = false; const sl = root.querySelector(".cc-slots"), hit = sl.classList.contains("drop"); sl.classList.remove("drop");
      b.classList.remove("drag"); b.style.removeProperty("--mx"); b.style.removeProperty("--my");
      if (moved){ b._skip = true; setTimeout(() => b._skip = false, 0); if (hit) b._skip = false, b.click(); } };
    b.addEventListener("pointerup", end); b.addEventListener("pointercancel", end);
    b.addEventListener("click", e => { if (b._skip){ e.stopImmediatePropagation(); e.preventDefault(); b._skip = false; } }, true);
  }
  new MutationObserver(() => { const root = document.querySelector("#view .cc"); if (root && !root.querySelector(".cc-hand")) layout(root); })
    .observe(document.getElementById("view") || document.body, {childList:true, subtree:false});
  const root0 = document.querySelector("#view .cc"); if (root0) layout(root0);
})();
