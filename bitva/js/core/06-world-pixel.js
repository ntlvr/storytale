/* ---------- Мир: пиксельное окно ---------- */
// Логическое разрешение 240×135, масштаб целыми пикселями через CSS.
// Если рядом со страницей есть art/manifest.json с фонами (240×135) и спрайтами
// (лента из 4 кадров 48×48: покой, удар, ранен, повержен; ноги внизу по центру), они заменяют процедурную графику.
let GY = 112;
const W = 240, H = 135, K = 4, PS = 1.5; // K — пикселей холста на единицу сцены, PS — масштаб процедурных спрайтов
const wv = {g:null, bg:{}, parts:[], nums:[], shake:0, st:{hero:fstate(), villain:fstate()}, enter:0};
function fstate(){ return {lunge:0, flash:0, knock:0, deadAt:0, aura:0}; }
const ART = {bg:{}, bgv:{}, spr:{}};
function loadArt(){
  /* v167 (PV: «подлагивает загрузка»): ленивая загрузка арта — манифест читается сразу, а картинки грузятся только для выбранного жанра
     (остальные жанры — когда игрок их выберет). Ключи: "fantasy", "fantasy@x", "knight", "fantasy-x", "comp-fantasy-x". */
  const tryImg = (src, put) => { const im = new Image(); im.decoding = "async"; im.onload = () => (im.decode ? im.decode().catch(() => {}) : Promise.resolve()).then(() => put(im)); im.src = src; }; // v168: декод заранее, не на первом кадре
  const gOf = k => k === "knight" ? "fantasy" : (k.replace(/^comp-/, "").match(/^[a-z]+/) || [""])[0];
  const done = new Set(), P = {}; let M = null, mRes; const mP = new Promise(r => mRes = r);
  const genre = () => { try { return ui.genre; } catch(e){ return null; } };
  function load(g){ if (!M || !g || done.has(g)) return; done.add(g); const W = []; const tryImg = (src, put) => { W.push(new Promise(r => { const im = new Image(); im.decoding = "async"; im.onload = () => (im.decode ? im.decode().catch(() => {}) : Promise.resolve()).then(() => { put(im); r(); }); im.onerror = () => r(); im.src = src; })); };
    Object.entries(M.bg || {}).forEach(([k, v]) => { if (gOf(k) !== g) return;
      const acts = typeof v === "string" ? [[v]] : v;
      ART.bgv[k] = acts.map(() => []);
      acts.forEach((list, a) => (Array.isArray(list) ? list : [list]).forEach((src, i) => tryImg(src, im => { ART.bgv[k][a][i] = im; ART.bgv[k][a] = ART.bgv[k][a].filter(Boolean); ART.bg[k] = ART.bg[k] || im; })));
    });
    Object.entries(M.sprites || {}).forEach(([k, o]) => { if (gOf(k) === g) tryImg(o.src, im => { ART.spr[k] = {...o, im}; }); });
    P[g] = {n:W.length, d:0, all:Promise.all(W.map(w => w.then(() => P[g].d++)))};
  }
  // v169: стартовый экран ждёт картинки жанра — artReady(g) → {n, d, all}
  window.artReady = g => mP.then(() => { load(g); return P[g] || {n:0, d:0, all:Promise.resolve()}; });
  window.artLoadGenre = load;
  fetch("art/manifest.json").then(r => r.ok ? r.json() : null).then(m => { if (!m) return mRes(); M = m; load(genre()); mRes(); setInterval(() => load(genre()), 300); }).catch(() => mRes());
}
function mulberry(a){ return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const R = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), w, h); };
function disc(g, cx, cy, r, c){ for (let y = -r; y <= r; y++){ const w = Math.round(Math.sqrt(r*r - y*y)); R(g, cx - w, cy + y, w*2 + 1, 1, c); } }
function sky(g, cols, y1){
  const n = cols.length, bh = y1 / n;
  cols.forEach((c, i) => R(g, 0, Math.floor(i*bh), W, Math.ceil(bh) + 1, c));
  for (let i = 1; i < n; i++){ const y = Math.floor(i*bh); for (let x = 0; x < W; x += 2){ R(g, x, y - 1, 1, 1, cols[i]); R(g, x + 1, y, 1, 1, cols[i-1]); R(g, x, y - 3, 1, 1, cols[i]); } }
}
function stars(g, rng, n, ymax, cols){ for (let i = 0; i < n; i++) R(g, rng()*W, rng()*ymax, 1, 1, cols[i % cols.length]); }
function peaks(g, list, c, floor){ for (let x = 0; x < W; x++){ let y = floor; list.forEach(([px, py, s]) => { y = Math.min(y, py + Math.abs(x - px) * s); }); R(g, x, y, 1, floor - y + 1, c); } }
function windows(g, rng, x0, y0, x1, y1, step, lit, dark, p){ for (let y = y0; y < y1; y += step) for (let x = x0; x < x1; x += step) R(g, x, y, 2, 2, rng() < p ? lit : dark); }

