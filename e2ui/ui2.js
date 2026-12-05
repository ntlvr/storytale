/* v156 (PV): UI-кит v2 — декоратор экрана настройки героя/злодея (Фэнтези): картинки на карточках черт и перков,
   иконки полюсов у шкал, стрелочный прибор «Напряжение». Разметку движка не меняет, только дополняет. */
(function(){
  const ART = {h:"hero arc coward debt friends hot lone memory naive oath revenge selfless sly tongue", v:"villain ace arrogant cruel fanatic ghost retinue shadow sly sore survive tired tongue"};
  const HAS = {}; for (const s in ART){ const a = ART[s].split(" "); HAS[s] = new Set(a.slice(1)); HAS[s].pre = a[0]; }
  const POLE = {"Отвага":"fantasy-courage", "Мудрость":"fantasy-wisdom", "Сила":"fantasy-strength", "Хитрость":"fantasy-cunning", "Клятва":"fantasy-oath", "Воля":"fantasy-will",
    "Напор":"detective-pressure", "Чутьё":"detective-instinct", "Кулак":"detective-fist", "Блеф":"detective-bluff", "Закон":"detective-law", "Свои правила":"detective-ownrules"}; // v159: + Детектив
  const fant = () => typeof ui === "undefined" || ui.genre === "fantasy" || ui.genre === "detective";
  function deco(root){
    if (!fant()) return;
    const side = root.classList.contains("cc-v") ? "v" : "h";
    root.classList.add("u2");
    // v158 (PV): картинки на карточках черт/перков пока не нужны (на каждый жанр слишком много арта) — только рамки по типу
    if (window.U2_CARD_ART) root.querySelectorAll(".cc-card[data-k]").forEach(b => {
      if (b.querySelector(".u2-art")) return; const k = b.dataset.k;
      const a = document.createElement("span"); a.className = "u2-art"; a.setAttribute("aria-hidden", "true");
      if (HAS[side].has(k)) a.style.backgroundImage = "url(art/ui2/" + HAS[side].pre + "-" + k + ".webp)"; else a.classList.add("none");
      b.prepend(a); });
    root.querySelectorAll(".cc-pl").forEach(p => { if (p.querySelector(".u2-pole")) return; const key = POLE[p.textContent.trim()]; if (!key) return;
      const i = document.createElement("span"); i.className = "u2-pole"; i.style.backgroundImage = "url(art/ui2/pole-" + key + ".webp)";
      if (p.classList.contains("r")) p.append(i); else p.prepend(i); });
    const ten = root.querySelector(".cc-ten"), bar = ten && ten.querySelector(".cc-tbar");
    if (bar && !ten.querySelector(".u2-gauge")){
      const b = bar.querySelector("b"), pos = b ? parseFloat(b.style.left) || 50 : 50, ang = (pos - 50) * 2.4;
      const g = document.createElement("div"); g.className = "u2-gauge";
      g.innerHTML = '<span class="g-l">злодей</span><span class="g-r">герой</span><i class="g-face"></i><i class="g-needle" style="--a:' + ang.toFixed(1) + 'deg"></i><i class="g-cap"></i><i class="g-bezel"></i>';
      bar.after(g); bar.classList.add("u2-hide");
      const prev = ten._ang; ten._ang = ang;
      if (prev != null && prev !== ang){ const n = g.querySelector(".g-needle"); n.style.setProperty("--a", prev + "deg"); requestAnimationFrame(() => requestAnimationFrame(() => n.style.setProperty("--a", ang.toFixed(1) + "deg"))); }
    }
  }
  /* v158: итог — карточка «Судьба злодея» с картинкой на досье злодея (только если герой победил и судьба решена) */
  const FATE = {kill:["fate-kill", "Добит", "Герой не оставил злодею второго шанса."], spare:["fate-spare", "Пощажён", "Герой опустил меч и отпустил злодея."],
    jail:["fate-trial", "Под суд", "Злодея взяли живым и отдали под суд."], yield:["fate-surrender", "Сдался", "Злодей сам сложил оружие."]};
  function fateCard(){
    const dos = document.querySelector("#view .edr-dos"); if (!dos || dos.querySelector(".u2-fate") || (typeof ui !== "undefined" && ui.genre !== "fantasy")) return;
    let k = null; try { k = ui.f && ui.f.e2 && ui.f.e2.R && ui.f.e2.R.meta && ui.f.e2.R.meta.fate; } catch(e){}
    const F = FATE[k]; if (!F) return;
    const c = document.createElement("div"); c.className = "u2-fate"; c.setAttribute("data-etip", "Судьба злодея: " + F[1] + "\n" + F[2]);
    c.innerHTML = '<small>Судьба злодея</small><span class="f-im"></span><i class="f-st"></i>';
    c.querySelector(".f-im").style.backgroundImage = "url(art/ui2/" + F[0] + ".webp)"; c.querySelector(".f-st").textContent = F[1];
    dos.appendChild(c); requestAnimationFrame(() => requestAnimationFrame(() => c.classList.add("on")));
  }
  let busy = false;
  const mo = new MutationObserver(() => { if (busy) return; const root = document.querySelector("#view .cc"); busy = true; try { if (root) deco(root); else fateCard(); } finally { busy = false; } });
  mo.observe(document.getElementById("view") || document.body, {childList:true, subtree:true});
})();

