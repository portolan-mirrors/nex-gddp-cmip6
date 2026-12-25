#!/usr/bin/env python3
"""Upload the state the published catalog was built from.

Writes ``work/state/{cogs.parquet,netcdf.parquet,probe.json}`` to
``<write_prefix>/sync/``, one file at a time and in that order, with
probe.json last: tools/sync.py probes against it, so a run that fails part
way leaves an old probe state and the next sync sees the change again.
tools/build_catalog.py --from-published rebuilds the tree from the listings
(the overview records and the ``updated`` stamps are tracked in git). Run it
only after tools/publish.py --confirm succeeded: the state must never get
ahead of the published catalog, or the next sync would see no change and
skip a republish.

Run: .venv/bin/python tools/publish_state.py [--via-proxy] --confirm
"""
from __future__ import annotations

import argparse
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
    session = publish.aws_session(config)
    for p in paths:  # in order, so probe.json goes only after the listings
        failed = publish.upload_all(session, bucket, [publish.Upload(
            p, f"{prefix}/sync/{p.name}", TYPES[p.suffix])], config)
        if failed:
            sys.exit(f"upload failed: {failed}; probe.json was not replaced, so the "
                     "next sync retries")
    print("uploaded the sync state")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
