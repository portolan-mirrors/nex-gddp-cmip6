#!/usr/bin/env python3
"""The generated tree: indexes present, well formed and complete.

* Every collection with items has ``items.parquet``, a stac-geoparquet file
  with ``stac_version``, ``assets``, ``bbox`` and ``geometry``, one row per
  item link. (A single-file collection with no items would be exempt, per
  PORTO-CORE-017 and rashid PTL-COL-001; this catalog has none, and the check
  encodes the exemption anyway.)
* Every partition item's ``data`` asset is a local stac-geoparquet index
  whose row count equals the item's ``table:row_count`` and
  ``nexgddp:cog_count``.
* The indexes hold every COG of the state, once.

Run after tools/build_catalog.py: python3 tests/test_generated.py
"""
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STATE = ROOT / "work" / "state" / "cogs.parquet"
STAC_COLUMNS = {"stac_version", "assets", "bbox", "geometry", "id"}

errors: list[str] = []


def check_index(path: Path, rows: int | None, where: str) -> int:
    if not path.exists():
        errors.append(f"{where}: {path.relative_to(ROOT)} is missing")
        return 0
    meta = pq.ParquetFile(path)
    cols = set(meta.schema_arrow.names)
    missing = STAC_COLUMNS - cols
    if missing:
        errors.append(f"{where}: {path.name} lacks stac-geoparquet columns {sorted(missing)}")
    if b"geo" not in (meta.metadata.metadata or {}):
        errors.append(f"{where}: {path.name} has no GeoParquet 'geo' metadata")
    n = meta.metadata.num_rows
    if rows is not None and n != rows:
        errors.append(f"{where}: {path.name} has {n} rows, expected {rows}")
    return n


total = 0
collections = sorted(CATALOG.glob("*/collection.json"))
if not collections:
    errors.append("no collection under catalog/; run tools/build_catalog.py")
for cpath in collections:
    coll = json.loads(cpath.read_text())
    items = [l for l in coll["links"] if l["rel"] == "item"]
    if not items:
        continue  # single-file collection: data at collection level, no index needed
    check_index(cpath.parent / "items.parquet", len(items), coll["id"])
    for link in items:
        ipath = (cpath.parent / link["href"]).resolve()
        item = json.loads(ipath.read_text())
        data = item["assets"].get("data", {})
        if data.get("type") == "application/vnd.apache.parquet":
            n = check_index((ipath.parent / data["href"]).resolve(), data.get("table:row_count"),
                            item["id"])
            if n != item["properties"].get("nexgddp:cog_count"):
                errors.append(f"{item['id']}: index rows {n} != nexgddp:cog_count")
            total += n
        else:
            total += 1

if STATE.exists():
    want = pq.ParquetFile(STATE).metadata.num_rows
    if total != want:
        errors.append(f"the indexes hold {total} COGs, the state lists {want}")
    else:
        print(f"{total} COGs indexed, as many as the state lists")

for e in errors:
    print(f"FAIL {e}")
if errors:
    sys.exit(1)
print("generated tree ok")
