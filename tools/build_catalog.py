"""Write the whole catalog tree from the state.

Inputs: ``work/state/cogs.parquet`` and ``netcdf.parquet`` (tools/upstream.py),
the overview COGs and their records (tools/make_overview.py), the thumbnails
(tools/make_thumbnail.py) and ``tools/variables.json``.

Output, under ``catalog/``:

* one collection per variable (``hurs`` ... ``tasmin``) and one for the
  warming crossing year;
* in a variable collection, one partition item per model and scenario
  (daily) and per ensemble statistic and scenario (monthly). Each item's
  ``data`` asset is a stac-geoparquet index with one row (one STAC item) per
  COG, written next to the item JSON. Daily items also carry the yearly
  NetCDF files the COGs were cut from as ``source`` assets;
* ``items.parquet`` per collection (stac-geoparquet of its JSON items), the
  styles, READMEs and agent guides.

The 1.6 million COGs are never written as item JSON: a tree of that size
cannot be crawled. Item JSON, the indexes and the overviews are git-ignored;
the collection and catalog JSON, READMEs, agent guides and styles are
tracked.

    python tools/build_catalog.py [--from-published]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (BBOX, BROWSER, CATALOG, COG_BUCKET, COG_HTTPS, CONTACT,  # noqa: E402
                    CROSSING_EDGES, HOST_URL, ISSUE_URL, NC_HTTPS, PUBLIC_BASE, RECORDS,
                    REPO_URL, SCENARIOS, STAMPS, STATE, STATS, load_json,
                    md5_multihash, parse_cog, parse_nc, save_json, sources_digest,
                    variables, write_json)

PUBLIC = PUBLIC_BASE
STAC = "1.1.0"
EXT = {
    "portolan": "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json",
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "proj": "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "render": "https://stac-extensions.github.io/render/v2.0.0/schema.json",
    "table": "https://stac-extensions.github.io/table/v1.2.0/schema.json",
    "sci": "https://stac-extensions.github.io/scientific/v1.0.0/schema.json",
    "contacts": "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
    "class": "https://stac-extensions.github.io/classification/v2.0.0/schema.json",
}
COG_TYPE = "image/tiff; application=geotiff; profile=cloud-optimized"
NC_TYPE = "application/x-netcdf"
PARQUET = "application/vnd.apache.parquet"
GEOM = {"type": "Polygon", "coordinates": [[[BBOX[0], BBOX[1]], [BBOX[2], BBOX[1]],
                                            [BBOX[2], BBOX[3]], [BBOX[0], BBOX[3]],
                                            [BBOX[0], BBOX[1]]]]}
PROJ = {"proj:code": "EPSG:4326", "proj:shape": [600, 1440],
        "proj:transform": [0.25, 0.0, -180.0, 0.0, -0.25, 90.0]}
MODELS = {
    "GFDL-CM4": {"institution": "NOAA Geophysical Fluid Dynamics Laboratory (NOAA-GFDL)",
                 "member": "r1i1p1f1", "grid": "gr1"},
    "GISS-E2-1-G": {"institution": "NASA Goddard Institute for Space Studies (NASA-GISS)",
                    "member": "r1i1p1f2", "grid": "gn"},
}
CITATION = ("Thrasher, B., Wang, W., Michaelis, A., Melton, F., Lee, T. & Nemani, R. (2022). "
            "NASA Global Daily Downscaled Projections, CMIP6. Scientific Data 9, 262. "
            "https://doi.org/10.1038/s41597-022-01393-4")
DATASET_CITATION = ("Thrasher, B., Wang, W., Michaelis, A. & Nemani, R. (2021). NEX-GDDP-CMIP6. "
                    "NASA Center for Climate Simulation. https://doi.org/10.7917/OFSG3345")
LICENSE_QUOTE = ("As of September 2022, all NEX-GDDP-CMIP6 outputs are made available under a "
                 "blanket Creative Commons Zero license (CC0) license.")
ACK = ("Climate scenarios used were from the NEX-GDDP-CMIP6 dataset, prepared by the Climate "
       "Analytics Group and NASA Ames Research Center using the NASA Earth eXchange (NEX) and "
       "distributed by the NASA Center for Climate Simulation (NCCS).")
TECH_NOTE = f"{NC_HTTPS}/NEX-GDDP-CMIP6-v2-Tech_Note.pdf"
AWS_REGISTRY = "https://registry.opendata.aws/nex-gddp-cmip6/"
CROSSING = "warming-crossing-year"

# Ramps for the float data COGs: the browser knows these names. The explicit
# colour stops live on the classed overviews (tools/variables.json).
DATA_RENDER = {
    "hurs": ("ylgn", [10, 100], [10, 100]),
    "huss": ("ylgn", [0, 0.02], [0, 0.02]),
    "pr": ("ylgn", [0, 0.0005], [0, 300]),
    "rlds": ("magma", [100, 450], [100, 450]),
    "rsds": ("magma", [0, 350], [0, 350]),
    "sfcWind": ("viridis", [0, 10], [0, 10]),
    "tas": ("magma", [240, 310], [240, 310]),
    "tasmax": ("magma", [245, 315], [245, 315]),
    "tasmin": ("magma", [235, 305], [235, 305]),
}


def cid(var: str) -> str:
    return var.lower()


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_fields(path: Path) -> dict:
    return {"file:size": path.stat().st_size, "file:checksum": md5_multihash(md5_file(path))}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fmt(n: int) -> str:
    return f"{n:,}"


def link(rel: str, href: str, typ: str, title: str | None = None) -> dict:
    out = {"rel": rel, "href": href, "type": typ}
    if title:
        out["title"] = title
    return out


def common_links(rel_json: str, depth: int) -> list[dict]:
    up = "../" * depth
    return [
        link("alternate", f"{BROWSER}/{rel_json}", "text/html", "Open in the Portolan data browser"),
        link("vcs", REPO_URL, "text/html", "Source repository"),
        link("issues", f"{REPO_URL}/issues", "text/html", "Report a problem"),
        link("about", HOST_URL, "text/html", "Hosting page on Source Cooperative"),
        link("license", "https://creativecommons.org/publicdomain/zero/1.0/legalcode",
             "text/html", "CC0 1.0 Universal (NASA's statement on the AWS registry)"),
        link("root", f"{up}catalog.json", "application/json", "NEX-GDDP-CMIP6 (Portolan mirror)"),
    ]


def providers(cid_: str) -> list[dict]:
    return [
        {"name": "NASA Earth Exchange (NEX), NASA Ames Research Center", "roles": ["producer", "licensor"],
         "url": "https://www.nasa.gov/nasa-earth-exchange-nex/",
         "description": "Produced NEX-GDDP-CMIP6 with the Climate Analytics Group (BCSD "
                        "bias correction and spatial disaggregation of CMIP6 runs) and "
                        "licenses it CC0."},
        {"name": "NASA Center for Climate Simulation (NCCS)", "roles": ["processor"],
         "url": "https://www.nccs.nasa.gov/services/data-collections/land-based-products/nex-gddp-cmip6",
         "description": "Distributes the archive and cut the COG subset from the NetCDF files."},
        {"name": "Portolan Mirrors", "roles": ["host"], "url": HOST_URL, "email": CONTACT,
         "description": "Maintains this catalog: the STAC items, the stac-geoparquet indexes, "
                        "the overviews and the documentation. The COGs and NetCDF files stay "
                        "in NASA's buckets on the Registry of Open Data on AWS."},
    ]


CONTACTS = [{"name": "Portolan Mirrors", "organization": "Portolan Mirrors",
             "emails": [{"value": CONTACT}], "roles": ["host", "maintainer"],
             "links": [{"rel": "about", "href": HOST_URL, "type": "text/html"}]}]


# ------------------------------------------------------------------ state

def load_state() -> tuple[list[dict], list[dict]]:
    cogs = pq.read_table(STATE / "cogs.parquet").to_pylist()
    ncs = pq.read_table(STATE / "netcdf.parquet").to_pylist()
    return cogs, ncs


def state_problems(cogs: list[dict], ncs: list[dict]) -> list[str]:
    out = []
    if len(cogs) < 1_000_000:
        out.append(f"only {len(cogs)} COGs in the state")
    multi = [r["key"] for r in cogs if "-" in r["etag"] or len(r["etag"]) != 32]
    if multi:
        out.append(f"{len(multi)} COGs have a multipart ETag, e.g. {multi[0]}; "
                   "their MD5 is unknown")
    unknown = [r["key"] for r in cogs if not parse_cog(r["key"])]
    if unknown:
        out.append(f"{len(unknown)} keys this build cannot parse, e.g. {unknown[0]}")
    nomd5 = [r["key"] for r in ncs if not r.get("md5")]
    if nomd5:
        out.append(f"{len(nomd5)} NetCDF files have no MD5 in NASA's indexes, e.g. {nomd5[0]}")
    return out


def overview_records() -> dict:
    return load_json(RECORDS)


# ------------------------------------------------------------- colours

def palette(name: str, n: int) -> list[str]:
    import matplotlib
    cmap = matplotlib.colormaps[name]
    return ["#%02X%02X%02X" % tuple(int(round(c * 255)) for c in cmap((i + 0.5) / n)[:3])
            for i in range(n)]


def classes_for(edges: list[float], colors: str, unit: str) -> list[dict]:
    hexes = palette(colors, len(edges) + 1)
    out = [{"value": 0, "name": "no-data", "title": "No data",
            "description": "Ocean, Antarctica south of 60 S, or no value", "nodata": True}]
    for i, c in enumerate(hexes):
        lo = edges[i - 1] if i > 0 else None
        hi = edges[i] if i < len(edges) else None
        if lo is None:
            label = f"below {g(hi)} {unit}"
        elif hi is None:
            label = f"{g(lo)} {unit} and above"
        else:
            label = f"{g(lo)} to {g(hi)} {unit}"
        out.append({"value": i + 1, "name": f"class-{i + 1}", "title": label,
                    "color_hint": c.lstrip("#")})
    return out


def g(x: float) -> str:
    return f"{x:g}"


def colormap_object(classes: list[dict]) -> dict:
    out = {}
    for c in classes:
        if c.get("nodata"):
            out[str(c["value"])] = [0, 0, 0, 0]
        else:
            h = c["color_hint"]
            out[str(c["value"])] = [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255]
    return out


# -------------------------------------------------------------- overviews

def overview_defs(var: str, spec: dict, records: dict, cogs: list[dict]) -> list[dict]:
    import make_overview
    out = []
    for kind, ov in spec["overview"].items():
        name = f"{var}-{kind}"
        rec = records.get(name)
        if rec is None:
            raise SystemExit(f"no overview record for {name}; run tools/make_overview.py")
        if rec["spec"] != ov:
            raise SystemExit(f"{name}: tools/variables.json changed since the overview was "
                             "built; run tools/make_overview.py")
        srcs = make_overview.sources(cogs, var, *make_overview.PERIODS["baseline"])
        if kind != "baseline":
            srcs += make_overview.sources(cogs, var, *make_overview.PERIODS["future"])
        if rec["sources_digest"] != sources_digest(srcs):
            raise SystemExit(f"{name}: its source COGs changed since the overview was built; "
                             "run tools/make_overview.py")
        years = rec["ssp585_years"]
        if kind == "baseline":
            title = f"{spec['long_name']}, 1985-2014 mean ({ov['unit']})"
            what = (f"The 1985-2014 mean of NASA's monthly ensemble-median {var} COGs "
                    f"(historical experiment, 360 months)")
        else:
            missing = sorted(set(range(2070, 2100)) - set(years))
            gap = (f"; NASA publishes no {var} SSP5-8.5 months for {', '.join(map(str, missing))}, "
                   f"so that year is left out of the mean") if missing else ""
            if ov["transform"] == "difference":
                title = f"Change in {spec['long_name'].lower()}, 2070-2099 SSP5-8.5 minus 1985-2014 (K)"
                what = (f"The 2070-2099 SSP5-8.5 mean of NASA's monthly ensemble-median {var} COGs "
                        f"minus their 1985-2014 historical mean, in K{gap}")
            else:
                title = "Change in precipitation, 2070-2099 SSP5-8.5 relative to 1985-2014 (%)"
                what = ("The 2070-2099 SSP5-8.5 mean of NASA's monthly ensemble-median pr COGs "
                        "relative to their 1985-2014 historical mean, in percent; cells with a "
                        f"baseline at or below {ov['min_base']:g} mm/month are no data" + gap)
        classes = classes_for(ov["edges"], ov["colors"], ov["unit"])
        out.append({"kind": kind, "name": name, "title": title, "what": what, "spec": ov,
                    "classes": classes, "years": years,
                    "file": rec["files"][f"overview-{kind}.tif"], "stats": rec.get("stats")})
    return out


def overview_asset(cdir: Path, d: dict, start: str, end: str) -> dict:
    path = cdir / f"overview-{d['kind']}.tif"
    a = {"href": f"./overview-{d['kind']}.tif", "type": COG_TYPE, "roles": ["overview", "visual"],
         "title": f"Overview: {d['title']}",
         "description": (f"{d['what']}. Classed into {len(d['classes']) - 1} classes on the "
                         "data's own 0.25 degree grid and stored as a uint8 COG (class 1 to "
                         f"{len(d['classes']) - 1}, 0 is no data), so it is a picture of the data "
                         "at full resolution. Read values from the linked COGs. Built by "
                         "`tools/make_overview.py`."),
         "start_datetime": start, "end_datetime": end, **PROJ,
         "bands": [{"name": "class", "data_type": "uint8"}], "nodata": 0,
         "classification:classes": d["classes"]}
    a.update(recorded_file(path, d["file"]))
    return a


def recorded_file(path: Path, rec: dict) -> dict:
    """The size and MD5 tools/make_overview.py recorded for an overview COG.
    A local copy (on the machine that built it) must match its record."""
    if path.exists() and file_fields(path) != rec:
        raise SystemExit(f"{path} does not match its record in tools/overviews.json; "
                         "rerun tools/make_overview.py --force")
    return dict(rec)


_PUBLISHED: dict | None = None


def published_fields(coll: str, name: str) -> dict:
    """file:size and file:checksum of a file this build did not make, from the
    published collection (a --from-published build)."""
    global _PUBLISHED
    if _PUBLISHED is None:
        _PUBLISHED = {}
    key = f"{coll}/{name}"
    if key not in _PUBLISHED:
        with urllib.request.urlopen(f"{PUBLIC}/{coll}/collection.json", timeout=60) as r:
            c = json.load(r)
        for a in c.get("assets", {}).values():
            href = a.get("href", "")
            if href.startswith("./"):
                _PUBLISHED[f"{coll}/{href[2:]}"] = {k: a[k] for k in ("file:size", "file:checksum")
                                                   if k in a}
    if key not in _PUBLISHED:
        raise SystemExit(f"{key} is neither on disk nor published")
    return _PUBLISHED[key]


def thumbnail_asset(c: str, title: str) -> dict:
    """The thumbnail asset, or {} before the first tools/make_thumbnail.py run
    of a collection that was never published."""
    path = CATALOG / c / "thumbnail.png"
    if path.exists():
        fields = file_fields(path)
    else:
        try:
            fields = published_fields(c, "thumbnail.png")
        except Exception:  # noqa: BLE001 - first build, nothing published yet
            return {}
    return {"thumbnail": {"href": "./thumbnail.png", "type": "image/png", "roles": ["thumbnail"],
                          "title": f"Thumbnail: {title}",
                          "description": ("The collection's default style rendered at 1024 x 683 "
                                          "in Web Mercator over Esri World Light Gray."),
                          **fields}}


def style_for(coll: str, d: dict) -> dict:
    stops = []
    for c in d["classes"]:
        if not c.get("nodata"):
            stops += [c["value"], "#" + c["color_hint"]]
    return {
        "version": 8,
        "name": d["title"],
        "metadata": {"portolan:description": (
            f"{d['title']}: the collection's classed uint8 overview COG, coloured by class "
            "with nearest-neighbour resampling. Class 0 (no data) is transparent. Needs "
            "maplibre-cog-protocol for the cog:// source."),
            "portolan:legend": [{"value": c["value"], "label": c["title"], "color": "#" + c["color_hint"]}
                                for c in d["classes"] if not c.get("nodata")]},
        "sources": {
            "basemap": {"type": "raster", "tileSize": 256,
                        "attribution": "Esri, HERE, Garmin, (c) OpenStreetMap contributors",
                        "tiles": ["https://services.arcgisonline.com/ArcGIS/rest/services/"
                                  "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"]},
            "overview": {"type": "raster", "tileSize": 256,
                         "url": f"cog://{PUBLIC}/{coll}/overview-{d['kind']}.tif",
                         "attribution": "NEX-GDDP-CMIP6, NASA NEX/NCCS (CC0)"},
        },
        "layers": [
            {"id": "basemap", "type": "raster", "source": "basemap"},
            {"id": "overview", "type": "raster", "source": "overview",
             "paint": {"raster-resampling": "nearest", "raster-opacity": 0.9}},
        ],
    }


# ------------------------------------------------------------- partitions

class Part:
    """One partition item: a variable's daily COGs for one model and scenario,
    or its monthly COGs for one ensemble statistic and scenario."""

    def __init__(self, var: str, kind: str, group: str, scenario: str):
        self.var, self.kind, self.group, self.scenario = var, kind, group, scenario
        self.rows: list[dict] = []
        self.ncs: dict[int, list[dict]] = defaultdict(list)

    @property
    def id(self) -> str:
        g = self.group.lower() if self.kind == "daily" else f"ensemble-{self.group}"
        return f"{cid(self.var)}-{self.kind}-{g}-{self.scenario}"

    @property
    def years(self) -> list[int]:
        return sorted({r["f"]["year"] for r in self.rows})

    def bounds(self) -> tuple[str, str]:
        y = self.years
        return f"{y[0]}-01-01T00:00:00Z", f"{y[-1]}-12-31T23:59:59Z"

    def title(self, spec: dict) -> str:
        scen = SCENARIOS[self.scenario]
        if self.kind == "daily":
            return f"{spec['long_name']} ({self.var}), daily, {self.group}, {scen}"
        return f"{spec['long_name']} ({self.var}), monthly {STATS[self.group]}, {scen}"

    def gaps(self) -> list[str]:
        if self.kind == "daily":
            have = {(r["f"]["year"], r["f"]["month"], r["f"]["day"]) for r in self.rows}
            out = []
            for y in self.years:
                d = dt.date(y, 1, 1)
                while d.year == y:
                    if not (d.month == 2 and d.day == 29) and (y, d.month, d.day) not in have:
                        out.append(d.isoformat())
                    d += dt.timedelta(days=1)
            return out
        have = {(r["f"]["year"], r["f"]["month"]) for r in self.rows}
        return [f"{y}-{m:02d}" for y in range(self.years[0], self.years[-1] + 1)
                for m in range(1, 13) if (y, m) not in have]


def vintage(parts: list[Part]) -> str:
    """The month range of the S3 LastModified dates of a collection's COGs."""
    dates = sorted(r["last_modified"][:7] for p in parts for r in p.rows)
    fmt_m = lambda ym: dt.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y")  # noqa: E731
    return fmt_m(dates[0]) if dates[0] == dates[-1] else f"{fmt_m(dates[0])} to {fmt_m(dates[-1])}"


