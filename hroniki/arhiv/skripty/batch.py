"""Один процесс на мир. В родительский процесс возвращаются только итоги."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os


def run_worlds(worker, seeds, *, jobs=3):
    seeds = tuple(seeds)
    if not seeds:
        return []
    if len(set(seeds)) != len(seeds):
        raise ValueError("Для параллельной записи нужны разные зёрна")
    if jobs < 1:
        raise ValueError("Количество процессов должно быть положительным")
    count = min(jobs, len(seeds), os.cpu_count() or 1)
    if count == 1:
        return [worker(seed) for seed in seeds]
    with ProcessPoolExecutor(max_workers=count, mp_context=get_context("spawn"),
                             max_tasks_per_child=1) as pool:
        return list(pool.map(worker, seeds))
