-- Local pixel coordinates. The two links are solved before snapping to the art grid.
local g=love.graphics
local floor,sin=math.floor,math.sin
local function rnd(x) return floor(x+.5) end
local function box(c,x,y,w,h)
 g.setColor(math.floor(c/65536)/255,math.floor(c/256)%256/255,c%256/255)
 g.rectangle("fill",rnd(x),rnd(y),w,h)
end
local function stroke(c,x,y,u,v,w)
 local n=math.max(1,math.ceil(math.max(math.abs(u-x),math.abs(v-y))))
 for i=0,n do box(c,x+(u-x)*i/n-floor(w/2),y+(v-y)*i/n-floor(w/2),w,w) end
end
local dark=0x161422
local function sprite(map,pal,x,y)
 for j,s in ipairs(map) do
  for i=1,#s do local c=pal[s:sub(i,i)]
   if c then box(c,x+i-1,y+j-1,1,1) end
  end
 end
end
local head={
 '......rrrr.....',
 '....rrhhrrhh...',
 '...rrrrrrrhhhr.',
 '..mrmmrrrrrrrhh',
 '..mmrrrrmmrrhr.',
 '..dmmmmmmmsll..',
 '.mdmmmmmsfffl..',
 '..dmmmmmsfffl..',
 '..ddmmmsffffl..',
 '...dmmsfffffl..',
 '....mmssffffl..',
 '......ssffffl..',
 '........sfffl..',
 '..........ff...'}
local function face(x,y,age)
 local pal={d=dark,m=0x512330,r=0xa84428,h=0xec7d37,s=0xc47750,f=0xf7ae70,l=0xffcf89}
 if age then pal.m=0x4b4147 pal.r=0x968585 pal.h=0xffdbaf end
 sprite(head,pal,x,y)
 -- bridge in half grid steps, shadow below the tip
 g.push()
 g.translate(x,y) g.scale(.5)
 box(pal.l,26,17,1,2)
 box(pal.l,26,19,2,2)
 box(0xe29259,26,21,1,1)
 g.pop()
end
local front={d=0x201d2a,s=0x343042,m=0x494457,b=0x5c5564,h=0x776b72,l=0xa88575}
local back={d=0x181622,s=0x282638,m=0x38364a,b=0x484458,h=0x585163,l=0x716171}
-- Rows from the kneecap to the turned-up trouser cuff.
local shin={
 '...dhhl..',
 '..mbbbhl.',
 '.smmmbbh.',
 'dssmmmbh.',
 '.dsbbhhh.',
 '..dssmbh.',
 '.dsmmmbh.',
 '.dsmmmbh.',
 'dsmmmbbh.',
 'dsmmmbbh.',
 'dsmmmbbh.',
 'dsmmmbbh.',
 'dsmmmbbh.',
 'dsmmmbh..',
 'dsmmmbh..',
 '.dsmmmh..',
 '.dsmmmbh.',
 '.dsmmmbh.',
 '.dsmmmbh.',
 '.dsmmmbh.',
 '.dsmmbbh.',
 '.dsbbhhs.',
 '..dssmmbh',
 '.dsmmmbh.',
 'dssbbbbl.',
 'dssssmmd.',
 '.dddddd..'}
local leather={d=0x171422,s=0x39232a,b=0x643a2b,h=0x96563b,l=0xe79854}
local shade={d=0x12111b,s=0x2e2028,b=0x462c2b,h=0x714337,l=0xac6843}
local boot={
 'dssbbhd......',
 'dsbbshh......',
 'dsbbblsd.....',
 'dssbbbhhd....',
 'dhssbbbshhlh.',
 'dsssssbbbbbbd',
 'ddddddddddddd',
 'dddd...dddddd'}
local stand,lower=require('figure')(box,stroke,face,front,back,leather,shade,boot,sprite)
local function elbow(sx,sy,wx,wy)
 local dx,dy=wx-sx,wy-sy
 local d=math.sqrt(dx*dx+dy*dy)
 local a,b=15,15
 assert(d<a+b and d>math.abs(a-b))
 local q=(d*d+a*a-b*b)/(2*d)
 local h=math.sqrt(a*a-q*q)
 return sx+(dx*q-dy*h)/d,sy+(dy*q+dx*h)/d
