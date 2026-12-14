-- Pose geometry in local art pixels. Distances measured joint to joint.
return function(R,L,face,front,back,leather,shade,boot,sprite)
 local thigh,shin=21,19
 local function segment(x,y,u,v,p,r)
  local dx,dy=u-x,v-y
  local length=math.sqrt(dx*dx+dy*dy)
  local nx,ny=dy/length,-dx/length
  for i=0,math.ceil(length*2) do
   local f=i/math.ceil(length*2)
   local a,b=x+dx*f,y+dy*f
   local w=r+((r==3 and f>.74) and -1 or 0)
   for j=-w,w do
    local c=j==-w and p.d or j==w and p.h or j==-w+1 and p.s or j>0 and p.b or p.m
    R(c,a+nx*j,b+ny*j,1,1)
   end
  end
 end
 local function limb(x,y,kx,ky,lean,p,shoe)
  local ax=kx+lean
  local ay=ky+math.sqrt(shin^2-lean^2)
  segment(x,y,kx,ky,p,4)
  segment(kx,ky,ax,ay,p,3)
  R(p.m,kx-3,ky-3,6,5) R(p.b,kx-2,ky-3,5,3)
  R(p.h,kx-1,ky-4,4,1) R(p.h,kx+3,ky-3,1,4)
  L(p.s,kx-3,ky+1,kx,ky+3,1) L(p.b,kx,ky+3,kx+2,ky+2,1)
  sprite(boot,shoe,ax-3,ay-1)
  R(p.d,ax-3,ay-2,7,2) R(p.b,ax-3,ay-3,7,1)
  R(p.h,ax+1,ay-3,3,1) R(p.s,ax-3,ay-4,4,1)
 end
 local function hips(x,y)
  R(front.d,x-6,y-6,12,10) R(front.m,x-5,y-6,11,10)
  R(front.b,x-3,y-5,8,4) R(front.s,x-5,y-1,2,5)
  L(front.h,x-2,y-5,x-4,y-2,1)
  R(0x331d24,x-5,y-8,11,2) R(0xd29354,x+4,y-8,2,2)
  R(front.b,x+1,y-7,1,3)
 end
 local function stand()
  local x,y=12,46
  limb(14,y,17,y+math.sqrt(thigh^2-9),3,back,shade)
  limb(10,y,9,y+math.sqrt(thigh^2-1),-2,front,leather)
  hips(x,y)
  L(0x886456,17,20,19,34,4) L(0xb2724a,19,35,21,49,3)
  R(0xc78350,20,49,3,5)
  R(0x573039,6,18,12,20) R(0xa38372,8,17,11,20)
  R(0xd2af89,10,17,9,19) R(0xffdfa2,18,18,2,12)
  L(0xb26c45,13,16,15,10,5) L(0xe7a061,15,16,17,11,3)
  face(9,0,false)
  L(0xffe8bd,10,15,17,18,2) L(0x65322b,7,17,8,37,2)
  L(0x97796a,11,20,9,34,5) L(0xd2af89,10,19,8,33,4)
  L(0xffdfa2,9,18,7,32,1) L(0x9b523b,9,34,11,49,3)
  L(0xf1a561,10,34,12,49,2) R(0xffe3ab,6,32,7,3)
  R(0xcd7850,10,48,4,5) R(0xffbf79,11,48,3,6) R(0xffd696,14,49,1,3)
 end
 local function sit()
  limb(10,46,10+thigh,46,-6,back,shade)
  hips(12,46)
  limb(13,46,13+thigh,46,2,front,leather)
  L(front.s,10,46,17,48,1) L(front.b,14,44,22,45,1) L(front.h,13,43,15,42,1) R(front.s,8,49,10,2) R(front.d,9,51,10,1)
 end
 return stand,sit
end
