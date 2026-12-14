-- E3.1 · Судьбы: источники тяжёлых потерь (пиррова победа и трагедия).
--
-- Зачем: PV 14.12.2026 — «не хочется всё сводить к заложникам». Трагедия должна вырастать из
-- разных причин в графе, и ни одна причина не должна встречаться больше чем в ~25–30% историй.
-- Это правила МИРА (ключи случайности 'fate/…', навыки автора не участвуют), поэтому исход
-- от навыка не зависит. Жанр выбирает свой набор: в пакете p.fates[id] = тексты судьбы;
-- нет записи — судьба в этом жанре не случается. Тексты — sim/e3cast.lua (поле fates).
--
-- Связи: вызывается из sim/e3core.lua — F.step (из step), F.conflict (из succeed, обход
-- преграды), F.mistake (из attempt, ошибка «думал / на деле»), F.due (из M.choose, срок акта 3),
-- F.resolve (из finale, до классификации), F.coda (текст финала). Потеря записывается
-- e3core.lose как факт loss/fate/<id> со значением-видом; вес — e3core.WEIGHT (3 — невосполнимо).
--
-- Судьбы (id → вид потери, вес 3, когда случается):
--   hostage   — близкий или союзник (вид задаёт жанр). Шаг 2 противника: берёт заложника.
--               Шанс 0.2·tone + 0.03·следы. Судьба решается в финале: успел с запасом — спасён,
--               впритык или поражение — потерян.
--   betrayal  — 'предательство'. Шаг 2, если заложника не взяли и противник заметил след
--               героя (знает о погоне и покупает человека рядом с героем). Шанс 0.2·tone.
--               Последствие в мире: противник узнаёт план, срок акта 3 на такт раньше (F.due).
--   ally      — 'союзник'. Обход преграды (стычка): спутник закрывает героя собой.
--               Шанс 0.15·tone, не чаще раза за историю.
--   catastrophe — 'катастрофа'. Поражение, хотя герой добыл всё нужное: противник успел раньше
--               («злодей пойман, но план уже сработал»). Причина — шаг 3.
--   error     — 'ошибка'. Поражение, а герой по ходу дела шёл по ложному следу (ошибка «думал /
--               на деле» или неудача): страдает невиновный. Причина — факт неудачи и шаг 3.
--   sacrifice — 'жертва'. Победа впритык после стычки (или раненым, запас ≤ 1 такт): герой
--               доводит дело до конца ценой жизни.
--   fall      — 'падение'. Победа после стычки (жанр может ограничить чертами героя: fall.traits):
--               победа жестокостью или подлогом.
--   Финальная судьба выбирается из доступных (ключ 'pick'); шанс 0.6·tone для поражения
--   и 0.3·tone для победы.
-- В финале (F.resolve) сначала решается заложник, затем — не больше одной финальной судьбы,
-- и только если невосполнимой потери ещё нет. Поэтому финальных карточек судьбы не больше
-- двух (запас — e3core.reserve).
--------------------------------------------------------------------------------
local F={}
local function C() return require 'sim.e3core' end   -- ленивая ссылка: e3core грузит этот модуль
local function rnd(v,...) return C().rnd(v,'fate',...) end
local function tone(p) return p.tone or 0 end

-- Сцена судьбы. who — роль, pair — {название, текст}; why — почему (для визуализации).
local function scene(v,who,pair,key,why)
 local core=C()
 local n=core.live(v,core.node(v,'action',who,pair[1],pair[2]),'fate/'..key,'plot')
 n.why=why n.fate=key
 return n