end
local ticks={0,1,0,1,0,0,1,0,1,0,1,0,0,1,0,1}
local function pose(frame)
 local p=frame%144
 local row=math.min(2,floor(p/36))
 local k=p-row*36
 local base=40
 if k<29 then
  local dx=floor(k/4)
  return base+dx,36-ticks[(k%16)+1],row,dx,false
 elseif row<2 then
  local i=k-28
  return base+({7,6,5,3,2,1,0})[i],36-({1,3,4,4,3,2,1})[i],row,10,false
 else
  if k>=73 then return 39,26+(k-73)*1.5,row,9,k<76 end
  local i=math.min(6,math.ceil((k-28)/2),math.ceil((80-k)/2))
  return base+7-({1,2,4,6,7,8})[i],36-({2,4,6,8,9,10})[i],row,10,i>=4
 end
end
local function paint(t,style,age,rest)
 local frame=floor(t*12)
 local tip,py,row,count,up=pose(frame)
 local breath=(frame%47<17) and 1 or 0
 local phase=frame%144
 local lift=math.max(0,math.min(1,(phase-101)/9,(144-phase)/8))
 local x=20-rnd(2*lift)
 local y=20-breath
 local coat=style==2
 local base=coat and 0x862f3b or 0xd2af89
 local mid=coat and 0x5f2231 or 0x97796a
 local hi=coat and 0xcf5244 or 0xffdfa2
 lower()
 -- distant arm is partly hidden by the page
 if not rest then
 stroke(0x876352,x+2,y+1,28,35,3)
 stroke(0x9a563a,28,35,36,36,2)
 stroke(0xd28a58,35,36,39,36,1)
 end
 -- waist and shoulder
 stroke(dark,12,36,x-1,y,8)
 stroke(mid,12,36,x-1,y,7)
 stroke(base,11,35,x,y-1,7)
 stroke(hi,8,34,x-2,y-3,1)
 stroke(coat and 0x461c2e or 0x56302b,11,37,x-1,y-2,2)
 box(0x331d24,7,38,11,2) box(0xe7a458,11,38,2,2)
 local hx=x+1-rnd(2*lift)
 local hy=y-17-rnd(lift)
 -- Same connection to the nape throughout the head lift.
 for i=0,6 do
  local a=rnd(x+(hx+5-x)*i/6)
  box(0xa85138,a,y-3-i,4,1)
  box(0xde8653,a+1,y-3-i,3,1)
  if i<4 then box(0xffba72,a+3,y-3-i,1,1) end
 end
 face(hx,hy,age)
 stroke(0xffe9bd,x-1,y-4,x+3,y-2,2)
 if coat then box(0xf4bb66,x+3,y+2,1,1) end
 if rest then
  stroke(mid,x,y,19,34,5) stroke(base,x,y,19,34,4) stroke(hi,x-1,y,18,34,1)
  stroke(0xf4aa67,19,34,32,40,3) box(0xffe3ab,16,32,6,3)
  box(0xffc482,31,39,5,3) box(0xffc482,35,41,2,3)
  return
 end
 -- fresh words on the sheet
 for j=0,row do
  local n=j==row and count or 10
  for i=0,n-1 do if (i+j)%5~=3 then box(0x926543,39+i,35+j,1,1) end end
 end
 local wx,wy=tip-4,py-2
 local ex,ey=elbow(x,y,wx,wy)
 g.push()
 g.scale(.5)
 for i=0,32 do
  local q=i/32
  local ax,ay=2*(ex+(wx-ex)*q),2*(ey+(wy-ey)*q)
  local width=6-rnd(q)
  box(0x894438,ax,ay-3,2,width)
  box(0xed9b5c,ax,ay-3,2,width-1)
  box(0xffc87e,ax,ay-3,2,1)
 end
 g.pop()
 stroke(mid,x,y,ex,ey-3,4)
 stroke(base,x,y-1,ex,ey-4,3)
 stroke(hi,x+1,y-2,ex+1,ey-4,1)
 stroke(0x987568,ex-2,ey-1,ex+3,ey-4,3)
 stroke(0xffe3ab,ex-2,ey-2,ex+3,ey-5,2)
 stroke(0xf2ca94,ex-1,ey,ex+4,ey-3,1)
 local angle=(frame%4<2 and 4 or 5)
 stroke(0x21151d,tip-angle,py-8,tip,py,1)
 box(0xffde93,tip-angle,py-8,1,1)
 box(0xca7855,wx,wy-1,4,2)
 box(0xffbf79,wx,wy-2,3,2)
 box(0xffd096,wx+3,wy-1,1,2)
end
return {face=face,stand=stand,paint=paint,box=box,stroke=stroke,pose=pose}
