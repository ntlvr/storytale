import subprocess,json,os,sys
sys.path.insert(0,'.')
HT={'oscar':196,'nora':182,'glenn':186,'self-oscar':196,'self-nora':182,'self-glenn':186,'time':214,'past':200,
'debt':200,'fired':196,'illness':196,'eviction':204,'rumors':196,'bottle':190,
'comp-wife':180,'comp-husband':188,'comp-son':178,'comp-daughter':166,'comp-mother':168,'comp-father':180,'comp-friend':182,'comp-sister':178,'comp-exwife':182,'comp-exhusband':188}
man={}
for n,h in HT.items():
    subprocess.run(['python3','flat.py','raw/'+n+'.png','flat/'+n+'.png'],check=True)
    out='out/art/dr-'+n+'.png'
    r=subprocess.run(['python3','/mnt/project-files/prototypes/sim/cutgrid2.py','flat/'+n+'.png',out,str(h)],capture_output=True,text=True)
    print(n,r.stdout.strip().replace('\n',' | '),r.stderr[-300:])
    key=('comp-drama-'+n[5:]) if n.startswith('comp-') else ('drama-self-'+n[5:] if n.startswith('self-') else 'drama-'+n)
    man[key]={"src":"art/dr-"+n+".png","fw":400,"fh":240,"ax":200,"ay":236,"idle":[0],"breath":int(236-h*0.5),"atk":1,"hurt":2,"dead":3}
json.dump(man,open('man_sprites.json','w'),indent=0)
