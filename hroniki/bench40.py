"""Run the same twenty centuries with a fixed worker count. No story search."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
import bench39

SEEDS = range(40182601, 40182621)
ROOT = Path('__pycache__/world40')


def run(job):
    version, seed, tag = job
    bench39.CACHE = ROOT
    bench39.OLD = SEEDS
    return bench39.sample(job)


def cache(version, seed, tag=''):
    return ROOT / f'{tag}{version}-{seed}'


def read(version, seed, tag=''):
    return json.loads(cache(version,seed,tag).with_suffix('.json').read_text(encoding='utf8'))


def log(version, seed, tag=''):
    bench39.CACHE = ROOT
    return bench39.load(version, seed, tag)


if __name__ == '__main__':
    versions = list(map(int,sys.argv[1].split(',')))
    tag = sys.argv[2] if len(sys.argv)>2 else ''
    seeds = list(map(int,sys.argv[3:])) or list(SEEDS)
    with ProcessPoolExecutor(2) as pool:
        for result in pool.map(run, [(v,s,tag) for s in seeds for v in versions]):
            print(result,flush=True)
