"""Expand a locked candidate using typed journal references. No search scores."""
from collections import defaultdict
from .read234 import Reader,ref,cap,years
from .phrases236 import Voice

BACK={
    'hex':'cause','peril':'','cursed_land':'origin','fiend':'origin',
    'gate_open':'origin','vault_open':'origin vow','descent':'vow',
    'legend_origin':'origin','legend_lives':'origin','law_bell':'cause',
    'legend_stolen':'chain origin','legend_told':'','legend_rescue':'origin',
    'pact':'vow','pact_due':'cause','maim':'cause','restore':'cause',
    'form_change':'change','form_sign':'trigger','form_burn':'proof',
    'form_mercy':'change previous proof','form_still':'change',
    'organ_graft':'origin','organ_taken':'dead','organ_sale':'',
    'curse_pass':'cause','judgement':'result motive','wolf_answer':'cause',
    'attack':'motive risk','win':'contest support','turn':'contest','news':'report',
    'release':'cell result','kill':'blow','wound':'result','spare':'result',
    'capture':'','vow':'cause','risk':'','letter':'report',
    'epic_win':'vow origin previous result','epic_fail':'vow result',
    'epic_oath':'result risk vow','epic_call':'origin','sealed_inside':'vow previous',
    'hold_pass':'rescue vow','refugees':'risk vow','egg_hatch':'vow origin previous',
    'egg_found':'vow','harm_effect':'response','harm_trigger':'cause',
    'reject_aid':'identity evidence','recoil':'evidence','recognition':'evidence',
    'remembered_aid':'evidence identity','aid':'contest','jilted':'cause',
    'redirect':'cause','spellbound':'cause','reckoning':'result','rethink':'risk',
    'dispel':'cell','revive':'release curse'
}
BACK={k:set(v.split()) for k,v in BACK.items()}
# Only direct responses. A shared time or settlement never joins two lives.
RESPONSES={'cleanse','compensation','verdict','settle','form_change','pact_due','maim',
           'remembered_aid','revive','dispel','curse_pass','form_end','law_clang',
           'harm_choice','harm_effect','wolf_answer','epic_win','recognition','reject_aid'}