/* v161 (PV: «карточки странно называются»): шаги героя Детектива на e2 (cond FIND/WEAK/…) не было в таблице битов → на итоге светилось «HSTEP».
   Названия по cond и своя картинка на каждый вид шага. */
(function(){
  if (typeof DBI === "undefined") return;
  const D = {FIND:[["Адрес","Ниточка","Где его искать"], "goal", "Сыщик выясняет, где искать злодея."],
    WEAK:[["Слабое место","Грязное бельё","Ахиллесова пята"], "blackmail", "Сыщик находит, за что можно зацепить злодея."],
    ARMY:[["Свои люди","Подмога","Город на нашей стороне"], "trap", "Сыщик собирает людей, которые пойдут с ним до конца."],
    ENTER:[["Внутрь","Чёрный ход","По пожарной лестнице"], "hstep", "Сыщик пробирается туда, куда чужих не пускают."],
    MEANS:[["Козырь","Компромат","Рычаг"], "proof", "Сыщик добывает то, чем можно прижать злодея."],
    PRICE:[["Деньги","Конверт с наличными","Цена вопроса"], "theft", "Сыщик достаёт деньги: в этом городе без них ни шагу."],
    INSIDE:[["Свой человек","Человек внутри","Ухо в логове"], "mtrace", "У сыщика появляется свой человек по ту сторону."],
    ALLY:[["Союзник","Нас двое","Рука помощи"], "resist", "К сыщику приходит неожиданная помощь."],
    ROAD:[["Дорога из города","Последний поезд","Билет в один конец"], "escape", "Сыщик ищет путь, которым уйдёт злодей или он сам."],
    PEOPLE:[["Свидетели","Кто-то видел","Показания"], "wit", "Сыщик находит тех, кто видел больше, чем сказал полиции."],
    PLAN:[["План","Ход конём","Расчёт"], "trick", "Сыщик продумывает ход, которого злодей не ждёт."],
    LEGACY:[["Записи погибшего","Старые бумаги","Последнее письмо"], "twist", "Сыщику попадают бумаги погибшего, и в них есть зацепка."],
    hstep:[["Новый след","Шаг расследования","Ниточка"], "found", "Сыщик делает ещё один шаг по делу."]};
  for (const k in D) if (!DBI[k]) DBI[k] = [D[k][0], "", D[k][2]];
  if (typeof beatInfo === "function"){ const _bi = beatInfo;
    beatInfo = function(b, R, S){ if (b && b.kind === "hstep" && b.ok !== false && !(b.cond in DBI) && (typeof SIMG_CUR !== "undefined" && SIMG_CUR === "detective")) b.cond = "hstep"; return _bi.apply(this, arguments); }; }
  const det = () => (typeof SIMG_CUR !== "undefined" ? SIMG_CUR : ui.genre) === "detective";
  function wrap(){ const f = window.bcPhoto; if (!f || f._v161) return !!f;
    const w = function(b){ if (b && typeof b === "object" && det() && b.kind === "hstep" && b.ok !== false){ const d = D[b.cond] || D.hstep; return "art/bc/detective/" + d[1] + ".jpg"; } return f.apply(this, arguments); };
    w._v161 = true; window.bcPhoto = w; return true; }
  if (!wrap()){ const t = setInterval(() => { if (wrap()) clearInterval(t); }, 500); }
})();

/* v168 (PV: «подвисает между экранами»): 1) переход к бою — движок считает книгу ~0.4 с одним куском; прикрываем его листом
   «Автор садится за машинку» (анимация на композиторе крутится и во время расчёта); 2) картинки следующих экранов (кит, рамки,
   досье, колесо) предзагружаются и декодируются в фоне, пока игрок на экране выбора. */
