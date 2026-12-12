"""Read-only input preflight for Experiment038 Parallel HS32.

Run from the isolated checkout. No new SDP, no archive mutation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

E37 = Path("results/gset/experiment037-best-known-dashboards/full/data/storage_manifest.json")
E38 = Path("results/gset/experiment038-patience300/full/data")
INVENTORY = Path("results/gset/experiment021-complete-71-gset/inventory.json")
REFERENCE = Path("documents/presentations/data/experiment025_gset_reference_snapshot_2026-11-05.csv")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def local_path(value):
    return Path(value.replace("\\", "/"))


def require_files(paths):
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing frozen inputs:\n" + "\n".join(missing))


def main(archive_root=None, source=None):
    require_files([INVENTORY, E37, E38 / "storage_manifest.json",
                   E38 / "per_start_policy.csv", REFERENCE])
    inventory = read(INVENTORY)
    records = inventory["records"]
    if len(records) != 71 or len({r["graph"] for r in records}) != 71 or inventory["missing_factors"]:
        raise ValueError("Invalid frozen graph inventory")
    paths = []
    for row in records:
        folder = local_path(row["factor_source"])
        graph = row["graph"]
        paths.extend([local_path(row["graph_path"]),
                      folder / "factors" / (graph + ".npz"),
                      folder / "cases" / (graph + ".json")])
    require_files(paths)
    print("PASS all 71 frozen input paths", flush=True)
    if archive_root is not None:
        if not archive_root.is_dir():
            raise FileNotFoundError(f"Experiment038 archive root unavailable: {archive_root}")
        print("Experiment038 archive root:", archive_root, flush=True)
        print("Existing archive directories:", sorted(p.name for p in archive_root.iterdir() if p.is_dir()), flush=True)
        historical = local_path(read(E38 / "storage_manifest.json")["root"])
        print("Historical E038 root:", historical, "exists:", historical.is_dir(), flush=True)
    if source is not None:
        committed = read(E37)
        vm = read(source / "storage_manifest.json")
        expected = {x["path"]: x["sha256"] for x in committed["files"]}
        actual = {x["path"]: x["sha256"] for x in vm["files"]}
        if actual != expected:
            raise ValueError("E037 VM and committed checksum inventories differ")
        require_files([source / x for x in expected])
        print("PASS historical E037 archive file inventory:", source, flush=True)
        # Exact trajectory and manifest hashes are checked in the patience driver.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    main(args.archive_root, args.source)
