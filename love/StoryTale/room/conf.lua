function love.conf(t)
 t.window.icon="icon.png"
 t.identity="StoryTale06"
 t.window.title="StoryTale     •     0.7.7f"
 t.window.width=1280 t.window.height=720 t.window.resizable=true
 t.window.minwidth=800 t.window.minheight=450
 t.modules.physics=false
 -- Keep love.sound for offline PCM export without opening an audio device.
 local silent={verify=true,hudtest=true,test=true,film=true,bench=true}
 if silent[arg[#arg]] then t.modules.audio=false end
 if arg[#arg]=='bench' then
  t.window=false
  for _,k in ipairs({'window','graphics','audio','sound','mouse','keyboard','joystick','touch','video'}) do t.modules[k]=false end
 end
end

