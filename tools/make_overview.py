"""Build each collection's overview COGs from NASA's monthly ensemble COGs.

Every overview is a 30-year mean over the monthly ``ensemble-median`` COGs
(``monthly/CMIP6_ensemble_median/<var>/``), at the data's own 0.25 degree
grid, so it is full resolution, not a coarse preview:

* ``baseline``: 1985-2014 (historical), for every variable;
* ``change``: 2070-2099 under SSP5-8.5 minus the baseline (NASA's monthly
  SSP series end in 2099) (tas, tasmax,
  tasmin in K, pr in percent), where ``tools/variables.json`` asks for it.

Each is classed by the edges in ``tools/variables.json`` into a uint8 COG
(class 1..N, 0 = no data) that carries its classes and colours, plus a float32
copy under ``work/overviews/``. Each overview's record in the tracked
``tools/overviews.json`` holds a digest of its source keys and ETags, its
definition, and the size and MD5 of the COG it wrote; an overview whose
sources and definition did not change is not rebuilt, and its name is
not printed; tools/sync.py re-renders the thumbnails of the collections
whose overview was rebuilt.

    python tools/make_overview.py [--var tas] [--force]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (CATALOG, COG_HTTPS, CROSSING_EDGES, RECORDS, STATE, WORK,  # noqa: E402
                    load_json, md5_multihash, parse_cog, save_json, sources_digest, variables)

OUT = WORK / "overviews"
PERIODS = {"baseline": ("historical", 1985, 2014), "future": ("ssp585", 2070, 2099)}


def sources(cogs: list[dict], var: str, scenario: str, y0: int, y1: int) -> list[dict]:
    out = []
    for r in cogs:
        f = parse_cog(r["key"])
        if (f and f["kind"] == "monthly" and f["stat"] == "median" and f["var"] == var
                and f["scenario"] == scenario and y0 <= f["year"] <= y1):
            out.append(r)
    years: dict[int, int] = {}
    for r in out:
        y = parse_cog(r["key"])["year"]
        years[y] = years.get(y, 0) + 1
    partial = [y for y, n in years.items() if n != 12]
    missing = sorted(set(range(y0, y1 + 1)) - set(years))
    # NASA's monthly SSP series stop in 2099 and two of them lack a year
    # (tas SSP5-8.5 2096, tasmin SSP5-8.5 2093): take the mean over the
    # years present, and refuse more than two missing or any partial year.
    if partial or len(missing) > 2:
        raise SystemExit(f"{var} {scenario} {y0}-{y1}: partial years {partial}, "
                         f"missing years {missing}")
    return sorted(out, key=lambda r: r["key"])


def mean_of(rows: list[dict]) -> tuple[np.ndarray, dict]:
    def read(r):
        with rasterio.open(f"/vsicurl/{COG_HTTPS}/{r['key']}") as ds:
            return ds.read(1, masked=True).astype("float64"), ds.profile
    with ThreadPoolExecutor(16) as ex:
        arrs = list(ex.map(read, rows))
    profile = arrs[0][1]
    stack = np.ma.stack([a for a, _ in arrs])
    return np.ma.mean(stack, axis=0), profile


def classify(arr: np.ma.MaskedArray, edges: list[float]) -> np.ndarray:
    """Class 1..len(edges)+1 by ``edges`` (lower bound inclusive); 0 = no data."""
    out = (np.digitize(arr.filled(np.nan), edges) + 1).astype("uint8")
    out[np.ma.getmaskarray(arr) | ~np.isfinite(arr.filled(np.nan))] = 0
    return out


def write_cog(arr: np.ndarray, profile: dict, path: Path, dtype: str, nodata) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.tif"
        p = {"driver": "GTiff", "height": arr.shape[0], "width": arr.shape[1], "count": 1,
             "dtype": dtype, "crs": profile["crs"], "transform": profile["transform"],
             "nodata": nodata}
        with rasterio.open(raw, "w", **p) as ds:
            ds.write(arr.astype(dtype), 1)
        resampling = "MODE" if dtype == "uint8" else "AVERAGE"
        subprocess.run(["gdal_translate", "-q", "-of", "COG", "-co", "COMPRESS=DEFLATE",
                        "-co", "BLOCKSIZE=512", "-co", f"RESAMPLING={resampling}",
                        "-co", "STATISTICS=YES", str(raw), str(path)], check=True)
    for aux in path.parent.glob(path.name + ".aux.xml"):
        aux.unlink()


def file_fields(path: Path) -> dict:
    import hashlib
    h = hashlib.md5(path.read_bytes()).hexdigest()
    return {"file:size": path.stat().st_size, "file:checksum": md5_multihash(h)}


def core(rec: dict | None) -> dict | None:
    """A record without what the build measured (the files it wrote, the
    value summary the docs quote)."""
    return None if rec is None else {k: v for k, v in rec.items() if k not in ("files", "stats")}


def stats(val) -> dict:
    """Summary of a float overview over its valid (land) cells, unweighted by
    area, for the generated docs."""
    v = np.asarray(val.compressed() if np.ma.isMaskedArray(val) else val[~np.isnan(val)],
                   dtype="float64")
    v = v[np.isfinite(v)]
    q = np.percentile(v, [5, 50, 95])
    return {"cells": int(v.size), "p5": round(float(q[0]), 3), "median": round(float(q[1]), 3),
            "p95": round(float(q[2]), 3)}


def build(var: str, spec: dict, cogs: list[dict], force: bool, records: dict) -> list[str]:
    done = []
    base_rows = sources(cogs, var, *PERIODS["baseline"])
    jobs = [("baseline", spec["overview"]["baseline"], base_rows, None)]
    if "change" in spec["overview"]:
        jobs.append(("change", spec["overview"]["change"], base_rows,
                     sources(cogs, var, *PERIODS["future"])))
    for kind, ov, rows, future in jobs:
        name = f"{var}-{kind}"
        srcs = rows + (future or [])
        record = {"sources_digest": sources_digest(srcs), "n_sources": len(srcs),
                  "ssp585_years": sorted({parse_cog(r["key"])["year"] for r in future or []}),
                  "spec": ov, "version": 1}
        target = CATALOG / var.lower() / f"overview-{kind}.tif"
        # An unchanged record means the published overview is current, even
        # when this checkout (a CI runner) does not hold the file.
        if not force and core(records.get(name)) == record:
            continue
        base, profile = mean_of(rows)
        if future is None:
            val = base
        else:
            fut, _ = mean_of(future)
            if ov["transform"] == "difference":
                val = fut - base
            elif ov["transform"] == "percent":
                safe = np.ma.masked_less_equal(base, ov.get("min_base", 0))
                val = (fut - safe) / safe * 100.0
            else:
                raise SystemExit(f"unknown transform {ov['transform']}")
        if future is None and ov.get("transform") == "offset":
            val = val + ov["offset"]
        elif future is None and ov.get("transform") == "scale":
            val = val * ov["scale"]
        write_cog(val.filled(np.nan), profile, OUT / f"{name}.tif", "float32", float("nan"))
        write_cog(classify(val, ov["edges"]), profile, target, "uint8", 0)
        records[name] = {**record, "files": {target.name: file_fields(target)},
                         "stats": stats(np.ma.masked_invalid(val.filled(np.nan)))}
        done.append(name)
        print(f"built {target.relative_to(CATALOG)}", flush=True)
    return done



def build_crossing(rows: list[dict], force: bool, records: dict) -> bool:
    """Class NASA's two crossing-year COGs by decade (2101, whose meaning is undocumented,
    is its own class) into ``warming-crossing-year/overview-<ssp>.tif``."""
    rows = sorted(rows, key=lambda r: r["key"])
    if len(rows) != 2:
        raise SystemExit(f"want 2 crossing-year COGs, found {len(rows)}")
    record = {"sources_digest": sources_digest(rows), "n_sources": len(rows),
              "edges": CROSSING_EDGES, "version": 1}
    cdir = CATALOG / "warming-crossing-year"
    if not force and core(records.get("crossing")) == record:
        return False
    files = {}
    for r in rows:
        with rasterio.open(f"/vsicurl/{COG_HTTPS}/{r['key']}") as ds:
            arr, profile = ds.read(1, masked=True), ds.profile
        arr = np.ma.masked_invalid(arr)
        scen = parse_cog(r["key"])["scenario"]
        target = cdir / f"overview-{scen}.tif"
        write_cog(classify(arr, CROSSING_EDGES), profile, target, "uint8", 0)
        files[target.name] = file_fields(target)
        print(f"built warming-crossing-year/overview-{scen}.tif", flush=True)
    records["crossing"] = {**record, "files": files}
    return True


def run(force: bool = False, only: list[str] | None = None) -> list[str]:
    """Rebuild the stale overviews. Returns the ids of the collections whose
    overviews changed (their thumbnails need a new render)."""
    allc = pq.read_table(STATE / "cogs.parquet", columns=["key", "etag"]).to_pylist()
    cogs = [r for r in allc if r["key"].startswith("monthly/CMIP6_ensemble_median/")]
    changed = []
    records = load_json(RECORDS)
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        if not only and build_crossing([r for r in allc if r["key"].startswith("crossing/")],
                                       force, records):
            changed.append("warming-crossing-year")
        for var, spec in variables()["variables"].items():
            if only and var not in only:
                continue
            if build(var, spec, cogs, force, records):
                changed.append(var.lower())
    finally:
        save_json(RECORDS, records)  # keep what was built, even if a later one fails
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--var", action="append")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for c in run(a.force, a.var):
        print(f"rebuilt the overviews of {c}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
