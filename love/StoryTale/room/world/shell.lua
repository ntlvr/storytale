local g=love.graphics
local R,L=require('writer').box,require('writer').stroke
local function timber(x,y,w,h)
 R(0x0f101b,x-5,y-4,w+10,h+13)
 R(0x38262d,x,y,w,h) R(0x211c24,x+6,y+6,w-11,h-14)
 R(0x613a2c,x,y+h-6,w,6)
 for a=x+22,x+w-10,135 do R(0x13121b,a,y+10,6,6) end
end
local function door(x,rich)
 local dark,base,hi=0x170f1c,rich and 0x684039 or 0x493034,rich and 0xba7443 or 0x78513b
 R(0x16131c,x-17,175,319,632)
 R(base,x-9,180,300,620)
 R(hi,x-9,180,300,7)
 R(dark,x+5,197,273,601) R(base,x+14,207,256,584)
 for _,y in ipairs({232,537}) do
  local h=y==232 and 267 or 222
  for i=0,1 do
   local a=x+34+i*116
   R(hi,a,y,100,h) R(dark,a,y,100,h-6) R(0x35212a,a+7,y+8,86,h-18)
   R(base,a+14,y+15,74,h-30)
  end
 end
 for _,y in ipairs({270,673}) do R(0x251c24,x+6,y,12,44) R(hi,x+8,y,4,30) end
 R(0x261521,x+228,495,26,52) R(0xaa7243,x+231,499,20,43)
 R(dark,x+238,520,6,13) R(0xd39550,x+209,503,38,12) R(0xffcd71,x+213,503,30,4)
 R(hi,x,794,276,6)
 if rich then R(dark,x+100,288,80,40) R(0xc89155,x+104,292,72,32)
  R(base,x+123,299,6,18) R(base,x+143,299,15,5) R(base,x+153,304,5,13) end
end
local function floorboards(w,rng,rich)
 R(0x18151f,0,791,w,150)
 for row=0,8 do
  local x=-rng:random(290)
  while x<w do
   local width=rng:random(210,527)
   local y=801+row*16
   R(({0x33212a,0x412934,0x372733,0x472b31})[rng:random(4)],x,y,width-3,14)
   for k=1,8 do
    R(k%3==1 and 0x503337 or 0x271c27,x+rng:random(width-75),y+3*rng:random(0,3),rng:random(12,71),3)
   end
   x=x+width
  end
 end
end
return function(h)
 local w=h.width
 local rich=h.style=='damask'
 local rng=love.math.newRandomGenerator(w)
 local canvas=g.newCanvas(w,941)
 g.push('all') g.origin() g.setCanvas(canvas)
 R(rich and 0x425054 or 0x30373e,0,0,w,804)
 if rich then
  for x=0,w,42 do
   R(0x39454d,x,0,4,588)
   for y=72,560,60 do
    local a=x+21
    R(0x525954,a-3,y,6,16) R(0x505952,a-8,y+5,16,5)
    R(0x293e44,a-3,y+20,6,6)
   end
  end
  R(0x211a23,0,548,w,248)
  for x=0,w,114 do
   R(0x574039,x,568,108,213) R(0x30232d,x+6,576,94,198)
   R(0x402d31,x+16,586,76,181)
  end
  timber(0,538,w,24) timber(0,0,w,74) R(0xbe8650,0,75,w,5)
  R(0x161622,0,82,w,9)
 else
  for i=1,39 do
   local x,y=rng:random(w),rng:random(130,743)
   for k=1,9 do
    R(0x554540,x+5*rng:random(-4,3),y+5*rng:random(-4,4),rng:random(2,6)*5,10)
   end
  end
  R(0x11111c,0,0,w,80)
  for x=0,w,127 do R(0x2c2029,x,0,18,43) end
  for _,mirror in ipairs({1,-1}) do
   g.push() if mirror==-1 then g.translate(w,0) g.scale(-1,1) end
   for j=0,29 do
    R(0x11121e,0,j*5,573-j*6,5)
    R(0x493039,497-j*6,j*5,62,5)
    R(0x714433,549-j*6,j*5,8,5)
    R(0x392631,217-j*6,j*5,52,5)
   end
   for j=0,71 do
    R(0x151420,365+j*5,428-j*5,78,5)
    R(0x472f2e,373+j*5,421-j*5,59,5)
    R(0x251d25,373+j*5,421-j*5,45,5)
   end
   timber(366,0,55,796)
   g.pop()
  end
  timber(0,19,w,60)
  for x=800,w-550,1110 do timber(x,0,57,122) end
 end
 R(0x191620,0,763,w,40) R(0x513135,0,766,w,6)
 floorboards(w,rng,rich)
 door(h.door,rich)
 for _,v in ipairs(h.windows) do
  local x,y,a,b=v.x,v.y,v.w,v.h
  R(0x101322,x-33,y-31,a+66,b+73)
  R(0x54353b,x-26,y-26,a+52,b+54)
  R(0x252334,x-17,y-16,a+34,b+37)
  R(0x405474,x-11,y-12,a+22,b+24)
  R(0x101424,x-7,y-8,a+14,b+16)
  R(0x181826,x-46,y+b+24,a+92,20)
  R(0x775044,x-46,y+b+18,a+92,11)
  R(0x97816c,x-39,y+b+18,a+78,4)
  g.setBlendMode('replace') g.setColor(0,0,0,0)
  g.rectangle('fill',x,y,a,b) g.setBlendMode('alpha')
  for j=1,v.panes-1 do
   local a=x+math.floor(j*v.w/v.panes)
   R(0x101523,a-8,y,16,b) R(0x354666,a+5,y,3,b)
  end
  R(0x14192c,x,y+83,a,14) R(0x37445c,x,y+83,a,4)
  if v.blinds then
   for j=0,4 do R(0x161c2a,x,y+11*j,a/v.panes,7) R(0x53627a,x,y+11*j+5,a/v.panes,2) end
   R(0x1c1f2b,x+172,y,3,133) R(0xd3a55f,x+169,y+130,9,13)
  end
  if v.drape then
   R(0x251923,x-74,y-38,a+148,10)
   for _,side in ipairs({0,1}) do
    for j=0,17 do
     local w=8+j
     R(({0x592436,0x963d41,0xb84e45,0x713039})[j%4+1],x+side*a-60+j*6+(2*side-1)*math.floor(2*math.sin(j*.65)),y-31,7,b+113+math.floor(8*math.sin(j*.62)))
    end
    R(0xcb8d4e,x+side*a-61,y+b+65,106,6)
   end
  end
 end
 g.pop()
 return canvas
end
