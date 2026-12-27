-- Потоки случайных чисел из одного зерна. Вызов random возвращает функцию выбора числа от 1 до max включительно.
local M={}
-- Park–Miller: произведение меньше 2^53, точно представимо в LuaJIT.
-- У географии, поведения и ударов независимые последовательности.
function M.random(seed,stream)
 local n=((seed%2147483646)+(stream or 0)*982451653)%2147483646+1
 local function nextInt(max)
  n=n*48271%2147483647
  return math.floor(n/2147483647*max)+1
 end
 nextInt(1) nextInt(1)
 return nextInt
end

return M
