local g=love.graphics
local R=require('writer').box
local M={bedOffset=84}
local tiles={}
local function tile(img,x,y,w,h,u,v)
 local id=x+y*2048
 if not tiles[id] then tiles[id]=g.newQuad(x,y,w,h,img:getDimensions()) end
 g.setColor(1,1,1)
 g.draw(img,tiles[id],u,v)
end
local function door(img)
 -- The plinth, threshold and rear legs of the bed share one baseline.
 tile(img,580,805,280,70,0,802)
 R(0x293239,0,384,260,388)
 R(0x161620,0,770,260,33)
 R(0x26222c,0,776,260,20)
 -- Tie the jamb into the existing sloped rafters.
 R(0x10111b,0,201,180,184)
 for i=0,20 do
  local x=103-i*5
  R(0x37252a,x,201+i*5,47,5)
  R(0x533331,x+38,201+i*5,9,5)
 end
 R(0x1b1a24,0,301,227,502)
 R(0x2d2127,0,302,218,497)
 R(0x654337,0,302,218,6)
 R(0x523636,195,309,17,490)
 R(0x694338,195,309,5,488)
 R(0x13111b,0,323,195,475)
 R(0x402b2c,0,334,183,459)
 R(0x5c3c33,0,334,181,6)
 R(0x28202a,177,340,6,452)
 for _,y in ipairs({359,593}) do
  local h=y==359 and 183 or 157
  R(0x201921,0,y,152,h)
  R(0x694336,0,y+h-5,152,5)
  R(0x523439,0,y+7,146,h-13)
  R(0x38252c,0,y+12,141,h-18)
  for x=21,140,53 do
   R(0x291d27,x,y+12,4,h-18)
   R(0x503037,x+4,y+12,3,h-18)
  end
 end
 R(0x16121c,142,548,23,39)
 R(0x79503b,146,551,16,33)
 R(0x281c22,149,566,5,13)
 R(0x271923,131,551,27,15)
 R(0xb07341,130,549,27,10)
 R(0xffbd67,131,549,20,4)
 R(0x795242,0,798,210,4)
 R(0x261a23,0,802,219,5)
 -- Reuse the old cap silhouette as a small hanging prop.
 for _,a in ipairs({
 {48,328,42,30},{54,358,49,12},{56,370,59,21},{50,391,80,16},
 {46,407,94,26},{55,433,84,10},{62,443,63,12},{70,455,42,15},{75,470,23,9}
 }) do tile(img,a[1],a[2],a[3],a[4],a[1]-12,a[2]+43) end
 tile(img,176,501,375,362,176+M.bedOffset,501)
 -- A visible return edge on the footboard where the old door used to overlap.
 R(0x10121c,255,604,10,248)
 R(0x52323d,258,610,5,29)
 R(0x14131e,254,641,17,13)
 -- Keep the suitcase in front of the footboard and clear of the threshold.
 R(0x0e0f1a,235,849,211,14)
 tile(img,96,747,185,109,247,747)
 R(0x181422,239,754,14,99)
 R(0x49302b,246,757,6,91)
 R(0x171621,260,732,36,15)
 R(0x503047,268,732,13,15)
 R(0x1a141e,292,731,65,8)
 R(0x704330,295,732,59,5)
 for _,x in ipairs({292,350}) do
  R(0x211a22,x,736,8,17) R(0xae7740,x,748,10,5)
 end
end
local function frame()
 R(0x0b101d,436,88,792,399)
 R(0x302831,443,98,776,386)
 R(0x483237,443,98,776,7)
 R(0x192132,461,115,742,368)
 R(0x42506a,467,122,731,7)
 R(0x29334a,467,129,7,350)
 R(0x39465d,1190,129,7,350)
 R(0x131829,475,129,715,350)
 for _,x in ipairs({669,836,1006}) do
  R(0x0e1422,x-8,135,16,330)
  R(0x28364e,x+5,137,3,324)
 end
 R(0x273552,490,221,684,4)
 R(0x101628,490,225,684,9)
 R(0x47506a,466,478,735,6)
 R(0x1b1a26,437,485,790,17)
 R(0x49373d,437,485,790,6)
end
function M.draw(img)
 door(img)
 frame()
end
return M
