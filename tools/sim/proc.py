import json,os
from PIL import Image
O='out/art/'; os.makedirs(O+'sc-drama',exist_ok=True)
def fit(src,W,H):
    im=Image.open(src).convert('RGB'); w,h=im.size
    if w/h>W/H: nw=int(h*W/H); im=im.crop(((w-nw)//2,0,(w-nw)//2+nw,h))
    else: nh=int(w*H/W); im=im.crop((0,(h-nh)//2,w,(h-nh)//2+nh))
    return im.resize((W,H),Image.LANCZOS)
for g in ['fantasy','detective','drama']: fit(f'raw/setup-{g}.png',1600,1200).save(O+f'setup-{g}.jpg',quality=84)
bgs=['1-oscar','1-nora','1-glenn','2-1','2-2','2-debt','2-fired','2-illness','2-eviction','2-rumors','2-bottle','3-self','3-time','3-past']
for b in bgs: fit(f'raw/bg-{b}.png',960,540).save(O+f'bg-drama-{b}.jpg',quality=90)
for k in ['oscar','nora','glenn','self','time','past']: fit(f'raw/pt-{k}.png',480,600).save(O+f'pt-{k}.jpg',quality=86)
for k in ['wife','husband','son','daughter','mother','father','friend','sister','exwife','exhusband']: fit(f'raw/pt-c-{k}.png',480,600).save(O+f'cp-dr-{k}.jpg',quality=86)
for k in "village dawn camp oath thread book storm shadow throne speech betray gates fire duel sword army".split(): fit(f'raw/sc-{k}.png',480,268).save(O+f'sc-drama/{k}.jpg',quality=84)
m=json.load(open('/tmp/claude-0/-home-user/2a9e3824-9574-51b8-a341-eb048de14b58/scratchpad/artifact-files/323a0a9f-0eda-4501-a462-b882314e3947/art/manifest.json'))
m['sprites'].update(json.load(open('man_sprites.json')))
B='art/bg-drama-'
m['bg']['drama']=[[B+'1-oscar.jpg'],[B+'2-1.jpg',B+'2-2.jpg'],[B+'3-time.jpg']]
m['bg'].update({'drama@nora':[[B+'1-nora.jpg']],'drama@glenn':[[B+'1-glenn.jpg']]})
for c in ['debt','fired','illness','eviction','rumors','bottle']: m['bg']['drama@c-'+c]=[[B+'2-'+c+'.jpg']]
for b in ['self','time','past']: m['bg']['drama@final-'+b]=[[B+'3-'+b+'.jpg']]
json.dump(m,open(O+'manifest.json','w'),ensure_ascii=False)
print(len(os.listdir(O)), sum(os.path.getsize(O+f) for f in os.listdir(O) if os.path.isfile(O+f))//1024,'KB')