function buildBG(genre){
  const c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d"); const rng = mulberry(7);
  if (genre === "fantasy"){
    sky(g, ["#0a0e26","#121638","#1d1f4a","#2c2a5c","#3b3468"], GY);
    stars(g, rng, 70, 70, ["#cfd6ff","#8f9bdc","#ffffff"]);
    disc(g, 196, 24, 9, "#f2e8c4"); disc(g, 199, 21, 3, "#e0d4a8"); disc(g, 192, 27, 2, "#e0d4a8");
    peaks(g, [[20,70,1.1],[70,58,0.9],[130,66,1],[230,60,1]], "#1c1f42", GY);
    peaks(g, [[0,88,0.6],[100,84,0.7],[180,90,0.6]], "#151834", GY);
    // цитадель
    R(g, 150, 60, 40, 30, "#10122a"); [[148,48],[166,40],[184,50]].forEach(([x,y]) => { R(g, x, y, 8, 50, "#10122a"); for (let i = 0; i < 4; i++) R(g, x + i*2, y - 2, 1, 2, "#10122a"); });
    for (let i = 0; i < 7; i++) R(g, 152 + rng()*34, 52 + rng()*30, 1, 2, rng() < .7 ? "#ffc65a" : "#ff9a3c");
    R(g, 0, GY, W, H - GY, "#16301f"); for (let x = 0; x < W; x += 3) R(g, x, GY - (x*7 % 3), 1, 2 + (x % 2), "#1f4229");
    for (let i = 0; i < 40; i++) R(g, rng()*W, GY + 4 + rng()*18, 2, 1, "#0f2216");
  } else if (genre === "scifi"){
    sky(g, ["#04030d","#0a0720","#150c33","#221145"], GY);
    stars(g, rng, 140, GY - 10, ["#ffffff","#a6b8ff","#ffd7f5","#6c7bd6"]);
    disc(g, 60, 34, 18, "#4b3a91"); disc(g, 55, 29, 13, "#6a52b8"); disc(g, 52, 26, 6, "#8f76d9");
    for (let x = -34; x <= 34; x++){ const y = Math.round(34 + x*0.18 + Math.sqrt(Math.max(0, 1 - (x/34)**2))*4); if (Math.abs(x) > 16 || y > 40) R(g, 60 + x, y, 1, 1, "#c7b8ff"); }
    // станция вдали
    R(g, 150, 70, 80, 6, "#1b1d33"); R(g, 170, 56, 6, 20, "#1b1d33"); R(g, 205, 62, 4, 14, "#1b1d33"); for (let x = 152; x < 228; x += 6) R(g, x, 72, 2, 1, "#5ef2ff");
    R(g, 0, GY - 22, W, 22, "#141729"); for (let x = 0; x < W; x += 24){ R(g, x, GY - 22, 1, 22, "#232843"); R(g, x + 4, GY - 16, 14, 8, "#0b0d1c"); R(g, x + 5, GY - 15, 12, 6, "#0f2a3d"); }
    R(g, 0, GY, W, H - GY, "#20243b"); for (let x = 0; x < W; x += 16) R(g, x, GY, 1, H - GY, "#2c3150"); R(g, 0, GY, W, 1, "#5ef2ff");
  } else if (genre === "history"){
    sky(g, ["#140f26","#2a1838","#4a2440","#7a3a3e","#b25a3a","#d98b4a"], GY - 10);
    stars(g, rng, 25, 30, ["#e9d9ff","#ffffff"]);
    disc(g, 120, GY - 14, 14, "#f0b860");
    let x = 0; while (x < W){ const w = 14 + rng()*20 | 0, h = 26 + rng()*30 | 0; R(g, x, GY - h, w, h, "#24131f"); for (let i = 0; i < w; i++) R(g, x + i, GY - h - Math.min(i, w - i)*0.6, 1, Math.min(i, w - i)*0.6 + 1, "#24131f"); if (rng() < .6) R(g, x + 3, GY - h - 12, 3, 8, "#24131f"); windows(g, rng, x + 3, GY - h + 6, x + w - 3, GY - 6, 6, "#ffcf6a", "#1a0d17", .35); x += w + 1; }
    // баррикада
    for (let i = 0; i < 9; i++){ const bx = 92 + i*7, by = GY - 6 - (i % 3)*5; R(g, bx, by, 9, 6, "#3a2418"); R(g, bx, by, 9, 1, "#5a3a24"); }
    disc(g, 104, GY - 14, 5, "#2a1810"); disc(g, 104, GY - 14, 3, "#3a2418");
    R(g, 0, GY, W, H - GY, "#2b2024"); for (let y = GY + 2; y < H; y += 4) for (let x = (y % 8 ? 0 : 3); x < W; x += 7) R(g, x, y, 5, 2, "#362a2e");
  } else if (genre === "detective"){
    sky(g, ["#070a12","#0c111d","#121a29","#1a2436"], GY);
    let x = -4; while (x < W){ const w = 22 + rng()*24 | 0, h = 40 + rng()*55 | 0; R(g, x, GY - h, w, h, rng() < .5 ? "#0e1420" : "#121927"); windows(g, rng, x + 3, GY - h + 4, x + w - 3, GY - 8, 5, rng() < .5 ? "#ffcf6a" : "#ffb04a", "#0a0f19", .28); x += w + 2; }
    R(g, 30, 62, 18, 7, "#2a0f22"); R(g, 31, 63, 16, 5, "#ff4fa3"); R(g, 33, 64, 12, 3, "#ffc2e2");
    R(g, 206, 52, 2, GY - 52, "#1d2433"); R(g, 200, 50, 12, 3, "#1d2433"); R(g, 202, 53, 6, 2, "#ffe7a0");
    for (let i = 0; i < 26; i++) for (let w = 0; w < 26 - i; w++) if ((w + i) % 2 === 0) R(g, 205 - (26 - i)/2 + w, 55 + i*2, 1, 1, "#ffe7a01c");
    R(g, 0, GY, W, H - GY, "#0d1320"); for (let i = 0; i < 70; i++) R(g, rng()*W, GY + 2 + rng()*20, 3 + rng()*6, 1, rng() < .3 ? "#ffcf6a55" : "#26324a");
  } else {
    sky(g, ["#060b09","#0b1511","#112019","#182b21"], GY);
    stars(g, rng, 30, 50, ["#c9e6d0","#7f9e88"]);
    disc(g, 62, 30, 12, "#cfe3c2"); disc(g, 58, 27, 3, "#b4cca6"); disc(g, 66, 34, 2, "#b4cca6");
    peaks(g, [[0,92,0.4],[120,88,0.35],[240,94,0.4]], "#0e1813", GY);
    // дом на холме
    R(g, 160, 64, 46, 34, "#0a110d"); for (let i = 0; i < 24; i++) R(g, 160 + i, 64 - i*0.8, 46 - i*2, 1, "#0a110d"); R(g, 196, 46, 5, 14, "#0a110d");
    R(g, 170, 74, 5, 6, "#ffcf6a"); R(g, 172, 74, 1, 6, "#0a110d"); R(g, 170, 76, 5, 1, "#0a110d");
    // деревья
    [[22,GY],[112,GY],[226,GY]].forEach(([tx, ty]) => { R(g, tx, ty - 40, 3, 40, "#050907"); for (let i = 0; i < 5; i++){ const by = ty - 38 + i*7, d = i % 2 ? 1 : -1; for (let k = 0; k < 10 - i; k++) R(g, tx + 1 + d*k, by - k*0.7, 1, 1, "#050907"); } });
    for (let i = 0; i < 5; i++){ const gx = 70 + i*16; R(g, gx, GY - 9, 6, 9, "#1f2a24"); R(g, gx + 1, GY - 10, 4, 1, "#1f2a24"); R(g, gx + 2, GY - 7, 2, 4, "#2c3a32"); }
    R(g, 0, GY, W, H - GY, "#0f1a14"); for (let i = 0; i < 40; i++) R(g, rng()*W, GY + 3 + rng()*20, 2, 1, "#16251c");
  }
  return c;
}

