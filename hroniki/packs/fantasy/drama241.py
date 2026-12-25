"""Scene-level edition of drama234. Keep the original extractor and model frozen."""
from collections import Counter,defaultdict
from .drama234 import (Index as Base,group_focus,reference,kind,SETTLED,HARD,WORK,
                       CURSES,order)


class Index(Base):
    def __init__(self,w):
        super().__init__(w)
        self.stats=Counter()

    def proposals(self):
        L=self.L
        for r,prop,path,obj in self.story_entries():
            n=path[0];out=path[-1]
            root=L[r];use=L[n];end=L[out]
            h=group_focus(root)
            if not h or h not in self.w.p:
                continue
            x=self.act(n);y=self.act(out)
            if len(path)>1 and not x.people & y.people:
                continue
            if (len(path)>1 and y.people!=x.people and end.kind in ('kill','spare','release')):continue
            if end.kind in ('wolf_answer','borrow') or (len(path)==1 and end.kind=='harm_choice' and end.why in ('withdraw','credit','miss_work')):
                continue
            if end.kind in WORK and not end.c:
                continue
            if end.kind in ('kill','spare') and not (h in y.people or set((root.a,root.b)) & y.people):
                continue
            if len(path)>1 and sum(L[i].kind=='attack' for i in path)>2:
                continue
            hints,why=self.alternatives(r,path)
            if obj:
                why.extend(obj[1:])
                hints.append((38,obj[1],obj[2],'object'))
            if len(path)>1:
                hints=[q for q in hints if q[3] not in ('return','change') or (self.act(q[1]).people==y.people)]
            # Look for an intervention directed back at a person who made it possible.
            # The source may have a chain of custody or an earlier transaction.
            for carrier,both in self.originators(r):
                if carrier!=r and len(both)==2 and both==x.people and x.sign<0:
                    hints.append((28,carrier,n,'maker'))
            if len(path)==1 and use.kind=='form_life':
                pawn=reference(use,'proof')
                if pawn and L[pawn].b==use.b:
                    death=reference(L[pawn],'dead')
                    if death and L[death].a==use.a:
                        hints.append((30,death,n,'old_deed'))
                        why.append(pawn)
            hints.sort(key=lambda a:(-a[0],a[1],a[2],a[3]))
            strength,b,at,reason=hints[0] if hints else (0,0,0,'effect')
            # Only the one turn and one distinct supporting fact that fit
            # in the reader's account can influence its evaluation.
            if b and b not in path:why.append(b)
            if use.kind in ('relic_will','legend_rescue') and prop in ('living_song','own_will'):
                if not b:continue
            extra=0
            if obj and reason=='memory':
                extra=obj[2]
            elif reason=='choice' and len(hints)>1:
                extra=next((i for _,i,_,why2 in hints if why2 in ('change','return')),0)
            if extra:why.append(extra)
            if not b and len(path)==1 and end.kind not in SETTLED:
                continue
            # Determine the point of view after choosing an ending.
            central={h}|y.people
            if b:
                central|=self.act(b).people & x.people
            def stake(i):
                return (4*(i in y.people)+3*(i==h)+2*(i in x.people)+
                        2*bool(b and i in self.act(b).people)+int(i==y.b))
            preferred=max((i for i in central if i in self.w.p),key=lambda i:(stake(i),-i))
            if use.kind=='cure' or self.w.p[preferred].born>root.t:
                preferred=h
            people=y.people | ({end.c} if end.kind in ('keep_bound','rest_granted') else set())
            options=[preferred]+sorted((i for i in people if i and i!=preferred and i in self.w.p),
                                       key=lambda i:(-stake(i),i))
            openings={}
            for actor in options:
                start=self.a.opening(actor,root,[i for i in why if i<r])
                if start:openings[actor]=start
            if preferred not in openings:
                self.stats['opening_failed']+=1
                if openings:self.stats['opening_recovered']+=1
            if not openings:
                continue
            hero=next(iter(openings))
            close=False
            for i in (n,out,b):
                if not i: continue
                f=self.act(i)
                close|=bool(self.a.relative(f.a,f.b,i))
            if use.kind=='cure':
                close=bool(self.a.relative(use.a,h,n))
            old=0
            if root.kind in ('bind_body','dead_rise'):
                old=reference(root,'dead')
            if root.kind=='hex' and root.why=='curse_pass':
                moved=reference(root,'cause')
                if moved:
                    old=reference(L[moved],'cause')
                    why.append(moved)
            if root.kind=='form_change':
                sign=root.delta.get('sign')
                if sign:old=reference(L[sign],'trigger')
                if old and L[old].kind!='organ_graft':old=0
            if old:why.append(old)
            if use.kind in ('relic_will','legend_rescue','form_life'):
                blow=reference(use,'blow')
                if blow:
                    attempt=reference(L[blow],'contest')
                    if attempt:why.append(attempt)
            # Evidence budget: distinct recorded events, not a reward for length.
            proof=sorted(set([r,*path,*why])-{0})
            if len(proof)<3 or (len(proof)<4 and not (strength and close)):
                continue
            if not strength and not close and len(path)<3:
                continue
            if len(path)==1 and strength<15 and end.kind not in HARD:
                continue
            if strength==0 and x.label==y.label:
                continue
            # An action that is followed by its direct resolution cannot
            # stand in for the resolution itself.
            if end.kind in ('borrow','harm_choice','form_still') and any(
                   L[i].kind in SETTLED|{'attack','wolf_answer'} for i in self.cause.get(out,())):
                continue
            if any(L[i].kind in ('law_wage','settle','borrow') for i in path) and sum(
                   L[i].kind in ('law_wage','settle') for i in path)>1:continue
            if use.kind in WORK and (not b or not use.c or self.act(n).people!=self.act(b).people):continue
            if use.kind=='remembered_aid' and n==out: continue
            if len(path)>1 and sum(L[i].kind=='attack' for i in path)>1 and reason not in ('changed_stake','choice'): continue
            if end.kind=='bind_freed':
                why.extend([reference(end,'dead'),reference(end,'contest')])
                proof=sorted(set(proof+why)-{0})
            # A whole family of similar acts should not win for being plentiful.
            # Test whether receiver, object or choice on the first beat returns.
            direct = b and self.act(b).people == y.people and len(y.people)>1
            decisive = reason in ('opposition','attachment','choice','changed_stake','memory','legacy','maker','object')
            effect=14 if end.kind in HARD else 11 if end.kind in SETTLED else 4
            # A contrast must be readable without a second independent dispute.
            if b and reason in ('change','return') and L[b].kind==use.kind:
                continue
            if end.kind in ('reject_aid','defy_order') and not end.b:continue
            if end.kind=='cleanse' and use.kind!='remembered_aid':continue
            if root.kind=='soul_return' and root.delta.get('feat')!='underworld':continue
            if root.kind=='hex' and root.delta.get('trouble') not in CURSES:continue
            if end.kind=='kill' and any(L[i].kind=='win' and {L[i].a,L[i].b}!=y.people for i in path):continue
            change=bool(out!=n and any(L[i].kind in ('attack','judgement','borrow','ask_rest','bind_struggle','wolf_answer') for i in path))
            weight=dict(turn=strength,closure=effect,stake=8*int(close),decision=6*int(change),continuity=7*int(bool(direct or decisive)),
                        echo=9*int(bool(extra)),exact=5*int(bool(old and old in (b,at) and reason!='maker')),
                        weak=-8*int(end.kind in WORK or end.kind=='law_wage'))
            if strength<15 and effect<10:continue
            sig=(kind(root),reason,x.label,y.label)
            yield dict(root=r,witness=n,turn=b or n,finish=out,hero=hero,opening=openings[hero],options=list(openings.items()),fallback=preferred!=hero,kind=kind(root),
                  action=prop,contrast=extra,reason=reason,setup=old,proof=proof,
                  path=list(path),signature=sig,weight=weight,focus=at or n)

