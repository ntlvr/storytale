function handApply(){ for (const k in HAND) delete HAND[k]; let saved = {}; try { saved = JSON.parse(localStorage.getItem("bitva-hand") || "{}"); } catch(e){}
  for (const src of [BOOK_HAND, saved]) for (const k in src){ HAND[k] = HAND[k] || {awful:[], bad:[], mid:[], high:[]}; for (const t of HAND_TIERS) HAND[k][t] = HAND[k][t].concat(src[k][t] || []); }
  for (const k in BOOK_DRAFT){ HAND[k] = HAND[k] || {awful:[], bad:[], mid:[], high:[]}; for (const t of ["awful","bad"]) if (!HAND[k][t].length) HAND[k][t] = (BOOK_DRAFT[k][t] || []).slice(); }
  const n = Object.values(HAND).reduce((a, x) => a + HAND_TIERS.reduce((b, t) => b + x[t].length, 0), 0);
  const el = $("#handOut"); if (el) el.textContent = n ? `Ручных вариантов: ${n} в ${Object.keys(HAND).length} строках. Они идут в книги вместо генерированных примерно в 7 случаях из 10.` : "Ручных вариантов пока нет. Таблица: shablony-knigi.xlsx в файлах проекта.";
}
function handParse(wb){
  const out = {}, T = {"Ужасный":"awful", "Плохой":"bad", "Средний":"mid", "Высокий":"high"};
  for (const name of wb.SheetNames){ if (!["События","Книга"].includes(name)) continue;
    XLSX.utils.sheet_to_json(wb.Sheets[name], {defval:""}).forEach(r => { const key = String(r["Ключ"] || "").trim(); if (!key) return;
      for (const col in r){ const m = col.match(/^(Ужасный|Плохой|Средний|Высокий)/); const v = String(r[col] || "").trim(); if (!m || !v) continue;
        (out[key] = out[key] || {awful:[], bad:[], mid:[], high:[]})[T[m[1]]].push(v); } }); }
  return out;
}
function loadXLSXLib(){ return window.XLSX ? Promise.resolve() : new Promise((ok, bad) => { const sc = document.createElement("script"); sc.src = "https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"; sc.onload = ok; sc.onerror = bad; document.head.appendChild(sc); }); }
$("#handFile").addEventListener("change", async e => {
  const file = e.target.files[0]; if (!file) return; $("#handOut").textContent = "Читаю таблицу…";
  try { await loadXLSXLib(); const wb = XLSX.read(await file.arrayBuffer(), {type:"array"}), data = handParse(wb);
    try { localStorage.setItem("bitva-hand", JSON.stringify(data)); } catch(x){ Object.assign(BOOK_HAND, data); }
    handApply(); } catch(x){ $("#handOut").textContent = "Не получилось прочитать файл: " + x.message; }
  e.target.value = "";
});
$("#handReset").addEventListener("click", () => { try { localStorage.removeItem("bitva-hand"); } catch(x){} handApply(); });
handApply();

$("#simBtn").addEventListener("click", () => {
  const r = simulate(setup(), 100);
  const order = ["epic","saga","solid","cardboard","pyrrhic","tragedy","drama","rout","open","cut"];
  $("#simOut").innerHTML = `<b>${HC().role} против: ${VC().name}.</b> победа героя ${Math.round(r.wins*100)}%, литературность ≈ ${Math.round(r.lit)}, читабельность ≈ ${Math.round(r.read)}.<br>` +
    order.filter(k => r.count[k]).map(k => `${OUTCOMES[k].name} ${r.count[k]}%`).join(" · ");
});

function hudNames(){
  fixCast(); const P = HC(), A = VC();
  $("#nm-hero").textContent = P.name; $("#rl-hero").textContent = P.role;
  $("#nm-villain").textContent = A.name; $("#rl-villain").textContent = A.role;
  const sv = $("#world .side.v"); if (sv) sv.style.visibility = "visible";
}
function setGenre(){
  const g = GENRES[ui.genre];
  $("#sheet").style.setProperty("--genre-tint", g.tint);
  hudNames();
}