class Book(Voice,Reader):
    def __init__(self,w):
        super().__init__(w)
        self.after=defaultdict(list)
        self.persons=defaultdict(list)
        self.songs=defaultdict(list)
        for e in self.L[1:]:
            for x in e.refs:self.after[x].append(e)
            self.persons[e.a,e.kind].append(e)
            if e.kind.startswith('legend_'):self.songs[e.delta.get('fact')].append(e)

    def link(self,e,edge):
        return self.L[ref(e,edge)] if e else None

    def follow(self,e,kind,edge=None):
        return next((t for t in self.after[e.id] if t.kind==kind and
                    (not edge or t.refs[e.id]==edge)),None) if e else None

    def select(self,s):
        L=self.L
        self.hero=s['hero']
        self.r=r=L[s['root']]
        self.z=z=L[s['finish']]
        self.cast=set(s['names'])|{self.hero}
        self.focus={s[k] for k in ('root','finish','witness','turn')}
        facts=set(s['proof'])|set(s['used'])
        # A proof can contain an earlier, separate episode illustrating a
        # relationship. Expand only the connected part around the selected acts.
        chosen=set()
        queue=[]
        def add(e):
            if e and e.id not in chosen:
                chosen.add(e.id);queue.append(e)
        for n in sorted(self.focus):add(L[n])
        for n in sorted(facts):
            e=L[n]
            if e.kind in ('form_sign','form_change','organ_graft','legend_lives',
                          'form_burn','law_clang','spellbound','jilted','deny','marry',
                          'wolf_answer','harm_choice','harm_effect','remembered_aid',
                          'recoil','reject_aid','attack','curse_pass','peril','maim',
                          'pact_due','epic_call','refugees','hold_pass','legend_rescue',
                          'recognition','form_challenge','release','compensation','vow',
                          'egg_found','sealed_inside','epic_oath','form_still','kill'):
                add(e)
        for e in queue:
            for x,edge in e.refs.items():
                if edge not in BACK.get(e.kind,()):continue
                p=L[x]
                if p.kind=='vault_open' and e.kind=='gate_open' and p.a!=self.hero:continue
                if p.kind=='form_still' and p.b!=self.hero and p.a!=self.hero:continue
                if p.kind in ('form_sign','form_change','egg_found') and p.a!=self.hero:continue
                if p.kind=='vow' and p.a!=self.hero:continue
                if p.kind=='legend_told' and p.b!=r.a:continue
                if p.kind=='vow' and p.why not in ('hunt','save','epic','explore'):continue
                if p.kind=='vow' and p.a!=self.hero and p.why=='explore':continue
                if p.kind=='attack' and p.why=='ambush' and p.b!=self.hero and e.kind!='win':continue
                if p.kind=='harm_choice' and p.delta.get('source')!=r.id and p.why!='beast':continue
                add(p)
            if e==r or e.kind in ('maim','pact_due','form_sign','organ_graft','peril','judgement') or e.why=='borrow':
                for t in self.after[e.id]:
                    if t.kind not in RESPONSES:continue
                    if e.kind=='peril' and t.kind!='revive':continue
                    if t.kind=='form_end':continue
                    if t.id>z.id and t.kind=='cleanse' and any(f.kind=='settle' and f.id<t.id for loan in self.after[e.id] if loan.why=='borrow' for f in self.after[loan.id]):continue
                    if t.kind=='harm_choice' and t.why not in ('gift','borrow','consent','follow','buy','miss_work','silent','rest','helper','retrain','beast','stay','restrained'):continue
                    if t.kind=='harm_effect' and t.why not in ('ask','reprieve'):continue
                    if t.kind in ('harm_choice','harm_effect') and t.delta.get('source')!=e.id:continue
                    if t.kind in ('remembered_aid','recognition','maim') and t.id>z.id:continue
                    if t.kind=='epic_win' and t.a!=self.hero:continue
                    if t.kind=='dispel' and t.b!=self.hero:continue
                    if t.kind=='revive' and t.a!=self.hero:continue
                    if t.kind=='wolf_answer' and e!=r:continue
                    if t.kind=='curse_pass' and t.id>z.id:continue
                    add(t)
            if e.kind=='form_change' and e.a==self.hero:
                for t in self.after[e.delta['sign']]:
                    if e.id<t.id<=z.id and t.kind in ('form_challenge','form_still','form_take') and ({t.a,t.b}&self.cast)-{self.hero}:add(t)
            if e.kind=='vow' and e.a==self.hero:
                for t in self.after[e.id]:
                    if t.kind in ('attack','reckoning','egg_feed','epic_pay','epic_step','hero_quirk','epic_oath') and t.a==e.a:
                        add(t)
            if e.kind=='attack' and e.a==self.hero:
                win=self.follow(e,'win','contest')
                if win and e.why in ('hunt','save','avenge'):
                    add(win)
                    for t in self.after[win.id]:
                        if t.kind in ('kill','spare','form_life','release','wound'):add(t)
            if e.kind=='harm_choice' and e.b:
                bond=self.spouses.get(frozenset((e.a,e.b)))
                if bond and bond<e.id and e.why in ('consent','beast'):add(L[bond])
            if e.kind=='peril' and e.why=='stone' and e.b==self.hero:
                for p in self.persons[e.a,'peril']:
                    if p.why==e.why and p.b==e.b and p.id<=z.id:add(p)
            if e.kind=='legend_origin' and e==r:
                for t in self.songs[e.delta['fact']]:
                    if t.kind in ('legend_lives','legend_rescue') and t.a==e.a and t.id<=z.id:add(t)
            if e.kind=='gate_open' and e.a==self.hero:
                for t in self.after[e.id]:
                    if t.kind=='fiend' and t.id<=z.id:add(t)
            if e.kind=='egg_hatch':
                for t in self.after[e.id]:
                    if t.kind in ('magic_work','magic_forge') and t.id<=z.id and any(
                        x.get('source')==e.id and x.get('kind')=='dragon' for x in t.delta.get('team',())):add(t)
            if e.kind=='refugees':
                for j in e.affected:
                    for arr in self.persons[j,'arrive']:
                        if e.id<arr.id<z.id and arr.delta.get('dest')==e.delta['place']:
                            trip=L[arr.delta['journey']]
                            if trip.why=='return' and trip.id<e.id and ref(e,'previous') in trip.refs:
                                add(trip);add(arr)
                            break
            if e.kind=='harm_choice' and e.why=='follow':
                # An animal can meet the person again in an actual recorded
                # action. Require the same animal and the same burden in combat.
                for win in self.after[r.id]:
                    if win.kind!='win' or win.b!=e.b or not e.id<win.id<=z.id:continue
                    aid=next((L[x] for x,tag in win.refs.items() if tag=='support' and L[x].a==e.a),None)
                    if aid:
                        add(win);add(aid);add(self.follow(win,'kill','blow'))
                        add(self.link(aid,'bond'))
            if e.kind=='cleanse' and e.id>z.id and e.a==self.hero:
                # Returning to a lost occupation is evidence of recovery,
                # not a new conflict or a conjecture about the character's aims.
                if any(t.kind=='harm_choice' and t.why=='silent' for t in self.after[r.id]):
                    add(next((t for t in self.persons[e.a,'legend_told'] if t.id>e.id and t.delta.get('bard')),None))
        self.events=[L[x] for x in sorted(chosen)]

    def read(self,s):
        self.named=set()
        self.used=set()
        self.select(s)
        self.cards=[]
        self.groups=defaultdict(list)
        for e in self.events:self.groups[e.kind,e.why].append(e)
        for e in self.events:
            self.current=e
            self.used=set()
            self.describe(e)
        # Each fact has one home. If different views of it collide, prefer
        # the more specific one, preserving the initiating and closing facts.
        kept=[];claimed=set()
        for c in sorted(self.cards,key=lambda x:(-x['weight'],x['id'])):
            if c['id'] in claimed:continue
            claimed.add(c['id']);kept.append(c)
            if len(kept)==12:break
        kept.sort(key=lambda c:c['id'])
        last=None
        for c in kept:
            gap=(c['day']-last)//360 if last is not None else 0
            if gap>=1:c['gap']='Год спустя' if gap==1 else years(gap)+' спустя'
            last=c['day']
            del c['weight']
        return kept

    def card(self,text,*extra,weight=6,at=None):
        e=at or self.current
        self.use(*extra)
        ids=sorted(j for j in self.used|{e.id} if j<=e.id)
        if self.focus.intersection(ids):weight+=20
        self.cards.append(dict(id=e.id,day=e.day,events=ids,text=cap(text.strip().rstrip('.'))+'.',weight=weight))

