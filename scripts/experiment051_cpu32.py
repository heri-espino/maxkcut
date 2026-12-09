"""E051 execution-only thread override; retain the exact solver/config identity.

Only Numba's worker ceiling changes. Reuse E051's existing hash-checked
checkpoint/final-factor code and original source/config bytes. The effective
worker count is printed and saved by the original solver. Do not mutate any
historical factor or patch the mathematical configuration.
"""
import argparse
import os
from pathlib import Path
from numba import config
from threadpoolctl import threadpool_limits
import experiment051_eva as e51

THREADS = 32

def run(graph, archive, summary, backend):
    original = e51.set_num_threads
    def configure(_requested):
        count = min(THREADS, config.NUMBA_NUM_THREADS, os.cpu_count() or 1)
        print("E051 execution-only override:", count, "Numba threads", flush=True)
        original(count)
    e51.set_num_threads = configure
    try:
        e51.run(graph, archive, summary, backend)
    finally:
        e51.set_num_threads = original

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["test", "factor"])
    p.add_argument("--graph")
    p.add_argument("--archive", type=Path)
    p.add_argument("--summary", type=Path)
    p.add_argument("--backend", choices=["cpu", "hybrid"], default="cpu")
    x = p.parse_args()
    with threadpool_limits(limits=1):
        if x.command == "test":
            e51.test(x.backend)
        else:
            run(x.graph, x.archive, x.summary, x.backend)