def noleap_doy(d: dt.date) -> int:
    """Day of year on the archive's ``365_day`` calendar, which has no
    29 February: 1 March is day 60 in every year."""
    doy = d.timetuple().tm_yday
    leap = d.year % 4 == 0 and (d.year % 100 != 0 or d.year % 400 == 0)
    return doy - 1 if leap and d.month > 2 else doy


def cog_row(part: Part, r: dict, spec: dict, nc: dict | None) -> dict:
    f = r["f"]
    stem = r["key"].rsplit("/", 1)[1][:-4]
    if part.kind == "daily":
        day = dt.date(f["year"], f["month"], f["day"])
        start, end = day, day
        unit = spec["unit"]
    else:
        start = dt.date(f["year"], f["month"], 1)
        end = (dt.date(f["year"] + (f["month"] == 12), f["month"] % 12 + 1, 1)
               - dt.timedelta(days=1))
        unit = spec["monthly_unit"]
    ramp, rescale_d, rescale_m = DATA_RENDER[part.var]
    props = {
        "datetime": f"{start.isoformat()}T00:00:00Z",
        "start_datetime": f"{start.isoformat()}T00:00:00Z",
        "end_datetime": f"{end.isoformat()}T23:59:59Z",
        "nexgddp:variable": part.var,
        "nexgddp:scenario": part.scenario,
        "nexgddp:frequency": "day" if part.kind == "daily" else "month",
        "nexgddp:year": f["year"],
        **PROJ,
        "renders": {"data": {"title": f"{spec['long_name']} ({ramp})", "assets": ["data"],
                             "colormap_name": ramp, "nodata": "nan",
                             "rescale": [rescale_d if part.kind == "daily" else rescale_m]}},
    }
    if part.kind == "daily":
        props.update({"nexgddp:model": part.group, "nexgddp:member": f["member"],
                      "nexgddp:grid_label": f["grid"]})
    else:
        props["nexgddp:statistic"] = part.group
    assets = {"data": {
        "href": f"{COG_HTTPS}/{r['key']}", "type": COG_TYPE, "roles": ["data"],
        "title": f"{part.var} COG", "file:size": r["size"],
        "file:checksum": md5_multihash(r["etag"]),
        # NaN is no data; rustac's band model takes a number only, so the
        # nodata is stated in the description rather than as "nan".
        "description": "float32, NaN outside land and south of 60 S.",
        "bands": [{"name": part.var, "data_type": "float32", "unit": unit}],
    }}
    if nc is not None:
        assets["source"] = {
            "href": f"{NC_HTTPS}/{nc['key']}", "type": NC_TYPE, "roles": ["source"],
            "title": f"NetCDF v1.0 the COG was cut from ({f['year']})",
            "description": f"Band {noleap_doy(start)} (1-based) of the file's 365-day time axis.",
            "file:size": nc["size"], "file:checksum": md5_multihash(nc["md5"]),
        }
    return {
        "type": "Feature", "stac_version": STAC,
        "stac_extensions": [EXT["file"], EXT["proj"], EXT["render"]],
        "id": stem, "collection": cid(part.var), "geometry": GEOM, "bbox": BBOX,
        "properties": props, "assets": assets,
        "links": [link("collection", f"{PUBLIC}/{cid(part.var)}/collection.json", "application/json"),
                  link("parent", f"{PUBLIC}/{cid(part.var)}/{part.id}/{part.id}.json",
                       "application/geo+json")],
    }