end
-- Потеря от судьбы id: факт loss/fate/<id>, запомнить id для текста финала и статистики.
local function lose(v,p,n,id)
 local s=p.fates[id]
 v.fates[#v.fates+1]=id
 return C().lose(v,p,n,'fate/'..id,s.kind)
end
F.reserve=function(p) return p.fates and 2 or 0 end

-- Шаг k противника (узел n). Шаг 2 — поворот второго акта: заложник или предательство.
function F.step(v,p,n,k)
 local fs=p.fates
 if not fs or k~=2 then return end
 local core=C()
 if fs.hostage and rnd(v,'hostage')<tone(p)*.2+.03*#v.alarm then
  n.body=n.body..' '..fs.hostage.taken
  v.hostage=core.put(v,n,'hostage',fs.hostage.kind,{'lead','other'}).id
 elseif fs.betrayal and #v.alarm>=1 and rnd(v,'betrayal')<tone(p)*.2 then
  local x=scene(v,p.other.role,fs.betrayal.scene,'betrayal','предательство')
  for _,id in ipairs(v.alarm) do core.use(v,x,v.history[id],'trace','знает о погоне') end
  core.use(v,x,core.knows(v,'plan2'),'need',p.other.steps[2].name)
  v.betrayed=true
  lose(v,p,x,'betrayal')
 end
end

-- Срок акта 3: предатель выдал план — противник на такт раньше. Вызов из M.choose.
function F.due(v,p) return v.betrayed and 1 or 0 end

-- Стычка: обход преграды x (после блока barrier). Возвращает true, если спутник погиб
-- (тогда рана в этой стычке не пишется — см. e3core.succeed).
function F.conflict(v,p,x,barrier)
 -- Ключ броска — цель и номер попытки по ней (мировые величины). Номер узла x.id для этого
 -- не годится: авторские сцены сдвигают нумерацию (ревью Codex 14.12.2026).
 local key=barrier.key:match('^blocked/(.+)$')
 local fs=p.fates
 if not fs or not fs.ally or v.allyLost or rnd(v,'ally',key,v.spent[key])>=tone(p)*.15 then return false end
 x.body=x.body..' '..fs.ally.fall
 v.allyLost=true
 lose(v,p,x,'ally')
 return true
end

-- Ошибка «думал / на деле» (узел n, факт неудачи fail): запомнить для судьбы error.
function F.mistake(v,p,n,fail) v.mistake=fail.id end

-- Ложный след для судьбы error: ошибка «думал / на деле» или любая неудача героя по ходу
-- истории (он какое-то время шёл не туда). Возвращает факт или nil.
local function falseLead(v,p)
 local core=C()
 if v.mistake then return v.history[v.mistake] end
 for _,c in ipairs(p.lead.needs) do
  local f=core.knows(v,'failed/'..c[1])
  if f then return f end
 end
end

-- Финальные судьбы: id → {шанс(v,p), сцена(v,p,margin)}. Шанс — от мрачности жанра.
-- Поражение: catastrophe (герой добыл всё, но опоздал) или error (ложный след);
-- победа: sacrifice (стычка и ни такта запаса — герой гибнет) или fall (стычка, победа
-- жестокостью). Из доступных судьба выбирается ключом 'pick', затем бросок шанса.
local LATE={'catastrophe','error'}
local WIN={'sacrifice','fall'}
local function available(v,p,id,goal,margin)
 local fs=p.fates
 local s=fs[id]
 if not s then return false end
 if id=='catastrophe' then return goal
 elseif id=='error' then return falseLead(v,p)~=nil
 elseif id=='sacrifice' then return #v.clashes>=1 and margin<=0 or v.wounded~=nil and margin<=1
 elseif id=='fall' then return #v.clashes>=1 and (not s.traits or s.traits[p.lead.trait]) end
end
local function apply(v,p,id)
 local core=C()
 local s=p.fates[id]
 local who=(id=='sacrifice' or id=='fall') and 'герой' or p.other.role
 local why=({catastrophe='опоздание',error='ошибка',sacrifice='жертва',fall='падение'})[id]
 local n=scene(v,who,s.scene,id,why)
 if id=='catastrophe' then
  core.use(v,n,core.knows(v,'plan3'),'need',p.other.steps[3].name)
 elseif id=='error' then
  core.use(v,n,falseLead(v,p),'need','ложный след')
  if v.stepNode[3] then core.use(v,n,core.knows(v,'plan3'),'need',p.other.steps[3].name) end
 elseif id=='sacrifice' then
  if v.wounded then core.use(v,n,v.history[v.wounded],'need','рана') end
  core.use(v,n,v.history[v.clashes[#v.clashes]] or v.history[v.wounded],'trace','последняя стычка')
 else
  -- Причина — последние стычки (факты преград, которые герой обходил силой; e3core.succeed).
  for i=math.max(1,#v.clashes-1),#v.clashes do core.use(v,n,v.history[v.clashes[i]],'trace','жестокость') end
 end
 lose(v,p,n,id)
end

-- Финал: судьба заложника, затем не больше одной финальной судьбы, если невосполнимой
-- потери ещё нет. Вход: goal, threat, open — как в e3core.finale.
function F.resolve(v,p,goal,threat,open)
 local fs=p.fates
 if not fs or open then return end
 local core=C()
 local win=goal and not threat
 local margin=(v.due[3] or 0)-v.beat
 if v.hostage then
  local h,f=fs.hostage,v.history[v.hostage]
  if win and margin>=(h.margin or 1) then
   local n=scene(v,'герой',h.saved,'hostage/saved','спасение')
   core.use(v,n,f,'bypass','успели')
   core.put(v,n,'hostage','спасён',{'lead','other'})
  else
   local n=scene(v,p.other.role,win and h.late or h.lost,'hostage','цена')
   core.use(v,n,f,'need','заложник')
   if v.stepNode[3] then core.use(v,n,core.knows(v,'plan3'),'need',p.other.steps[3].name) end
   lose(v,p,n,'hostage')
  end
 end
 for _,id in ipairs(v.cost) do
  if core.weight(p,v.history[id].value)>=3 then return end
 end
 local pool={}
 for _,id in ipairs(win and WIN or LATE) do
  if available(v,p,id,goal,margin) then pool[#pool+1]=id end
 end
 if #pool==0 then return end
 -- Шанс: поражение становится трагедией с вероятностью 0.6·tone, победа — пирровой 0.3·tone.
 if rnd(v,'final')>=tone(p)*(win and .3 or .6) then return end
 apply(v,p,pool[1+math.floor(rnd(v,'pick')*#pool)])
end

-- Текст-кода финала для класса ('пиррова победа'/'трагедия') по судьбе id (или nil).
function F.coda(p,class,id)
 local s=id and p.fates and p.fates[id]
 if not s then return nil end
 return class=='трагедия' and s.tragedy or class=='пиррова победа' and s.pyrrhic or nil
end
return F
