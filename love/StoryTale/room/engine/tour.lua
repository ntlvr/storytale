return function(j,test,C,s,idx,selectRoom)
 local n=j%(test and 5 or 240)
 local id=1+math.floor(j/(test and 5 or 240))
 if id~=idx then selectRoom(id) end
 local start=s.x+215-836
 local function ease(k) return .5-.5*math.cos(math.pi*math.max(0,math.min(1,k))) end
 local z=1
 local x=start
 if test then
  if n==1 then x=0 elseif n==2 then x=C.width-1672 end
  if n==4 then z=1.4 x=start+205 end
 else
  x=start*(1-ease((n-14)/56))+(C.width-1672)*ease((n-76)/89)
  z=1+.21*ease((n-174)/54)
  x=x+(start+145-C.width+1672)*ease((n-174)/54)
 end
 C.x=x C.to=x C.aim=z C.zoom=z C.update(0,0)
end
