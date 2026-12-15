-- E4 · Точка входа «симуляции мира» (эксперимент 15.12.2026, PV + «Редколлегия»).
--
-- Зачем: E3 заморожен, E4 — проверка другой идеи: мир живёт сам (карта, вещи, восемь
-- персонажей со своими целями и знаниями), а история потом вырезается из прожитого.
-- Сейчас только первый эксперимент: мир + симуляция + журнал. Драматургического
-- анализатора, навыков автора, поиска будущего (MCTS) и текста книги пока НЕТ.
--
-- Слои (совет «Редколлегии»): WORLD = e4world (+пакет e4fantasy), SIMULATION = e4sim +
-- e4mind (GOAP) + e4act (действия, знания, реакции). SEARCH / DRAMATURGY / COMPOSITION — потом.
--
-- API:
--   local E4=require 'sim.e4'
--   local W=E4.world(seed)                     -- этапы 1–5: мир от зерна (без симуляции)
--   E4.simulate(W, simSeed, interventions, ticks) -- прогон; W.events, W.frames, W.stats
--   E4.run(seed, simSeed, interventions, ticks)   -- то и другое сразу
-- Детерминизм: одинаковые (seed, simSeed, interventions) → одинаковый журнал (E4.fingerprint).
--
-- Стенд: tools/e4/run.lua (luajit) — 20 миров, журналы TXT и данные для просмотрщика.

local World=require 'sim.e4world'
local Sim=require 'sim.e4sim'
local Pack=require 'sim.e4fantasy'
local M={}

function M.world(seed,pack,opts) return World.build(seed,pack or Pack,opts) end
function M.simulate(W,simSeed,iv,ticks) return Sim.run(W,simSeed,iv,ticks) end
function M.run(seed,simSeed,iv,ticks,opts) return Sim.run(World.build(seed,Pack,opts),simSeed or seed,iv,ticks) end
M.fingerprint=Sim.fingerprint

return M
