"""E3 terminal lab. The DLL runs the same pure Lua modules as the game."""
import argparse
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
GENRES=['Фэнтези','Детектив','Семейная комедия','Выживание','Комедия + выживание']
# Версия движка для запусков: '1' — E3.1 (по умолчанию), '0' — замороженная E3.0 (--control).
VER="'1'"

sys.stdout.reconfigure(encoding='utf-8')

class Lua:
    def __init__(self):
        os.chdir(ROOT)
        # Windows: lua51.dll из LÖVE рядом со стендом (build_e3.py кладёт её туда).
        # Linux/macOS (облачная сессия): системный LuaJIT, путь можно задать E3_LUAJIT,
        # например после «apt install libluajit-5.1-2». Lua-модули те же, что в игре.
        dll=ROOT/'lua51.dll'
        if os.name!='nt':
            import ctypes.util
            dll=os.environ.get('E3_LUAJIT') or ctypes.util.find_library('luajit-5.1') or 'libluajit-5.1.so.2'
        self.lib=ct.CDLL(str(dll))
        ptr,num,string=ct.c_void_p,ct.c_int,ct.c_char_p
        def bind(name,result,*args):
            f=getattr(self.lib,name)
            f.argtypes=list(args)
            f.restype=result
            return f
        self.L=bind('luaL_newstate',ptr)()
        if not self.L:
            raise MemoryError
        bind('luaL_openlibs',None,ptr)(self.L)
        self.load=bind('luaL_loadstring',num,ptr,string)
        self.call=bind('lua_pcall',num,ptr,num,num,num)
        self.top=bind('lua_settop',None,ptr,num)
        self.text=bind('lua_tolstring',string,ptr,num,ptr)
        self.close=bind('lua_close',None,ptr)
        self.eval("package.path='./?.lua'; require 'lab'; return 'OK'")

    def eval(self,source):
        self.top(self.L,0)
        status=self.load(self.L,source.encode()) or self.call(self.L,0,1,0)
        raw=self.text(self.L,-1,None)
        if status:
            raise RuntimeError(raw.decode(errors='replace'))
        return raw

def decode(raw):
    # E3 save lengths are UTF-8 byte lengths. Never execute a saved story.
    i=5
    def get():
        nonlocal i
        t=raw[i:i+1]
        i+=1
        if t==b'{':
            obj={}
            while raw[i]!=125:
                key=get()
                obj[key]=get()
            i+=1
            if all(isinstance(k,int) for k in obj):
                return [obj.get(k) for k in range(1,max(obj,default=0)+1)]
            return obj
        if t in (b'T',b'F'):
            return t==b'T'
        if t==b'=':
            end=raw.index(b';',i)
            value=raw[i:end]
            i=end+1
            try:
                return int(value)
            except ValueError:
                return float(value)
        end=raw.index(b':',i)
        size=int(raw[i-1:end])
        i=end+1+size
        return raw[end+1:i].decode()
    v=get()
    assert i==len(raw)
    return v

def prompt(label,default,lo,hi):
    while True:
        value=input(f'{label} [{default}] > ').strip() or str(default)
        if value.isdecimal() and lo<=int(value)<=hi:
            return int(value)
        print(f'Введи число от {lo} до {hi}.')

def report(v):
    lines=[v['title'],'',v['intro']]
    for act,paragraph in enumerate(v['syn'],1):
        lines.extend(['',f'АКТ {act}',paragraph,''])
        for i,c in enumerate(v['cards'],1):
            if c['act']!=act:
                continue
            n=v['nodes'][c['event']-1]
            flag='вода' if c['water'] else 'нить'
            if c.get('coin'):
                flag+=' / рояль'
            if n.get('mistaken'):
                flag+=' / устаревшее знание'
            if n.get('why'):
                flag+=' / '+n['why']
            lines.append(f"{i:02}  {c['name']}   [{flag} · тир {c['tier']} · {c['value']} очк.]")
            lines.append('    '+c['txt'])
            reasons=[f"№{l['from']} ({l['facts']})" for l in v['links'] if l['to']==i]
            if reasons:
                lines.append('    ← '+', '.join(reasons))
            for a in c['alts']:
                lines.append('    · Не выбрано — '+a['name'])
    sc=v['score']
    lines.extend(['',f"{v['ending'].upper()}   Сюжет {sc['total']:.1f}/100   Сцен {len(v['cards'])}   Вода {sc['water']}   Узлов {len(v['nodes'])}"])
    if v.get('warnings'):
        lines+=v['warnings']
    return '\n'.join(lines)