INDEX_COLUMNS = [
    ("id", "string", "The COG's file name without `.tif`."),
    ("datetime", "timestamp", "Start of the day or month (UTC)."),
    ("start_datetime", "timestamp", "Start of the day or month."),
    ("end_datetime", "timestamp", "End of the day or month."),
    ("nexgddp:variable", "string", "CMIP6 variable name, such as `tasmax`."),
    ("nexgddp:scenario", "string", "`historical`, `ssp245` or `ssp585`."),
    ("nexgddp:frequency", "string", "`day` or `month`."),
    ("nexgddp:year", "int64", "Calendar year, for filtering."),
    ("assets", "struct", "`assets.data.href` is the COG's HTTPS URL; daily rows also have "
                          "`assets.source.href`, the yearly NetCDF."),
    ("geometry", "geometry", "The grid's footprint, 180 W to 180 E, 60 S to 90 N."),
]


def write_index(path: Path, rows: list[dict]) -> None:
    import rustac
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.parquet")
    rustac.write_sync(str(tmp), rows)
    if path.exists() and md5_file(path) == md5_file(tmp):
        tmp.unlink()
    else:
        tmp.replace(path)


def nc_assets(part: Part) -> dict:
    out = {}
    for y in part.years:
        files = {n["version"]: n for n in part.ncs.get(y, [])}
        v1 = files.get("1.0")
        if v1:
            out[f"netcdf-{y}"] = {
                "href": f"{NC_HTTPS}/{v1['key']}", "type": NC_TYPE, "roles": ["source"],
                "title": f"NetCDF v1.0, {y}",
                "description": "The yearly file the daily COGs were cut from (365 days).",
                "file:size": v1["size"], "file:checksum": md5_multihash(v1["md5"])}
        later = [v for v in sorted(files, key=lambda s: tuple(map(int, s.split(".")))) if v != "1.0"]
        if later:
            v = later[-1]
            n = files[v]
            out[f"netcdf-{y}-v{v}"] = {
                "href": f"{NC_HTTPS}/{n['key']}", "type": NC_TYPE, "roles": ["data"],
                "title": f"NetCDF v{v}, {y} (newest revision)",
                "description": (f"NASA's v{v} revision of the same year. Values can differ from "
                                "the COGs, which were cut from v1.0; the v2 Tech Note lists the "
                                "changes."),
                "file:size": n["size"], "file:checksum": md5_multihash(n["md5"])}
    return out


