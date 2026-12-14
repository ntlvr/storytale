-- Точка входа E3, общая для игры (sim/ideas.lua) и стенда (tools/e3/lab.lua).
--
-- Версии движка:
--   E3.1 (v.engine='e3.1') — текущая: sim/e3core.lua + e3author.lua + e3worlds.lua + e3result.lua;
--   E3.0 (есть packVersion, нет engine) — замороженная контрольная: sim/e3v0*.lua. Нужна,
--        чтобы продолжить недописанные идеи старых сохранений и для сравнения в стенде;
--   без packVersion — ещё более старый прототип sim/e3legacy.lua.
-- Новые идеи всегда E3.1. M.new(args,'0') создаёт контрольную E3.0 (только стенд).
--
-- snapshot добавляет к состоянию раскладку по тактам (timeline) для анимации доски
-- (№42) и сериализует всё в v.raw (sim/e3save.lua). Поля — docs/e3-contract.md.
local save=require 'sim.e3save'
local M={}
local ENGINES={
 ['1']={core='sim.e3core',world='sim.e3worlds',result='sim.e3result'},
 ['0']={core='sim.e3v0core',world='sim.e3v0worlds',result='sim.e3v0result'}}
local function engineOf(v) return v.engine=='e3.1' and ENGINES['1'] or ENGINES['0'] end

local function snapshot(v)
 require(engineOf(v).result).project(v)
 -- Каждый снимок — ещё и сценарий показа: что появилось на каждом прожитом такте.
 v.timeline={}
 for i=0,#v.lived do v.timeline[i+1]={tick=i,nodes={},edges={},resolved={},event=v.lived[i]} end
 for _,n in ipairs(v.nodes) do table.insert(v.timeline[n.appears+1].nodes,n.id) end
 for i,e in ipairs(v.edges) do
  table.insert(v.timeline[e.tick+1].edges,i)
  if e.resolved then table.insert(v.timeline[e.resolved+1].resolved,i) end
 end
 v.log='{"villain":"'..v.villain..'","seed":'..v.args[2]..',"choices":"'..table.concat(v.choices)..'"}'
 v.raw=save.encode(v)
 return v
end
-- Новая история. args — паспорт (docs/e3-contract.md), version — '1' (по умолчанию) или '0'.
function M.new(args,version)
 local e=ENGINES[version or '1']
 local p=require(e.world)(args)
 local v=require(e.core).new(p,args)
 v.e3=true v.modern=true v.genre=args[1] v.villain=p.villain or 'environment'
 return snapshot(v)
end
-- Выбор k (1..#options) в текущей развилке. item — прошлый снимок; состояние берётся из
-- item.raw, поэтому повтор с тем же входом даёт тот же результат (детерминизм №49).
function M.choose(item,k)
 if not item.packVersion then return require('sim.e3legacy').choose(item,k) end
 local v=save.read(item.raw)
 local e=engineOf(v)
 return snapshot(require(e.core).choose(v,require(e.world)(v.args),k))
end
function M.restore(raw)
 local v=save.read(raw)
 v.raw=raw
 return v
end
return M
