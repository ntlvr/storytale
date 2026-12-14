return function(S)
 local P=require 'sim.publishing'
 local sim=S.sim
 local function cycle(c)
  local s=sim.encode(c)
  local d=assert(sim.decode(s))
  assert(sim.encode(d)==s)
  return d
 end
 local c=cycle(S.c)
 local a=c.shelf[1]
 c.money=1000 c.fame=80
 local baseline=c.money-c.earned+c.spent
 a.result.lit=96 a.result.read=92 a.result.rank=8
 assert(P.submit(c,a,1) and not P.submit(c,a,1))
 assert(P.submit(c,a,2) and P.submit(c,a,3) and not P.submit(c,a,4))
 c=cycle(c)
 sim.advance(c,56)
 c=cycle(c) a=c.shelf[1]
 local i
 for j=1,3 do if a.pub.requests[j].adv then i=j break end end
 assert(i)
 local alt=cycle(c)
 assert(P.deal(alt,alt.shelf[1],i,'reject') and not P.submit(alt,alt.shelf[1],i))
 alt=cycle(c)
 assert(P.deal(alt,alt.shelf[1],i,'haggle'))
 cycle(alt)
 local before=c.money
 assert(P.deal(c,a,i,'sign') and not P.deal(c,a,i,'sign') and not P.deal(c,a,0,'self'))
 assert(c.money==before+a.pub.paid and P.pending(a)==0)
 local d=cycle(c)
 for w=1,32 do
  sim.advance(c,7) sim.advance(d,7)
  d=cycle(d)
  assert(sim.encode(c)==sim.encode(d))
 end
 local p=a.pub
 assert(p.total>0 and p.paid==p.adv and #p.reviews==3)
 assert(math.abs(p.royalties-math.max(0,p.earned-p.adv))<.00001)
 assert(math.abs(c.money-c.earned+c.spent-baseline)<.001)
 for j,h in ipairs(P.houses) do
  local career=cycle(S.c)
  career.money=1000 career.fame=100
  local b=career.shelf[1]
  b.result.lit=96 b.result.read=95 b.result.rank=8
  assert(P.submit(career,b,j))
  b.pub.requests[j].due=math.floor(career.day/7)+1
  career.seed=1
  sim.advance(career,7)
  assert(P.inbox(career)==1)
  assert(P.deal(career,b,j,'sign'))
  local initial=b.pub.paid
  assert(initial==b.pub.adv/(j==1 and 1 or 3))
  sim.advance(career,7*(h[8]-1))
  assert(not b.pub.start)
  career=cycle(career)
  sim.advance(career,7)
  local pub=career.shelf[1].pub
  assert(pub.paid==pub.adv and pub.wk==1 and pub.total>0)
  cycle(career)
 end
 local low=cycle(S.c)
 low.money=0
 assert(not P.deal(low,low.shelf[1],0,'self') and not P.submit(low,low.shelf[1],1))
 S.c.money=1000
 assert(P.deal(S.c,S.c.shelf[1],0,'self'))
 sim.advance(S.c,42)
 local pub=S.c.shelf[1].pub
 assert(pub.total>0 and pub.royalties>0 and #pub.reviews==3)
 assert(S.save()) S.load(false) assert(S.c.shelf[1].pub.total==pub.total)
 print('Publishers, advances, weekly sales, reviews and ST6 OK')
end
