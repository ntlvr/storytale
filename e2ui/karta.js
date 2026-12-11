/* v145: глобальная карта-колесо (тред «Сделать глобальную карту-колесо»).
   Колесо под героем = такты истории e2 (ui.f.e2.list): сектор = этап (место, событие), текущий этап — сверху под героем.
   Мирные такты идут на колесе, такт с боем = колесо доезжает, гаснет, и играет обычный автобой; после боя колесо возвращается.
   Слева на колесе — сводка «Рукопись» (тексты последних этапов). Чужие файлы не правит: только обёртки startFight и loop. */
(function(){
  if (!window.E2 || typeof startFight !== "function" || typeof loop !== "function") return;
  const ON = () => ui.f && ui.f.e2 && ui.engine === "e2" && (ui.genre === "fantasy" || ui.genre === "detective") && ui.karta !== false;
  const CW = 1600, CH = 900, R = 900, CX = 800, CY = 380 + R;
  let K = null;

  // пока колесо крутится (или гаснет перед боем), такты истории стоят
  const _lp = loop;
  loop = function(now){
    if (K && K.hold && ui.f && !ui.finished){ const p = ui.paused; ui.paused = true; try { return _lp(now); } finally { ui.paused = p; } }
    return _lp(now);
  };
  const _sf = startFight;
  startFight = function(){
    kill();
    const out = _sf.apply(this, arguments);
    try { if (ON()) init(); } catch(err){ console.warn("karta", err); kill(); }
    return out;
  };

  function kill(){ if (K){ cancelAnimationFrame(K.raf); K.el.remove(); K = null; } }
  window.__karta = () => K;
  function init(){
    const w = document.getElementById("world"); if (!w) return; SKY = loadSky(ui.genre);
    const el = document.createElement("div"); el.className = "karta";
    el.innerHTML = '<canvas width="' + CW + '" height="' + CH + '"></canvas><div class="k-log"><b>Рукопись</b><div class="k-l"></div></div><div class="k-ctl"><button type="button" class="k-auto">Авто</button><button type="button" class="k-step">Шаг ▸</button></div>';
    w.appendChild(el);
    const list = ui.f.e2.list;
    K = {el, g:el.querySelector("canvas").getContext("2d"), log:el.querySelector(".k-l"), list, N:list.length, A:Math.PI * 2 / Math.max(list.length, 6),
      si:-1, rot:0, rot0:0, rot1:0, t0:0, walking:false, hold:false, shown:true, travel:0, raf:0, logN:-1, e2:ui.f.e2, chg:{}, fork:null};
    K.step = el.querySelector(".k-step"); K.auto = el.querySelector(".k-auto");
    K.step.onclick = () => { if (K && K.wait) K.go = true; };
    K.auto.onclick = () => { ui.kartaAuto = !ui.kartaAuto; stepUI(); if (ui.kartaAuto && K.wait) K.go = true; };
    stepUI();
    K.raf = requestAnimationFrame(frame);
  }
  // v150 (PV): герой идёт по кнопке «Шаг» (как в первом прототипе); «Авто» — сам
  function stepUI(){ if (!K) return; K.auto.classList.toggle("on", !!ui.kartaAuto); K.step.disabled = !K.wait; K.step.classList.toggle("ready", !!K.wait); }
  document.addEventListener("keydown", e => { if (!K || !K.wait || !K.shown) return; if (e.key === "ArrowRight" || (e.key === " " && !/INPUT|TEXTAREA|BUTTON/.test((document.activeElement || {}).tagName || ""))){ e.preventDefault(); K.go = true; } });

  /* ---------- состояние ---------- */
  const isFight = s => !!(s && s.fight);
  function sync(now){
    const f = ui.f; if (!f || !f.e2 || f.e2 !== K.e2){ kill(); return; }
    if (f.e2.list !== K.list) adopt(f.e2.list, now);
    const si = Math.min(f.si || 0, K.N - 1), cur = K.list[si];
    if (K.si < 0){ K.si = si; K.rot = -si * K.A; vis(!isFight(cur)); writeLog(si); return; }
    if (si !== K.si && !K.walking && !ui.kartaAuto && !K.go && !ui.finished){ if (!K.wait){ K.wait = true; K.hold = true; if (!K.shown) vis(true); stepUI(); } return; }
    if (si !== K.si && !K.walking){
      K.go = false; if (K.wait){ K.wait = false; stepUI(); }
      // новый этап: колесо (если было скрыто боем — сначала появляется) доезжает до сектора
      K.from = K.si; K.si = si; K.hold = true; writeLog(si);
      if (!K.shown){ vis(true); K.t0 = now + 450; } else K.t0 = now;
      K.walking = true; K.rot0 = K.rot; K.rot1 = -si * K.A;
    }
    if (K.walking){
      const dur = 1500 / Math.sqrt(ui.speed || 1), t = Math.max(0, Math.min(1, (now - K.t0) / dur)), e = t < .5 ? 2*t*t : 1 - (-2*t + 2)**2 / 2;
      const prev = K.rot; K.rot = K.rot0 + (K.rot1 - K.rot0) * e; K.travel += (prev - K.rot) * R;
      if (t >= 1){ K.walking = false;
        if (isFight(cur)){ vis(false); setTimeout(() => { if (K) K.hold = false; }, 450); }
        else K.hold = false; }
    }
    if (ui.finished && K.shown) vis(false);
  }
  // история пересчитана (развилка): сектора впереди перерисовываются
  function adopt(list, now){
    list.forEach((s, i) => { const o = K.list[i]; if (!o || o.title !== s.title || o.place !== s.place || !!o.fight !== !!s.fight) K.chg[i] = now; });
    K.list = list; K.N = list.length; K.A = Math.PI * 2 / Math.max(list.length, 6); K.rot = -K.si * K.A; K.logN = -1;
  }
  // развилка: колесо стоит, игрок выбирает одну из двух дорог (превью — следующие такты каждой ветки)
  // движок сам останавливает бой перед этапом с развилкой и зовёт onE2Fork; бой идёт дальше после E2branch
  window.onE2Fork = function(f, k){
    let br = []; try { br = E2preview(f, k) || []; } catch(err){ console.warn("karta fork", err); }
    const auto = br.find(b => b.auto) || br[0];
    if (!K || !ON() || br.length < 2){ try { E2branch(f, k, auto ? auto.pick : 0); } catch(err){ console.warn("karta fork", err); } return; }
    forkAsk(f, k, br);
  };
  function forkAsk(f, k, br){
    vis(true); K.fork = {k};
    const box = document.createElement("div"); box.className = "k-fork";
    box.innerHTML = '<div class="k-fh">Развилка</div><div class="k-fq"></div><div class="k-roads"></div>';
    box.querySelector(".k-fq").textContent = "Куда свернёт " + ((ui.f.hero && ui.f.hero.short) || "герой") + "?";
    br.slice(0, 3).forEach((b, i) => {
      const L = (b.stages || b.list || []).filter(s => s && s.title).slice(0, 3), im = bgOf(L[0]);
      const btn = document.createElement("button"); btn.className = "k-road"; btn.type = "button";
      btn.innerHTML = '<span class="k-ri"></span><b></b><ol></ol>';
      if (im && im.src) btn.querySelector(".k-ri").style.backgroundImage = 'url("' + im.src + '")';
      btn.querySelector("b").textContent = b.label || ["Одна дорога", "Другая дорога", "Третья дорога"][i];
      // v171: способ действия (теги планировщика) — чтобы похожие дороги различались
      const TW = {force:"силой", cunning:"хитростью", talk:"словом", sacrifice:"ценой жертвы", solo:"в одиночку", group:"с людьми"}, tw = (b.tags || []).map(t => TW[t]).filter(Boolean);
      if (tw.length){ const i2 = document.createElement("i"); i2.className = "k-rt"; i2.textContent = tw.join(", "); btn.querySelector("b").after(i2); }
      const ol = btn.querySelector("ol");
      L.forEach(s => { const li = document.createElement("li"); li.textContent = (s.fight ? (s.boss ? "Финальный бой" : "Стычка") : s.short || s.title); if (s.fight) li.className = "foe"; ol.appendChild(li); });
      btn.onclick = () => { box.remove(); if (K) K.fork = null; try { E2branch(f, k, b.pick != null ? b.pick : i); } catch(err){ console.warn("karta fork", err); } };
      box.querySelector(".k-roads").appendChild(btn);
    });
    K.el.appendChild(box);
  }
  function vis(on){ K.shown = on; K.el.classList.toggle("off", !on); }
  /* ---------- сводка «Рукопись»: кликабельные имена и такты (v149, PV) ---------- */
  const HELP = {"Беда":"Завязка: что случилось и почему герой выходит в путь.", "Поворот":"Герой узнаёт тайну злодея. Это меняет его план.",
    "Помеха":"Автор ставит новое препятствие: у цели героя появилось ещё одно условие.", "Удар":"Злодей узнал о герое и бьёт в ответ: отнимает добытое.",
    "Тень":"Ход злодея: его замысел продвигается, пока герой занят своим.", "Привал":"Передышка: герой и попутчик сближаются, силы понемногу возвращаются.",
    "Случай":"Счастливое совпадение: автор выручает героя. Чем слабее Сюжет, тем чаще так бывает.", "Осечка":"Попытка героя не удалась. Провал станет причиной следующих событий.",
    "Пауза":"Затишье: в эти дни ничего не происходит.", "Стычка":"Бой со слугами злодея. Исход боя станет фактом истории.", "Босс":"Финальный бой со злодеем.",
    "Эпилог":"Чем всё кончилось.", "Обрыв":"Рукопись заглохла: автор не дописал историю.", "След":"Шаг к цели: герой выясняет, где злодей и пленник.",
    "Слабость":"Шаг к цели: герой ищет слабое место злодея.", "Средство":"Шаг к цели: герой добывает то, чем можно одолеть злодея.", "Люди":"Шаг к цели: герой собирает людей.",
    "Логово":"Шаг к цели: герой пробирается к логову злодея.", "Выкуп":"Шаг к цели: герой собирает выкуп.", "Свой":"Шаг к цели: у героя появляется свой человек у злодея.",
    "Союз":"Шаг к цели: герой ищет союзника.", "Улика":"Шаг к цели: герой добывает доказательство.", "Тропа":"Шаг к цели: герой ищет тайную тропу.",
    "Замысел":"Шаг к цели: герой узнаёт, что задумал злодей.", "Наследие":"Шаг к цели: герой собирает наследие старшего.", "Шаг":"Герой делает шаг к своей цели.",
    // v159: такты Детектива
    "Звонок":"Завязка: убийство, с которого начинается дело.", "Адрес":"Шаг к цели: сыщик выясняет, где искать.", "Внутрь":"Шаг к цели: сыщик пробирается туда, куда чужих не пускают.",
    "Козырь":"Шаг к цели: сыщик добывает козырь против злодея.", "Деньги":"Шаг к цели: сыщик достаёт деньги.", "Дорога":"Шаг к цели: сыщик ищет путь из города.",
    "Свидетели":"Шаг к цели: сыщик ищет тех, кто видел.", "Записи":"Шаг к цели: сыщик находит записи погибшего.", "Передышка":"Передышка: можно перевести дух и выпить кофе."};
  // v162: расследование Детектива (тред движка) — свои пояснения поверх фэнтезийных
  const HELP_D = {"Улика":"Расследование: сыщик находит деталь, которая потом укажет на убийцу.", "Ложь":"Расследование: один из подозреваемых врёт. Не обязательно потому, что убийца.",
    "Поворот":"Поворот: улика щёлкает, и у убийцы появляется имя.", "Ложный след":"Расследование: улика указывает на невиновного. Слишком удобно.",
    "Свидетель":"Расследование: кто-то видел больше, чем сказал полиции.", "Заметены":"Убийца заметает следы. Внимательный читатель это запомнит.",
    "Крот":"Кто-то из своих работает на убийцу.", "Алиби":"Расследование: чьё-то алиби проверяют на прочность.", "Слабость":"Шаг к цели: сыщик ищет, за что зацепить злодея.",
    "Люди":"Шаг к цели: сыщик собирает своих людей.", "Свой":"Шаг к цели: у сыщика появляется свой человек у злодея.", "Союз":"Шаг к цели: сыщику кто-то протягивает руку.",
    "Удар":"Злодей бьёт в ответ.", "Погоня":"Погоня за подручными убийцы. Пойманный громила может дать показания, и это засчитается как улика.", "Угроза":"Люди убийцы громят квартиру или стреляют: его пугают, значит, сыщик близко.", "Имя убийцы":"Улика щёлкает, и у убийцы появляется имя.", "Допрос":"Допрос: сыщик давит на убийцу или проверяет подозреваемого. Удачный допрос выдаёт замысел или снимает подозрение с лжеца.", "Подкуп":"Убийца покупает полицию. Теперь нужен честный коп, иначе убийцу отпустят из участка.", "Честный коп":"Шаг к цели: сыщик ищет в купленном участке хоть одного честного полицейского.", "Коп":"Шаг к цели: сыщик ищет в купленном участке хоть одного честного полицейского.", "Осечка":"Шаг расследования не удался, придётся искать другой путь."};
  for (const k in HELP_D){ const f = HELP[k]; Object.defineProperty(HELP, k, {get: () => ui.genre === "detective" ? HELP_D[k] : f, enumerable:true, configurable:true}); }
  const PLN = {"@shepherd":"Родная деревня", "@archer":"Лесная чаща", "@warg":"Лесная чаща", "@tavern":"Таверна", "@market":"Рыночная площадь", "@pass":"Горный перевал", "@library":"Монастырская библиотека",
    "@guard":"Старый мост", "@xbow":"Старый мост", "@mob":"Овраг", "@camp":"Лагерь у костра", "@forge":"Кузня гномов", "@drowned":"Болото", "@burned":"Сожжённая деревня", "@lt":"Двор крепости",
    "@skel":"Склеп", "@golem":"Подступы к логову",
    // v159: Детектив
    "@precinct":"Полицейский участок", "@newsroom":"Редакция газеты", "@morgue":"Городской морг", "@office":"Контора сыщика", "@street":"Угол Сорок второй", "@diner":"Ночная закусочная",
    "@bar":"Бар «Якорь»", "@station":"Вокзал", "@hotel":"Холл отеля «Гранд»", "@alley":"Задний двор ломбарда", "@pier":"Пирс у маяка", "@court":"Зал суда",
    "@club":"Клуб «Синяя луна»", "@docks":"Доки", "@garage":"Гараж на окраине"};
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
  function glossary(){
    const G = [], add = (forms, title, text, cls) => { const fs = [...new Set((forms || []).filter(x => typeof x === "string" && x.length > 2))]; if (fs.length) G.push({fs, title, text, cls}); };
    const vals = o => o ? Object.values(o) : [];
    try {
      const H = typeof SIMF_HEROES !== "undefined" && SIMF_HEROES[ui.protag], V = typeof SIMF_VILLAINS !== "undefined" && SIMF_VILLAINS[ui.antag], r = (ui.f.e2.R || {})._run || {};
      const hn = H ? H.full : "герой", vn = V ? V.full : "злодей", sub = s => String(s || "").replace(/\{H[^}]*\}/g, hn).replace(/\{V[^}]*\}/g, vn).replace(/\{[^}]+\}/g, "");
      const D = typeof SIMF_DESIRE !== "undefined" && SIMF_DESIRE[r.desire];
      if (H) add([H.full, ...vals(H.f)], H.full, "Главный герой книги." + (D && D.name ? " Чего хочет: " + sub(D.name) + "." : ""), "h");
      if (V && !K.hideV){ const goal = V.goals && V.goals[r.vGoal];
        add([V.full, ...vals(V.f)], V.full, "Злодей." + (goal && goal.aim ? " Замысел: " + sub(goal.aim) + "." : "") + (goal && goal.why ? " Зачем: " + sub(goal.why) + "." : ""), "v");
        add(vals(V.M), V.M && V.M.n ? V.M.n[0].toUpperCase() + V.M.n.slice(1) : "Слуги", "Слуги злодея (" + vn + "). С ними герой бьётся в стычках.", "v");
        add(vals(V.L).filter(x => !/^в /.test(x)), V.L && V.L.n ? V.L.n[0].toUpperCase() + V.L.n.slice(1) : "Логово", "Логово злодея (" + vn + "). Здесь будет финальный бой.", "v"); }
      if (H && H.close) add([...vals(H.close.full), ...vals(H.close.f)], H.close.full && H.close.full.n, "Близкий человек героя. " + sub(H.close.rel), "c");
      if (H && H.elder) add([...vals(H.elder.full), ...vals(H.elder.f)], H.elder.full && H.elder.full.n, "Старший в жизни героя: " + sub(H.elder.rel) + ".", "c");
      const BN = typeof BOOK_NOUNS !== "undefined" && BOOK_NOUNS.ru;
      (ui.f.comps || []).forEach(c => { const f = BN && BN["comp-" + ui.genre + "-" + c.id]; const fs = f ? f.split("|").slice(0, 5) : [c.name];
        add(fs.concat(c.name ? [c.name] : []), c.name || fs[0], "Попутчик героя." + (c.alive === false ? " Погиб в пути." : " Помогает в боях и в шагах «вместе»."), "c"); });
    } catch(err){ console.warn("karta glossary", err); }
    const all = []; G.forEach((g, i) => g.fs.forEach(f => all.push([f, i]))); all.sort((a, b) => b[0].length - a[0].length);
    G.re = all.length ? new RegExp("(" + all.map(x => x[0].replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "g") : null;
    G.map = new Map(all); return G;
  }
  function markup(text, G){
    if (!G.re) return esc(text);
    let out = "", last = 0; text.replace(G.re, (m, _1, idx) => { const prev = text[idx - 1], next = text[idx + m.length];
      if ((prev && /[а-яёa-z]/i.test(prev)) || (next && /[а-яёa-z]/i.test(next))) return m;
      out += esc(text.slice(last, idx)) + '<a class="k-w k-' + G[G.map.get(m)].cls + '" data-g="' + G.map.get(m) + '">' + esc(m) + "</a>"; last = idx + m.length; return m; });
    return out + esc(text.slice(last));
  }
  function writeLog(si){
    if (K.logN === si) return; K.logN = si;
    // v171: Детектив — убийца не выбирается игроком, поэтому его имя не подсвечиваем, пока история его не назовёт
    const hideV = ui.genre === "detective" && !K.list.slice(0, si + 1).some(x => x.boss || x.title === "Имя убийцы");
    if (K.hideV !== hideV){ K.hideV = hideV; K.G = null; }
    if (!K.G) K.G = glossary();
    // v151 (PV): рукопись показывает текущий шаг целиком; прошлые — только метками-ссылками
    const s = K.list[si] || {}, lab = s.short || s.title || "", pv = si > 0 ? K.list[si - 1] : null;
    const past = K.list.slice(Math.max(0, si - 4), si).map((p, j) => '<a class="k-st" data-s="' + (Math.max(0, si - 4) + j) + '">' + esc(p.short || p.title || "") + "</a>").join(" ");
    K.log.parentNode.querySelector("b").textContent = "Рукопись · шаг " + (si + 1) + " из " + K.N;
    K.log.innerHTML = (past ? '<div class="k-past">' + past + "</div>" : "") +
      // v152 (PV): исход боя не спойлерим — текст боя появляется в рукописи только после боя (на следующем шаге)
      (pv && pv.fight ? '<p class="k-prev"><a class="k-st" data-s="' + (si - 1) + '">' + esc(pv.short || pv.title || "") + "</a> " + markup(pv.text || "", K.G) + "</p>" : "") +
      '<p><a class="k-st cur" data-s="' + si + '">' + esc(lab) + "</a> " + (s.fight ? '<span class="k-wait">' + (s.boss ? "Впереди финальный бой. Чем он кончится, станет ясно после схватки." : "Впереди стычка. Чем она кончится, станет ясно после схватки.") + "</span>" : s.text ? markup(s.text, K.G) : esc(s.title || "")) + "</p>";
  }
  function pop(el, title, text, extra){
    const old = K.el.querySelector(".k-pop"); if (old) old.remove();
    const p = document.createElement("div"); p.className = "k-pop";
    p.innerHTML = "<b></b><span></span>" + (extra ? "<i></i>" : ""); p.querySelector("b").textContent = title || ""; p.querySelector("span").textContent = text || "";
    if (extra) p.querySelector("i").textContent = extra;
    K.el.appendChild(p);
    const W = K.el.getBoundingClientRect(), r = el.getBoundingClientRect();
    let x = r.left - W.left, y = r.bottom - W.top + 6; const pw = p.offsetWidth, ph = p.offsetHeight;
    if (x + pw > W.width - 6) x = W.width - pw - 6; if (y + ph > W.height - 6) y = r.top - W.top - ph - 6;
    p.style.left = Math.max(6, x) + "px"; p.style.top = Math.max(6, y) + "px";
  }
  document.addEventListener("click", e => {
    if (!K) return; const a = e.target.closest && e.target.closest(".karta .k-w, .karta .k-st");
    if (!a){ if (!(e.target.closest && e.target.closest(".karta .k-pop"))){ const o = K.el.querySelector(".k-pop"); if (o) o.remove(); } return; }
    e.preventDefault();
    if (a.classList.contains("k-w")){ const g = K.G[+a.dataset.g]; if (g) pop(a, g.title, g.text); return; }
    const i = +a.dataset.s, s = K.list[i]; if (!s) return; const keys = K.keys || placeKeys(K.list), lab = s.short || s.title;
    pop(a, s.title + " · акт " + ["I","II","III"][s.act || 0], HELP[lab] || HELP[s.title] || "Такт истории.", (PLN[keys[i]] || (keys[i] === "@lair" ? "Логово злодея" : "")) ? "Место: " + (PLN[keys[i]] || "логово злодея") : "");
  }, true);

  /* v154 (PV): карточки этапов на ленте снизу — всплывашка при наведении: что за такт, акт, место; пройденные — что случилось */
  (function(){
    let tip = null, cur = null;
    const hide = () => { cur = null; if (!tip) return; const t = tip; tip = null; t.classList.remove("on"); t.classList.add("off"); setTimeout(() => t.remove(), 260); };
    document.addEventListener("mouseover", e => {
      const li = e.target.closest && e.target.closest(".edb-strip li"); if (!li){ if (cur) hide(); return; }
      if (li === cur) return;
      const f = ui.f, list = f && f.e2 && f.e2.list; if (!list) return;
      if (li.title){ li.dataset.t = li.title; li.removeAttribute("title"); }
      const i = [...li.parentNode.children].indexOf(li), s = list[i]; if (!s) return;
      if (tip) hide(); cur = li;
      const lab = s.short || s.title, keys = (K && K.keys) || placeKeys(list), pl = PLN[keys[i]] || (keys[i] === "@lair" ? "логово злодея" : "");
      const st = i < f.si || ui.finished ? "done" : i === f.si ? "cur" : "next";
      const txt = st === "done" ? s.text : st === "cur" ? (s.fight ? "Идёт бой. Чем кончится — узнаем после." : s.text) : "Ещё впереди.";
      const ic = li.querySelector(".edb-ic"), img = ic && st !== "next" ? getComputedStyle(ic).backgroundImage : "";
      const t = document.createElement("div"); t.className = "edb-tip s-" + st + (s.fight ? " fight" : "");
      t.innerHTML = (img && img !== "none" ? '<div class="et-im"></div>' : "") + "<small></small><b></b><em></em><p></p><i></i>";
      if (img && img !== "none") t.querySelector(".et-im").style.backgroundImage = img;
      t.querySelector("small").textContent = "Акт " + ["I","II","III"][s.act || 0] + " · " + (st === "done" ? "пройдено" : st === "cur" ? "сейчас" : "впереди");
      t.querySelector("b").textContent = s.title;
      t.querySelector("em").textContent = HELP[lab] || HELP[s.title] || "Такт истории.";
      t.querySelector("p").textContent = txt || ""; t.querySelector("i").textContent = pl ? "Место: " + pl : "";
      document.body.appendChild(t); tip = t;
      const r = li.getBoundingClientRect(), tw = t.offsetWidth, th = t.offsetHeight;
      let x = r.left + r.width / 2 - tw / 2, y = r.top - th - 14; if (y < 6) y = r.bottom + 14;
      t.style.left = Math.max(6, Math.min(innerWidth - tw - 6, x)) + "px"; t.style.top = y + "px";
      t.style.setProperty("--ax", (r.left + r.width / 2 - Math.max(6, Math.min(innerWidth - tw - 6, x))) + "px");
      requestAnimationFrame(() => requestAnimationFrame(() => t.classList.add("on")));
    });
    addEventListener("scroll", hide, true);
  })();

  /* ---------- рисование ---------- */
  let seed = 11; const sr = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const STARS = Array.from({length:150}, () => [sr()*CW, sr()*520, sr()*1.6 + .4, sr()*6]);
  const MT = [0, 1].map(() => Array.from({length:40}, () => sr()));
  const CL = Array.from({length:6}, () => [sr()*1800, 80 + sr()*260, 120 + sr()*160]);
  // v147 (PV): небо — отдельные картинки (облака, луна, солнце, горы), день сменяется ночью по ходу пути героя
  const SKYS = {}; let SKY = {};
  // v159: картинки неба/обода по жанру: Фэнтези в art/karta/, Детектив в art/karta/detective/ (имена те же)
  // v168: небо колеса грузим и декодируем заранее — как только выбран жанр, а не при входе в бой
  setInterval(() => { try { if (ui.genre === "fantasy" || ui.genre === "detective") loadSky(ui.genre); } catch(e){} }, 700);
  function loadSky(g){ if (SKYS[g]) return SKYS[g]; const SK = SKYS[g] = {}, dir = g === "detective" ? "art/karta/detective/" : "art/karta/"; ["cloud0", "cloud1", "cloud2", "cloud3", "cloud4", "cloud5", "cloud6", "cloud7", "moon", "sun", "mountains", "ring", "rim", "plate", "seal", "medal", "hills0"].forEach(k => { const im = new Image(); im.onload = () => (im.decode ? im.decode().catch(() => {}) : Promise.resolve()).then(() => { SK[k] = im; if (/cloud|mount|hills/.test(k)) SK[k + "N"] = tint(im, /mount|hills/.test(k) ? "rgba(12,16,40,.68)" : "rgba(30,34,70,.6)"); }); im.src = dir + k + ".webp"; }); return SK; }
  SKY = loadSky("fantasy");
  // ночная версия картинки считается один раз (фильтры холста на каждом кадре слишком медленные)
  function tint(im, col){ const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; const x = c.getContext("2d"); x.drawImage(im, 0, 0); x.globalCompositeOperation = "source-atop"; x.fillStyle = col; x.fillRect(0, 0, c.width, c.height); return c; }
  function dn(g, k, night, f){ const D = SKY[k], N = SKY[k + "N"]; if (!D) return; if (night < .98){ g.globalAlpha = 1; f(D); } if (N && night > .02){ g.globalAlpha = night; f(N); } g.globalAlpha = 1; }
  const KEYS = [[0, "#5d8fd0", "#cfe3f2"], [.38, "#4a6fb3", "#e9d6b0"], [.5, "#3a3f7e", "#f09a62"], [.62, "#232552", "#9b5068"], [.78, "#0b1028", "#2b3356"], [1, "#0a0d22", "#252c4e"]];
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), mix = (a, b, k) => { const A = hex(a), B = hex(b); return "rgb(" + A.map((v, i) => Math.round(v + (B[i] - v) * k)).join(",") + ")"; };
  const sm = (a, b, x) => { const k = Math.max(0, Math.min(1, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
  function skyCol(p){ for (let i = 1; i < KEYS.length; i++) if (p <= KEYS[i][0]){ const a = KEYS[i - 1], b = KEYS[i], k = (p - a[0]) / (b[0] - a[0]); return [mix(a[1], b[1], k), mix(a[2], b[2], k)]; } return [KEYS[5][1], KEYS[5][2]]; }
  // v150 (PV): облаков мало (3), все разные, медленные, у каждого своя скорость; ушедшее за край возвращается другим видом
  const CLOUDS = [0, 1, 2].map(i => ({k:"cloud" + i * 3, x:200 + i * 560 + sr() * 200, y:50 + sr() * 260, s:.4 + sr() * .35, v:.0012 + sr() * .0025}));
  let cloudT = 0;
  function cloudStep(now){ const dt = cloudT ? Math.min(100, now - cloudT) : 0; cloudT = now;
    for (const c of CLOUDS){ const im = SKY[c.k], w = im ? im.width * c.s : 300; c.x -= dt * c.v + (K.travel - (c.tr ?? K.travel)) * .08; c.tr = K.travel;
      if (c.x < -w - 60){ const used = CLOUDS.map(o => o.k), free = [0,1,2,3,4,5,6,7].map(n => "cloud" + n).filter(k => !used.includes(k));
        c.k = free[Math.floor(sr() * free.length)] || c.k; c.x = CW + 40 + sr() * 300; c.y = 50 + sr() * 260; c.s = .4 + sr() * .35; c.v = .0012 + sr() * .0025; } } }
  // v160 (PV: «не нуарно, солнце как в фэнтези»): Детектив — вечная дождливая ночь: свинцовое небо, натриевое зарево города, луна в дымке, тучи сплошным пологом, туман, косой дождь, редкие зарницы
  const NOIRK = [[0, "#262c38", "#6a4e3c"], [.5, "#1a1f2b", "#4e3634"], [1, "#0a0c13", "#2c2026"]];
  const RAIN = Array.from({length:260}, () => [sr() * 1700, sr() * 900, .6 + sr() * .9, sr()]);
  const NCL = Array.from({length:9}, (_, i) => ({k:"cloud" + (i % 8), x:i * 210 - 200 + sr() * 120, y:-60 + sr() * 150, s:.8 + sr() * .5, v:.004 + sr() * .004}));
  let flash = 0, nT = 0;
  function noirSky(g, now, p){
    const dt = nT ? Math.min(100, now - nT) : 0; nT = now; const night = .8 + .2 * p;
    let top = NOIRK[0][1], bot = NOIRK[0][2]; for (let i = 1; i < NOIRK.length; i++) if (p <= NOIRK[i][0]){ const a = NOIRK[i - 1], b = NOIRK[i], k = (p - a[0]) / (b[0] - a[0]); top = mix(a[1], b[1], k); bot = mix(a[2], b[2], k); break; }
    const gr = g.createLinearGradient(0, 0, 0, 640); gr.addColorStop(0, top); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(0, 0, CW, CH);
    // луна в дымке, наполовину за тучами
    if (SKY.moon){ const mx = 1120 - p * 120, my = 150 + p * 30, sz = 110, rg = g.createRadialGradient(mx, my, 20, mx, my, 230);
      rg.addColorStop(0, "rgba(214,212,190,.22)"); rg.addColorStop(1, "rgba(214,212,190,0)"); g.fillStyle = rg; g.fillRect(mx - 230, my - 230, 460, 460);
      g.globalAlpha = .55; g.drawImage(SKY.moon, mx - sz/2, my - sz/2, sz, sz); g.globalAlpha = 1; }
    // зарница
    if (flash <= 0 && Math.random() < dt / 14000) flash = 1;
    if (flash > 0){ g.fillStyle = `rgba(190,200,220,${.18 * flash * (Math.sin(flash * 40) > 0 ? 1 : .4)})`; g.fillRect(0, 0, CW, 620); flash -= dt / 500; }
    if (SKY.mountains){ const M = SKY.mountains, h = 230, w = M.width * h / M.height, off = ((K.travel * .12) % (w * 2) + w * 2) % (w * 2);
      dn(g, "mountains", .55, I => { for (let x = -off; x < CW; x += w * 2){ g.drawImage(I, x, 610 - h, w, h); g.save(); g.translate(x + w * 2, 0); g.scale(-1, 1); g.drawImage(I, 0, 610 - h, w, h); g.restore(); } }); }
    // туман над городом
    const fg = g.createLinearGradient(0, 420, 0, 640); fg.addColorStop(0, "rgba(120,110,105,0)"); fg.addColorStop(.6, "rgba(120,108,100,.28)"); fg.addColorStop(1, "rgba(60,52,54,.1)"); g.fillStyle = fg; g.fillRect(0, 420, CW, 220);
    // сплошной полог туч
    const tg = g.createLinearGradient(0, 0, 0, 260); tg.addColorStop(0, "rgba(14,16,22,.85)"); tg.addColorStop(1, "rgba(14,16,22,0)"); g.fillStyle = tg; g.fillRect(0, 0, CW, 260);
    for (const c of NCL){ const im = SKY[c.k]; if (!im) continue; const w = im.width * c.s; c.x -= dt * c.v + (K.travel - (c.tr ?? K.travel)) * .08; c.tr = K.travel;
      if (c.x < -w - 40) c.x = CW + sr() * 200; dn(g, c.k, night, I => g.drawImage(I, c.x, c.y, w, im.height * c.s)); }
    if (SKY.hills0){ const h = 440, w0 = SKY.hills0.width * h / SKY.hills0.height, per = w0 * 2, o = ((K.travel * .5) % per + per) % per;
      for (let x = -o; x < CW; x += per){ dn(g, "hills0", .45, I => g.drawImage(I, x, CH - h + 6, w0, h)); dn(g, "hills0", .45, I => { g.save(); g.translate(x + per, 0); g.scale(-1, 1); g.drawImage(I, 0, CH - h + 6, w0, h); g.restore(); }); } }
    // косой дождь
    g.strokeStyle = "rgba(170,182,200,.32)"; g.lineWidth = 1.4; g.beginPath(); const t = now * .9;
    for (const d of RAIN){ const y = (d[1] + t * d[2]) % 920 - 20, x = ((d[0] - t * d[2] * .22) % 1720 + 1720) % 1720 - 10, L = 14 + d[3] * 16; g.moveTo(x, y); g.lineTo(x - L * .25, y + L); }
    g.stroke();
    K.night = night;
  }
  function sky(g, now){
    const p = K.N > 1 ? Math.max(0, Math.min(1, -K.rot / (K.A * (K.N - 1)))) : 0, day = 1 - sm(.36, .6, p);
    if (ui.genre === "detective") return noirSky(g, now, p);
    const night = sm(.5, .78, p);
    const [top, bot] = skyCol(p), gr = g.createLinearGradient(0, 0, 0, 620); gr.addColorStop(0, top); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(0, 0, CW, CH);
    if (night > 0){ for (const [x, y, r, ph] of STARS){ g.globalAlpha = night * (.45 + .45 * Math.sin(now/700 + ph)); g.fillStyle = "#e8e4d0"; g.fillRect(x, y, r*2, r*2); } g.globalAlpha = 1; }
    // солнце садится справа, луна поднимается слева
    const sunK = sm(0, .58, p), sx = 980 + sunK * 470, sy = 120 + sunK * sunK * 540;
    if (SKY.sun && sy < 640){ const sz = 200; g.globalAlpha = .9; g.drawImage(SKY.sun, sx - sz/2, sy - sz/2, sz, sz * SKY.sun.height / SKY.sun.width); g.globalAlpha = 1; }
    const moonK = sm(.45, 1, p), mx = 180 + moonK * 1000, my = 640 - Math.sin(moonK * Math.PI * .5) * 470;
    if (SKY.moon && moonK > 0){ const sz = 120, rg = g.createRadialGradient(mx, my, 30, mx, my, 170); rg.addColorStop(0, `rgba(242,234,208,${.3 * night})`); rg.addColorStop(1, "rgba(242,234,208,0)"); g.fillStyle = rg; g.fillRect(mx - 170, my - 170, 340, 340);
      g.drawImage(SKY.moon, mx - sz/2, my - sz/2, sz, sz); }
    // горы: дальний слой, медленный параллакс, к ночи темнеют
    if (SKY.mountains){ const M = SKY.mountains, h = 230, w = M.width * h / M.height, off = ((K.travel * .12) % (w * 2) + w * 2) % (w * 2);
      dn(g, "mountains", night, I => { for (let x = -off; x < CW; x += w * 2){ g.drawImage(I, x, 610 - h, w, h); g.save(); g.translate(x + w * 2, 0); g.scale(-1, 1); g.drawImage(I, 0, 610 - h, w, h); g.restore(); } }); }
    // облака плывут сами и чуть быстрее, когда герой идёт
    cloudStep(now);
    for (const c of CLOUDS){ const im = SKY[c.k]; if (!im) continue; const w = im.width * c.s; dn(g, c.k, night, I => g.drawImage(I, c.x, c.y, w, im.height * c.s)); }
    // ближние холмы-силуэт поверх гор
    // v152 (PV): вместо плоской заливки — нарисованные предгорья (лес, поля, деревни), лист и его зеркало, без шва
    if (SKY.hills0){ const h = 440, w0 = SKY.hills0.width * h / SKY.hills0.height, per = w0 * 2, o = ((K.travel * .5) % per + per) % per;
      for (let x = -o; x < CW; x += per){ dn(g, "hills0", night, I => g.drawImage(I, x, CH - h + 6, w0, h)); dn(g, "hills0", night, I => { g.save(); g.translate(x + per, 0); g.scale(-1, 1); g.drawImage(I, 0, CH - h + 6, w0, h); g.restore(); }); }
    } else {
    const off = K.travel * .5, seg = 80, m = MT[1]; g.fillStyle = mix("#3d5a4a", "#161b33", night); g.beginPath(); g.moveTo(0, CH);
    for (let x = -seg; x <= CW + seg; x += seg/2){ const i = Math.floor((x + off)/seg), fr = (x + off)/seg - i, h1 = m[(i%40 + 40)%40], h2 = m[((i+1)%40 + 40)%40]; g.lineTo(x, 470 + (1 - (h1 + (h2 - h1)*fr)) * 70); }
    g.lineTo(CW, CH); g.closePath(); g.fill(); }
    K.night = night;
  }
  // v147 (PV): у каждого сектора своё место — по главному событию такта, иначе из набора мест акта; одинаковые подряд не идут
  const POOLS = {fantasy:[["@shepherd", "@archer", "@tavern", "@market", "@pass"], ["@pass", "@library", "@guard", "@mob", "@camp", "@forge", "@drowned", "@tavern"], ["@burned", "@lt", "@skel", "@golem", "@drowned"]],
    // v159: Детектив — места Портсити по актам (фоны art/det-bg)
    detective:[["@office", "@street", "@diner", "@newsroom", "@bar"], ["@station", "@hotel", "@alley", "@pier", "@morgue", "@bar", "@street"], ["@court", "@alley", "@pier", "@station"]]};
  const START = {fantasy:"@shepherd", detective:{inspector:"@precinct", reporter:"@newsroom", coroner:"@morgue"}};
  let POOL = POOLS.fantasy;
  function placeKeys(list){
    const out = []; let prev = null; POOL = POOLS[ui.genre] || POOLS.fantasy;
    const st = START[ui.genre], start = typeof st === "string" ? st : (st && st[ui.protag]) || "@office";
    list.forEach((s, i) => {
      let k = s.boss ? "@lair" : s.fight ? "@" + s.fight.kind : s.last ? (s.act < 2 ? null : "@lair") : s.t === 0 ? start : s.loc && !(s.loc === "@lair" && s.act < 2) ? s.loc : null;
      if (k === "@lair" && s.last && !list.some(x => x.boss)) k = null;
      if (!k || k === prev){ const P = POOL[Math.min(s.act || 0, 2)]; for (let j = 0; j < P.length; j++){ const c = P[(i * 3 + j) % P.length]; if (c !== prev){ k = c; break; } } }
      out.push(k); prev = k; });
    return out;
  }
  function bgOf(s, i){
    if (!K.keys || K.keys.list !== K.list){ K.keys = placeKeys(K.list); K.keys.list = K.list; }
    const p = s && i != null && K.list[i] === s ? K.keys[i] : s ? placeKeys([s])[0] : null;
    const G = ui.genre, key = !p ? null : p === "@lair" ? G + "@lair-" + ui.antag : G + p;
    const L = key && ART.bgv[key]; if (L && L[0] && L[0][0]) return L[0][0];
    const F = ART.bgv[ui.genre] || ART.bgv.fantasy; if (!F) return null; const a = Math.min(s ? s.act : 0, F.length - 1); return (F[a] && F[a][0]) || (F[0] && F[0][0]);
  }
  function spr(key, x, y, sc, flip, ang, frame){
    const s = ART.spr[key]; if (!s || !s.im) return; const g = K.g, fw = s.fw, fh = s.fh || 240;
    g.save(); g.translate(x, y); g.rotate(ang || 0); g.scale(flip ? -sc : sc, sc);
    g.drawImage(s.im, (frame || (s.idle ? s.idle[0] : 0)) * fw, 0, fw, fh, -(s.ax ?? fw/2), -(s.ay ?? fh - 4), fw, fh); g.restore();
  }
  const kindOf = s => !s ? "blank" : s.boss ? "boss" : s.fight ? "foe" : s.last ? "home" : s.t === 0 ? "start" : s.stall ? "stall"
    : s.short === "Привал" ? "rest" : s.short === "Поворот" ? "reveal" : s.short === "Помеха" || s.short === "Удар" || s.short === "Тень" ? "threat"
    : s.short === "Случай" ? "luck" : s.short === "Пауза" ? "pause" : s.short === "Осечка" ? "miss" : "step";
  function icon(g, k, done){
    const red = k === "foe" || k === "boss" || k === "threat", base = red ? SKY.seal : SKY.medal;
    let col = red ? "#a3201c" : k === "rest" || k === "luck" ? "#2f6b3a" : "#6b4f30";
    if (base){ const s = 92 / Math.max(base.width, base.height); g.drawImage(base, -base.width * s / 2, -base.height * s / 2, base.width * s, base.height * s); col = red ? "#f3e6c8" : "#3a2410"; g.scale(1.15, 1.15); }
    else { g.fillStyle = "#e9dcbd"; g.strokeStyle = "#2a1d12"; g.lineWidth = 3; g.fillRect(-34, -34, 68, 68); g.strokeRect(-34, -34, 68, 68); g.strokeStyle = col; g.lineWidth = 4; g.beginPath(); g.arc(0, 0, 25, 0, 7); g.stroke(); }
    g.fillStyle = col; g.strokeStyle = col;
    if (k === "foe" || k === "boss"){ g.beginPath(); g.arc(0, -4, 13, 0, 7); g.fill(); g.fillRect(-8, 6, 16, 9); g.fillStyle = "#e9dcbd"; g.fillRect(-7, -6, 5, 5); g.fillRect(2, -6, 5, 5);
      if (k === "boss"){ g.fillStyle = col; g.beginPath(); g.moveTo(-14,-16); g.lineTo(-14,-26); g.lineTo(-7,-20); g.lineTo(0,-28); g.lineTo(7,-20); g.lineTo(14,-26); g.lineTo(14,-16); g.fill(); } }
    else if (k === "rest"){ g.beginPath(); g.moveTo(-12,12); g.lineTo(0,-14); g.lineTo(12,12); g.fill(); g.fillStyle = "#e9dcbd"; g.beginPath(); g.moveTo(-5,12); g.lineTo(0,0); g.lineTo(5,12); g.fill(); }
    else if (k === "home" || k === "start"){ g.beginPath(); g.moveTo(-14,0); g.lineTo(0,-14); g.lineTo(14,0); g.fill(); g.fillRect(-10, 0, 20, 14); }
    else if (k === "threat"){ g.beginPath(); g.moveTo(4,-18); g.lineTo(-10,3); g.lineTo(0,3); g.lineTo(-4,18); g.lineTo(10,-3); g.lineTo(0,-3); g.closePath(); g.fill(); }
    else if (k === "reveal"){ g.lineWidth = 3; g.beginPath(); g.ellipse(0, 0, 15, 9, 0, 0, 7); g.stroke(); g.beginPath(); g.arc(0, 0, 5, 0, 7); g.fill(); }
    else if (k === "pause"){ [-9, 0, 9].forEach(x => { g.beginPath(); g.arc(x, 0, 3, 0, 7); g.fill(); }); }
    else if (k === "blank"){ g.lineWidth = 2; [-8, 0, 8].forEach(y => { g.beginPath(); g.moveTo(-12, y); g.lineTo(12, y); g.stroke(); }); }
    else { g.font = "30px TT2020,monospace"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(k === "luck" ? "!" : k === "miss" ? "×" : k === "stall" ? "…" : "✒", 0, 2); }
    if (done){ g.strokeStyle = red ? "#2a1d12" : "#a3201c"; g.lineWidth = 5; g.beginPath(); g.moveTo(-22, 2); g.lineTo(-6, 18); g.lineTo(26, -22); g.stroke(); }
  }
  function wheel(now){
    const g = K.g, A = K.A, n = Math.round(Math.PI * 2 / A);
    for (let i = 0; i < n; i++){
      let a = K.rot + i * A; a = Math.atan2(Math.sin(a), Math.cos(a)); if (Math.abs(a) > 1.6) continue;
      const s = K.list[i]; g.save(); g.translate(CX, CY); g.rotate(a);
      g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R, -Math.PI/2 - A/2, -Math.PI/2 + A/2); g.closePath(); g.save(); g.clip();
      const im = bgOf(s, i);
      if (im) g.drawImage(im, -500, -R - 12, 1000, 563); else { g.fillStyle = "#d9c9a3"; g.fillRect(-600, -R - 20, 1200, 700); }
      if (!s){ g.fillStyle = "rgba(217,201,163,.85)"; g.fillRect(-600, -R - 20, 1200, 700); }
      const ch = K.chg[i] != null ? Math.max(0, 1 - (now - K.chg[i]) / 900) : 0; if (ch > 0){ g.fillStyle = `rgba(233,220,189,${ch})`; g.fillRect(-600, -R - 20, 1200, 700); }
      const dim = i === K.si && !K.walking ? 0 : Math.min(.6, .22 + Math.abs(a) * .3); g.fillStyle = `rgba(8,10,24,${dim})`; g.fillRect(-600, -R - 20, 1200, 700);
      g.restore();
      const prevS = K.list[(i + n - 1) % n], actEdge = s && (!prevS || prevS.act !== s.act) && i > 0;
      spoke(g, -A/2, actEdge);
      if (actEdge){ g.save(); g.rotate(-A/2); g.translate(0, -R + 420); g.fillStyle = "#a3201c"; g.fillRect(-50, -16, 100, 30); g.fillStyle = "#f5ead0"; g.font = "20px TT2020,monospace"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("АКТ " + ["I","II","III"][s.act], 0, 0); g.restore(); }
      g.save(); g.translate(0, -R + 230); icon(g, kindOf(s), s && i < K.si); g.restore();
      if (s){ g.save(); g.translate(0, -R + 100); g.font = "24px TT2020,monospace"; g.textAlign = "center"; g.textBaseline = "middle"; const lab = s.short || s.title, w = g.measureText(lab).width + 54;
        if (SKY.plate) g.drawImage(SKY.plate, -w/2, -22, w, 44); else { g.fillStyle = "#e9dcbdee"; g.fillRect(-w/2, -17, w, 32); }
        g.fillStyle = SKY.plate ? "#2a1808" : "#2a1d12"; g.fillText(lab, 0, 1); g.restore(); }
      g.restore();
    }
    g.save(); g.translate(CX, CY);
    if (SKY.rim){ // v150 (PV): обод тонкий — полоса текстуры обода, уложенная по дуге
      const I = SKY.rim, TW = I.width, TH = I.height, sw = 14, d = sw / R;
      for (let th = -1.62; th < 1.62; th += d){ let u = ((th - K.rot) * R) % TW; if (u < 0) u += TW; const w1 = Math.min(sw, TW - u);
        g.save(); g.rotate(th); g.drawImage(I, u, 0, w1, TH, -sw/2 - .5, -(R + 10), w1 + .5, TH);
        if (w1 < sw) g.drawImage(I, 0, 0, sw - w1, TH, -sw/2 + w1 - .5, -(R + 10), sw - w1 + 1, TH); g.restore(); }
      g.lineWidth = 3; g.strokeStyle = "#120c08"; g.beginPath(); g.arc(0, 0, R + 10, 0, 7); g.stroke(); g.beginPath(); g.arc(0, 0, R + 10 - TH, 0, 7); g.stroke();
      g.restore(); }
    else {
    g.lineWidth = 30; g.strokeStyle = "#4a3a22"; g.beginPath(); g.arc(0, 0, R - 14, 0, 7); g.stroke();
    g.lineWidth = 10; g.strokeStyle = "#5f6b35"; g.beginPath(); g.arc(0, 0, R - 4, 0, 7); g.stroke();
    g.lineWidth = 6; g.strokeStyle = "#120c08"; g.beginPath(); g.arc(0, 0, R + 1, 0, 7); g.stroke();
    g.restore(); }
    // противники ещё не пройденных боёв стоят на ободе и «подъезжают» справа
    for (let i = 0; i < K.N; i++){
      const s = K.list[i]; if (!s.fight || i < K.si || (i === K.si && !K.walking && !K.shown)) continue;
      let a = K.rot + i * K.A + K.A * .3; a = Math.atan2(Math.sin(a), Math.cos(a)); if (Math.abs(a) > 1.5) continue;
      const key = s.boss ? ui.genre + "-" + ui.antag : ui.genre + "-" + s.fight.kind, MB = s.boss && moleInfo();
      if (MB && MB.rev){ const ck = "comp-detective-" + MB.c.id, a2 = a + (MB.mm ? .05 : -.07), main = MB.mm ? ck : key, side = MB.mm ? key : ck;
        spr(side, CX + Math.sin(a2) * (R + 8), CY - Math.cos(a2) * (R + 8), MB.mm ? .62 : .6, true, a2);
        spr(main, CX + Math.sin(a) * (R + 8), CY - Math.cos(a) * (R + 8) + Math.sin(now/400 + i) * 1.5, MB.mm ? .7 : .8, true, a); continue; }
      spr(key, CX + Math.sin(a) * (R + 8), CY - Math.cos(a) * (R + 8) + Math.sin(now/400 + i) * 1.5, s.boss ? .8 : .62, true, a);
    }
    g.save(); g.translate(CX, CY - R - 8); g.fillStyle = "#a3201c"; g.beginPath(); g.moveTo(-9, -10); g.lineTo(9, -10); g.lineTo(0, 6); g.fill(); g.restore();
  }
  // v150 (PV): граница сектора — деревянная спица с латунными болтами (на смене акта — с красной полосой)
  function spoke(g, ang, act){
    g.save(); g.rotate(ang);
    const r0 = R - 640, r1 = R - 30, w0 = 16, w1 = 11, gr = g.createLinearGradient(-w0, 0, w0, 0);
    gr.addColorStop(0, "#2e1d0e"); gr.addColorStop(.35, "#7a5532"); gr.addColorStop(.6, "#5b3b1f"); gr.addColorStop(1, "#24160a");
    g.fillStyle = gr; g.strokeStyle = "#120c08"; g.lineWidth = 3; g.beginPath(); g.moveTo(-w0, -r0); g.lineTo(-w1, -r1); g.lineTo(w1, -r1); g.lineTo(w0, -r0); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "#00000055"; g.lineWidth = 1.5; [-.35, .3].forEach(k => { g.beginPath(); g.moveTo(w0 * k, -r0); g.lineTo(w1 * k, -r1); g.stroke(); });
    if (act){ g.fillStyle = "#a3201c"; g.fillRect(-w1 - 2, -R + 150, (w1 + 2) * 2, 26); g.strokeStyle = "#120c08"; g.lineWidth = 2; g.strokeRect(-w1 - 2, -R + 150, (w1 + 2) * 2, 26); }
    [R - 70, R - 300, R - 520].forEach(r => { const b = g.createRadialGradient(-2, -r - 2, 1, 0, -r, 9); b.addColorStop(0, "#ffe7a8"); b.addColorStop(.5, "#c08a3a"); b.addColorStop(1, "#5a3a12");
      g.fillStyle = b; g.beginPath(); g.arc(0, -r, 8, 0, 7); g.fill(); g.strokeStyle = "#2a1808"; g.lineWidth = 1.5; g.stroke(); });
    g.restore();
  }
  // v163: крот и кукловод (расследование Детектива, r._run.inv). До раскрытия попутчик идёт с героем;
  // после этапа «Крот» (или с финала, если такого этапа нет) уходит к злодею, у кукловода он сам становится боссом.
  function moleInfo(){ try { const f = ui.f, X = f && f.e2, r = X && X.R && X.R._run, inv = r && r.inv; if (ui.genre !== "detective" || !inv || !inv.mole) return null;
    const c = (f.comps || []).find(x => x.id === r.compId); if (!c) return null;
    const L = X.list || [], bi = L.findIndex(s => s.boss), mi = L.findIndex(s => s.title === "Крот" || s.short === "Крот"), ri = mi >= 0 ? mi : bi;
    return {c, mm:!!inv.mm, rev:ri >= 0 && (f.si || 0) >= ri, atBoss:bi >= 0 && (f.si || 0) >= bi}; } catch(e){ return null; } }
  setInterval(() => { const M = moleInfo(), f = ui.f; if (!M || !M.rev || !f) return;
    const N = M.c.name.charAt(0).toUpperCase() + M.c.name.slice(1), fem = /а$|я$/.test(M.c.name.split(" ")[0]) || /singer|cabbie/.test(M.c.id);
    if (!M.mm && !ui.moleTurn) ui.moleTurn = M.c;
    if (M.mm && M.atBoss && f.foe && f.foe.boss && !ui.mmComp){ ui.mmComp = M.c; f.foe.name = N; f.foe.role = "Кукловод"; f.foe.kinds = ["comp-detective-" + M.c.id, ...(f.foe.kinds || [])]; }
    if (f._v163 !== (M.mm && M.atBoss ? 2 : 1)){ const first = !f._v163; f._v163 = M.mm && M.atBoss ? 2 : 1;
      try { if (f._v163 === 2) showOverlay("Кукловод", N, true); else if (first) showOverlay("Крот", N, true); } catch(e){}
      try { if (f._v163 === 2) logLine("crit", N + " выходит вперёд. Всё это время " + (fem ? "она" : "он") + " дёргал" + (fem ? "а" : "") + " за ниточки, а злодей лишь исполнял.");
        else if (first) logLine("crit", N + " отходит от сыщика и встаёт рядом со злодеем. Всё это время " + (fem ? "она работала" : "он работал") + " на другую сторону."); } catch(e){} } }, 400);
  function party(now){
    const walk = K.walking, bob = walk ? Math.abs(Math.sin(now/110)) * 9 : Math.sin(now/600) * 1.5, tilt = walk ? Math.sin(now/110) * .03 : 0;
    const MI = moleInfo(); (ui.f.comps || []).filter(c => c.alive !== false && !(MI && MI.rev && c === MI.c)).slice(0, 3).forEach((c, j) => {
      const a = -.1 - j * .085;
      spr("comp-" + ui.genre + "-" + c.id, CX + Math.sin(a) * (R + 8), CY - Math.cos(a) * (R + 8) - (walk ? Math.abs(Math.sin(now/110 + j + 1)) * 8 : 0), .6, false, a); });
    const hk = ui.protag === "knight" ? "knight" : ui.genre + "-" + ui.protag, dead = ui.f.hero && ui.f.hero.hp <= 0, hs = ART.spr[hk];
    spr(hk, CX, CY - R - 8 - (dead ? 0 : bob), .82, false, dead ? 0 : tilt, dead && hs ? hs.dead : 0);
  }
  function frame(now){
    if (!K) return;
    try { sync(now); if (!K) return;
      if (K.shown || K.walking){ sky(K.g, now); wheel(now); party(now); }
    } catch(err){ console.warn("karta", err); kill(); return; }
    K.raf = requestAnimationFrame(frame);
  }
})();