def compare(lua,prefix,form,choices,other):
    if any(len(line)!=3 or not set(line)<=set('123') for line in (choices,other)):
        raise SystemExit('Для сравнения задай два набора по три цифры.')
    books=[]
    for path in (choices,other):
        try:
            story=decode(lua.eval(f"return run({prefix},'{path}','{form}',{VER})"))
        except RuntimeError as exc:
            if 'invalid E3 choice' in str(exc):
                raise SystemExit('В этой развилке нет третьей карты. Попробуй 1 или 2.')
            raise
        books.append(story)
    left,right=books
    rows=['Две версии книги «'+left['title']+'»', 'Паспорт '+prefix,'']
    for act in range(1,4):
        rows.append('АКТ '+str(act))
        for path,v in zip((choices,other),books):
            rows.append(path+'   '+v['picks'][act-1]['name']+'   →   '+v['syn'][act-1])
        rows.append('')
    for path,v in zip((choices,other),books):
        score=v['score']
        rows.append(f"{path}   {v['ending']}   ·   {len(v['cards'])} сцен   ·   вода {score['water']}   ·   оценка {score['total']:.1f}")
        rows.append('На нити    '+', '.join(c['name'] for c in v['cards'] if c['chain']))
        rows.append('Вне нити    '+(', '.join(c['name'] for c in v['cards'] if c['water']) or 'нет'))
    text='\n'.join(rows)
    print(text)
    out=ROOT/'stories'/('compare-'+prefix.replace(',','-')+'-'+form+'-'+choices+'-'+other+'.txt')
    out.parent.mkdir(exist_ok=True)
    out.write_text(text,encoding='utf8')
    print(out)

def demo(lua):
    # Search only in the explicit lab demo. Gameplay never rolls rejected options.
    for seed in range(1,101):
        prefix=f'5,{seed},55,55,55,55,55'
        v=decode(lua.eval(f"return run({prefix},'11','open',{VER})"))
        if v['world'].get('route'):
            continue
        route=next((o['index']+1 for o in v['options'] if o['action']=='platform'),None)
        other=next((o['index']+1 for o in v['options'] if o['action'] in ('car','ride','check')),None)
        if route and other:
            return compare(lua,prefix,'open','11'+str(route),'11'+str(other))
    raise RuntimeError('Нет пары для сравнения')

def save_text(text,name):
    # Печать и сохранение отчёта стенда в stories/<name>.txt.
    print(text)
    out=ROOT/'stories'/(name+'.txt')
    out.parent.mkdir(exist_ok=True)
    out.write_text(text,encoding='utf8')
    print(out)

def check_baseline(lua):
    # Постоянный эталон: хэши итоговых снимков для матрицы паспортов (lab.lua baseline).
    # E3.0 заморожена и обязана совпадать всегда; E3.1 меняется только через --rebase.
    path=ROOT/'baseline.txt'
    if not path.exists():
        raise SystemExit('Нет baseline.txt: создай эталон командой --rebase')
    want=path.read_text(encoding='utf8').split()
    got=lua.eval('return baseline()').decode().split()
    if want!=got:
        w=path.read_text(encoding='utf8').splitlines()
        g=lua.eval('return baseline()').decode().splitlines()
        diff=[f'{a}  →  {b}' for a,b in zip(w,g) if a!=b]
        raise SystemExit('Эталон расходится ('+str(len(diff))+' строк):\n'+'\n'.join(diff[:12]))
    print(f'Baseline OK {len(got)//3} runs (E3.0 + E3.1)')