def part_item(part: Part, spec: dict, index: Path, n_rows: int) -> dict:
    start, end = part.bounds()
    gaps = part.gaps()
    unit = spec["unit"] if part.kind == "daily" else spec["monthly_unit"]
    if part.kind == "daily":
        desc = (f"NASA's daily {part.var} COGs for {part.group} ({MODELS[part.group]['member']}, "
                f"grid {MODELS[part.group]['grid']}) under {SCENARIOS[part.scenario]}: "
                f"{fmt(n_rows)} COGs, one per day of a 365-day calendar, in {unit}. The `data` "
                "asset is their stac-geoparquet index (one row per COG, with its URL, size and "
                "MD5); the `netcdf-<year>` assets are the yearly NetCDF files they were cut from.")
    else:
        desc = (f"NASA's monthly {STATS[part.group]} {part.var} COGs under "
                f"{SCENARIOS[part.scenario]}: {fmt(n_rows)} COGs, one per month, in {unit}. "
                "NASA describes them as \"monthly aggregations across both models\"; which "
                "inputs and method produced them is unresolved (see the root AGENTS.md). "
                "The `data` asset is their stac-geoparquet index.")
    if gaps:
        desc += (f" NASA's bucket lacks {len(gaps)} "
                 f"{'days' if part.kind == 'daily' else 'months'} in this range: "
                 f"{', '.join(gaps[:12])}{' ...' if len(gaps) > 12 else ''}.")
    props = {"title": part.title(spec), "description": desc, "datetime": None,
             "start_datetime": start, "end_datetime": end,
             "nexgddp:variable": part.var, "nexgddp:scenario": part.scenario,
             "nexgddp:frequency": "day" if part.kind == "daily" else "month",
             "nexgddp:cog_count": n_rows, "nexgddp:missing": gaps, **PROJ}
    if part.kind == "daily":
        props.update({"nexgddp:model": part.group, "nexgddp:member": MODELS[part.group]["member"],
                      "nexgddp:grid_label": MODELS[part.group]["grid"]})
    else:
        props["nexgddp:statistic"] = part.group
    assets = {"data": {
        "href": "./cogs.parquet", "type": PARQUET, "roles": ["data"],
        "title": "COG index (stac-geoparquet)",
        "description": ("One row per COG: a STAC item with `assets.data.href` (the COG on "
                        f"s3://{COG_BUCKET}, over HTTPS), `file:size`, `file:checksum` (MD5), "
                        "`datetime` and the `nexgddp:` properties."),
        "table:row_count": n_rows, **file_fields(index)}}
    assets.update(nc_assets(part))
    ext = [EXT["file"], EXT["proj"], EXT["table"]]
    return {"type": "Feature", "stac_version": STAC, "stac_extensions": ext, "id": part.id,
            "collection": cid(part.var), "geometry": GEOM, "bbox": BBOX,
            "properties": props, "assets": assets,
            "links": [link("root", "../../catalog.json", "application/json"),
                      link("parent", "../collection.json", "application/json"),
                      link("collection", "../collection.json", "application/json"),
                      link("self", f"{PUBLIC}/{cid(part.var)}/{part.id}/{part.id}.json",
                           "application/geo+json")]}


