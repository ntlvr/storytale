-- Отдельный поток на смену зерна. Только CPU, никакого доступа к окну.
-- Пересылаем объекты LÖVE с общим владением. В канал не попадает сам
-- граф с циклическими ссылками, он дёшево собирается повторно по зерну.
local seed,queue=...
require 'love.image'
require 'love.data'
local function build()
 local b=require('landscape.world').make(seed)
 local z=require('landscape.relief').build(b)
 local img,mask=require('landscape.paint').layer(z)
 return {buffer=z.buffer,visible=z.visible,pixels=img,mask=mask,seed=seed}
end
local ok,data=pcall(build)
if ok then queue:push(data) else queue:push({error=tostring(data)}) end
