import numpy as np, subprocess, json, os
from PIL import Image
R='/mnt/project-files/art/detective/'; O='work/art/'
os.makedirs(O+'sc-detective',exist_ok=True)
def bands(prof, thr, n):
    on = prof > thr; segs=[]; i=0
    while i < len(on):
        if on[i]:
            j=i
            while j < len(on) and on[j]: j+=1
            if j-i > len(on)*0.05: segs.append((i,j))
            i=j
        else: i+=1
    assert len(segs)==n, (len(segs), segs)
    return segs
def grid(path, cols, rows):
    im = Image.open(path).convert('RGB'); a = np.asarray(im).astype(float).mean(2)
    cx = bands(a.mean(0), a.mean(0).min()+12, cols); ry = bands(a.mean(1), a.mean(1).min()+12, rows)
    return im, [(x0,y0,x1,y1) for (y0,y1) in ry for (x0,x1) in cx]
def fit(im, box, W, H, inset=0.015):
    x0,y0,x1,y1 = box; w,h = x1-x0, y1-y0; x0+=int(w*inset); x1-=int(w*inset); y0+=int(h*inset); y1-=int(h*inset); w,h=x1-x0,y1-y0
    if w/h > W/H: nw=int(h*W/H); x0+=(w-nw)//2; x1=x0+nw
    else: nh=int(w*H/W); y0+=(h-nh)//2; y1=y0+nh
    return im.crop((x0,y0,x1,y1)).resize((W,H), Image.LANCZOS)
im,b = grid(R+'sheets/pt-detective.png',3,2)
for n,bx in zip(['inspector','reporter','coroner','widow','banker','professor'],b): fit(im,bx,480,600).save(O+f'pt-{n}.jpg',quality=86)
im,b = grid(R+'sheets/cp-detective.png',3,2)
for n,bx in zip(['rookie','informant','dog','cabbie','singer','newsboy'],b): fit(im,bx,480,600).save(O+f'cp-{n}.jpg',quality=86)
SC=["village","fire","oath","shadow","army","book","sword","camp","gates","betray","speech","duel","storm","thread","dawn","throne"]
for k in (1,2):
    im,b = grid(R+f'sheets/sc-detective-{k}.png',4,2)
    for n,bx in zip(SC[(k-1)*8:k*8],b): fit(im,bx,480,268).save(O+f'sc-detective/{n}.jpg',quality=84)
for f in sorted(os.listdir(R+'bg')):
    Image.open(R+'bg/'+f).convert('RGB').resize((960,540),Image.LANCZOS).save(O+f)
HT={'inspector':188,'reporter':184,'coroner':188,'widow':200,'banker':200,'professor':196,'rookie':184,'informant':176,'dog':110,'cabbie':184,'singer':186,'newsboy':150,'min-guard':204,'min-mob':190,'min-lt':200}
m=json.load(open(O+'manifest.json'))
for n,h in HT.items():
    out = O+('d-'+n if n.startswith('min') else 'd-'+n)+'.png'
    r = subprocess.run(['python3','cutgrid2.py',R+'sprites/'+n+'.png',out,str(h)],capture_output=True,text=True); print(n, r.stdout.strip().replace('\n',' | '), r.stderr[-300:])
    br = int(236 - h*0.5)
    key = ('detective-'+n[4:]) if n.startswith('min-') else (('comp-detective-'+n) if n in ('rookie','informant','dog','cabbie','singer','newsboy') else 'detective-'+n)
    m['sprites'][key] = {"src":"art/"+os.path.basename(out),"fw":400,"fh":240,"ax":200,"ay":236,"idle":[0],"breath":br,"atk":1,"hurt":2,"dead":3}
B='art/bg-detective-'
m['bg']['detective'] = [[B+'1-precinct.png'],[B+'2-1.png',B+'2-2.png'],[B+'3-1.png']]
m['bg'].update({'detective@reporter':[[B+'1-newsroom.png']],'detective@coroner':[[B+'1-morgue.png']],'detective@guard':[[B+'2-club.png']],'detective@mob':[[B+'2-docks.png']],'detective@lt':[[B+'2-garage.png']],'detective@tavern':[[B+'2-bar.png']],'detective@lair-widow':[[B+'2-lair-widow.png']],'detective@lair-banker':[[B+'2-lair-banker.png']],'detective@lair-professor':[[B+'2-lair-professor.png']]})
json.dump(m,open(O+'manifest.json','w'),ensure_ascii=False)