# ------------------------------------------------------------ collections

def collection_items_parquet(cdir: Path, items: list[dict], depth_url: str) -> None:
    rows = []
    for it in items:
        it = json.loads(json.dumps(it))
        base = f"{PUBLIC}/{depth_url}/{it['id']}/"
        for a in it["assets"].values():
            if a["href"].startswith("./"):
                a["href"] = base + a["href"][2:]
        it["links"] = [link("self", f"{base}{it['id']}.json", "application/geo+json"),
                       link("collection", f"{PUBLIC}/{depth_url}/collection.json", "application/json")]
        rows.append(it)
    write_index(cdir / "items.parquet", rows)


def var_collection(var: str, spec: dict, parts: list[Part], defs: list[dict],
                   items: list[dict], updated: str) -> dict:
    c = cid(var)
    cdir = CATALOG / c
    n_daily = sum(it["properties"]["nexgddp:cog_count"] for it in items
                  if it["properties"]["nexgddp:frequency"] == "day")
    n_monthly = sum(it["properties"]["nexgddp:cog_count"] for it in items
                    if it["properties"]["nexgddp:frequency"] == "month")
    assets = {
        "items": {"href": "./items.parquet", "type": PARQUET, "roles": ["collection-mirror"],
                  "title": "Partition item index (stac-geoparquet)",
                  "description": (f"The {len(items)} partition items of this collection, one row "
                                  "each. Each row's `assets.data.href` is the COG index of that "
                                  "partition."),
                  "table:row_count": len(items), **file_fields(cdir / "items.parquet")},
        **thumbnail_asset(c, defs[0]["title"]),
    }
    for i, d in enumerate(defs):
        if d["kind"] == "baseline":
            s, e = "1985-01-01T00:00:00Z", "2014-12-31T23:59:59Z"
        else:
            s, e = "1985-01-01T00:00:00Z", "2099-12-31T23:59:59Z"
        assets[f"overview-{d['kind']}"] = overview_asset(cdir, d, s, e)
        assets[f"style-{d['kind']}"] = {
            "href": f"./styles/{d['kind']}.json", "type": "application/vnd.mapbox.style+json",
            "roles": ["style", "default"] if i == 0 else ["style"], "title": d["title"],
            "description": (f"MapLibre style: the `overview-{d['kind']}` COG coloured by class "
                            "over Esri World Light Gray. Needs maplibre-cog-protocol."),
            **file_fields(cdir / "styles" / f"{d['kind']}.json")}
    ramp, rd, rm = DATA_RENDER[var]
    renders = {}
    for d in defs:
        renders[f"overview-{d['kind']}"] = {
            "title": d["title"], "assets": [f"overview-{d['kind']}"], "nodata": 0,
            "rescale": [[0, len(d["classes"]) - 1]], "colormap": colormap_object(d["classes"])}
    renders["data-daily"] = {"title": f"Daily {var} COGs ({ramp}, {rd[0]:g} to {rd[1]:g} {spec['unit']})",
                             "assets": ["data"], "colormap_name": ramp, "rescale": [rd], "nodata": "nan"}
    renders["data-monthly"] = {"title": f"Monthly {var} COGs ({ramp}, {rm[0]:g} to {rm[1]:g} "
                                        f"{spec['monthly_unit']})",
                               "assets": ["data"], "colormap_name": ramp, "rescale": [rm], "nodata": "nan"}
    years = sorted({y for p in parts for y in p.years})
    links = [link("parent", "../catalog.json", "application/json"),
             link("self", f"{PUBLIC}/{c}/collection.json", "application/json"),
             link("describedby", "./README.md", "text/markdown", f"{var} collection README"),
             link("agents", "./AGENTS.md", "text/markdown", f"{var} agent guide"),
             link("via", AWS_REGISTRY, "text/html",
                  "NEX-GDDP-CMIP6 on the Registry of Open Data on AWS (licence statement)"),
             link("cite-as", "https://doi.org/10.7917/OFSG3345", "text/html",
                  "NEX-GDDP-CMIP6 dataset DOI (NCCS)"),
             link("describedby", TECH_NOTE, "application/pdf", "NEX-GDDP-CMIP6 v2 Tech Note (NASA)"),
             link("related", "../warming-crossing-year/collection.json", "application/json",
                  "Year the 2 degree warming threshold is crossed")]
    links += [l for l in common_links(f"{c}/collection.json", 1) if l["rel"] != "root"]
    links.insert(0, link("root", "../catalog.json", "application/json", "NEX-GDDP-CMIP6 (Portolan mirror)"))
    links += [link("item", f"./{it['id']}/{it['id']}.json", "application/geo+json",
                   it["properties"]["title"]) for it in items]
    return {
        "type": "Collection", "stac_version": STAC,
        "stac_extensions": [EXT["portolan"], EXT["file"], EXT["proj"], EXT["render"],
                            EXT["table"], EXT["sci"], EXT["contacts"], EXT["class"]],
        "id": c,
        "title": f"{spec['long_name']} ({var}), NEX-GDDP-CMIP6 COGs",
        "description": (
            f"NASA's NEX-GDDP-CMIP6 {spec['long_name'].lower()} (`{var}`, {spec['unit']}) at 0.25 "
            f"degrees, from the COG subset on AWS: {fmt(n_daily)} daily COGs from two CMIP6 "
            f"models only (GFDL-CM4 and GISS-E2-1-G), historical {min(years)}-2014 and SSP2-4.5 "
            f"and SSP5-8.5 2015-{max(years)}, plus {fmt(n_monthly)} monthly ensemble COGs "
            "(median, 10th and 90th percentile). The full archive's other models and scenarios "
            "exist only as NetCDF and are not indexed here. The COGs and NetCDF files are "
            "linked in place in NASA's buckets. Each partition item's stac-geoparquet index "
            "lists its COGs. Read the [agent guide](AGENTS.md) before you query."),
        "keywords": ["climate", "climate projections", "CMIP6", "NEX-GDDP-CMIP6", "downscaling",
                     "bias correction", "BCSD", "NASA", "daily", "0.25 degree", "global",
                     spec["standard_name"].replace("_", " "), var],
        "license": "CC0-1.0",
        "providers": providers(c),
        "contacts": CONTACTS,
        "extent": {"spatial": {"bbox": [BBOX]},
                   "temporal": {"interval": [[f"{min(years)}-01-01T00:00:00Z",
                                              f"{max(years)}-12-31T23:59:59Z"]]}},
        "updated": updated,
        "sci:doi": "10.7917/OFSG3345",
        "sci:citation": DATASET_CITATION,
        "sci:publications": [{"doi": "10.1038/s41597-022-01393-4", "citation": CITATION}],
        "summaries": {
            "nexgddp:model": sorted({p.group for p in parts if p.kind == "daily"}),
            "nexgddp:scenario": sorted({p.scenario for p in parts}),
            "nexgddp:statistic": sorted({p.group for p in parts if p.kind == "monthly"}),
            "nexgddp:frequency": ["day", "month"],
        },
        "renders": renders,
        "assets": assets,
        "links": links,
    }


