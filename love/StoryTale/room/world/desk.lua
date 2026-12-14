local R,L=require('writer').box,require('writer').stroke
local floor,sin=math.floor,math.sin
return function(part,desk,light,t)
 local function Y(y) return y<52 and y or 52+math.floor((y-52)*20/26+.5) end
 local function R(c,x,y,w,h) require('writer').box(c,x,Y(y),w,math.max(1,Y(y+h)-Y(y))) end
 local function L(c,x,y,u,v,w) require('writer').stroke(c,x,Y(y),u,Y(v),w) end
 local b=0x251920
 if part=='seat' then
 if desk then
  R(0x5a282a,-1,30,6,47) R(0x7c4729,1,31,3,46)
  R(0x312429,3,34,5,18) R(0x425144,3,35,4,16)
  R(0x291921,0,52,26,4) R(0x8f502e,0,52,26,2)
  R(0x5b3427,2,55,3,23) R(0x5b3427,20,55,3,23)
  R(0xad6736,21,55,1,22) R(0xeeb360,0,30,5,1)
 else
  R(0x432828,1,52,23,26) R(0x69412e,2,53,21,24)
  for j=5,22,5 do R(0x593423,j,55,1,21) end
  L(0x42272a,4,74,21,56,3) L(0x895238,4,73,21,55,2)
  R(0x96552e,1,52,23,2) R(0x854b30,2,75,22,2)
 end
 elseif part=='table' then
 R(0x271b23,83,39,3,39)
 R(b,22,37,70,4) R(0x784029,22,37,70,2) R(0xb26734,32,37,59,1)
 if desk then
  R(0x311d22,63,41,27,36)
  for j=0,2 do
   R(0x77402a,65,42+j*11,23,10)
   R(0xbb7140,65,42+j*11,23,1)
   R(0x432226,66,44+j*11,21,6)
   R(0x673023,67,45+j*11,19,4)
   R(0xefa846,74,46+j*11,5,1)
  end
 end
 R(0x21191e,86,40,4,38) R(0x603a2d,87,40,2,38)
 R(0x6e422e,27,41,58,2)
 elseif part=='paper' then
 R(0xffdb9a,32,35,20,2) R(0xffefb7,33,35,18,1)
 R(0x11121e,54,31,5,6) R(0x262333,55,32,3,4)
 R(0x14131d,55,30,3,2) R(0xffde9a,55,30,3,1)
 R(0x9291aa,55,32,1,2)
 elseif part=='books' then
 for i=0,2 do
  local x,y=74+i%2*2,34-i*3
  R(({0x52272a,0x223044,0x6a392a})[i+1],x,y,14,3)
  R(0xc49a70,x+2,y+1,11,1)
 end
 elseif part=='lamp' then
 R(0x381d1c,61,35,11,2) R(0xb56929,62,34,9,2)
 R(0xfbbd4e,64,34,6,1) R(0x543020,65,27,3,7)
 R(0xe89c3a,66,28,1,6) R(0x251921,63,25,7,3)
 R(0xbd6e26,63,26,7,1)
 local glass=light and 0xffbf4b or 0x756054
 R(glass,64,7,1,11) R(glass,69,7,1,11) R(glass,64,7,6,1)
 for y=17,24 do
  local r=5-floor(math.abs(y-21)/2)
  R(glass,66-r,y,1+r*2,1)
  R(light and 0xc57a2e or 0x4a4548,67-r,y,r*2-1,1)
 end
 if light then
  R(0xffd655,64,20,5,5) R(0xfff9cc,65,20,3,4)
  R(0xfff7af,66,17+floor(sin(t*7)),1,5)
 end
end

end
