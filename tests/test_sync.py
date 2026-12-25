#!/usr/bin/env python3
"""Change detection, state checks and publish refusals, offline.

The probe runs against a fake S3 client that answers like the COG bucket:
an unchanged bucket must report nothing, and a new day, a new prefix, a
vanished last key or a revised NetCDF md5 index must each be reported.

Run: python3 tests/test_sync.py
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_catalog  # noqa: E402
import preflight  # noqa: E402
import sync  # noqa: E402
import upstream  # noqa: E402
from common import parse_cog, parse_nc, sources_digest  # noqa: E402

failures: list[str] = []


def check(cond: bool, what: str) -> None:
    print(f"{'ok  ' if cond else 'FAIL'} {what}")
    if not cond:
        failures.append(what)


LEAF = "daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/"
K1 = LEAF + "tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2100_12_30.tif"
K2 = LEAF + "tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2100_12_31.tif"


class FakeS3:
    def __init__(self, keys, indexes):
        self.keys, self.indexes = sorted(keys), indexes

    def list_objects_v2(self, Bucket, Prefix="", Delimiter=None, MaxKeys=1000,
                        StartAfter="", ContinuationToken=None):
        if Bucket == upstream.NC_BUCKET:
            return {"Contents": [{"Key": k, "ETag": f'"{e}"'} for k, e in self.indexes.items()]}
        keys = [k for k in self.keys if k.startswith(Prefix) and k > StartAfter]
        if Delimiter:
            subs = sorted({Prefix + k[len(Prefix):].split("/", 1)[0] + "/"
                           for k in keys if "/" in k[len(Prefix):]})
            if subs:
                return {"CommonPrefixes": [{"Prefix": s} for s in subs]}
            return {"Contents": [{"Key": k} for k in keys[:MaxKeys]], "KeyCount": min(len(keys), MaxKeys)}
        got = keys[:MaxKeys]
        return {"Contents": [{"Key": k} for k in got], "KeyCount": len(got)}


def probe(keys, indexes, state):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "probe.json"
        p.write_text(json.dumps(state))
        return upstream.probe(FakeS3(keys, indexes), p)


IDX = {"index_md5.txt": "a", "index_v2.0_md5.txt": "b"}
state = {"leaves": {LEAF: {"count": 2, "last": K2}}, "md5_indexes": IDX}
check(probe([K1, K2], IDX, state) == [], "an unchanged bucket reports nothing")
new_day = LEAF + "tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2101_01_01.tif"
check(any("new key" in c for c in probe([K1, K2, new_day], IDX, state)), "a new day is found")
check(any("last key gone" in c for c in probe([K1], IDX, state)), "a vanished last key is found")
other = "daily/GFDL-CM4/ssp370/r1i1p1f1/tasmax/x.tif"
check(any("leaf added" in c for c in probe([K1, K2, other], IDX, state)), "a new prefix is found")
check(any("md5 index changed" in c for c in probe([K1, K2], dict(IDX, **{"index_v2.0_md5.txt": "c"}), state)),
      "a revised NetCDF md5 index is found")
check(any("md5 index changed" in c for c in probe([K1, K2], dict(IDX, **{"index_v2.1_md5.txt": "d"}), state)),
      "a new NetCDF md5 index is found")

# key parsing
f = parse_cog(K2)
check(f and f["kind"] == "daily" and f["year"] == 2100 and f["day"] == 31, "a daily key parses")
f = parse_cog("monthly/CMIP6_ensemble_p10/sfcWind/sfcWind_month_ensemble-p10_ssp585_209912.tif")
check(f and f["kind"] == "monthly" and f["stat"] == "p10" and f["var"] == "sfcWind", "a monthly key parses")
check(parse_cog("crossing/tas_CrossingYear_CMIP6_ssp245.tif")["kind"] == "crossing", "a crossing key parses")
check(parse_cog("index.html") is None, "the bucket's index.html is ignored")
n = parse_nc("NEX-GDDP-CMIP6/GISS-E2-1-G/ssp245/r1i1p1f2/pr/pr_day_GISS-E2-1-G_ssp245_r1i1p1f2_gn_2050_v2.0.nc")
check(n and n["version"] == "2.0" and n["year"] == 2050, "a NetCDF revision parses")
check(parse_nc("NEX-GDDP-CMIP6/GISS-E2-1-G/ssp245/r1i1p1f2/pr/pr_day_GISS-E2-1-G_ssp245_r1i1p1f2_gn_2050.nc")["version"] == "1.0",
      "an unsuffixed NetCDF is v1.0")

# state checks
cogs = [{"key": K2, "size": 1, "etag": "0" * 32}] * 1_000_000
check(build_catalog.state_problems(cogs, []) == [], "a clean state has no problem")
bad = cogs + [{"key": K1, "size": 1, "etag": "abc-2"}]
check(any("multipart" in p for p in build_catalog.state_problems(bad, [])),
      "a multipart COG ETag is refused (its MD5 is unknown)")
check(any("no MD5" in p for p in build_catalog.state_problems(cogs, [{"key": "x.nc", "md5": None}])),
      "a NetCDF without an MD5 is refused")
check(any("only" in p for p in build_catalog.state_problems(cogs[:10], [])), "a truncated listing is refused")

# updated stamps move only with their inputs
st = {}
first = build_catalog.stamp_for(st, "tas", "fp1", "2026-01-01T00:00:00Z")
check(build_catalog.stamp_for(st, "tas", "fp1", "2027-01-01T00:00:00Z") == first, "same inputs keep updated")
check(build_catalog.stamp_for(st, "tas", "fp2", "2027-01-01T00:00:00Z") != first, "new inputs move updated")

# day numbers on the archive's 365_day calendar (no 29 February)
import datetime as dt  # noqa: E402
for d, want in [((2052, 2, 28), 59), ((2052, 3, 1), 60), ((2052, 12, 31), 365),
                ((2051, 3, 1), 60), ((2000, 12, 31), 365), ((1900, 3, 1), 60)]:
    got = build_catalog.noleap_doy(dt.datetime(*d))
    check(got == want, f"noleap_doy{d} is {want} (got {got})")

# the overview sources digest does not depend on row order
rows = [{"key": "a", "etag": "1"}, {"key": "b", "etag": "2"}]
check(sources_digest(rows) == sources_digest(rows[::-1]), "the sources digest ignores order")
check(sources_digest(rows) != sources_digest([rows[0], {"key": "b", "etag": "3"}]),
      "the sources digest moves with an ETag")

# a NetCDF MD5 revised in NASA's index, with the file unchanged, is a change
with tempfile.TemporaryDirectory() as tmp:
    import pyarrow as pa  # noqa: E402
    import pyarrow.parquet as pq  # noqa: E402
    a, b = Path(tmp) / "a.parquet", Path(tmp) / "b.parquet"
    pq.write_table(pa.table({"key": ["x.nc"], "size": [1], "etag": ["e-2"], "md5": ["00"]}), a)
    pq.write_table(pa.table({"key": ["x.nc"], "size": [1], "etag": ["e-2"], "md5": ["ff"]}), b)
    check(sync.fingerprint(a) != sync.fingerprint(b), "an MD5-only revision changes the fingerprint")

# the state upload order puts probe.json last
check(build_catalog.SYNC_FILES[-1] == "probe.json", "probe.json is uploaded last")

# preflight
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    (base / "catalog.json").write_text(json.dumps({"id": "other", "links": []}))
    (base / "stray").mkdir()
    found = preflight.problems(base)
    check(any("not 'nex-gddp-cmip6'" in p for p in found), "preflight refuses a foreign root")
    check(any("stray/" in p for p in found), "preflight refuses a directory the root does not link")

if failures:
    sys.exit(1)
print("sync checks passed")