# --------------------------------------------------------------- crossing

def crossing_build(cogs: list[dict], updated: str, records: dict) -> tuple[dict, list[dict]]:
    c = CROSSING
    cdir = CATALOG / c
    rows = sorted([r for r in cogs if parse_cog(r["key"])["kind"] == "crossing"],
                  key=lambda r: r["key"])
    if len(rows) != 2:
        raise SystemExit(f"want 2 crossing-year COGs, found {len(rows)}")
    rec = records.get("crossing")
    if rec is None or rec["sources_digest"] != sources_digest(rows) or \
            rec.get("edges") != CROSSING_EDGES:
        raise SystemExit("the crossing-year overview is missing or stale; run "
                         "tools/make_overview.py")
    classes = crossing_classes()
    items = []
    for r in rows:
        scen = parse_cog(r["key"])["scenario"]
        iid = f"tas-crossing-year-{scen}"
        it = {
            "type": "Feature", "stac_version": STAC,
            "stac_extensions": [EXT["file"], EXT["proj"], EXT["render"]],
            "id": iid, "collection": c, "geometry": GEOM, "bbox": BBOX,
            "properties": {
                "title": f"Year of crossing 2 degrees of warming, {SCENARIOS[scen].split(' (')[0]}",
                "description": (
                    f"NASA's crossing-year COG for {scen}. The AWS registry entry says it "
                    "\"indicates the number of years until the average daily temperature is "
                    "expected to pass the 2 degree limit from the Paris Agreement\". The values "
                    "are calendar years, measured from 2005 to 2101. NASA does not document the "
                    "reference period, the models used, or what 2101 means (unconfirmed; "
                    "possibly cells that do not cross by 2100)."),
                "datetime": None, "start_datetime": "2005-01-01T00:00:00Z",
                "end_datetime": "2100-12-31T23:59:59Z", "nexgddp:variable": "tas",
                "nexgddp:scenario": scen, **PROJ,
                "renders": {"data": {"title": "Crossing year (classed)", "assets": ["data"],
                                     "colormap_name": "magma", "rescale": [[2005, 2101]],
                                     "nodata": "nan"}}},
            "assets": {"data": {
                "href": f"{COG_HTTPS}/{r['key']}", "type": COG_TYPE, "roles": ["data"],
                "title": "Crossing year (float64 COG)", "file:size": r["size"],
                "file:checksum": md5_multihash(r["etag"]),
                "description": "float64 calendar years; NaN outside land and south of 60 S.",
                "bands": [{"name": "crossing_year", "data_type": "float64", "unit": "year"}]}},
            "links": [link("root", "../../catalog.json", "application/json"),
                      link("parent", "../collection.json", "application/json"),
                      link("collection", "../collection.json", "application/json"),
                      link("self", f"{PUBLIC}/{c}/{iid}/{iid}.json", "application/geo+json")],
        }
        items.append(it)
    assets = {
        "items": {"href": "./items.parquet", "type": PARQUET, "roles": ["collection-mirror"],
                  "title": "Item index (stac-geoparquet)", "table:row_count": len(items),
                  "description": "The collection's two items as stac-geoparquet rows.",
                  **file_fields(cdir / "items.parquet")} if (cdir / "items.parquet").exists() else None,
    }
    defs = []
    for i, scen in enumerate(("ssp245", "ssp585")):
        k = f"overview-{scen}"
        path = cdir / f"{k}.tif"
        assets[k] = {
            "href": f"./{k}.tif", "type": COG_TYPE, "roles": ["overview", "visual"],
            "title": f"Overview: crossing year, {SCENARIOS[scen].split(' (')[0]}",
            "description": ("NASA's crossing-year COG classed by decade on its own 0.25 degree "
                            "grid, as a uint8 COG (0 is no data). Built by `tools/make_overview.py`."),
            "start_datetime": "2005-01-01T00:00:00Z", "end_datetime": "2100-12-31T23:59:59Z",
            **PROJ, "bands": [{"name": "class", "data_type": "uint8"}], "nodata": 0,
            "classification:classes": classes,
            **recorded_file(path, rec["files"][path.name])}
        d = {"kind": scen, "title": f"Year of crossing 2 degrees, {SCENARIOS[scen].split(' (')[0]}",
             "classes": classes}
        defs.append(d)
        assets[f"style-{scen}"] = {
            "href": f"./styles/{scen}.json", "type": "application/vnd.mapbox.style+json",
            "roles": ["style", "default"] if i == 0 else ["style"], "title": d["title"],
            "description": (f"MapLibre style: the `overview-{scen}` COG coloured by decade over "
                            "Esri World Light Gray. Needs maplibre-cog-protocol.")}
    return {"items": items, "assets": assets, "defs": defs, "classes": classes}, items


