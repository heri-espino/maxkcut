"""E057: isolated Great Britain full-prescribed-rank EVA using E050 CPU/CUDA kernels."""
from __future__ import annotations
import argparse, json, math, os, platform, shutil, sys
from pathlib import Path
import psutil
import numpy as np
import experiment047_eva as e47
import experiment050_eva as e50

CFG = Path("configs/experiment057-great-britain.json")
GRAPH = "great-britain"
GIB = 2**30

def preflight(archive, summary):
    import cupy as cp
    import scipy, numba
    archive.mkdir(parents=True, exist_ok=True)
    summary.mkdir(parents=True, exist_ok=True)
    spec = next(g for g in e47.read_json(e47.CONFIG)["graphs"] if g["name"] == GRAPH)
    rank = e47.recommended_rank(spec["n"])
    assert (spec["n"], spec["m"], rank, spec["reference"]) == (7733822,8156517,3933,7912861)
    factor = e47.factor_bytes(spec, "row_scaled_int16")
    free, total = cp.cuda.Device(0).mem_info
    ram = psutil.virtual_memory()
    disk = shutil.disk_usage(archive)
    folder = archive / GRAPH
    # The old solver checks three complete factor generations on a fresh start.
    # Resume also needs space for a new immutable checkpoint while retaining the old one.
    required = (factor + 5*GIB if (folder/"checkpoints"/"latest.json").is_file()
                else 3*factor + 5*GIB)
    receipt = dict(machine=platform.node(), runner=os.getenv("RUNNER_NAME"),
                   commit=os.getenv("GITHUB_SHA"), graph=GRAPH, n=spec["n"], m=spec["m"],
                   rank=rank, reference=spec["reference"], factor_bytes=factor,
                   ram_total=ram.total, ram_available=ram.available,
                   disk_free=disk.free, disk_required=required,
                   vram_free=free, vram_total=total,
                   gpu=str(cp.cuda.runtime.getDeviceProperties(0)["name"]),
                   logical_cpu=os.cpu_count(), python=sys.version,
                   numpy=np.__version__, scipy=scipy.__version__, numba=numba.__version__,
                   cupy=cp.__version__, archive=str(archive),
                   config_sha256=e47.sha256_file(CFG),
                   kernel_sha256=e47.sha256_file(Path(e50.__file__)))
    e47.write_json(summary/"preflight.json",receipt)
    print(json.dumps(receipt,indent=2),flush=True)
    if platform.node().upper() != "PCAG103A-13" or os.getenv("RUNNER_NAME","").upper() != "PCAG103A-13":
        raise RuntimeError("Wrong runner")
    if ram.available < 8*GIB:
        raise MemoryError("Less than 8 GiB available before starting")
    if free < 3*GIB:
        raise MemoryError("Less than 3 GiB free CUDA VRAM")
    if disk.free < required:
        raise OSError("Insufficient disk; do not delete previous research archives")
    return receipt

def main():
    p=argparse.ArgumentParser()
    p.add_argument("command", choices=["test","factor"])
    p.add_argument("--archive",type=Path)
    p.add_argument("--summary",type=Path)
    args=p.parse_args()
    e50.CFG=CFG
    if args.command=="test":
        e50.test("cpu")
        e50.test_hybrid(False)
        return
    preflight(args.archive,args.summary)
    e50.test("gpu")
    e50.test_hybrid(True)
    try:
        e50.run(GRAPH,args.archive,args.summary,"hybrid")
    finally:
        folder=args.archive/GRAPH
        dst=args.summary/GRAPH
        dst.mkdir(parents=True,exist_ok=True)
        for name in ("sweeps.jsonl","factor.json","graph.json"):
            if (folder/name).is_file():
                shutil.copy2(folder/name,dst/name)
        pointer=folder/"checkpoints"/"latest.json"
        if pointer.is_file():
            info=e47.read_json(pointer)
            state=folder/"checkpoints"/info["dir"]/"state.json"
            if state.is_file():
                shutil.copy2(state,dst/"latest_checkpoint_state.json")
                e47.write_json(dst/"checkpoint_location.json",dict(path=str(state.parent),status="durable checkpoint; not necessarily converged"))

if __name__=="__main__":
    main()
