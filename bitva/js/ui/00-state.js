/* ---------- Состояние интерфейса ---------- */
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const ui = {
  skills:{...SKILL_DEF},
  genre:"fantasy", protag:"knight", antag:"wizard",
  f:null, speed:1, paused:false, hand:[], sel:null, holdUntil:0, acc:0, last:0, draft:1, biblio:[],
};
try { const saved = JSON.parse(localStorage.getItem("bitva-setup")||"null"); if (saved) Object.assign(ui, saved); } catch(e){}
ui.comboWant = String(ui.genre || "").includes("+") ? ui.genre : null; if (ui.comboWant) ui.genre = ui.comboWant.split("+")[0];
// Временно работаем только с фэнтези (просьба PV 2026-11-25). Остальные жанры не удалены: чтобы вернуть, впиши их сюда или сделай null.