def crossing_classes() -> list[dict]:
    e = CROSSING_EDGES
    hexes = palette("magma_r", len(e))
    out = [{"value": 0, "name": "no-data", "title": "No data",
            "description": "Ocean, Antarctica south of 60 S, or no value", "nodata": True}]
    for i in range(len(e)):
        if i == 0:
            label = f"before {e[0]}"
        elif e[i] == 2101:
            label = f"{e[i - 1]} to 2100"
        else:
            label = f"{e[i - 1]} to {e[i] - 1}"
        out.append({"value": i + 1, "name": f"class-{i + 1}", "title": label,
                    "color_hint": hexes[i].lstrip("#")})
    out.append({"value": len(e) + 1, "name": "class-not-crossed", "title": "2101 (meaning unconfirmed)",
                "color_hint": "D9D9D9"})
    return out


# ------------------------------------------------------------------ build

def build(from_published: bool = False) -> dict:
    if from_published:
        download_published()
    cogs, ncs = load_state()
    problems = state_problems(cogs, ncs)
    if problems:
        raise SystemExit("the state is not buildable:\n  " + "\n  ".join(problems))
    records = overview_records()
    spec_all = variables()["variables"]
    nc_by = defaultdict(list)
    for n in ncs:
        f = parse_nc(n["key"])
        nc_by[(f["model"], f["scenario"], f["var"], f["year"])].append({**n, **f})
    parts: dict[tuple, Part] = {}
    for r in cogs:
        f = parse_cog(r["key"])
        if f["kind"] == "crossing":
            continue
        group = f["model"] if f["kind"] == "daily" else f["stat"]
        k = (f["var"], f["kind"], group, f["scenario"])
        if k not in parts:
            parts[k] = Part(*k)
        parts[k].rows.append({**r, "f": f})
    unknown = sorted({k[0] for k in parts} - set(spec_all))
    if unknown:
        raise SystemExit(f"variables not in tools/variables.json: {unknown}")
    updated = now()
    summary = {"collections": {}, "cogs": 0}
    stamp = load_stamps()
    for var, spec in spec_all.items():
        c = cid(var)
        cdir = CATALOG / c
        vparts = sorted([p for k, p in parts.items() if k[0] == var],
                        key=lambda p: (p.kind, p.group, p.scenario))
        items = []
        for p in vparts:
            p.rows.sort(key=lambda r: r["key"])
            if p.kind == "daily":
                for (m, s, v, y), files in nc_by.items():
                    if (m, s, v) == (p.group, p.scenario, var):
                        p.ncs[y] = files
            rows = []
            for r in p.rows:
                nc = None
                if p.kind == "daily":
                    nc = next((n for n in p.ncs.get(r["f"]["year"], []) if n["version"] == "1.0"),
                              None)
                    if nc is None:
                        raise SystemExit(f"no v1.0 NetCDF for {r['key']}")
                rows.append(cog_row(p, r, spec, nc))
            idir = cdir / p.id
            write_index(idir / "cogs.parquet", rows)
            it = part_item(p, spec, idir / "cogs.parquet", len(rows))
            write_json(idir / f"{p.id}.json", it)
            items.append(it)
            summary["cogs"] += len(rows)
        defs = overview_defs(var, spec, records, cogs)
        for d in defs:
            write_json(cdir / "styles" / f"{d['kind']}.json", style_for(c, d))
        collection_items_parquet(cdir, items, c)
        fingerprint = hashlib.md5(json.dumps(
            [it["assets"] for it in items] + [[d["spec"], records[d["name"]]["sources_digest"]]
                                              for d in defs], sort_keys=True).encode()).hexdigest()
        upd = stamp_for(stamp, c, fingerprint, updated)
        coll = var_collection(var, spec, vparts, defs, items, upd)
        import docs
        (cdir / "README.md").write_text(docs.collection_readme(var, spec, vparts, defs, coll,
                                                               vintage(vparts)))
        (cdir / "AGENTS.md").write_text(docs.collection_agents(var, spec, vparts, defs, coll))
        write_json(cdir / "collection.json", coll)
        summary["collections"][c] = {"items": len(items),
                                     "cogs": sum(len(p.rows) for p in vparts)}
    # warming crossing year
    import docs
    cx, citems = crossing_build(cogs, updated, records)
    cdir = CATALOG / CROSSING
    for it in citems:
        write_json(cdir / it["id"] / f"{it['id']}.json", it)
    collection_items_parquet(cdir, citems, CROSSING)
    cx, citems = crossing_build(cogs, updated, records)
    for d in cx["defs"]:
        write_json(cdir / "styles" / f"{d['kind']}.json", style_for(CROSSING, d))
        cx["assets"][f"style-{d['kind']}"].update(file_fields(cdir / "styles" / f"{d['kind']}.json"))
    fp = hashlib.md5(json.dumps([it["assets"] for it in citems], sort_keys=True).encode()).hexdigest()
    ccoll = crossing_collection(cx, stamp_for(stamp, CROSSING, fp, updated))
    (cdir / "README.md").write_text(docs.crossing_readme(ccoll, cx))
    (cdir / "AGENTS.md").write_text(docs.crossing_agents(ccoll, cx))
    write_json(cdir / "collection.json", ccoll)
    summary["collections"][CROSSING] = {"items": 2, "cogs": 2}
    summary["cogs"] += 2
    save_stamps(stamp)
    root = root_catalog(spec_all, summary, max(s["updated"] for s in stamp.values()))
    (CATALOG / "README.md").write_text(docs.root_readme(spec_all, summary, parts, ncs))
    (CATALOG / "AGENTS.md").write_text(docs.root_agents(spec_all, summary, vintage(list(parts.values()))))
    write_json(CATALOG / "catalog.json", root)
    if summary["cogs"] != len(cogs):
        raise SystemExit(f"indexed {summary['cogs']} COGs, the state lists {len(cogs)}")
    return summary