// Фоны: bg[жанр] = "файл" (акт I) или [[варианты акта I], [акта II], [акта III]]; вариант выбирается случайно на каждый бой.
function pickBg(genre, act){
  const L = ART.bgv[genre]; if (!L) return null;
  for (let a = act; a >= 0; a--){ const list = L[a]; if (list && list.length){ const i = (ui.bgPick ? ui.bgPick[a] : 0) % list.length; return {im:list[i], act:a}; } }
  return null;
}
function actTint(g){
  const a = wv.tintAct || 0; if (!a) return;
  if (a === 1){ g.fillStyle = "rgba(255,120,40,0.13)"; g.fillRect(0, 0, W, H); }
  else { g.fillStyle = "rgba(30,8,50,0.38)"; g.fillRect(0, 0, W, H); const gr = g.createRadialGradient(W/2, H*0.6, H*0.3, W/2, H*0.6, W*0.75); gr.addColorStop(0, "rgba(0,0,0,0)"); gr.addColorStop(1, "rgba(0,0,0,0.55)"); g.fillStyle = gr; g.fillRect(0, 0, W, H); }
}
function rain(g, t){
  for (let i = 0; i < 90; i++){ const x = (i*37 + t*0.09) % (W + 20) - 10, y = (i*53 + t*0.35) % H; R(g, x, y, 0.25, 3, "#b9cbe866"); }
  for (let i = 0; i < 8; i++){ const k = ((t/600 + i*0.37) % 1); if (k < 0.3) R(g, (i*61 + Math.floor(t/600)*29) % W, GY + 4 + (i*7) % 16, 1 + k*6, 0.25, "#cfdcf088"); }
}
function ambient(g, genre, t){
  const rng = mulberry(Math.floor(t / 400));
  if (genre === "detective" || genre === "horror" && false){
    for (let i = 0; i < 70; i++){ const x = (i*37 + t*0.09) % (W + 20) - 10, y = (i*53 + t*0.35) % H; R(g, x, y, 1, 3, "#8fa6c855"); }
  }
  if (genre === "detective"){ for (let i = 0; i < 6; i++){ const x = (i*41 + t*0.02) % W; R(g, x, GY + 6 + (i*7) % 14, 1, 1, "#9fb6d8aa"); } if ((t % 3200) < 140) R(g, 31, 63, 16, 5, "#2a0f22"); }
  if (genre === "horror"){ for (let i = 0; i < 4; i++){ const y = GY - 14 + i*6, off = (t*0.012*(i % 2 ? 1 : -1) + i*50) % W; for (let x = -40; x < W + 40; x += 2) if (Math.sin((x + off)*0.06 + i) > 0.2) R(g, x, y, 2, 2, "#9fbfab14"); } if ((t % 5000) < 90) R(g, 170, 74, 5, 6, "#0a110d"); }
  if (genre === "fantasy" || genre === "scifi"){ for (let i = 0; i < 8; i++) if (rng() < .5) R(g, rng()*W, rng()*60, 1, 1, "#ffffff"); }
  if (genre === "scifi"){ const on = Math.floor(t / 500) % 2; for (let x = 4; x < W; x += 24) R(g, x + 10, GY - 20, 2, 2, on ? "#5ef2ff" : "#ff4fa3"); }
  if (genre === "history"){ for (let i = 0; i < 10; i++){ const x = 96 + (i*13) % 60, y = GY - 20 - ((t*0.02 + i*17) % 40); R(g, x + Math.sin(t/300 + i)*2, y, 1, 1, i % 2 ? "#ffb04a" : "#ff7a3a"); } }
}

