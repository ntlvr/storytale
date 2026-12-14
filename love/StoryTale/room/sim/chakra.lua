-- Windows JSRT. Only the packaged E2 script is loaded. Save text is never code.
jit.off(true,true)
local ffi=require 'ffi'
ffi.cdef[[
int __stdcall JsDisposeRuntime(void*);
int __stdcall JsRelease(void*,unsigned*);
int __stdcall JsAddRef(void*,unsigned*);
int __stdcall JsCreateRuntime(unsigned,void*,void**);
int __stdcall JsCreateContext(void*,void**);
int __stdcall JsSetCurrentContext(void*);
int __stdcall JsRunScript(const wchar_t*,uintptr_t,const wchar_t*,void**);
int __stdcall JsGetAndClearException(void**);
int __stdcall JsConvertValueToString(void*,void**);
int __stdcall JsStringToPointer(void*,const wchar_t**,size_t*);
int __stdcall MultiByteToWideChar(unsigned long,unsigned long,const char*,int,wchar_t*,int);
int __stdcall WideCharToMultiByte(unsigned long,unsigned long,const wchar_t*,int,char*,int,const char*,int*);
]]
local js=ffi.load('Chakra')
local function wide(s)
 local w=ffi.new('wchar_t[?]',#s+1)
 assert(ffi.C.MultiByteToWideChar(65001,8,s,#s,w,#s)>0)
 return w
end
local function str(v)
 local p,n=ffi.new('const wchar_t*[1]'),ffi.new('size_t[1]')

 assert(js.JsStringToPointer(v[0],p,n)==0)
 local len=tonumber(n[0])
 local b=ffi.new('char[?]',len*4+1)
 local s=ffi.string(b,ffi.C.WideCharToMultiByte(65001,0,p[0],len,b,len*4,nil,nil))

 return s
end
local ctx,runtime=ffi.new('void*[1]'),ffi.new('void*[1]')
assert(js.JsCreateRuntime(9,nil,runtime)==0,'Chakra runtime')
assert(js.JsCreateContext(runtime[0],ctx)==0,'Chakra context')
assert(js.JsAddRef(ctx[0],nil)==0)
package.loaded['sim.closeE2']=function()
 js.JsSetCurrentContext(nil)
 js.JsRelease(ctx[0],nil)
 js.JsDisposeRuntime(runtime[0])
end
local serial=0

local url=wide("e2.js")
local function execute(source)
 serial=serial+1
 assert(js.JsSetCurrentContext(ctx[0])==0)
 local v=ffi.new('void*[1]')
 local buffer=wide(source)
 local code=js.JsRunScript(buffer,serial,url,v)
 if code~=0 then
  local message=js.JsGetAndClearException(v)==0 and js.JsConvertValueToString(v[0],v)==0 and str(v) or ''
  js.JsSetCurrentContext(nil)
  error('E2 '..code..' '..message)
 end
 local s=str(v)
 js.JsSetCurrentContext(nil)
 return s
end
execute(assert(love.filesystem.read('e2.txt'))..'\n"ready"')
return function(args)
 local numbers={}
 for i,x in ipairs(args) do
  assert(type(x)=='number' and math.abs(x)<1e12)
  numbers[i]=string.format('%.17g',x)
 end
 return execute('var snapshot=story('..table.concat(numbers,',')..'); snapshot.charCodeAt(snapshot.length-1);snapshot')
end
