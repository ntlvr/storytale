"""Secondary index for change over time. Journal-only, no generation hooks."""
from collections import defaultdict
from .wonder_data233 import POWERS

# Index effects by the actual event that enabled them, including the other
# end of a vow or a saved life. Do not follow shared location or chronology.
DIRECT={'cause','burden','rescue','result','affliction','origin','vow','need',
        'decision','blow','work','motive','trigger','support','consequence'}
ENDS={'epic_win','epic_fail','organ_heal','harm_choice','harm_effect','redirect',
      'restore','release','settle','cleanse','free','beast_return','magic_rescue'}
MOVES={'harm_choice','vow','epic_oath','harm_choice','organ_brew','organ_graft','redirect',
       'pact','borrow','magic_work','magic_rescue','release','settle','restore'}
MAGIC=set(POWERS)|{'vault_open','egg_found','epic_oath'}

class Archive:
    def __init__(self,w):
        self.log=w.log
        self.effects=defaultdict(list)
        self.attempts=defaultdict(list)
        self.losses=defaultdict(list)
        self.songs=defaultdict(list)
        self.saves=defaultdict(list)
        for e in w.log[1:]:
            if e.kind in ('epic_win','epic_fail'):
                self.attempts[e.a,e.delta['feat']].append(e)
            if e.kind in ('maim','hex'):
                self.losses[e.a].append(e)
            if e.kind=='legend_rescue':
                self.songs[e.a,e.delta['fact']].append(e)
            if e.kind=='relic_will':
                self.saves[e.delta['relic_id']].append(e)
            for parent,edge in e.refs.items():
                if edge in DIRECT and 0<parent<e.id:
                    self.effects[parent].append(e)

    def extra(self):
        # Backtrack from an effect. A separate material choice must be
        # attributable to this actor, with a named source in the proof.
        for end in self.log[1:]:
            if end.kind not in ENDS or not end.a:
                continue
            if end.kind in ('harm_choice','harm_effect') and end.why not in (
                    'reprieve','consent','follow','miss_work','wood','retrain'):
                continue
            found={end.id:end}
            front=[end]
            for _ in range(4):
                linked=[self.log[i] for e in front for i,v in e.refs.items()
                        if v in DIRECT and i not in found and 0<i<e.id]
                found.update((e.id,e) for e in linked)
                front=linked
            acts=[e for e in found.values() if e.kind in MOVES and e.a==end.a and e.id<end.id]
            if not acts:continue
            sources=[e for e in found.values() if e.kind in MAGIC and e.id<end.id]
            if not sources:continue
            # Prefer the enabling property nearest to the change.
            sources=[e for e in sources if e.kind!='epic_oath']
            if not sources:continue
            root=max(sources,key=lambda e:e.id)
            if root.kind in ('hex','pact','organ_graft','organ_brew') and root.a!=end.a:continue
            actions=sorted(e.id for e in acts if e.id>=root.id)
            if not actions:continue
            costs=[e for e in found.values() if e.a==end.a and e.kind in ('maim','sealed_inside')]
            affected=any(e.b==end.a for e in sources)
            score=18+9*affected+9*bool(costs)+6*bool(end.delta.get('saved'))
            yield dict(hero=end.a,root=root.id,witness=actions[0],turn=actions[-1],
                       finish=end.id,proof=sorted(found),score=score,source='echo')