/* спрайты: p(dx, dy, w, h, цвет), ось x смотрит «вперёд», ноги на y=0 */
const q4 = v => Math.round(v * K) / K;
const LIT = {};
function lighten(c){ if (LIT[c]) return LIT[c]; const m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(c); if (!m) return c; const n = parseInt(m[1], 16), mix = v => Math.round(v + (255 - v)*0.5).toString(16).padStart(2, "0"); return LIT[c] = "#" + mix(n >> 16) + mix((n >> 8) & 255) + mix(n & 255) + (m[2] || ""); }
function painter(g, cx, fy, dir, flash, sc){ const S = sc || PS; return (dx, dy, w, h, c) => { g.fillStyle = flash ? lighten(c) : c; const x = dir > 0 ? cx + dx*S : cx - (dx + w)*S; g.fillRect(q4(x), q4(fy + dy*S), w*S, h*S); }; }
function human(p, o, t, pose){
  const step = pose === "atk" ? 1 : 0;
  if (o.cape) p(-7, -18, 4, 17, o.cape);
  p(-3, -8, 2, 7, o.legs); p(1 + step, -8, 2, 7, o.legs); p(-4, -1, 3, 1, o.boot); p(1 + step, -1, 3, 1, o.boot);
  if (o.back) o.back(p, t);
  p(-5, -16, 2, 7, o.sleeve || o.body);
  p(-4, -17, 8, o.long ? 13 : 10, o.body);
  if (o.belt) p(-4, -10, 8, 1, o.belt);
  if (o.trim) o.trim(p, t);
  p(-3, -23, 6, 6, o.skin); p(1, -21, 1, 1, o.eye || "#0d0d14");
  if (o.hair) { p(-3, -24, 6, 2, o.hair); p(-3, -23, 1, o.hairLong ? 6 : 3, o.hair); }
  if (o.head) o.head(p, t);
  const ax = pose === "atk" ? 2 : 0;
  p(3 + ax, -16, 2, 6, o.sleeve || o.body); p(3 + ax, -10, 2, 2, o.skin);
  if (o.hand) o.hand(p, t, ax);
}
const SPR = {
  knight:(p, t, pose) => human(p, {body:"#8d97ad", legs:"#5d6577", boot:"#3a3f4d", skin:"#e0b48c",
    back:p => { p(-9, -17, 4, 8, "#2e5aa8"); p(-8, -15, 2, 3, "#f2d16b"); },
    trim:p => { p(-2, -16, 4, 8, "#2e5aa8"); p(-1, -14, 2, 2, "#f2d16b"); },
    head:p => { p(-4, -25, 8, 8, "#a7b0c4"); p(0, -21, 4, 1, "#1a1d26"); p(-3, -25, 6, 1, "#c4ccdc"); p(-2, -28, 2, 3, "#c0392b"); },
    hand:(p, t, ax) => { p(2 + ax, -11, 5, 1, "#c9a227"); p(4 + ax, -24, 1, 13, "#e8ecf5"); p(5 + ax, -23, 1, 11, "#aab2c4"); }}, t, pose),
  scientist:(p, t, pose) => human(p, {body:"#e9edf2", long:true, legs:"#3b4252", boot:"#222631", skin:"#f0c6a0", hair:"#6b3f2a", hairLong:true,
    trim:p => { p(-1, -17, 2, 13, "#c9d1db"); p(-3, -12, 2, 2, "#5aa3e8"); },
    head:p => { p(0, -21, 2, 1, "#88c0ff"); p(-2, -21, 2, 1, "#88c0ff"); },
    hand:(p, t, ax) => { p(5 + ax, -15, 1, 3, "#cccccc"); p(4 + ax, -12, 3, 4, (t % 600) < 300 ? "#7cfc9a" : "#4be37a"); p(5 + ax, -13 - (t % 900)/300, 1, 1, "#c8ffd6"); }}, t, pose),
  common:(p, t, pose) => human(p, {body:"#7a5236", legs:"#3b5a8a", boot:"#2b2b2b", skin:"#e5b48e", hair:"#3a2a1f",
    trim:p => { p(-1, -17, 2, 10, "#e8e0cf"); },
    head:p => { p(-4, -25, 7, 2, "#4b6b3a"); p(2, -24, 3, 1, "#4b6b3a"); },
    hand:() => {}}, t, pose),
  detective:(p, t, pose) => human(p, {body:"#b59a6a", long:true, belt:"#6e5a36", legs:"#2f2f38", boot:"#1d1d22", skin:"#dcae8a",
    trim:p => { p(-1, -17, 1, 13, "#8d7448"); p(-4, -17, 3, 2, "#8d7448"); },
    head:p => { p(-5, -24, 11, 1, "#3a3530"); p(-3, -27, 7, 3, "#3a3530"); p(-3, -25, 7, 1, "#7a1f1f"); p(3, -19, 3, 1, "#eeeeee"); },
    hand:(p, t, ax) => { p(5 + ax, -11, 4, 1, "#222222"); p(5 + ax, -10, 1, 2, "#222222"); if (ax) p(10, -12, 2, 2, "#ffe08a"); }}, t, pose),
  rebel:(p, t, pose) => human(p, {body:"#3d3d4a", legs:"#4a3b33", boot:"#1f1a17", skin:"#e8b896", hair:"#d9822b", hairLong:true,
    trim:p => { p(-3, -18, 6, 2, "#d64541"); p(-6, -17, 3, 4, "#d64541"); },
    hand:(p, t, ax) => { p(5 + ax, -17, 1, 8, "#7a5236"); const f = (t % 300) < 150; p(4 + ax, -20, 3, 3, f ? "#ffb347" : "#ff7b29"); p(5 + ax, -22 + (f ? 0 : 1), 1, 2, "#ffe08a"); }}, t, pose),
  wizard:(p, t, pose) => {
    for (let i = 0; i < 18; i++) p(-4 - Math.floor(i/4), -17 + i, 8 + Math.floor(i/2), 1, i % 5 === 4 ? "#3b2266" : "#4b2d7f");
    p(-3, -23, 6, 6, "#c9b39a"); p(1, -21, 1, 1, "#ff5ad1");
    p(-1, -19, 4, 5, "#d8d8e0"); p(0, -15, 2, 2, "#d8d8e0");
    p(-5, -25, 10, 2, "#3b2266"); p(-3, -28, 6, 3, "#3b2266"); p(-1, -31, 4, 3, "#3b2266"); p(0, -34, 2, 3, "#3b2266"); p(-3, -26, 6, 1, "#c9a227");
    const ax = pose === "atk" ? 3 : 0;
    p(6 + ax, -27, 1, 27, "#6b4a2e"); const glow = (t % 800) < 400; p(5 + ax, -30, 3, 3, glow ? "#b388ff" : "#e1c4ff"); if (glow) p(4 + ax, -29, 5, 1, "#b388ff66");
    p(3, -15, 3, 2, "#4b2d7f"); p(5 + ax, -14, 2, 2, "#c9b39a");
  },
  darkknight:(p, t, pose) => human(p, {body:"#23202b", legs:"#1a1820", boot:"#0f0e13", skin:"#3a3644", cape:"#5c0f16",
    trim:p => { p(-4, -17, 8, 1, "#3a3644"); p(-1, -15, 2, 6, "#5c0f16"); },
    head:p => { p(-4, -25, 8, 8, "#2d2a36"); p(0, -21, 3, 1, "#ff3b3b"); p(-6, -28, 2, 4, "#ccc0a0"); p(4, -28, 2, 4, "#ccc0a0"); p(-7, -29, 1, 2, "#ccc0a0"); p(6, -29, 1, 2, "#ccc0a0"); },
    hand:(p, t, ax) => { p(2 + ax, -11, 6, 1, "#777777"); p(4 + ax, -32, 2, 21, "#c7ccd6"); p(4 + ax, -32, 1, 21, "#e9ecf2"); }}, t, pose),
  orc:(p, t, pose) => {
    const ax = pose === "atk" ? 3 : 0, gr = "#5f8f3e", dk = "#466d2c";
    p(-5, -10, 4, 10, "#4a3628"); p(1 + (ax ? 1 : 0), -10, 4, 10, "#4a3628"); p(-6, -1, 5, 1, "#2a1e16"); p(1, -1, 5, 1, "#2a1e16");
    p(-8, -20, 3, 10, dk);
    p(-6, -21, 12, 12, "#6b4a2e"); p(-6, -13, 12, 2, "#3a2a1c"); p(-2, -21, 2, 8, "#8a6a44");
    p(-4, -28, 9, 8, gr); p(-4, -28, 9, 2, dk); p(2, -25, 2, 1, "#ff3b3b"); p(1, -22, 1, 2, "#f0ead6"); p(4, -22, 1, 2, "#f0ead6"); p(-5, -27, 2, 2, "#3a2a1c");
    p(5 + ax, -20, 3, 9, gr); p(5 + ax, -12, 3, 2, dk);
    p(8 + ax, -28, 1, 20, "#6b4a2e"); p(9 + ax, -29, 4, 7, "#aab0bb"); p(12 + ax, -28, 1, 5, "#d7dbe3");
  },
  madsci:(p, t, pose) => human(p, {body:"#e6e9ee", long:true, legs:"#2c2f3a", boot:"#151821", skin:"#efc9a8",
    trim:p => { p(-1, -17, 1, 13, "#b9c0cc"); p(-4, -9, 8, 1, "#c77dff"); },
    head:p => { [[-5,-27],[-2,-28],[1,-28],[4,-27],[-6,-24]].forEach(([x,y]) => p(x, y, 2, 3, "#f0f0f0")); p(-1, -22, 5, 2, "#3c3c3c"); p(0, -22, 1, 1, "#ffd166"); p(2, -22, 1, 1, "#ffd166"); },
    hand:(p, t, ax) => { p(5 + ax, -15, 1, 3, "#cccccc"); p(4 + ax, -12, 3, 4, "#c77dff"); const b = (t % 700)/700; p(5 + ax, -13 - b*5, 1, 1, "#efd6ff"); p(6 + ax, -12 - ((b + .5) % 1)*5, 1, 1, "#efd6ff"); }}, t, pose),
  narrator:(p, t, pose) => {
    const bob = Math.round(Math.sin(t/400)*2), ax = pose === "atk" ? 4 : 0;
    for (let i = 0; i < 34; i++){ const y = -6 - i + bob, x = 3 - i*0.35 + ax, w = i < 6 ? 1 : Math.min(7, Math.floor((i - 4)/2)); p(x - Math.floor(w/2), y, w, 1, i < 5 ? "#2b2b2b" : i % 6 === 0 ? "#cfc6ae" : "#ece5d1"); if (i > 6) p(x, y, 1, 1, "#b8ad90"); }
    p(3 + ax, -5 + bob, 1, 2, "#111111");
    const dr = (t % 1000)/1000; p(3 + ax, -3 + bob + dr*4, 1, 1, "#111111");
    p(-16, -34 + bob, 7, 3, "#f2efe6"); p(-13, -34 + bob, 2, 3, "#111111"); p(-16, -35 + bob, 7, 1, "#111111");
  },
  shadow:(p, t, pose) => {
    const ax = pose === "atk" ? 3 : 0;
    for (let y = -34; y <= 0; y++){ const k = (y + 35)/36, w = Math.round(9*Math.sin(Math.min(1, k*1.2)*Math.PI*0.62) + 3 + Math.sin(t/180 + y*0.7)); p(-Math.floor(w/2) + ax*(k < .5 ? 1 : 0) - 1, y, w + 2, 1, "#2a1b3d"); p(-Math.floor(w/2) + ax*(k < .5 ? 1 : 0), y, w, 1, "#06060b"); }
    if ((t % 2600) > 120){ p(-3 + ax, -26, 2, 1, "#f4f4ff"); p(2 + ax, -26, 2, 1, "#f4f4ff"); }
  },
  society:(p, t, pose) => {
    const mini = (ox, oy, c, hat, sk) => { p(ox - 2, oy - 6, 1, 6, "#2b2b33"); p(ox + 1, oy - 6, 1, 6, "#2b2b33"); p(ox - 2, oy - 13, 5, 7, c); p(ox - 2, oy - 17, 4, 4, sk); if (hat) hat(ox, oy); p(ox + 1, oy - 16, 1, 1, "#111"); };
    const b = i => Math.round(Math.sin(t/300 + i)*0.6) + (pose === "atk" && i % 2 ? -2 : 0);
    mini(-10, -4 + b(0), "#4a4f63", (x, y) => p(x - 3, y - 18, 6, 1, "#222"), "#c9a487");
    mini(4, -4 + b(1), "#6b3d3d", (x, y) => { p(x - 2, y - 19, 4, 2, "#3a2a1f"); }, "#e0b896");
    mini(12, -3 + b(2), "#3d5a4a", null, "#b98a6a");
    mini(-3, b(3), "#2f3b5c", (x, y) => { p(x - 3, y - 18, 6, 1, "#1a1a1a"); p(x - 2, y - 20, 4, 2, "#1a1a1a"); }, "#e5bf9d");
    mini(8, b(4) + 1, "#5c4a2f", (x, y) => p(x - 2, y - 18, 5, 1, "#aa3333"), "#d9a988");
    mini(-14, 1 + b(5), "#3b3b46", null, "#c69a7c");
  },
  time:(p, t, pose, ratio = 1) => {
    p(-10, -38, 20, 2, "#8b5a2b"); p(-10, -2, 20, 2, "#8b5a2b"); p(-10, -36, 2, 34, "#6b4420"); p(8, -36, 2, 34, "#6b4420");
    for (let i = 0; i < 16; i++){ const w = Math.max(1, 14 - Math.round(i*0.85)); p(-Math.floor(w/2), -36 + i, w, 1, "#a7d3e633"); p(-Math.floor(w/2), -3 - i, w, 1, "#a7d3e633"); }
    const top = Math.round(14*ratio), bot = 14 - top;
    for (let i = 0; i < top; i++){ const row = 15 - i, w = Math.max(1, 14 - Math.round(row*0.85)); p(-Math.floor(w/2), -36 + row, w, 1, "#e3c16f"); }
    for (let i = 0; i < bot; i++){ const w = Math.max(1, 14 - Math.round(i*0.85)); p(-Math.floor(w/2), -3 - i, w, 1, "#d4ad55"); }
    if (ratio > 0.02) for (let y = -20; y < -3 - bot; y++) if ((y + Math.floor(t/60)) % 3) p(0, y, 1, 1, "#f0d68a");
  },
};