(function(){
  if (typeof startFight !== "function") return;
  const LINES = ["Автор заправляет лист в машинку…", "Автор точит карандаш…", "Автор наливает кофе и садится за стол…", "Автор перечитывает заметки…"];
  function ov(){ let o = document.querySelector(".u2-load"); if (o) return o;
    o = document.createElement("div"); o.className = "u2-load"; o.setAttribute("aria-live", "polite");
    o.innerHTML = '<div class="ul-sheet"><i class="ul-pin"></i><b>Черновик</b><p class="ul-t"></p><span class="ul-bar"><i></i></span></div>'; document.body.appendChild(o); return o; }
  const _sf = startFight; let busy = false;
  startFight = function(){ const self = this, args = arguments;
    if (busy) return; busy = true; const o = ov(), t0 = performance.now();
    o.querySelector(".ul-t").textContent = LINES[Math.floor(Math.random() * LINES.length)]; o.classList.remove("off"); o.classList.add("on");
    requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(() => {
      try { _sf.apply(self, args); } finally { busy = false;
        const left = Math.max(0, 420 - (performance.now() - t0)); setTimeout(() => { o.classList.add("off"); o.classList.remove("on"); }, left); }
    }, 20))); };

  // предзагрузка: все картинки из стилей (art/ui2, art/kit, art/st) и обложки бит-карточек — по одной в простое
  function cssUrls(){ const out = new Set();
    for (const sh of document.styleSheets){ let rules; try { rules = sh.cssRules; } catch(e){ continue; } if (!rules) continue;
      for (const r of rules){ const t = r.cssText || ""; if (t.indexOf("url(") < 0) continue; t.replace(/url\(["']?(art\/(?:ui2|kit|st)\/[^"')]+)["']?\)/g, (_, u) => out.add(u)); } }
    return [...out]; }
  const idle = window.requestIdleCallback || (f => setTimeout(() => f({timeRemaining: () => 8}), 60)), keep = [];
  setTimeout(() => { const q = cssUrls(); (function next(){ idle(() => { for (let i = 0; i < 3 && q.length; i++){ const im = new Image(); im.decoding = "async"; im.src = q.shift(); keep.push(im); if (im.decode) im.decode().catch(() => {}); } if (q.length) next(); }); })(); }, 1500);
})();

/* v169 (PV: «при открытии всё висит, вместо картинок пиксельные заглушки»): стартовый лист ждёт шрифты, картинки первого экрана
   (теги img и фоны из стилей видимых элементов) и спрайты/фоны выбранного жанра — с декодом; потом плавно уходит. Не дольше 15 с. */
(function(){
  const B = document.getElementById("u2-boot"); if (!B) return;
  const bar = B.querySelector(".ub-bar i"), pct = B.querySelector(".ub-pct"), txt = B.querySelector(".ub-t"), t0 = performance.now();
  const LINES = ["Редактор раскладывает бумаги на столе…", "Редактор ищет красный карандаш…", "Редактор прикалывает досье к доске…", "Редактор наливает кофе…"];
  let li = 0; const lt = setInterval(() => { li = (li + 1) % LINES.length; txt.textContent = LINES[li]; }, 1600);
  let total = 0, done = 0, shown = 0;
  const set = () => { const k = total ? done / total : 0; shown = Math.max(shown, k); bar.style.transform = "scaleX(" + Math.max(.03, shown) + ")"; pct.textContent = Math.round(shown * 100) + "%"; };
  const track = p => { total++; set(); return Promise.resolve(p).catch(() => {}).then(() => { done++; set(); }); };
  const dec = im => im.decode ? im.decode().catch(() => {}) : null;
  const img = src => new Promise(r => { const im = new Image(); im.decoding = "async"; im.onload = () => Promise.resolve(dec(im)).then(r); im.onerror = r; im.src = src; });
  const tag = im => im.complete ? Promise.resolve(im.naturalWidth ? dec(im) : 0) : new Promise(r => { im.addEventListener("load", () => Promise.resolve(dec(im)).then(r), {once:true}); im.addEventListener("error", r, {once:true}); });
  const jobs = [];
  if (document.fonts && document.fonts.ready) jobs.push(track(document.fonts.ready));
  const seen = new Set();
  function scan(){ document.querySelectorAll("img").forEach(im => { if (seen.has(im) || !im.getAttribute("src")) return; seen.add(im); jobs.push(track(tag(im))); });
    document.querySelectorAll("body *").forEach(el => { if (el === B || B.contains(el) || !el.offsetParent && getComputedStyle(el).position !== "fixed") return;
      const bg = getComputedStyle(el).backgroundImage; if (!bg || bg === "none") return;
      bg.replace(/url\(["']?([^"')]+)["']?\)/g, (_, u) => { if (/^data:/.test(u) || seen.has(u)) return; seen.add(u); jobs.push(track(img(u))); }); }); }
  scan();
  if (window.artReady) jobs.push(track(window.artReady((() => { try { return ui.genre; } catch(e){ return "fantasy"; } })()).then(o => o.all)));
  let fin = false;
  function finish(){ if (fin) return; fin = true; clearInterval(lt); done = total; set(); const wait = Math.max(0, 700 - (performance.now() - t0));
    setTimeout(() => { B.classList.add("off"); setTimeout(() => B.remove(), 600); }, wait + 150); }
  // второй проход через кадр — экран выбора дорисовывается скриптами
  requestAnimationFrame(() => setTimeout(() => { scan(); Promise.all(jobs).then(() => setTimeout(() => { const n = jobs.length; scan(); (jobs.length > n ? Promise.all(jobs) : Promise.resolve()).then(finish); }, 50)); }, 120));
  setTimeout(finish, 15000);
})();
