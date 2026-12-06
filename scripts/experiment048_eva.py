"""E048: isolated five-hour EVA continuation; no rounding, no E047 writes."""
from __future__ import annotations
import argparse
import copy
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

import numpy as np
import psutil
from scipy import sparse

import experiment047_eva as e47

CONFIG = Path("configs/experiment048-eva-convergence.json")
STATE = "eva-q16-state.json"
FILES = ("factor_q16.npy", "factor_scale.npy")
LOG = "eva-sweeps.jsonl"


def configuration():
    settings = e47.read_json(CONFIG)
    cfg = copy.deepcopy(e47.read_json(e47.CONFIG))
    cfg["protocol"] = settings["protocol"]
    cfg["eva"]["time_target_seconds"] = settings["time_target_seconds"]
    cfg["eva"]["max_sweeps"] = settings["max_sweeps"]
    return settings, cfg


def identity(settings):
    value = e47.source_identity()
    value["protocol"] = settings["protocol"]
    for path in (CONFIG, Path(__file__).resolve()):
        key = CONFIG.as_posix() if path == CONFIG else "scripts/experiment048_eva.py"
        value["sources"][key] = e47.sha256_file(path)
    return value


def copy_checked(src, dst, expected=None):
    """Never hard-link mutable factor arrays across experiments."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".copying")
    shutil.copyfile(src, tmp)
    actual = e47.sha256_file(tmp)
    if actual != (expected or e47.sha256_file(src)):
        raise RuntimeError(f"Copy SHA mismatch: {src}")
    os.replace(tmp, dst)
    return actual


def clone_checkpoint(src, dst, new_identity, expected_hashes=None):
    """Clone a committed state and rebind only the experiment provenance."""
    state = e47.read_json(src / STATE)
    if state.get("in_progress") or state.get("q_file") != FILES[0] or state.get("scales_file") != FILES[1]:
        raise RuntimeError("Cannot clone an uncommitted or unexpected checkpoint")
    for name in FILES:
        copy_checked(src / name, dst / name, None if expected_hashes is None else expected_hashes[name])
    state["identity"]["experiment_source_identity"] = new_identity
    e47.write_json(dst / STATE, state)
    return state


def import_baseline(source, dest, spec, old_identity, new_identity, guard):
    if not (source / "factor.json").is_file():
        return None
    meta = e47.verify_factor(source, spec, old_identity, memory_guard=guard)
    state = e47.read_json(source / STATE)
    for key in ("identity", "sweeps", "objective", "elapsed_seconds", "converged"):
        if state.get(key) != meta["eva"].get(key):
            raise RuntimeError(f"Baseline checkpoint and final receipt disagree: {key}")
    if state.get("in_progress"):
        raise RuntimeError("Baseline final receipt points to an interrupted sweep")
    if not e47.copy_verified_graph_from(source, dest, spec):
        raise RuntimeError("Could not reuse verified E047 graph")
    hashes = dict(zip(FILES, (meta["factor_file_sha256s"]["vectors"], meta["factor_file_sha256s"]["scales"])))
    clone_checkpoint(source, dest, new_identity, hashes)
    # E048 records its own sweeps separately; preserve the original trace verbatim.
    if (source / LOG).is_file():
        copy_checked(source / LOG, dest / "e047-baseline-sweeps.jsonl")
    receipt = {"source": str(source), "factor_sha256": meta["factor_sha256"],
               "sweeps": state["sweeps"], "objective": state["objective"],
               "elapsed_seconds": state["elapsed_seconds"], "converged": state["converged"]}
    e47.write_json(dest / "baseline.json", receipt)
    return receipt


def snapshot(folder, snapshot_root, state, reserve):
    """Keep one committed hourly recovery copy; retain prior until new is valid."""
    need = sum((folder / name).stat().st_size for name in FILES)
    if shutil.disk_usage(folder).free < need + reserve:
        print("Snapshot skipped: insufficient disk above reserve", flush=True)
        return False
    snapshot_root.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="copy-", dir=snapshot_root))
    try:
        hashes = {name: copy_checked(folder / name, tmp / name) for name in FILES}
        copy_checked(folder / STATE, tmp / STATE)
        if (folder / LOG).is_file():
            copy_checked(folder / LOG, tmp / LOG)
        e47.write_json(tmp / "hashes.json", hashes)
        old = e47.read_json(snapshot_root / "latest.json").get("directory") if (snapshot_root / "latest.json").is_file() else None
        e47.write_json(snapshot_root / "latest.json", {"directory": tmp.name, "sweeps": state["sweeps"], "elapsed_seconds": state["elapsed_seconds"]})
        if old and old != tmp.name:
            shutil.rmtree(snapshot_root / old)
        print(f"Durable snapshot: sweep={state['sweeps']} elapsed={state['elapsed_seconds']:.1f}s", flush=True)
        return True
    except Exception:
        # Never discard a previously committed snapshot on failure.
        if tmp.exists() and not (snapshot_root / "latest.json").is_file():
            shutil.rmtree(tmp, ignore_errors=True)
        raise


def archive_interrupted_log(folder):
    if (folder / LOG).is_file():
        os.replace(folder / LOG, folder / f"interrupted-{time.time_ns()}-sweeps.jsonl")


def restore_if_needed(folder, baseline, spec, old_id, new_id, snapshot_root, guard):
    state_path = folder / STATE
    if state_path.is_file() and not e47.read_json(state_path).get("in_progress"):
        return
    archive_interrupted_log(folder)
    if (snapshot_root / "latest.json").is_file():
        pointer = e47.read_json(snapshot_root / "latest.json")
        src = snapshot_root / pointer["directory"]
        state = e47.read_json(src / STATE)
        if state["identity"]["experiment_source_identity"] != new_id:
            raise RuntimeError("Snapshot provenance mismatch")
        clone_checkpoint(src, folder, new_id, e47.read_json(src / "hashes.json"))
        if (src / LOG).is_file():
            copy_checked(src / LOG, folder / LOG)
        return
    receipt = import_baseline(baseline, folder, spec, old_id, new_id, guard)
    if receipt is None:
        # Keep any uncommitted E048 receipt; original solver restarts deterministically.
        e47.copy_verified_graph_from(baseline, folder, spec)
        if not (folder / "baseline.json").is_file():
            e47.write_json(folder / "baseline.json", {"source": None, "sweeps": 0, "elapsed_seconds": 0, "reason": "no completed E047 factor"})


def run_graph(name, archive, summary, source):
    if os.environ.get("RUNNER_NAME") != e47.EXPECTED_RUNNER or os.environ.get("COMPUTERNAME") != e47.EXPECTED_COMPUTER:
        raise RuntimeError("Wrong VM or runner")
    settings, cfg = configuration()
    spec = next(s for s in cfg["graphs"] if s["name"] == name)
    folder = archive / name
    folder.mkdir(parents=True, exist_ok=True)
    summary.mkdir(parents=True, exist_ok=True)
    snap = archive / "_snapshots" / name
    old_id, new_id = e47.source_identity(), identity(settings)
    e47.configure_process_working_set_limit(int(cfg["memory"]["max_process_rss_bytes"]))
    e47.wait_for_graph_memory(spec, archive, cfg)
    process = psutil.Process(os.getpid())
    def guard():
        return e47.check_process_memory(process, cfg)
    reserve = int(cfg["memory"]["disk_reserve_bytes"])
    if not (folder / "factor.json").is_file():
        needed = e47.required_disk_bytes(cfg["graphs"], spec, cfg,
            completed_names=[s["name"] for s in cfg["graphs"] if (archive / s["name"] / "factor.json").is_file()], archive=archive)
        if shutil.disk_usage(archive).free < needed:
            raise OSError(f"Insufficient disk for remaining E048 factors and reserve: need {needed} bytes")
        restore_if_needed(folder, source / name, spec, old_id, new_id, snap, guard)
    original = e47.solve_eva_int16
    def with_snapshots(*args, **kwargs):
        original_callback = kwargs["on_sweep"]
        checkpoint = Path(kwargs["checkpoint_path"])
        last = 0.0
        if checkpoint.is_file():
            last = float(e47.read_json(checkpoint).get("elapsed_seconds", 0))
        def callback(state):
            nonlocal last
            original_callback(state)
            elapsed = float(state["elapsed_seconds"])
            if elapsed - last >= settings["snapshot_interval_seconds"]:
                committed = e47.read_json(checkpoint)
                if not committed.get("in_progress") and committed["sweeps"] == state["sweeps"]:
                    if snapshot(folder, snap, state, reserve):
                        last = elapsed
        kwargs["on_sweep"] = callback
        return original(*args, **kwargs)
    e47.solve_eva_int16 = with_snapshots
    try:
        result = e47.factor_one(spec, archive, new_id, cfg, summary)
    finally:
        e47.solve_eva_int16 = original
    for name2 in ("baseline.json", "e047-baseline-sweeps.jsonl"):
        e47.copy_small_file(folder / name2, summary / name / name2)
    e47.write_json(summary / name / "factor-result.json", result)
    # Final factor has passed the full audit; recovery copy is no longer required.
    if snap.exists():
        shutil.rmtree(snap)
    print(json.dumps(result, indent=2), flush=True)


def test():
    settings, cfg = configuration()
    assert cfg["eva"]["time_target_seconds"] == 18000
    assert cfg["eva"]["tolerance"] == 0.001
    assert len(cfg["graphs"]) == 10
    assert all(s["storage"] == "row_scaled_int16" for s in cfg["graphs"])
    a = sparse.csr_matrix(np.array([[0,1,1,0],[1,0,1,1],[1,1,0,1],[0,1,1,0]],dtype=float))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        src, dst, direct = (root / v for v in ("source","dest","direct"))
        for p in (src,dst,direct):
            p.mkdir()
        kw = dict(rank=3, seed=2026, tolerance=1e-12, checkpoint_every=1, time_target_seconds=1000, block_rows=2, sweep_block_rows=2)
        old, new = {"protocol":"old"}, {"protocol":"new"}
        q,s,st = e47.solve_eva_int16(a, max_sweeps=2, checkpoint_path=src/STATE, source_identity=old, **kw)
        del q,s
        initial = {name:e47.sha256_file(src/name) for name in FILES}
        clone_checkpoint(src,dst,new,initial)
        q,s,res = e47.solve_eva_int16(a, max_sweeps=5, checkpoint_path=dst/STATE, source_identity=new, **kw)
        q2,s2,ref = e47.solve_eva_int16(a, max_sweeps=5, checkpoint_path=direct/STATE, source_identity=new, **kw)
        assert np.array_equal(q,q2) and np.array_equal(s,s2)
        assert res["sweeps"] == ref["sweeps"] and np.isclose(res["objective"],ref["objective"])
        assert all(e47.sha256_file(src/name)==initial[name] for name in FILES)
        del q,s,q2,s2
        assert snapshot(dst,root/"snap",res,0)
        p = e47.read_json(root/"snap"/"latest.json")
        snapdir = root/"snap"/p["directory"]
        assert e47.read_json(snapdir/STATE)["sweeps"] == res["sweeps"]
        assert all(e47.sha256_file(snapdir/name)==e47.sha256_file(dst/name) for name in FILES)
    print("PASS E048 exact warm continuation, immutable source, and recovery snapshot")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["test", "factor"])
    p.add_argument("--graph")
    p.add_argument("--archive",type=Path)
    p.add_argument("--summary",type=Path)
    p.add_argument("--source",type=Path)
    args = p.parse_args()
    if args.command == "test":
        test()
    else:
        if not all((args.graph,args.archive,args.summary,args.source)):
            p.error("factor requires graph, archive, summary and source")
        run_graph(args.graph,args.archive,args.summary,args.source)