/* цифры 3×5 */
const DIG = {"0":"111101101101111","1":"010110010010111","2":"111001111100111","3":"111001111001111","4":"101101111001001","5":"111100111001111","6":"111100111101111","7":"111001001001001","8":"111101111101111","9":"111101111001111","-":"000000111000000","+":"000010111010000"};
function drawNum(g, txt, x, y, col){
  const w = txt.length*4 - 1; let cx = Math.round(x - w/2);
  for (const ch of txt){ const m = DIG[ch]; if (m) for (let i = 0; i < 15; i++) if (m[i] === "1"){ const px = cx + i % 3, py = Math.round(y) + Math.floor(i/3); R(g, px - 1, py, 3, 1, "#0b0b12"); R(g, px, py - 1, 1, 3, "#0b0b12"); } cx += 4; }
  cx = Math.round(x - w/2);
  for (const ch of txt){ const m = DIG[ch]; if (m) for (let i = 0; i < 15; i++) if (m[i] === "1") R(g, cx + i % 3, Math.round(y) + Math.floor(i/3), 1, 1, col); cx += 4; }
}

const POS = {hero:78, villain:162};
const MINION_FALLBACK = {guard:"darkknight", mob:"society", lt:"orc"};
function drawFighter(g, side, kinds, now, foe){
  const keys = Array.isArray(kinds) ? kinds : [kinds];
  let kind = keys.find(k => ART.spr[k]); if (!kind) kind = keys.map(k => MINION_FALLBACK[k] || k).find(k => SPR[k]) || "common";
  const s = wv.st[side], dir = side === "hero" ? 1 : -1, f = ui.f;
  let x = POS[side];
  const lt = now - s.lunge; let pose = "idle";
  const rng = (typeof detMind === "function" && detMind()) || /archer|wizard|rebel|mage|witch|inspector|reporter|widow|singer|newsboy|detective-lt|drama-/.test(kind), LT = rng ? 340 : 440; if (lt < LT){ const t = lt / LT; if (rng) x += (t < 0.25 ? -t / 0.25 * 5 : t < 0.42 ? -5 + (t - 0.25) / 0.17 * 13 : 8 * (1 - (t - 0.42) / 0.58)) * dir; else { const reach = Math.max(0, POS.villain - POS.hero - 34), o = t < 0.28 ? 1 - Math.pow(1 - t / 0.28, 3) : t < 0.58 ? 1 : 1 - Math.pow((t - 0.58) / 0.42, 2); x += o * reach * dir; } pose = t > (rng ? 0.22 : 0.18) && t < 0.72 ? "atk" : "idle"; }
  const kt = now - s.knock; if (kt < 260) x -= Math.sin(kt/260*Math.PI) * 9 * dir;
  const bob = pose === "idle" && kind !== "narrator" && kind !== "time" && !ART.spr[kind] ? (Math.floor(now/500 + (side === "hero" ? 0 : 1)) % 2) * PS : 0;
  const flash = now < s.flash && s.flash - now > 190; // короткая вспышка, без «белых силуэтов»
  const dead = s.deadAt && now > s.deadAt;
  g.save();
  if (dead){ const k = Math.min(1, (now - s.deadAt)/500); g.globalAlpha = ART.spr[kind] && ART.spr[kind].dead != null ? 1 : 1 - k*0.55; if (kind !== "time" && kind !== "society" && !(ART.spr[kind] && ART.spr[kind].dead != null)){ g.translate(x, GY); g.rotate(-dir*k*Math.PI/2); g.translate(-x, -GY); } }
  // тень на земле
  g.fillStyle = "#00000055"; g.fillRect(q4(x - 11), GY, 22, 2);
  const art = ART.spr[kind];
  if (art){
    const idle = art.idle || [0], fr = dead && art.dead != null ? art.dead : now < s.flash && art.hurt != null ? art.hurt : pose === "atk" && art.atk != null ? art.atk : idle[Math.floor(now/520 + (side === "hero" ? 0 : 1)) % idle.length];
    g.translate(q4(x), GY); if (dir < 0) g.scale(-1, 1);
    if (flash && art.hurt == null) g.filter = "brightness(1.6)";
    const isIdle = !dead && pose !== "atk" && fr === idle[0] && art.breath;
    if (isIdle){
      // дыхание: верх корпуса поднимается на 0–2 пикселя, ноги стоят на месте
      const d = [0, 1, 2, 1][Math.floor(now/550 + (side === "hero" ? 0 : 2)) % 4], sp = art.breath, ov = 3;
      g.drawImage(art.im, fr*art.fw, 0, art.fw, sp + ov, -art.ax/K, (-art.ay - d)/K, art.fw/K, (sp + ov)/K);
      g.drawImage(art.im, fr*art.fw, sp, art.fw, art.fh - sp, -art.ax/K, (sp - art.ay)/K, art.fw/K, (art.fh - sp)/K);
    } else g.drawImage(art.im, fr*art.fw, 0, art.fw, art.fh, -art.ax/K, -art.ay/K, art.fw/K, art.fh/K);
    g.filter = "none";
  } else {
    const p = painter(g, x, GY + bob, dir, flash);
    const ratio = kind === "time" && foe ? clamp(foe.hp / foe.maxHp, 0, 1) : 1;
    SPR[kind](p, now, pose, ratio);
  }
  g.restore();
  if (now < s.aura){ for (let i = 0; i < 2; i++) wv.parts.push({x:x + (Math.random() - .5)*22, y:GY - Math.random()*42, vx:0, vy:-0.25, life:40, c:side === "hero" ? "#9fd0ff" : "#ff8fd0", s:1}); }
}

