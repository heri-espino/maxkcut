"""E061: audited Biq Mac native Max-Cut pilot on PCAG103A-15.

The official Mac/rudy and Mac/ising archives supply 178 native graphs.
The three-family pilot uses 2 paired starts and six historical rounding arms.
Raw data, complete checkpoints and EVA factors remain in a durable VM folder.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
import platform
import re
import tarfile
import urllib.request
from collections import Counter
from pathlib import Path

DATA_URL = "https://biqmac.aau.at/library/tar_files/mac_all.tar.gz"
FAMILIES = ("g05", "pm1s", "pm1d", "wd", "pwd", "t2g", "t3g", "ising2.5", "ising3.0")
COUNTS = dict(zip(FAMILIES, (30, 20, 20, 30, 30, 9, 9, 15, 15)))
METHODS = ("gw", "kmeansnm", "random-sweep", "centroid-sweep", "parallel-sweep32", "parallel-sweep96")
PILOT_FAMILIES = ("g05", "pm1d", "t2g")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, obj: object):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".writing")
    tmp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def family_of(name: str) -> str | None:
    """Strict official graph names; exclude QUBO and stray/empty source files."""
    if re.fullmatch(r"g05_(?:60|80|100)\.[0-9]", name): return "g05"
    if re.fullmatch(r"pm1s_(?:80|100)\.[0-9]", name): return "pm1s"
    if re.fullmatch(r"pm1d_(?:80|100)\.[0-9]", name): return "pm1d"
    if re.fullmatch(r"w(?:01|05|09)_100\.[0-9]", name): return "wd"
    if re.fullmatch(r"pw(?:01|05|09)_100\.[0-9]", name): return "pwd"
    if re.fullmatch(r"t2g(?:10|15|20)_(?:5555|6666|7777)", name): return "t2g"
    if re.fullmatch(r"t3g(?:5|6|7)_(?:5555|6666|7777)", name): return "t3g"
    if re.fullmatch(r"ising2\.5-(?:100|150|200|250|300)_(?:5555|6666|7777)", name): return "ising2.5"
    if re.fullmatch(r"ising3\.0-(?:100|150|200|250|300)_(?:5555|6666|7777)", name): return "ising3.0"
    return None


def catalog(data: bytes) -> tuple[list[dict], dict[str, bytes]]:
    out = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar:
            if not member.isfile(): continue
            # mac_all.tar.gz is the official Mac-only archive. Its internal
            # directory layout need not contain a literal Mac/rudy prefix.
            # Strict full-name whitelist below excludes non-graph files.
            name = Path(member.name).name
            family = family_of(name)
            if family is None: continue
            if name in out or member.size > 30_000_000:
                raise ValueError(f"Duplicate/oversized native graph {name}")
            entry = tar.extractfile(member)
            if entry is None: raise ValueError(name)
            out[name] = (family, entry.read())
    counts = Counter(family for family, _ in out.values())
    if counts != Counter(COUNTS):
        raise ValueError(f"Official inventory mismatch: {dict(counts)} != {COUNTS}")
    rows = []
    for name, (family, raw) in sorted(out.items()):
        lines = raw.decode("ascii").splitlines()
        if not lines or len(lines[0].split()) != 2:
            raise ValueError(f"Invalid Rudy header: {name}")
        n, m = map(int, lines[0].split())
        if not (20 <= n <= 5000 and 0 < m <= n*(n-1)//2) or len(lines) != m+1:
            raise ValueError(f"Unexpected dimensions/edge count {name}: {n},{m}")
        pairs = set()
        negative = zero = 0
        for line in lines[1:]:
            terms = line.split()
            if len(terms) != 3: raise ValueError(f"Malformed edge in {name}")
            i, j = map(int, terms[:2])
            w = float(terms[2])
            if not (1 <= i <= n and 1 <= j <= n and i != j and
                    w == w and abs(w) != float("inf")):
                raise ValueError(f"Invalid endpoint/weight in {name}")
            edge = (min(i,j), max(i,j))
            if edge in pairs: raise ValueError(f"Duplicate undirected edge in {name}")
            pairs.add(edge)
            negative += w < 0
            zero += w == 0
        rows.append(dict(name=name, family=family, n=n, m=m,
                         negative_edges=negative, zero_weight_edges=zero,
                         nonzero_edges=m-zero, raw_sha256=sha(raw)))
    return rows, {name: x[1] for name, x in out.items()}


def source_archive(path: Path, *, download: bool) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file(): return path.read_bytes()
    if not download: raise FileNotFoundError(path)
    req = urllib.request.Request(DATA_URL,
                                 headers={"User-Agent": "maxkcut-E061-auditor/1"})
    with urllib.request.urlopen(req, timeout=120) as response:
        data = response.read(60_000_000)
    if not 1024 < len(data) < 60_000_000:
        raise ValueError("Unexpected official archive size")
    tmp = path.with_suffix(".partial")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return data


def audit(args):
    data = source_archive(args.archive, download=args.download)
    rows, _ = catalog(data)
    write_json(args.output, dict(protocol="experiment061-biqmac-audit-v1",
        source_url=DATA_URL, tar_sha256=sha(data), total_graphs=len(rows),
        family_counts=COUNTS, graphs=rows))
    print("PASS E061 native Mac inventory:", len(rows),
          "graphs; SHA256", sha(data), flush=True)


def weighted_audit(data, a, initial):
    """Independent signed weighted edge sum; never count edges as unit weights."""
    import math
    import numpy as np
    from scipy.sparse import triu
    edges = triu(a, k=1, format="coo")
    scale = math.fsum(abs(float(w)) for w in edges.data)
    tol = max(1e-10, 16*np.finfo(float).eps*len(edges.data)*scale)
    c,b,w,cpu,d = (data[k] for k in ("cut","best","wall_ns","cpu_ns","directions"))
    assert len(c)==len(b)==len(w)==len(cpu)==len(d)
    assert c[0]==initial and w[0]==cpu[0]==d[0]==0
    assert np.isfinite(c).all()
    assert np.all(c >= math.fsum(float(v) for v in edges.data if v<0)-tol)
    assert np.all(c <= math.fsum(float(v) for v in edges.data if v>0)+tol)
    assert np.array_equal(b,np.maximum.accumulate(c))
    assert all(np.all(np.diff(z)>=0) for z in (w,cpu,d))
    idx=data["record_idx"]
    np.testing.assert_array_equal(idx,np.flatnonzero(np.r_[True,np.diff(b)>1e-8]))
    assert len(idx)==len(data["record_labels"])
    for i,packed in zip(idx,data["record_labels"]):
        x=np.unpackbits(packed)[:a.shape[0]]
        actual=math.fsum(float(v) for v in edges.data[x[edges.row]!=x[edges.col]])
        if abs(actual-c[i])>tol:
            raise AssertionError(f"Weighted score mismatch at {i}: independent={actual}, recorded={c[i]}, tolerance={tol}")
    for i,count in enumerate(np.diff(d)):
        vals=data["candidate_cuts"][i,:count]
        assert len(vals)==count and np.isfinite(vals).all()
        assert abs(float(vals.max())-c[i+1])<=tol
    assert str(data["reason"])!="incomplete"


def pilot(args):
    import numpy as np
    from threadpoolctl import threadpool_limits
    from maxkcut.io import load_graph
    from maxkcut.eva_numba import solve_eva_numba, load_eva_factor
    import experiment058_rounding as rounding
    from experiment052_rounding import unit, project, score, save

    if (os.getenv("RUNNER_NAME", "").lower() != "action-runner-maxkut" or
            os.getenv("COMPUTERNAME", "").upper() != "PCAG103A-15"):
        raise RuntimeError("Wrong physical PCAG103A-15 runner")
    if not args.archive_root.is_absolute():
        raise ValueError("VM archive must be an absolute durable path")
    data = source_archive(args.archive, download=False)
    rows, payloads = catalog(data)
    expected = json.loads(args.catalog.read_text(encoding="utf-8"))
    if expected["tar_sha256"] != sha(data) or expected["graphs"] != rows:
        raise RuntimeError("Input differs from hosted dataset audit")
    selected = [next(x for x in rows if x["family"] == family)
                for family in PILOT_FAMILIES]
    permanent = args.archive_root/"inputs"/"mac_all.tar.gz"
    permanent.parent.mkdir(parents=True, exist_ok=True)
    if permanent.exists() and sha(permanent.read_bytes()) != sha(data):
        raise RuntimeError("Existing durable archive differs from official preflight")
    if not permanent.exists(): permanent.write_bytes(data)
    args.output.mkdir(parents=True, exist_ok=True)
    threads = min(32, os.cpu_count() or 1)
    settings = dict(rounding.SETTINGS,
        protocol="experiment061-biqmac-pilot-v1", starts=args.starts, threads=threads,
        patience_directions=300, patience_parallel_batches=300,
        min_directions=10**12, min_wall_seconds=10**12,
        max_wall_seconds=1200, max_rounds=5000,
        checkpoint_rounds=25, checkpoint_seconds=60)
    records, failures = [], []
    def receipt(complete=False):
        write_json(args.output/"manifest.json", dict(
            protocol=settings["protocol"], settings=settings,
            source_commit=os.getenv("GITHUB_SHA"), machine=platform.node(),
            original_tar_sha256=sha(data), expected=len(selected)*args.starts*6,
            records=records, failures=failures, complete=complete))
    for graph_id, spec in enumerate(selected):
        name = spec["name"]
        try:
            folder = args.archive_root/"graphs"/name
            folder.mkdir(parents=True, exist_ok=True)
            input_file = folder/(name+".txt")
            if input_file.exists() and sha(input_file.read_bytes()) != spec["raw_sha256"]:
                raise RuntimeError("Historical source graph has changed")
            if not input_file.exists(): input_file.write_bytes(payloads[name])
            a = load_graph(input_file)
            if a.shape != (spec["n"], spec["n"]) or a.nnz != 2*spec["nonzero_edges"]:
                raise RuntimeError("Graph dimensions or signed edge identity changed")
            rank = int(np.ceil(np.sqrt(2*(spec["n"]+1))))
            factor = folder/"eva.npz"
            with threadpool_limits(limits=threads):
                y, state = solve_eva_numba(a, rank=rank, seed=2026,
                    checkpoint_path=factor, tolerance=1e-3, max_sweeps=10000,
                    checkpoint_every=10)
            if not state["converged"] or y.shape != (spec["n"],rank):
                raise RuntimeError("EVA did not converge; checkpoint retained")
            factor_sha = sha(factor.read_bytes())
            del y
            y, _ = load_eva_factor(factor)
            for start in range(args.starts):
                seed = [2026, 61, graph_id, start]
                normal = unit(np.random.default_rng([*seed,0]).standard_normal(rank))
                initial = (project(y,normal)>0).astype(np.uint8)
                initial_cut = float(score(a.indptr,a.indices,a.data,initial))
                for method in METHODS:
                    key = dict(protocol=settings["protocol"],graph=name,start=start,
                        method=method,rank=rank,graph_sha256=spec["raw_sha256"],
                        factor_sha256=factor_sha,source_sha="d9f491f4647d6d74aa1548699111cb6224fd721d",
                        runner_name=os.getenv("RUNNER_NAME"),settings=settings)
                    path = args.archive_root/"pilot"/name/f"{start:02d}"/(method+".npz")
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with threadpool_limits(limits=threads):
                        result = rounding.run_path(a,y,None,normal,initial,initial_cut,
                            method,[*seed,1],key,path,settings)
                    weighted_audit(result,a,initial_cut)
                    compact=args.output/f"{name}-{start:02d}-{method}.npz"
                    save(compact,{k:result[k] for k in
                        ("cut","best","wall_ns","cpu_ns","directions","intervals","candidate_cuts","candidate_intervals","candidate_valid","subbatch_widths","subbatch_ns","reason")})
                    records.append(dict(graph=name,family=spec["family"],start=start,
                        method=method,rank=rank,initial_cut=initial_cut,
                        best_cut=float(result["best"][-1]),rounds=len(result["best"])-1,
                        directions=int(result["directions"][-1]),
                        wall_seconds=float(result["wall_ns"][-1])/1e9,
                        reason=str(result["reason"]),source_graph_sha256=spec["raw_sha256"],
                        factor_sha256=factor_sha,raw_sha256=sha(path.read_bytes()),
                        file=compact.name,file_sha256=sha(compact.read_bytes())))
                    receipt()
                    print("RESULT",name,start,method,records[-1]["best_cut"],flush=True)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            failures.append(dict(graph=name,error=repr(exc)))
            receipt()
            break
    complete=not failures and len(records)==len(selected)*args.starts*6
    receipt(complete)
    if not complete:
        raise SystemExit("E061 pilot incomplete; VM checkpoints preserved")
    print("PASS E061 pilot:",len(records),"audited paths",flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=("audit","pilot"))
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--catalog",type=Path)
    parser.add_argument("--archive-root",type=Path)
    parser.add_argument("--starts",type=int,default=2)
    parser.add_argument("--download",action="store_true")
    args=parser.parse_args()
    if args.command=="audit": audit(args)
    else:
        if args.catalog is None or args.archive_root is None or not 1<=args.starts<=30:
            parser.error("pilot requires catalog, archive-root and 1..30 starts")
        pilot(args)
