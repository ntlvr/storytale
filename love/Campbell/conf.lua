-- Отдельный запуск и скрытые режимы проверки. В основном приложении
-- окно и цикл принадлежат StoryTale, а не этому экрану.
function love.conf(t)
 local mode=arg[#arg]
 t.version='11.5'
 t.identity='Campbell02'
 t.window.title='Кэмпбелл 0.2   •   Стол писателя'
 t.window.width=1920 t.window.height=1080 t.window.resizable=true
 t.window.minwidth=800 t.window.minheight=450 t.window.msaa=0
 t.modules.audio=false t.modules.physics=false t.modules.joystick=false
 local review={atlas=true,towns=true,nature=true,terrain=true,quick=true,play=true,film=true,study=true}
 if not review[mode] then
  t.window.fullscreen=true t.window.fullscreentype='desktop'
 else
  t.window.vsync=0
  if mode=='nature' or mode=='towns' or mode=='film' then
   t.window.width=1600 t.window.height=900
  end
 end
end
