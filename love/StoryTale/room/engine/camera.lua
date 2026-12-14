local C={zoom=1,aim=1,x=0,to=0}
local function clamp(x,m) return math.min(math.max(0,x),m) end
function C.focus(target,immediate)
 C.to=clamp(target,C.width-1672)
 C.aim=1
 if immediate then C.x=C.to C.zoom=1 end
end
function C.pan(dx)
 C.to=clamp(C.to+dx,C.width-1672/C.aim)
end
function C.wheel(step,x)
 local old=C.aim
 C.aim=math.min(1.55,math.max(1,C.aim+step*.11))
 C.pan(x*(1/old-1/C.aim))
end
function C.update(dt,dir)
 C.pan(dir*dt*710/C.aim)
 local a=1-math.exp(-10*dt)
 C.zoom=C.zoom+(C.aim-C.zoom)*a
 C.x=clamp(C.x+(C.to-C.x)*a,C.width-1672/C.zoom)
 C.left=math.floor(C.x+.5)
 C.top=math.floor(670*(1-1/C.zoom)+.5)
end
function C.world(x,y) return C.left+x/C.zoom,C.top+y/C.zoom end
return C
