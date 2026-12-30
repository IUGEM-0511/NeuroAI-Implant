"""Download exact upstream CPU code and a locked public FALCON H1 snapshot.

No data or third-party source code is committed to this project.
Only download assets listed by the public DANDI API; verify pinned hashes.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import argparse
import hashlib
import json
import time

UPSTREAM_COMMIT = "770c9b9597b8f58bf67b5a9ec6401ef705a2cb0f"
UPSTREAM_ROOT = f"https://raw.githubusercontent.com/snel-repo/falcon-challenge/{UPSTREAM_COMMIT}/"
DANDI_ROOT = "https://api.dandiarchive.org/api/dandisets/000954/versions/draft/assets/"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOCK = ROOT / "benchmarks/h1-v020-lock.json"

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()

def fetch(url, path, expected_size, expected_hash):
    path = Path(path)
    if path.exists() and path.stat().st_size == expected_size and digest(path) == expected_hash:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response, partial.open("wb") as f:
                for block in iter(lambda: response.read(1024**2), b""):
                    f.write(block)
            if partial.stat().st_size != expected_size or digest(partial) != expected_hash:
                raise ValueError(f"Snapshot hash/size mismatch: {path}; do not silently substitute data")
            partial.replace(path)
            return
        except Exception:
            if attempt == 2:
                partial.unlink(missing_ok=True)
                raise
            time.sleep(2)

def verify(root, lock):
    root = Path(root)
    for group, folder in (("assets", "raw"), ("reference_files", "reference")):
        for item in lock[group]:
            p = root / folder / item["path"]
            if not p.is_file() or p.stat().st_size != item["size"] or digest(p) != item["sha256"]:
                raise ValueError(f"Missing or changed locked input: {p}")

def download(root, lock_path=DEFAULT_LOCK):
    root = Path(root)
    lock = json.loads(Path(lock_path).read_text())
    if lock["reference_commit"] != UPSTREAM_COMMIT or lock["dandiset"] != "000954":
        raise ValueError("Unexpected lock identity")
    jobs = []
    for item in lock["assets"]:
        jobs.append((DANDI_ROOT + item["asset_id"] + "/download/", root/"raw"/item["path"], item["size"], item["sha256"]))
    for item in lock["reference_files"]:
        jobs.append((UPSTREAM_ROOT + item["path"], root/"reference"/item["path"], item["size"], item["sha256"]))
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda args: fetch(*args), jobs))
    verify(root, lock)
    print(f"Verified {len(lock['assets'])} NWB files and {len(lock['reference_files'])} upstream files")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("data/h1-v020"))
    p.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    a = p.parse_args()
    download(a.root, a.lock)

if __name__ == "__main__":
    main()
