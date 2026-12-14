return function(S,frozen)
 local W=require 'sim.writing'
 local sim=S.sim
 local function fresh(job)
  local c=sim.new(123,'Тест',2,'detective')
  c.job=job c.ideas=require('sim.ideas').restore(frozen)
  assert(W.take(c,1) and not W.take(c,1))
  return c
 end
 for job=1,3 do
  local c=fresh(job)
  local budget=sim.budget(c)
  sim.advance(c,7)
  assert(math.abs(c.money-120-budget.net)<1e-7 and c.work.cards[1].prog>0)
  assert(math.abs(c.ledger[1][3]-budget.cost)<1e-7)
  local encoded=sim.encode(c)
  assert(sim.encode(assert(sim.decode(encoded)))==encoded)
  c.work.paused=true
  local p=c.work.cards[1].prog
  sim.advance(c,7) assert(c.work.cards[1].prog==p)
  c.money=0 c.work.paused=false
  sim.tick(c) assert(c.work.cards[1].prog==p)
 end
 local resumed=fresh(3)
 resumed.food=1 resumed.money=0
 sim.advance(resumed,7)
 assert(resumed.money>0 and resumed.work.cards[1].prog==0 and resumed.work.ink==0)
 sim.tick(resumed)
 assert(resumed.work.cards[1].prog>0 and resumed.work.ink>0)
 local snap=sim.encode(resumed)
 assert(sim.encode(assert(sim.decode(snap)))==snap)
 local c=fresh(3)
 c.food=1 c.work.hours=8
 assert(W.put(c,1,'s_short') and W.put(c,1,nil) and W.put(c,1,'s_plain'))
 assert(not W.put(c,2,'s_plain') and not W.put(c,2,'k_world'))
 assert(W.put(c,2,'k_mystery') and W.put(c,3,'s_honest'))
 assert(W.effects(c.work).lit>0)
 assert(W.put(c,1,'s_lonely'))
 local fx=W.effects(c.work)
 assert(#fx.combos==1 and fx.combos[1].n=='Психологический детектив')
 assert(W.put(c,1,'s_plain'))
 local slow=fresh(3)
 slow.food=1 slow.work.hours=8
 local fast=sim.decode(sim.encode(c))
 sim.advance(slow,7) sim.advance(fast,7)
 assert(fast.work.cards[1].prog>slow.work.cards[1].prog)
 assert(math.abs(slow.money-fast.money)<.000001)
 local other=sim.decode(sim.encode(c))
 for j=1,700 do
  sim.advance(c,7) sim.advance(other,7)
  if j%30==0 then other=assert(sim.decode(sim.encode(other))) end
  if c.work.phase=='rewrite' then break end
 end
 assert(c.work.phase=='rewrite' and sim.encode(c)==sim.encode(other))
 for j=1,3 do assert(W.locked(c.work,j) and not W.put(c,j,nil)) end
 assert(c.work.raw==frozen)
 local F=require 'sim.finish'
 assert(F.rank(95,90)==8 and F.rank(90,82)==7 and F.rank(100,81)==6)
 assert(W.queue(c.work,1) and not W.queue(c.work,1) and W.queue(c.work,2))
 sim.tick(c)
 assert(c.work.rqh>0)
 other=assert(sim.decode(sim.encode(c)))
 sim.advance(c,84) sim.advance(other,84)
 assert(sim.encode(c)==sim.encode(other) and #c.work.rq==0)
 assert(c.work.cards[1].rw and not W.queue(c.work,1))
 local ready=sim.encode(c)
 local q=F.preview(c)
 assert(ready==sim.encode(c) and q.unfinished==0)
 assert(F.ship(c,2) and not c.work and not F.ship(c,2))
 assert(c.shelf[1].result.lit==q.lit and c.gxp.detective==1)
 local saved=sim.encode(c)
 assert(sim.encode(assert(sim.decode(saved)))==saved)
 c.ideas=require('sim.ideas').restore(frozen)
 assert(W.take(c,1))
 sim.tick(c)
 local active=sim.encode(c)
 c=assert(sim.decode(active))
 assert(sim.encode(c)==active and c.work and #c.shelf==1)
 local raw=F.preview(c)
 assert(raw.unfinished==#c.work.cards)
 assert(F.ship(c,3))
 assert(c.gxp.detective==2 and c.shelf[2].result.read==raw.read)
 for j,d in ipairs(c.shelf[2].cards) do assert(d.tier==math.max(0,d.tier0-2)) end
 assert(sim.encode(sim.decode(sim.encode(c)))==sim.encode(c))
 for _,case in ipairs({{10,1,'down'},{70,1,'up'},{40,1,'same'}}) do
  local x=sim.decode(ready)
  local d=x.work.cards[3]
  for j=1,5 do x.skills[j]=case[1] end
  d.tier=case[2] x.work.hours=77 x.job=1 x.insp=85
  assert(W.queue(x.work,3))
  W.day(x,function() return 0 end)
  assert(d.rw==case[3])
 end
 S.c=assert(sim.decode(saved))
 require('engine.checkpress')(S)
 print('Writing, ink, three jobs, slot locks and ST4 OK')
end
