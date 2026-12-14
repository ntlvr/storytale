local tracks={}
local function synth(k,raw)
 local rate=22050
 local d=love.sound.newSoundData(rate*6,rate,16,1)
 local a,b,hit=0,0,0
 local rng=love.math.newRandomGenerator(154+k)
 for i=0,rate*6-1 do
  local t=i/rate
  local n=rng:random()*2-1
  a=a*.966+n*.034 b=b*.997+n*.003
  local s
  if k==1 then s=(a+.12*n)*(.53+.14*math.sin(t*math.pi))
  elseif k==2 then
   if rng:random()<.00042 then hit=rng:random()*.55 end
   hit=hit*.987 s=b*1.7+hit*(n*.32+a)
  else
   local beat=t%1.5
   s=(n-a)*.086*(math.sin(beat*19)^6)*(beat<1.17 and 1 or 0)
  end
  d:setSample(i,math.max(-1,math.min(1,s))*math.min(1,t*25,(6-t)*25))
 end
 if raw then return d end
 return love.audio.newSource(d,'static')
end
return function(s,paused,export)
 if export then
  local mix=love.sound.newSoundData(22050*6,22050,16,1)
  for k,gain in ipairs({.43,.48,.62}) do
   local track=synth(k,true)
   for i=0,22050*6-1 do mix:setSample(i,mix:getSample(i)+gain*track:getSample(i)) end
  end
  local f=assert(io.open('blue.pcm','wb')) f:write(mix:getString()) f:close()
  return
 end
 if not love.audio then return end
 local volumes={s.weather==1 and .43 or .035,s.hasStove and s.fire*.64 or 0,.62}
 for k=1,3 do
  if not tracks[k] then
   tracks[k]=synth(k) tracks[k]:setLooping(true)
  end
  local a=tracks[k]
  a:setVolume(s.sound*volumes[k])
  if paused or s.sound==0 then a:pause() elseif not a:isPlaying() then a:play() end
 end
end
