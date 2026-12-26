"""No detector, predefined motif or prose input. Explore a fact in either direction."""
from pathlib import Path
from engine.packages import create
from argparse import ArgumentParser
from packs.fantasy.select17 import Editor
from round17 import write
from run import digest


def importance(e):
    if 'trouble' in e.delta or 'dead' in e.delta or 'free' in e.delta or 'saved' in e.delta:
        return 5
    if any(k in e.refs.values() for k in ('result','burden','blow','sacrifice','consequence','response','opposition','binding','proof')):
        return 4
    if any(k in e.refs.values() for k in ('motive','trigger','vow','price','support','decision')):
        return 2
    return 0


def explore(graph, event_id, radius=20):
    return graph.strands(event_id,importance,radius=radius)


def main():
    directory=Path(__file__).with_name('checks18')
    directory.mkdir(exist_ok=True)
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,default=17001)
    parser.add_argument('--event',type=int,help='start from this journal number')
    parser.add_argument('--people',nargs='+',type=int,help='only display a matching cast after discovery')
    args=parser.parse_args()
    if args.people and args.event is None:
        parser.error('--people requires --event')
    w=create('fantasy',args.seed,years=100).run().world
    checksum=digest(w)
    ed=Editor(w)
    graph=ed.graph
    if args.event is not None:
        if not 0<args.event<len(w.log):
            parser.error('event outside this journal')
        clusters=[]
        numbers={args.event}
        for people,ids in graph.clusters(args.event):
            if not args.people or people==set(args.people):
                clusters.append(dict(people={i:ed.j.names[i] for i in sorted(people)},events=ids))
                numbers.update(ids)
        if args.people and not clusters:
            parser.error('no cluster for this cast')
        paths=list(explore(graph,args.event))
        for path in paths:
            numbers.update(path)
        assert digest(w)==checksum
        write(directory/f'{args.seed}-{args.event}.json',dict(seed=w.seed,checksum=checksum,
              anchor=args.event,clusters=clusters,paths=paths,facts={i:vars(w.log[i]) for i in sorted(numbers)}))
        return
    out=[]
    for e in w.log[1:]:
        if importance(e)<5:
            continue
        path=next(explore(graph,e.id,10),())
        if len(path)>=5:
            out.append(dict(anchor=e.id,path=path,events=[vars(w.log[i]) for i in path]))
        if len(out)==20:
            break
    assert digest(w)==checksum
    write(directory/('paths.json' if args.seed==17001 else f'paths-{args.seed}.json'),dict(seed=w.seed,checksum=checksum,paths=out))


if __name__=='__main__':
    main()

