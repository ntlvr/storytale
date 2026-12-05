import sys
src,dst=sys.argv[1],sys.argv[2]
h=open(src,encoding='utf-8').read()
def rep(a,b,n=1):
    global h; c=h.count(a); assert c==n,(c,a[:80]); h=h.replace(a,b)
rep('const src = (ui.genre === "fantasy" || ui.genre === "detective") && PT_IMG[id];','const src = (ui.genre === "fantasy" || ui.genre === "detective" || ui.genre === "drama") && PT_IMG[id];')
rep('(ui.genre === "detective" || ui.genre === "drama")) ? "art/sc-detective/" : "art/sc/"','(ui.genre === "detective" || ui.genre === "drama")) ? (ui.genre === "drama" ? "art/sc-drama/" : "art/sc-detective/") : "art/sc/"')
rep('|singer|newsboy|detective-lt/.test(kind)','|singer|newsboy|detective-lt|drama-/.test(kind)')
js=open('ui_r2.js',encoding='utf-8').read()
i=h.rfind('</script>'); h=h[:i]+js+'\n'+h[i:]
open(dst,'w',encoding='utf-8').write(h)
print('ok',len(h))