def main(lua):
    p=argparse.ArgumentParser()
    p.add_argument('--demo',action='store_true')
    p.add_argument('--compare')
    p.add_argument('--test',action='store_true')
    p.add_argument('--genre',type=int,choices=range(1,6))
    p.add_argument('--seed',type=int,choices=None)
    p.add_argument('--skills',help='one level or five comma-separated levels')
    p.add_argument('--choices',default='')
    p.add_argument('--short',action='store_true')
    p.add_argument('--interactive',action='store_true')
    p.add_argument('--control',action='store_true',help='замороженная E3.0 вместо E3.1')
    p.add_argument('--audit',action='store_true',help='все комбинации выборов одного паспорта')
    p.add_argument('--audit-all',type=int,nargs='?',const=30,help='сводка аудита по N паспортам на клетку')
    p.add_argument('--stats',type=int,nargs='?',const=300,help='статистика по N историй на клетку')
    p.add_argument('--depth',type=int,nargs='?',const=300,help='Сюжет и Персонажи по ступеням: N историй на клетку')
    p.add_argument('--worlds',default='1,2,3,4,5',help='миры для --depth через запятую')
    p.add_argument('--rebase',action='store_true',help='переписать эталон baseline.txt')
    args=p.parse_args()
    global VER
    if args.control:
        VER="'0'"
    if args.demo:
        return demo(lua)
    if args.test:
        print(lua.eval('return verify()').decode())
        check_baseline(lua)
        return
    if args.rebase:
        (ROOT/'baseline.txt').write_text(lua.eval('return baseline()').decode()+'\n',encoding='utf8')
        print('Эталон записан в',ROOT/'baseline.txt','— перенеси его в StoryTale/tools/e3/baseline.txt')
        return
    if args.depth:
        return save_text(lua.eval(f"return depthStats({args.depth},'{args.worlds}')").decode(),f"depth-{args.depth}")
    if args.stats:
        return save_text(lua.eval(f'return stats({VER},{args.stats})').decode(),f"stats-E3.{VER[1]}-{args.stats}")
    if args.audit_all:
        return save_text(lua.eval(f'return auditAll({VER},{args.audit_all})').decode(),f"audit-all-E3.{VER[1]}-{args.audit_all}")
    manual=args.interactive or len(sys.argv)==1
    print('\n  ЧЕРНИЛА   /   Мастерская E3\n')
    if manual:
        print('\n'.join(f'{i}  {name}' for i,name in enumerate(GENRES,1)))
    genre=args.genre or (prompt('Мир',5,1,5) if manual else 5)
    seed=args.seed if args.seed is not None else (prompt('Номер истории',973,1,2000000000) if manual else 973)
    skills=args.skills or (str(prompt('Навыки автора',55,0,100)) if manual else '55')
    skills=[int(k) for k in skills.split(',')]
    if len(skills)==1:
        skills*=5
    if len(skills)!=5 or not all(0<=k<=100 for k in skills) or not 1<=seed<=2000000000:
        p.error('Навыки 0–100, номер 1–2000000000')
    if len(args.choices)>3 or any(k not in '123' for k in args.choices):
        p.error('Выборы задаются цифрами 1–3')
    choices=''
    form='short' if args.short else 'open'
    prefix=','.join(map(str,[genre,seed,*skills]))
    if args.compare:
        return compare(lua,prefix,form,args.choices or '111',args.compare)
    if args.audit:
        return save_text(lua.eval(f"return audit({prefix},'{form}',{VER})").decode(),'audit-'+prefix.replace(',','-')+'-'+form+f'-E3.{VER[1]}')
    for act in range(4):
        raw=lua.eval(f"return select_card({choices[-1]})" if act else f"return begin({prefix},'{form}',{VER})")
        v=decode(raw)
        if act==3:
            break
        if manual:
            if act:
                for c in v['cards']:
                    if c['act']==act:
                        print('  • '+c['txt'])
            else:
                print('\n'+v['intro'])
            print(f'\nАкт {act+1} · выбор')
            for j,o in enumerate(v['options'],1):
                print(f"  {j}. {o['name']}  ·  {o['profile']}  ·  тир {o['tier']}\n     {o['label']}")
        pick=int(args.choices[act]) if act<len(args.choices) else (prompt('Карта',1,1,len(v['options'])) if manual else 1)
        if pick>len(v['options']):
            p.error(f'В акте {act+1} доступно {len(v["options"])} вариантов')
        choices+=str(pick)
    base=ROOT/'stories'/f"{genre}-{seed}-{'-'.join(map(str,skills))}-{form}-{choices}-{hashlib.sha256(raw).hexdigest()[:10]}"
    base.parent.mkdir(exist_ok=True)
    text=report(v)
    print('\n'+text)
    base.with_suffix('.txt').write_text(text,encoding='utf8')
    base.with_suffix('.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    base.with_suffix('.e3').write_bytes(raw)
    print('\nФайлы истории →',base.parent)
    print(f"Повтор → python e3.py --genre {genre} --seed {seed} --skills {','.join(map(str,skills))} --choices {choices}"+(' --short' if args.short else ''))

if __name__=='__main__':
    runtime=Lua()
    try:
        main(runtime)
    except (EOFError,KeyboardInterrupt):
        print('Завершено.')
    finally:
        runtime.close(runtime.L)
