"""Shared constants and key parsers for the NEX-GDDP-CMIP6 mirror.

Two public, anonymous, us-west-2 buckets on the Registry of Open Data on AWS:

* ``nex-gddp-cmip6-cog``: NASA's COG subset (2 models, historical, SSP2-4.5,
  SSP5-8.5), the only data this catalog indexes item by item:

  - ``daily/<model>/<scenario>/<member>/<var>/<var>_day_<model>_<scenario>_<member>_<grid>_<YYYY>_<MM>_<DD>.tif``
  - ``monthly/CMIP6_ensemble_<stat>/<var>/<var>_month_ensemble-<stat>_<scenario>_<YYYYMM>.tif``
  - ``crossing/tas_CrossingYear_CMIP6_<scenario>.tif``

* ``nex-gddp-cmip6``: the full NetCDF archive (about 35 models, five
  experiments). Items link the yearly NetCDF each daily COG was cut from as a
  ``source`` asset, and the v2.0 revision of the same year where NASA has
  published one.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
STATE = WORK / "state"
CATALOG = ROOT / "catalog"

COG_BUCKET = "nex-gddp-cmip6-cog"
NC_BUCKET = "nex-gddp-cmip6"
REGION = "us-west-2"
COG_HTTPS = f"https://{COG_BUCKET}.s3.{REGION}.amazonaws.com"
NC_HTTPS = f"https://{NC_BUCKET}.s3.{REGION}.amazonaws.com"
NC_PREFIX = "NEX-GDDP-CMIP6/"
NC_MD5_INDEXES = ("index_md5.txt", "index_v1.1_md5.txt", "index_v1.2_md5.txt",
                  "index_v2.0_md5.txt")

PUBLIC_BASE = "https://data.source.coop/portolan-mirrors/nex-gddp-cmip6"
REPO_URL = "https://github.com/portolan-mirrors/nex-gddp-cmip6"
HOST_URL = "https://source.coop/portolan-mirrors/nex-gddp-cmip6"
BROWSER = "https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6"
CONTACT = "nissim@radiant.earth"
ISSUE_URL = "https://github.com/portolan-sdi/portolan-data/issues/109"

BBOX = [-180.0, -60.0, 180.0, 90.0]

DAILY_RE = re.compile(
    r"^daily/(?P<model>[^/]+)/(?P<scenario>[^/]+)/(?P<member>[^/]+)/(?P<var>[^/]+)/"
    r"(?P=var)_day_(?P=model)_(?P=scenario)_(?P=member)_(?P<grid>[^_/]+)_"
    r"(?P<y>\d{4})_(?P<m>\d{2})_(?P<d>\d{2})\.tif$")
MONTHLY_RE = re.compile(
    r"^monthly/CMIP6_ensemble_(?P<stat>[^/]+)/(?P<var>[^/]+)/"
    r"(?P=var)_month_ensemble-(?P=stat)_(?P<scenario>[^_/]+)_(?P<y>\d{4})(?P<m>\d{2})\.tif$")
CROSSING_RE = re.compile(r"^crossing/tas_CrossingYear_CMIP6_(?P<scenario>[^_/]+)\.tif$")
NC_RE = re.compile(
    r"^NEX-GDDP-CMIP6/(?P<model>[^/]+)/(?P<scenario>[^/]+)/(?P<member>[^/]+)/(?P<var>[^/]+)/"
    r"(?P=var)_day_(?P=model)_(?P=scenario)_(?P=member)_(?P<grid>[^_/]+)_(?P<y>\d{4})"
    r"(?:_v(?P<version>\d+\.\d+))?\.nc$")


# Decade classes of the crossing-year overviews (tools/make_overview.py
# classes the pixels, tools/build_catalog.py labels them). 2101 is its own
# class (its meaning is undocumented; possibly not crossed by 2100).
CROSSING_EDGES = [2020, 2030, 2040, 2050, 2060, 2070, 2080, 2090, 2101]

# Tracked in git, so a build from a clean checkout reproduces the tracked
# collection JSON: the overview records (sources digest, definition, and the
# size and MD5 of each overview COG) and the per-collection `updated` stamps.
RECORDS = ROOT / "tools" / "overviews.json"
STAMPS = ROOT / "tools" / "updated.json"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def save_json(path: Path, obj: dict) -> None:
    path.write_text(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def sources_digest(rows: list[dict]) -> str:
    """MD5 over the sorted ``key etag`` lines of an overview's source COGs."""
    import hashlib
    text = "\n".join(f"{r['key']} {r['etag']}" for r in sorted(rows, key=lambda r: r["key"]))
    return hashlib.md5(text.encode()).hexdigest()


def variables() -> dict:
    """tools/variables.json: name, unit, render ramp and overview classes."""
    return json.loads((ROOT / "tools" / "variables.json").read_text())


SCENARIOS = {
    "historical": "Historical (1950-2014)",
    "ssp245": "SSP2-4.5 (2015-2100)",
    "ssp585": "SSP5-8.5 (2015-2100)",
}
STATS = {"median": "ensemble median", "p10": "ensemble 10th percentile",
         "p90": "ensemble 90th percentile"}


def parse_cog(key: str) -> dict | None:
    """The fields of one COG key, or None for a key this catalog ignores."""
    if m := DAILY_RE.match(key):
        g = m.groupdict()
        return {"kind": "daily", "model": g["model"], "scenario": g["scenario"],
                "member": g["member"], "grid": g["grid"], "var": g["var"],
                "year": int(g["y"]), "month": int(g["m"]), "day": int(g["d"])}
    if m := MONTHLY_RE.match(key):
        g = m.groupdict()
        return {"kind": "monthly", "stat": g["stat"], "scenario": g["scenario"],
                "var": g["var"], "year": int(g["y"]), "month": int(g["m"])}
    if m := CROSSING_RE.match(key):
        return {"kind": "crossing", "scenario": m["scenario"], "var": "tas"}
    return None


def parse_nc(key: str) -> dict | None:
    if m := NC_RE.match(key):
        g = m.groupdict()
        return {"model": g["model"], "scenario": g["scenario"], "member": g["member"],
                "var": g["var"], "grid": g["grid"], "year": int(g["y"]),
                "version": g["version"] or "1.0"}
    return None


def md5_multihash(md5_hex: str) -> str:
    """file:checksum for an MD5 (multihash code 0xd5 as varint d501, length 0x10)."""
    return "d50110" + md5_hex.lower()


def write_json(path: Path, obj) -> bool:
    """Write pretty JSON when it changed. Returns True when it wrote."""
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == text:
        return False
    path.write_text(text)
    return True
