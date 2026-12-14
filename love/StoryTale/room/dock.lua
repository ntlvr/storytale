-- Hand-set sprites. One pixel here covers four room units.
local g=love.graphics
local palette={
 x=0x110f20,d=0x2b1d30,b=0x563039,r=0x904438,a=0xc56b42,
 h=0xf3a85b,y=0xffdc83,w=0xffebbc,p=0xe5b980,t=0xb18061,
 s=0x765052,n=0x43394b,f=0x264052,l=0x437071,m=0x78a08b,
 z=0x922733,v=0xe65230,o=0x35263a,u=0x64718b
}
local sprites={
{
'..xxxxxxxxxxxx..',
'.xahhhhhhhhhhax.',
'.xarbrrrrrrrrax.',
'.xrbaaaaaarbrbx.',
'.xabrbrrrrrbrbx.',
'.xarrbrrrrrrrbx.',
'.xdddbbbddddddx.',
'xraaarrrxyyyxbax',
'xbbbrbrbxydyxbax',
'xdddddddxhhhxddx',
'.xarrbrrrrrrrbx.',
'.xarrbaaarrrrbx.',
'.xrbbbbbbbbbbdx.',
'.xdxxxxxxxxxxdx.',
'.xbtppppppppptx.',
'.xarbbbbbbbbbrx.',
'..xxxxxxxxxxxx..'},
{
'..................',
'..................',
'.xxxxxxxxxxxxxxxx.',
'xtwwwwwwwwwwwwwwtx',
'xsbppppppppppppbsx',
'xtpbpwwwwwwwwwbptx',
'xtppbbpwwwwwpbbptx',
'xtppppbzzzzbpppptx',
'xtppppzvhvvzpppptx',
'xtppptzvvazztppptx',
'xtpptptzzzzdptpptx',
'xtptppptddtppptptx',
'xttppppppppppppttx',
'xsttttttttttttttsx',
'.xxxxxxxxxxxxxxxx.',
'..................'},
{
'..xxxxxxxxxxxx..',
'.xmppppppppppmx.',
'.xlfmmmmmmmmmlx.',
'.xmlffffffffflx.',
'.xlfllppppplflx.',
'.xmlflhhhhhlflx.',
'.xlflltttttlflx.',
'.xlfllllllllflx.',
'.xlfllllllllflx.',
'.xmlffffffffflx.',
'.xlfmmmmmmmmmlx.',
'.xlflllllllllfx.',
'.xdxxxxxxxxxxdx.',
'.xtppzzpppppppx.',
'.xfffvzfffffffx.',
'..xxxvzxxxxxxx..',
'.....z..........'},
{
'...xxxxxxxxxxxxxx.',
'..xpwwwwwwwwwwwwpx',
'..xpbbrbbrbbrbbbpx',
'.xxtbrbrbrbrbrbrpx',
'xtxpbbrbbrbbrbbbpx',
'xsxppppppppppppppx',
'xsxpttttttttttttpx',
'xsxpssssspbbbpbbpx',
'xsxpssptspwwwwwwpx',
'xsxpspttspsttpttpx',
'xsxpssssspwwwwwwpx',
'xsxpppppppsttpttpx',
'xsxptttpttpppppppx',
'xtxppppppptttpttpx',
'.xbtttttttttttttsx',
'..xxxxxxxxxxxxxxx.'},
{
'.xxxxxxxxxxxxxx.',
'.xwwwwwwwwwwwwx.',
'.xpnnnnnnnnnntx.',
'.xpnnsrrarnnntx.',
'.xpnnbrahhanntx.',
'.xpnbbrbtppnntx.',
'.xpnndbbppppntx.',
'.xpnnsdbtppnntx.',
'.xpnnnsttpnnntx.',
'.xpnntpwppnnntx.',
'.xpnfmmwmlfnntx.',
'.xpflmlpmlffntx.',
'.xpfflmtlfffdtx.',
'.xptttttttttttx.',
'.xpwwwwwwwwwwpx.',
'.xxxxxxxxxxxxxx.'}
}
local cache={}
local function sprite(i)
 if cache[i] then return cache[i] end
 local rows=sprites[i]
 local im=love.image.newImageData(#rows[1],#rows)
 for y,row in ipairs(rows) do
  assert(#row==#rows[1],row)
  for x=1,#row do
   local n=palette[row:sub(x,x)]
   if n then im:setPixel(x-1,y-1,math.floor(n/65536)/255,math.floor(n/256)%256/255,n%256/255,1) end
  end
 end
 local a=g.newImage(im) a:setFilter('nearest','nearest') cache[i]=a return a
end
return function(i,x,y,active,rect)
 local im=sprite(i)
 local w,h=im:getDimensions()
 local left,top=x+50-2*w,y+44-2*h
 rect(0x100e20,x+4,y+7,92,85,.86)
 rect(0x68403b,x+6,y+2,88,87)
 rect(0x3c2834,x+2,y+6,96,77)
 rect(active and 0xf6bb65 or 0xb37a50,x+7,y+2,86,3)
 rect(0x251e30,x+6,y+7,88,75)
 rect(active and 0x593337 or 0x222237,x+9,y+10,82,69)
 rect(active and 0x432932 or 0x191b30,x+9,y+50,82,29)
 rect(0x100f22,x+12,y+72,76,7,.65)
 for _,d in ipairs({0,1}) do
  local u=x+4+d*81
  rect(active and 0xffdc90 or 0xd1995a,u,y+5,11,3)
  rect(active and 0xffdc90 or 0xd1995a,u+8*d,y+5,3,10)
  rect(0x956045,u,y+80,11,3)
  rect(0x956045,u+8*d,y+73,3,10)
 end
 if active then rect(0xffce76,x+32,y+84,36,4) end
 g.setColor(.06,.045,.12,.7) g.draw(im,left+2,top+4,0,4,4)
 if active then g.setColor(1,1,1) else g.setColor(.90,.84,.85) end
 g.draw(im,left,top,0,4,4)
end
