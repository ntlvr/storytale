/* ---------- Оценка: судят только саму историю ----------
   Шесть составляющих (0–100), у критиков и читателей свои веса, у каждого жанра свои акценты.
   Навыки автора напрямую сюда почти не входят: они решают, какая история получится (см. «режиссёр»).
   Исключение — то, что живёт в самом тексте: проза (Стиль), оригинальность (Креативность), и немного
   глубина персонажей, живость реплик и ловкость интриги. */
const COMPS6 = [
  {id:"intr", name:"Интрига"}, {id:"tens", name:"Напряжение"}, {id:"arcs", name:"Арки персонажей"},
  {id:"live", name:"Живость сцен"}, {id:"prose", name:"Проза"}, {id:"orig", name:"Оригинальность"},
];
const SCORE_W = {lit:{intr:1, tens:0.6, arcs:1.4, live:0.6, prose:1.6, orig:1.3}, read:{intr:1.3, tens:1.6, arcs:0.9, live:1.4, prose:0.5, orig:0.5}};
const GENRE_W = { // акценты жанра: множители к весам составляющих
  fantasy:{intr:1, tens:1.1, arcs:1.1, live:1.1, prose:1, orig:1.2},
  detective:{intr:1.6, tens:1.1, arcs:0.8, live:0.9, prose:1, orig:1.3},
  adventure:{intr:1, tens:1.3, arcs:0.9, live:1.5, prose:0.8, orig:1},
  romance:{intr:0.8, tens:0.8, arcs:1.6, live:1.4, prose:1.1, orig:0.9},
  horror:{intr:1, tens:1.6, arcs:0.8, live:1.1, prose:1.1, orig:1},
  drama:{intr:0.9, tens:0.8, arcs:1.5, live:0.8, prose:1.4, orig:1},
};
const TALENT_W = { // какие навыки решают в жанре: из них «режиссёр» берёт талант автора
  fantasy:{creativity:0.3, plot:0.25, chars:0.2, dialog:0.1, style:0.15},
  detective:{creativity:0.3, plot:0.35, chars:0.1, dialog:0.1, style:0.15},
  adventure:{creativity:0.2, plot:0.35, chars:0.15, dialog:0.2, style:0.1},
  romance:{creativity:0.1, plot:0.1, chars:0.35, dialog:0.3, style:0.15},
  horror:{creativity:0.2, plot:0.3, chars:0.1, dialog:0.1, style:0.3},
  drama:{creativity:0.1, plot:0.1, chars:0.35, dialog:0.15, style:0.3},
};
const OUT6 = { // вклад исхода в интригу и напряжение
  epic:[70, 82], saga:[55, 66], solid:[32, 40], cardboard:[10, 14], pyrrhic:[80, 76], tragedy:[72, 76],
  drama:[56, 56], rout:[14, 20], open:[60, 44], cut:[26, 18],
};
const soft = x => x <= 80 ? Math.max(0, x) : 80 + 20 * (1 - Math.exp(-(x - 80) / 40)); // ближе к 100 — труднее

function talentOf(setup){ const s = normSkills(setup.skills), W = TALENT_W[setup.genre] || TALENT_W.fantasy; let t = 0; for (const k in W) t += W[k] * s[k]; return t; }

function storyParts(f){
  const type = classify(f), s = f.setup.skills, A = f.villain.kit, [oi, ot] = OUT6[type];
  const swing = Math.min(3, f.swings), win = f.end === "win", dead = f.compDeaths || 0;
  const joined = f.comps.length, rare = f.comps.reduce((a, c) => a + (c.rar === "L" ? 12 : c.rar === "R" ? 6 : 0), 0);
  const P = {
    intr: oi + 2*(s.plot - 5) + swing*5 + (A.abstract ? 6 : 0) + (f.refused && win ? 6 : 0) + (f.mentorDied ? 6 : 0) + (dead ? 6 : 0) - (f.cardKill ? 25 : 0),
    tens: ot + swing*6 + (f.minHero < 0.25 ? 10 : f.minHero < 0.4 ? 5 : 0) + Math.min(2, f.saves)*4 + (win && f.minHero < 0.25 && type !== "epic" ? 6 : 0),
    arcs: 24 + 3*(s.chars - 5) + (f.mentorDied ? 12 : 0) + (f.refused ? (win ? 10 : 4) : 0) + joined*7 + dead*12 + Math.min(2, f.saves)*5
      + (["win","lose","both"].includes(f.end) ? 10 : 0) - (f.end === "cut" ? 15 : 0) + (type === "cardboard" ? -10 : ["epic","tragedy","pyrrhic"].includes(type) ? 8 : 0),
    live: f.live*0.3 + 2.5*(s.dialog - 5) + Math.min(12, f.crits + f.specials)*2.6 + Math.min(6, f.fights)*3.5 + swing*3 + (f.skipped.length ? -6*f.skipped.length : 10),
    prose: 2 + 9.6*s.style + (f.live - 75)*0.12,
    orig: 7.4*s.creativity + rare + (A.abstract ? 9 : 0) + (["pyrrhic","tragedy","open","drama"].includes(type) ? 7 : 0) - 8*(f.setup.repeat || 0) + f.redrafts*1.5,
  };
  for (const k in P) P[k] = Math.round(soft(P[k]));
  return {type, P};
}
function weigh(P, kind, genre){ const W = SCORE_W[kind], G = GENRE_W[genre] || GENRE_W.fantasy; let a = 0, b = 0; for (const k in W){ const w = W[k] * G[k]; a += w * P[k]; b += w; } return a / b; }
const stretch = x => x * 0.92 + Math.max(0, x - 70) * 0.5; // середина чуть строже, шедевры отрываются от «просто хороших»
function storyScore(f){ const {type, P} = storyParts(f), lit = stretch(weigh(P, "lit", f.setup.genre)), read = stretch(weigh(P, "read", f.setup.genre)); return {type, P, lit, read, total:(lit + read) / 2}; }

function score(f){
  const {type, P, lit, read} = storyScore(f), C = CAST[f.setup.genre], O = {...OUTCOMES[type], name:(C.out && C.out[type]) || OUTCOMES[type].name};
  const G = GENRE_W[f.setup.genre] || GENRE_W.fantasy, notes = [];
  notes.push(["Тип истории: " + O.name, ""]);
  COMPS6.forEach(c => notes.push([c.name + (G[c.id] >= 1.3 ? " · важно в жанре" : G[c.id] <= 0.85 ? " · не главное в жанре" : ""), String(P[c.id])]));
  const d = f.dir[0];
  if (d) notes.push([`Талант автора в жанре ${talentOf(f.setup).toFixed(1)}: первая глава — дубль ${d.rank + 1} из ${d.n}`, `${Math.round(d.p * 100)}-й перцентиль`]);
  if (f.cards) notes.push([`Вмешательств автора: ${f.cards}, живость ${f.live}%`, ""]);
  return {type, O, lit:clamp(Math.round(lit), 0, 100), read:clamp(Math.round(read), 0, 100), P, notes};
}

