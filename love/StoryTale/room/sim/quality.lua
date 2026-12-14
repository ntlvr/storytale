-- Completed cards. Perks, random draws and market inputs are supplied by the caller.
local Q={}
local function round(x) return math.floor(x+.5) end
local function clamp(x) return math.min(100,math.max(0,x)) end
function Q.evaluate(cards,w,b)
 local p={0,0,0,0,0}
 local total,tier,prev,jump,sum=0,0,nil,0,0
 for _,c in ipairs(cards) do
  for i=1,5 do p[i]=p[i]+c.pts[i] end
  tier=tier+c.tier
  if c.dil then
   local gap=math.abs(c.dil-(prev or c.dil))
   sum=sum+gap jump=math.max(jump,gap) prev=c.dil
  end
 end
 for i=1,5 do total=total+p[i] end
 total=math.max(1,total)
 local mis=0
 for i=1,5 do mis=mis+math.abs(p[i]/total-w[i]) end
 local match=1-mis/2
 local seam=(b.drafts or (b.voina and #cards>=12)) and 0 or
  round(math.max(0,jump-25)*.06+math.max(0,sum-60)*.02)
 local base=(8+.75*(total/#cards)+2.5*(tier/#cards))*(.88+.12*match)-seam
 local lit=(base+40*((p[1]+p[3]+p[5])/total-.6)+b.lit+b.roll1)*b.mul
 local read=clamp((base+40*((p[2]+p[4])/total-.4)+b.read+b.roll2)*b.mul)
 return {lit=round(b.pure and math.max(0,lit*1.15) or clamp(lit)),
  read=round(b.dirty and math.min(79,read*2) or read),match=round(match*100),seam=seam}
end
function Q.launch(read,d,fan,ad,fame,year)
 local trend=d>=70 and 1.5 or d<30 and .6 or 1
 local q=.4+1.2*(read/100)^1.5
 local potential=(fan*.6+ad*(d/50)*trend*q)*fame
 local cap=(3e6+1.8e5*math.max(0,year-1930))*.25
 local start=cap*(1-math.exp(-potential/cap))
 local dec=math.min(.93,.5+.42*read/100)
 return start,dec,start+start/4*dec/(1-dec)
end
return Q
