"""Симуляция и сборка книг по отдельности. Не перезаписывает существующие миры."""
import argparse
from collections import Counter
import gc
from time import perf_counter

from engine.packages import create


def measure(seed, years, without):
    start = perf_counter()
    session = create("fantasy", seed, years=years, without=without).run()
    simulated = perf_counter()
    books = Counter(b.source for b in session.stories())
    elapsed = perf_counter() - simulated
    print(f"{seed=} {years=} events={len(session.world.log)-1} "
          f"simulation={simulated-start:.2f}s books={elapsed:.2f}s {dict(books)}", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("years", nargs="*", type=int, default=[100])
    cli.add_argument("--seed", type=int, default=1)
    cli.add_argument("--without", nargs="+", default=[])
    args = cli.parse_args()
    for duration in args.years:
        measure(args.seed, duration, args.without)
        gc.collect()
