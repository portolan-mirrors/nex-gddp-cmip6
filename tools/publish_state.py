#!/usr/bin/env python3
"""Upload the state the published catalog was built from.

Writes ``work/state/{cogs.parquet,netcdf.parquet,probe.json,updated.json,
overviews.json}`` to ``<write_prefix>/sync/``. tools/sync.py probes against it
and tools/build_catalog.py --from-published rebuilds the tree from it. Run it
only after tools/publish.py --confirm succeeded: the state must never get
ahead of the published catalog, or the next sync would see no change and
skip a republish.

Run: .venv/bin/python tools/publish_state.py [--via-proxy] --confirm
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import publish

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_catalog import SYNC_FILES, load_state, state_problems  # noqa: E402
from common import STATE  # noqa: E402

TYPES = {".parquet": "application/vnd.apache.parquet", ".json": "application/json"}


def checked() -> list[Path]:
    paths = [STATE / n for n in SYNC_FILES]
    missing = [p.name for p in paths if not p.exists()]
    if missing:
        sys.exit(f"missing state files {missing}; run tools/sync.py first")
    found = state_problems(*load_state())
    if found:
        sys.exit(f"the state is not publishable: {found[:5]}")
    recs = json.loads((STATE / "overviews.json").read_text())
    if not recs:
        sys.exit("overviews.json holds no overview record")
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--confirm", action="store_true", help="actually upload")
    parser.add_argument("--via-proxy", action="store_true",
                        help="write through data.source.coop (see publish.py)")
    args = parser.parse_args()
    config = publish.load_config()
    if args.via_proxy:
        config = publish.via_proxy(config)
    bucket, prefix = publish.split_s3_uri(config["write_prefix"])
    paths = checked()
    for p in paths:
        print(f"  {'upload' if args.confirm else 'would upload'}  s3://{bucket}/{prefix}/sync/{p.name}")
    if not args.confirm:
        print("dry run. re-run with --confirm to upload.")
        return 0
    client = publish.s3_client(publish.aws_session(config), config)
    for p in paths:
        client.upload_file(str(p), bucket, f"{prefix}/sync/{p.name}",
                           ExtraArgs={"ContentType": TYPES[p.suffix]})
    print("uploaded the sync state")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
