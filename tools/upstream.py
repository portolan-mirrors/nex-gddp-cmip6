"""List NASA's two NEX-GDDP-CMIP6 buckets anonymously and keep the state.

Every call is an unsigned S3 request to a public us-west-2 bucket: no bytes
of data are read, only listings and the small md5 index files.

State, under ``work/state/`` and published under ``sync/``:

* ``cogs.parquet``: one row per COG under ``daily/``, ``monthly/`` and
  ``crossing/`` (key, size, ETag, LastModified). Every COG is a single-part
  upload, so its ETag is its MD5; the build refuses one that is not.
* ``netcdf.parquet``: one row per NetCDF of the models the COG subset holds
  (key, size, ETag, LastModified, and the MD5 from NASA's ``index_*md5.txt``).
* ``probe.json``: what ``probe`` compares: the leaf prefixes of the COG
  bucket with their last key and count, and the ETags of NASA's md5 indexes.

    python tools/upstream.py list            # full listing, about 2 minutes
    python tools/upstream.py probe           # exit 0 unchanged, 3 changed
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (COG_BUCKET, NC_BUCKET, NC_MD5_INDEXES, NC_PREFIX, REGION,  # noqa: E402
                    STATE, parse_cog, parse_nc)

WORKERS = 16
COG_ROOTS = ("daily/", "monthly/", "crossing/")


def s3():
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config
    return boto3.client("s3", region_name=REGION, config=Config(
        signature_version=UNSIGNED, max_pool_connections=WORKERS * 2,
        retries={"max_attempts": 10, "mode": "standard"}))


def leaves(client, bucket: str, prefix: str) -> list[str]:
    """Every prefix under ``prefix`` that holds objects and no sub-prefix.

    In both of NASA's buckets a folder holds either sub-folders or files,
    never both, so a folder whose first page of a delimited listing has no
    sub-prefix and some keys is a leaf; its files are not paged through here.
    """
    out, todo = [], [prefix]
    while todo:
        p = todo.pop()
        resp = client.list_objects_v2(Bucket=bucket, Prefix=p, Delimiter="/", MaxKeys=1000)
        subs = [c["Prefix"] for c in resp.get("CommonPrefixes", [])]
        token = resp.get("NextContinuationToken") if subs else None
        while token:
            r = client.list_objects_v2(Bucket=bucket, Prefix=p, Delimiter="/",
                                       ContinuationToken=token, MaxKeys=1000)
            subs += [c["Prefix"] for c in r.get("CommonPrefixes", [])]
            token = r.get("NextContinuationToken")
        if subs:
            todo += subs
        elif resp.get("KeyCount", len(resp.get("Contents", []))):
            out.append(p)
    return sorted(out)


def list_prefix(client, bucket: str, prefix: str) -> list[dict]:
    rows = []
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
        for o in page.get("Contents", []):
            rows.append({"key": o["Key"], "size": o["Size"], "etag": o["ETag"].strip('"'),
                         "last_modified": o["LastModified"].strftime("%Y-%m-%dT%H:%M:%SZ")})
    return rows


def list_many(client, bucket: str, prefixes: list[str]) -> list[dict]:
    with ThreadPoolExecutor(WORKERS) as ex:
        parts = list(ex.map(lambda p: list_prefix(client, bucket, p), prefixes))
    return [r for part in parts for r in part]


def cog_leaves(client) -> list[str]:
    out = []
    for root in COG_ROOTS:
        out += leaves(client, COG_BUCKET, root)
    return out


def md5_indexes(client) -> tuple[dict[str, str], dict[str, str]]:
    """(key -> md5 from NASA's index files, index name -> ETag)."""
    md5, etags = {}, {}
    root = client.list_objects_v2(Bucket=NC_BUCKET, Delimiter="/")
    names = sorted(o["Key"] for o in root.get("Contents", [])
                   if o["Key"].startswith("index") and o["Key"].endswith("_md5.txt"))
    missing = set(NC_MD5_INDEXES) - set(names)
    if missing:
        raise SystemExit(f"NASA's md5 index files are gone: {sorted(missing)}")
    for name in names:
        obj = client.get_object(Bucket=NC_BUCKET, Key=name)
        etags[name] = obj["ETag"].strip('"')
        for line in obj["Body"].read().decode().splitlines():
            parts = line.split()
            if len(parts) == 2:
                md5[parts[1]] = parts[0].lower()
    return md5, etags


def full_listing(client=None) -> dict:
    """List both buckets; write cogs.parquet, netcdf.parquet and probe.json."""
    client = client or s3()
    lv = cog_leaves(client)
    cogs = [r for r in list_many(client, COG_BUCKET, lv) if parse_cog(r["key"])]
    if len(cogs) < 1_000_000:
        raise SystemExit(f"the COG listing holds only {len(cogs)} COGs; refusing")
    models = sorted({parse_cog(r["key"])["model"] for r in cogs
                     if parse_cog(r["key"])["kind"] == "daily"})
    nc_leaves = []
    for m in models:
        nc_leaves += leaves(client, NC_BUCKET, f"{NC_PREFIX}{m}/")
    md5, index_etags = md5_indexes(client)
    ncs = [r for r in list_many(client, NC_BUCKET, nc_leaves) if parse_nc(r["key"])]
    for r in ncs:
        r["md5"] = md5.get(r["key"])
    STATE.mkdir(parents=True, exist_ok=True)
    write_table(STATE / "cogs.parquet", cogs)
    write_table(STATE / "netcdf.parquet", ncs)
    probe = probe_state(client, lv, cogs, index_etags)
    (STATE / "probe.json").write_text(json.dumps(probe, indent=1, sort_keys=True) + "\n")
    return {"cogs": len(cogs), "netcdf": len(ncs), "leaves": len(lv),
            "netcdf_without_md5": sum(r["md5"] is None for r in ncs)}


def write_table(path: Path, rows: list[dict]) -> None:
    rows = sorted(rows, key=lambda r: r["key"])
    pq.write_table(pa.Table.from_pylist(rows), path, compression="zstd")


def probe_state(client, lv: list[str], cogs: list[dict], index_etags: dict) -> dict:
    by_leaf: dict[str, list[str]] = {}
    for r in cogs:
        by_leaf.setdefault(r["key"].rsplit("/", 1)[0] + "/", []).append(r["key"])
    return {"leaves": {p: {"count": len(by_leaf.get(p, [])),
                           "last": max(by_leaf[p]) if by_leaf.get(p) else ""} for p in lv},
            "md5_indexes": index_etags}


def probe(client=None, state: Path | None = None) -> list[str]:
    """Cheap change check against probe.json: about 250 requests, no listing
    of the 1.6 million COGs. Finds a new leaf prefix, a leaf that lost its
    last key, a key past a leaf's last key, and a changed md5 index (NASA
    adds an index with each NetCDF revision). Returns what changed."""
    client = client or s3()
    state = state or STATE / "probe.json"
    if not state.exists():
        return ["no probe state"]
    old = json.loads(state.read_text())
    changes = []
    lv = cog_leaves(client)
    for p in sorted(set(lv) ^ set(old["leaves"])):
        changes.append(f"leaf {'added' if p in lv else 'removed'}: {p}")

    def check(p: str) -> str | None:
        last = old["leaves"][p]["last"]
        after = client.list_objects_v2(Bucket=COG_BUCKET, Prefix=p, StartAfter=last, MaxKeys=1)
        if after.get("KeyCount", 0):
            return f"new key after {last}: {after['Contents'][0]['Key']}"
        head = client.list_objects_v2(Bucket=COG_BUCKET, Prefix=last, MaxKeys=1)
        if not head.get("KeyCount", 0):
            return f"last key gone: {last}"
        return None

    with ThreadPoolExecutor(WORKERS) as ex:
        changes += [c for c in ex.map(check, sorted(set(lv) & set(old["leaves"]))) if c]
    root = client.list_objects_v2(Bucket=NC_BUCKET, Delimiter="/")
    now = {o["Key"]: o["ETag"].strip('"') for o in root.get("Contents", [])
           if o["Key"].startswith("index") and o["Key"].endswith("_md5.txt")}
    for name in sorted(set(now) | set(old["md5_indexes"])):
        if now.get(name) != old["md5_indexes"].get(name):
            changes.append(f"md5 index changed: {name}")
    return changes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["list", "probe"])
    ap.add_argument("--state", type=Path, help="probe.json to compare with")
    a = ap.parse_args()
    if a.command == "list":
        print(json.dumps(full_listing()))
        return 0
    changes = probe(state=a.state)
    for c in changes:
        print(c)
    if not changes:
        print("unchanged")
    return 3 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
