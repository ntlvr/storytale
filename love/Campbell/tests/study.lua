-- Снимок самого окна. Этюд не зависит от теста и не читает файлы комнаты.
return function(s,scene)
 local count=0
 return {
  update=function()
   count=count+1
   scene.update(s,1/30)
   if count==36 then love.event.quit() end
  end,
  draw=function()
   if count==30 then
    love.graphics.captureScreenshot(function(image)
     assert(image:getWidth()==1920 and image:getHeight()==1080)
     local f=assert(io.open('grove-37.png','wb'))
     f:write(image:encode('png'):getString()) f:close()
    end)
   end
  end
 }
end
