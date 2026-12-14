local M={}
local mon={'января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'}
local function smooth(x)
 x=math.max(0,math.min(1,x))
 return x*x*(3-2*x)
end
function M.at(days)
 local year=1930+math.floor(days/364)
 local n=days%364
 local leap=year%4==0 and (year%100~=0 or year%400==0)
 local lengths={31,leap and 29 or 28,31,30,31,30,31,31,30,31,30,31}
 local m=1
 while n>=lengths[m] do n=n-lengths[m] m=m+1 end
 local f=m-1+n/lengths[m]
 local idx=math.floor((f+1)/3)%4+1
 local mix=smooth(((f+1)%3-2.35)/1.3)
 local prev=smooth((.65-(f+1)%3)/1.3)
 local w={0,0,0,0}
 w[idx]=1-mix-prev w[idx%4+1]=mix w[(idx+2)%4+1]=prev
 local rain=math.sin(days*.14)+.65*math.cos(days*.33)
 local weather=w[1]>.5 and 2 or rain>(.48+w[3]*.89-w[4]*.75) and 1 or 3
 return {name=math.floor(n+1)..' '..mon[m]..' '..year,weights=w,index=idx,weather=weather,month=m}
end
return M