function worldLoop(now){
  const cv = $("#cv"); if (!cv){ requestAnimationFrame(worldLoop); return; }
  const g = wv.g || (wv.g = cv.getContext("2d"));
  g.setTransform(K, 0, 0, K, 0, 0);
  g.imageSmoothingEnabled = false;
  const genre = ui.genre;
  g.save();
  if (wv.shake > 0){ g.translate(Math.round((Math.random() - .5)*wv.shake), Math.round((Math.random() - .5)*wv.shake)); wv.shake *= 0.86; if (wv.shake < 0.5) wv.shake = 0; }
  const G = GENRES[genre];
  const act = ui.f ? STAGES[Math.min(ui.f.si, STAGES.length - 1)].act : 0;
  const bgImg = pickBg(genre, act); wv.tintAct = bgImg && bgImg.act === act ? 0 : act;
  if (bgImg){ GY = bgImg.ground || G.ground; g.drawImage(bgImg.im, 0, 0, W, H); if (G.rain) rain(g, now); }
  else { GY = 112; const fb = G.fb; if (!wv.bg[fb]) wv.bg[fb] = buildBG(fb); g.drawImage(wv.bg[fb], 0, 0); ambient(g, fb, now); }
  const hc = HC(), vc = VC();
  drawComps(g, now);
  drawFighter(g, "hero", [ui.genre + "-" + ui.protag, hc.sprite || hc.base], now);
  if (!ui.f) drawFighter(g, "villain", [ui.genre + "-" + ui.antag, vc.sprite || vc.base], now);
  else if (ui.dispFoe) drawFighter(g, "villain", ui.dispFoe.kinds, now, ui.dispFoe);
  actTint(g);
  wv.parts = wv.parts.filter(q => q.life > 0);
  for (const q of wv.parts){ q.x += q.vx; q.y += q.vy; q.vy += q.gr || 0; q.life--; R(g, q.x, q.y, q.s, q.s, q.c); }
  wv.nums = wv.nums.filter(n => now - n.t0 < 900);
  for (const n of wv.nums){ const k = (now - n.t0)/900; drawNum(g, n.txt, n.x, n.y - k*16, n.c); }
  g.restore();
  // виньетка
  requestAnimationFrame(worldLoop);
}
function burst(side, col, n, spread){
  const x = POS[side], y = GY - 24;
  for (let i = 0; i < n; i++){ const a = Math.random()*Math.PI*2, v = 0.4 + Math.random()*spread; wv.parts.push({x, y, vx:Math.cos(a)*v, vy:Math.sin(a)*v - 0.6, gr:0.06, life:25 + Math.random()*20, c:col[i % col.length], s:Math.random() < .3 ? 2 : 1}); }
}
function wNum(side, txt, c){ wv.nums.push({txt, x:POS[side] + (Math.random() - .5)*8, y:GY - 56, c, t0:performance.now()}); }

