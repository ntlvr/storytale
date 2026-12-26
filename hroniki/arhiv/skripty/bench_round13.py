"""Столетние миры круга 13. Каждый замер в новом процессе, без записи книг."""
import argparse
from functools import partial
from engine.batch import run_worlds
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter, process_time


def sample(seed, freeze):
    from chapters import world_type
    from run import digest
    cls = world_type(13)
    gc.collect()
    spent = [0., 0., 0.]
    calls = [0, 0, 0]
    start_gc = 0.
    def watch(phase, info):
        nonlocal start_gc
        if phase == "start":
            start_gc = perf_counter()
        else:
            g = info["generation"]
            spent[g] += perf_counter() - start_gc
            calls[g] += 1
    gc.callbacks.append(watch)
    start = perf_counter()
    cpu = process_time()
    try:
        w = cls(seed)
        if freeze:
            gc.freeze()
        w.run()
        elapsed = perf_counter()-start
        cpu = process_time()-cpu
    finally:
        gc.callbacks.remove(watch)
        if freeze:
            gc.unfreeze()
    return dict(seed=seed, pid=os.getpid(), seconds=round(elapsed,4), cpu=round(cpu,4),
                gc_seconds=[round(t,5) for t in spent], gc_calls=calls,
                events=len(w.log)-1, books=len(w.arcs), sha256=digest(w))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1,314159,11])
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--worker", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    if args.worker is not None:
        print(json.dumps(sample(args.worker,args.freeze)))
        return
    def measure(seed):
        cmd = [sys.executable, __file__, "--worker", str(seed)]
        if args.freeze:
            cmd.append("--freeze")
        return json.loads(subprocess.check_output(cmd))
    start = perf_counter()
    if args.jobs > 1:
        rows = run_worlds(partial(sample, freeze=args.freeze), args.seeds, jobs=args.jobs)
    else:
        rows = [measure(seed) for seed in args.seeds]
    result = dict(python=sys.version.split()[0], jobs=args.jobs, freeze=args.freeze,
                  wall_with_digest=round(perf_counter()-start,4), samples=rows)
    text = json.dumps(result,indent=2)
    print(text)
    if args.output:
        args.output.write_text(text+"\n", encoding="utf8")
    if args.compare:
        previous = json.loads(args.compare.read_text(encoding="utf8"))["samples"]
        expected = {r["seed"]:r["sha256"] for r in previous}
        for row in rows:
            if expected[row["seed"]] != row["sha256"]:
                raise SystemExit(f"Journal differs for {row['seed']}")


if __name__ == "__main__":
    main()
