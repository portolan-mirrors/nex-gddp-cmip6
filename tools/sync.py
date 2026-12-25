"""Follow NASA's buckets: rebuild and stage the catalog only when they change.

1. Download the state the published catalog was built from (``sync/`` in the
   bucket), unless ``--local-state``.
2. Probe (tools/upstream.py ``probe``, about 250 list requests): a new or
   removed prefix, a key after a prefix's last known key, a vanished last
   key, or a changed NetCDF md5 index. ``--full`` skips the probe and lists
   everything (the monthly run does, to catch a replaced object).
3. Nothing changed: stop. Exit 0 and write ``changed=false`` to
   ``$GITHUB_OUTPUT``.
4. Otherwise list both buckets in full, rebuild the overviews whose sources
   changed (and their thumbnails), and rebuild the tree. Write
   ``changed=true``. Publishing is the caller's step (tools/publish.py, then
   tools/publish_state.py), so a failed gate publishes nothing.

    python tools/sync.py [--local-state] [--full] [--force]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_catalog  # noqa: E402
import make_overview  # noqa: E402
import upstream  # noqa: E402
from common import STATE, WORK  # noqa: E402


def fingerprint(path: Path) -> set[tuple]:
    if not path.exists():
        return set()
    t = pq.read_table(path, columns=["key", "size", "etag"]).to_pylist()
    return {(r["key"], r["size"], r["etag"]) for r in t}


def output(**kv) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if out:
            with open(out, "a") as f:
                f.write(f"{k}={v}\n")


def overviews_json() -> None:
    """Gather the overview records into the published state."""
    recs = {p.stem: json.loads(p.read_text()) for p in sorted((WORK / "overviews").glob("*.json"))}
    (STATE / "overviews.json").write_text(json.dumps(recs, indent=1, sort_keys=True) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--local-state", action="store_true", help="use work/state as it is")
    ap.add_argument("--full", action="store_true", help="skip the probe; list everything")
    ap.add_argument("--force", action="store_true", help="rebuild even when nothing changed")
    a = ap.parse_args()
    if not a.local_state:
        build_catalog.download_published()
    if not (a.full or a.force):
        changes = upstream.probe()
        for c in changes:
            print(f"probe: {c}")
        if not changes:
            print("NASA's buckets are unchanged since the published state")
            output(changed="false")
            return 0
    before = {n: fingerprint(STATE / n) for n in ("cogs.parquet", "netcdf.parquet")}
    summary = upstream.full_listing()
    print(json.dumps(summary))
    after = {n: fingerprint(STATE / n) for n in before}
    diff = {n: (len(after[n] - before[n]), len(before[n] - after[n])) for n in before}
    for n, (added, removed) in diff.items():
        print(f"{n}: {added} new or replaced, {removed} gone")
    if not a.force and all(x == (0, 0) for x in diff.values()):
        # The probe saw a change that touches nothing this catalog indexes
        # (say, a NetCDF index revised for another model). Keep the new probe
        # state so the next run does not see it again.
        overviews_json()
        print("no indexed file changed; only the probe state moves")
        output(changed="state")
        return 0
    rebuilt = make_overview.run(force=a.force)
    if rebuilt:
        import subprocess
        build_catalog.build()  # writes the classes the thumbnails read
        subprocess.run([sys.executable, str(Path(__file__).with_name("make_thumbnail.py")), *rebuilt],
                       check=True)
    overviews_json()
    print(json.dumps(build_catalog.build()))
    output(changed="true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