def crossing_collection(cx: dict, updated: str) -> dict:
    c = CROSSING
    renders = {}
    for d in cx["defs"]:
        renders[f"overview-{d['kind']}"] = {
            "title": d["title"], "assets": [f"overview-{d['kind']}"], "nodata": 0,
            "rescale": [[0, len(cx["classes"]) - 1]], "colormap": colormap_object(cx["classes"])}
    links = [link("root", "../catalog.json", "application/json", "NEX-GDDP-CMIP6 (Portolan mirror)"),
             link("parent", "../catalog.json", "application/json"),
             link("self", f"{PUBLIC}/{c}/collection.json", "application/json"),
             link("describedby", "./README.md", "text/markdown", "Crossing year README"),
             link("agents", "./AGENTS.md", "text/markdown", "Crossing year agent guide"),
             link("via", AWS_REGISTRY, "text/html",
                  "NEX-GDDP-CMIP6 on the Registry of Open Data on AWS (describes the crossing product)"),
             link("cite-as", "https://doi.org/10.7917/OFSG3345", "text/html", "NEX-GDDP-CMIP6 dataset DOI"),
             link("related", "https://cmip6.surge.sh/", "text/html",
                  "NASA's NEX-GDDP-CMIP6 dashboard, which shows these layers"),
             link("related", "../tas/collection.json", "application/json", "Daily near-surface air temperature")]
    links += [l for l in common_links(f"{c}/collection.json", 1) if l["rel"] != "root"]
    links += [link("item", f"./{it['id']}/{it['id']}.json", "application/geo+json",
                   it["properties"]["title"]) for it in cx["items"]]
    return {
        "type": "Collection", "stac_version": STAC,
        "stac_extensions": [EXT["portolan"], EXT["file"], EXT["proj"], EXT["render"],
                            EXT["table"], EXT["sci"], EXT["contacts"], EXT["class"]],
        "id": c, "title": "Year of crossing 2 degrees of warming (NEX-GDDP-CMIP6 COG)",
        "description": (
            "NASA's two crossing-year COGs from the NEX-GDDP-CMIP6 COG bucket, one for SSP2-4.5 "
            "and one for SSP5-8.5: per 0.25 degree cell, when the average daily temperature is "
            "expected to pass the Paris Agreement's 2 degree limit (AWS registry). The values are "
            "calendar years from 2005 to 2101; the meaning of 2101 is unconfirmed. Linked in place. Read the [agent guide](AGENTS.md)."),
        "keywords": ["climate", "climate projections", "CMIP6", "NEX-GDDP-CMIP6", "warming",
                     "Paris Agreement", "2 degrees", "temperature", "NASA"],
        "license": "CC0-1.0", "providers": providers(c), "contacts": CONTACTS,
        "extent": {"spatial": {"bbox": [BBOX]},
                   "temporal": {"interval": [["2005-01-01T00:00:00Z", "2100-12-31T23:59:59Z"]]}},
        "updated": updated, "sci:doi": "10.7917/OFSG3345", "sci:citation": DATASET_CITATION,
        "summaries": {"nexgddp:scenario": ["ssp245", "ssp585"]},
        "renders": renders,
        "assets": {k: v for k, v in cx["assets"].items() if v is not None}
        | thumbnail_asset(c, cx["defs"][0]["title"]),
        "links": links,
    }


def root_catalog(spec_all: dict, summary: dict, updated: str) -> dict:
    links = [link("root", "./catalog.json", "application/json", "NEX-GDDP-CMIP6 (Portolan mirror)"),
             link("self", f"{PUBLIC}/catalog.json", "application/json"),
             link("describedby", "./README.md", "text/markdown", "Catalog README"),
             link("agents", "./AGENTS.md", "text/markdown", "Catalog agent guide")]
    for var, spec in spec_all.items():
        links.append(link("child", f"./{cid(var)}/collection.json", "application/json",
                          f"{spec['long_name']} ({var})"))
    links.append(link("child", f"./{CROSSING}/collection.json", "application/json",
                      "Year of crossing 2 degrees of warming"))
    links += [l for l in common_links("catalog.json", 0) if l["rel"] != "root"]
    links += [link("via", AWS_REGISTRY, "text/html", "NEX-GDDP-CMIP6 on the Registry of Open Data on AWS"),
              link("cite-as", "https://doi.org/10.7917/OFSG3345", "text/html", "Dataset DOI"),
              link("related", ISSUE_URL, "text/html", "Tracking issue portolan-data#109"),
              link("related", "https://planetarycomputer.microsoft.com/dataset/nasa-nex-gddp-cmip6",
                   "text/html", "Microsoft Planetary Computer's copy of the NetCDF archive (Azure)"),
              link("icon", "./_assets/logo.png", "image/png", "Portolan Mirrors logo")]
    return {"type": "Catalog", "stac_version": STAC, "stac_extensions": [EXT["portolan"]],
            "id": "nex-gddp-cmip6", "title": "NEX-GDDP-CMIP6 downscaled climate projections",
            "description": (
                f"A Portolan mirror of NASA's NEX-GDDP-CMIP6 COG subset on AWS: {fmt(summary['cogs'])} "
                "COGs of nine daily variables at 0.25 degrees from two CMIP6 models (GFDL-CM4, "
                "GISS-E2-1-G), 1950-2100, historical, SSP2-4.5 and SSP5-8.5, with monthly "
                "ensemble statistics and the year 2 degrees of warming is crossed. Linked in "
                "place, with the NetCDF files they came from. CC0. Read the "
                "[agent guide](AGENTS.md) before you query."),
            "updated": updated, "links": links}


# ------------------------------------------------------------ stamps / pub

def load_stamps() -> dict:
    """tools/updated.json, tracked in git, so a clean checkout rebuilds the
    tracked collection JSON with the same ``updated`` values."""
    return load_json(STAMPS)


def save_stamps(s: dict) -> None:
    save_json(STAMPS, s)


def stamp_for(stamps: dict, c: str, fingerprint: str, updated: str) -> str:
    """``updated`` moves only when the collection's inputs change."""
    prev = stamps.get(c)
    if prev and prev["fingerprint"] == fingerprint:
        return prev["updated"]
    stamps[c] = {"fingerprint": fingerprint, "updated": updated}
    return updated


# Published under sync/, in upload order: probe.json last, because it is what
# the next sync compares with (tools/publish_state.py). The overview records
# and the stamps are tracked in git instead (tools/overviews.json,
# tools/updated.json).
SYNC_FILES = ("cogs.parquet", "netcdf.parquet", "probe.json")


def download_published() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    for name in SYNC_FILES:
        with urllib.request.urlopen(f"{PUBLIC}/sync/{name}", timeout=300) as r:
            (STATE / name).write_bytes(r.read())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-published", action="store_true",
                    help="download the published state first; no listing, no overviews")
    a = ap.parse_args()
    print(json.dumps(build(a.from_published), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
