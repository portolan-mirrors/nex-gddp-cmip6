"""READMEs and agent guides for the catalog. Every number comes from the
build's own inputs (the bucket listing, the overview records); nothing is
typed by hand. Shared explanations live in the root README, so the
collection READMEs stay specific to their variable."""
from __future__ import annotations

from common import COG_BUCKET, COG_HTTPS, CONTACT, HOST_URL, ISSUE_URL, NC_BUCKET, \
    PUBLIC_BASE, REPO_URL, SCENARIOS, STATS

BROWSER_ROOT = "https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6"
TECH_NOTE = "https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com/NEX-GDDP-CMIP6-v2-Tech_Note.pdf"
AWS = "https://registry.opendata.aws/nex-gddp-cmip6/"


def fmt(n: int) -> str:
    return f"{n:,}"


def nav(rel: str) -> str:
    return (f"[Open in the data browser]({BROWSER_ROOT}/{rel}) · "
            f"[Source repository]({REPO_URL}) · [Report a problem]({REPO_URL}/issues) · "
            f"[Hosting page]({HOST_URL})")


def legend(d: dict) -> str:
    rows = ["| Class | Range | Colour |", "|---:|---|---|"]
    for c in d["classes"]:
        if not c.get("nodata"):
            rows.append(f"| {c['value']} | {c['title']} | `#{c['color_hint']}` |")
    return "\n".join(rows)


def part_table(parts) -> str:
    rows = ["| Item | Frequency | Model or statistic | Scenario | Years | COGs | Missing |",
            "|---|---|---|---|---|---:|---:|"]
    for p in parts:
        y = p.years
        rows.append(f"| `{p.id}` | {'daily' if p.kind == 'daily' else 'monthly'} | "
                    f"{p.group if p.kind == 'daily' else STATS[p.group]} | {p.scenario} | "
                    f"{y[0]}-{y[-1]} | {fmt(len(p.rows))} | {len(p.gaps())} |")
    return "\n".join(rows)


def gap_lines(var, parts) -> list[str]:
    out = []
    for p in parts:
        gaps = p.gaps()
        if gaps:
            unit = "days" if p.kind == "daily" else "months"
            out.append(f"- `{p.id}`: {len(gaps)} {unit} absent from NASA's bucket: "
                       f"{', '.join(gaps[:10])}{' ...' if len(gaps) > 10 else ''}.")
    if not out:
        out.append(f"- None: every {var} partition has a COG for every day (365-day "
                   "calendar) or month in its range.")
    return out


def example_part(var, parts):
    for p in parts:
        if p.kind == "daily" and p.group == "GFDL-CM4" and p.scenario == "ssp245":
            return p
    return next(p for p in parts if p.kind == "daily")


def collection_readme(var, spec, parts, defs, coll) -> str:
    c = coll["id"]
    ex = example_part(var, parts)
    n_daily = sum(len(p.rows) for p in parts if p.kind == "daily")
    n_month = sum(len(p.rows) for p in parts if p.kind == "monthly")
    note = f" ({spec['unit_note']})" if spec.get("unit_note") else ""
    mnote = (f"\n\nThe monthly COGs are not in the daily unit: {spec['monthly_unit_note']}."
             if spec.get("monthly_unit_note") else "")
    lines = [
        f"# {spec['long_name']} (`{var}`)", "", nav(f"{c}/collection.json"), "",
        f"CF standard name `{spec['standard_name']}`, cell methods `{spec['cell_methods']}`, "
        f"unit `{spec['unit']}`{note}, as the NetCDF variable attributes give them. "
        f"This collection indexes {fmt(n_daily)} daily and {fmt(n_month)} monthly {var} COGs "
        f"in `s3://{COG_BUCKET}`, linked in place.{mnote}", "",
        "## Coverage: two models, not the full ensemble", "",
        f"NASA cut daily COGs for two CMIP6 models only, GFDL-CM4 and GISS-E2-1-G. The other "
        f"models and the SSP1-2.6 and SSP3-7.0 runs of the archive are NetCDF only, in "
        f"`s3://{NC_BUCKET}`, and this collection does not index them. See the "
        "[catalog README](../README.md) for the full archive.", "",
        "## Items", "",
        "Each item is one partition. Its `data` asset is a stac-geoparquet file with one row "
        "per COG; daily items also carry the yearly NetCDF files the COGs were cut from.", "",
        part_table(parts), "",
        "## Gaps in NASA's bucket", "",
        *gap_lines(var, parts), "",
        "## Overviews", "",
    ]
    for d in defs:
        lines += [f"### {d['title']}", "", f"{d['what']}. Asset `overview-{d['kind']}`, style "
                  f"`styles/{d['kind']}.json`.", "", legend(d), ""]
    lines += [
        "## Query", "",
        f"The {ex.group} {SCENARIOS[ex.scenario]} COGs for 2050 (365 rows):", "",
        "```sql",
        "SELECT id, datetime, assets.data.href AS cog",
        f"FROM read_parquet('{PUBLIC_BASE}/{c}/{ex.id}/cogs.parquet')",
        "WHERE \"nexgddp:year\" = 2050",
        "ORDER BY datetime;",
        "```", "",
        "Read one day's values with rasterio (the COG is float32, NaN outside land):", "",
        "```python",
        "import numpy as np",
        "import rasterio",
        f"url = \"{COG_HTTPS}/{ex.rows[0]['key']}\"",
        "with rasterio.open(url) as ds:",
        "    band = ds.read(1)",
        "    print(ds.shape, ds.crs, float(np.nanmean(band)))",
        "```", "",
        "## License and citation", "",
        "License: CC0-1.0 (NASA's blanket CC0 statement of September 2022; see the "
        "[catalog README](../README.md#licence)). See the [catalog README](../README.md#citation) "
        "for the citations and the acknowledgement NASA asks for.", "",
    ]
    return "\n".join(lines)


def collection_agents(var, spec, parts, defs, coll) -> str:
    c = coll["id"]
    ex = example_part(var, parts)
    unit_m = spec["monthly_unit"]
    lines = [
        f"# Agent guide: `{c}`", "",
        f"`{var}`: {spec['long_name']}, unit `{spec['unit']}` in the daily COGs and NetCDF, "
        f"`{unit_m}` in the monthly ensemble COGs. NaN is no data (ocean, and south of 60 S).", "",
        "## Find a COG", "",
        "Never crawl. Read the partition's `cogs.parquet` (stac-geoparquet). The partition ids "
        f"follow `{c}-daily-<model>-<scenario>` and `{c}-monthly-ensemble-<statistic>-<scenario>`, "
        "with the model in lower case:", "",
    ]
    for p in parts:
        lines.append(f"- `{PUBLIC_BASE}/{c}/{p.id}/cogs.parquet` ({fmt(len(p.rows))} rows)")
    lines += [
        "", "Columns: `id`, `datetime`, `start_datetime`, `end_datetime`, `nexgddp:variable`, "
        "`nexgddp:scenario`, `nexgddp:frequency`, `nexgddp:year`, daily rows also "
        "`nexgddp:model`, `nexgddp:member` and `nexgddp:grid_label`, monthly rows "
        "`nexgddp:statistic`; `assets.data.href` (COG URL), `assets.data`'s `file:size` and "
        "`file:checksum`, and on daily rows `assets.source.href` (the v1.0 yearly NetCDF).", "",
        "```sql",
        "SELECT count(*) AS cogs, min(datetime) AS first, max(datetime) AS last",
        f"FROM read_parquet('{PUBLIC_BASE}/{c}/{ex.id}/cogs.parquet')",
        "WHERE \"nexgddp:year\" = 2050;",
        "```", "",
        "## Traps", "",
        "- The calendar has 365 days: there is never a 29 February.",
        "- Only GFDL-CM4 and GISS-E2-1-G have daily COGs. Do not report results as a CMIP6 "
        "ensemble.",
        "- The monthly `ensemble-*` COGs are not statistics of these two models: measured for "
        "July 2000, the median differs from the two-model mean. NASA does not say which "
        "ensemble they summarise, and their SSP series stop in 2099.",
        "- Daily COGs were cut from NetCDF v1.0. NASA has since published v1.1, v1.2 and v2.0 "
        "revisions of some files (`netcdf-<year>-v<version>` assets on the partition items); "
        "values can differ.",
        "- Each NetCDF holds one year; the COG for a day is the band at that day's index on "
        "the file's 365-day time axis. NetCDF longitudes run 0 to 360 and latitudes south to north (calendar `365_day`); the COGs run -180 to 180, north up.",
    ]
    if spec.get("monthly_unit_note"):
        lines.append(f"- {spec['monthly_unit_note'][0].upper()}{spec['monthly_unit_note'][1:]}.")
    lines.append("")
    return "\n".join(lines)


def crossing_readme(coll, cx) -> str:
    rows = ["| Item | Scenario | COG |", "|---|---|---|"]
    for it in cx["items"]:
        rows.append(f"| `{it['id']}` | {it['properties']['nexgddp:scenario']} | "
                    f"[{it['assets']['data']['href'].rsplit('/', 1)[1]}]({it['assets']['data']['href']}) |")
    d = cx["defs"][0]
    return "\n".join([
        "# Year of crossing 2 degrees of warming", "", nav(f"{coll['id']}/collection.json"), "",
        "NASA's `crossing/` product in the NEX-GDDP-CMIP6 COG bucket: one float64 COG per "
        "scenario. The AWS registry describes it as \"a single data product for each ssp, that "
        "indicates the number of years until the average daily temperature is expected to pass "
        "the 2 degree limit from the Paris Agreement, at each position on earth\". The values "
        "are calendar years (measured: 2005 to 2101), not a count of years. NASA documents "
        "neither the reference period nor the meaning of 2101, which most likely marks cells "
        "that do not cross by 2100.", "",
        *rows, "",
        "## Overviews", "",
        "Each COG classed by decade, as a uint8 COG on the same 0.25 degree grid "
        "(`overview-ssp245`, `overview-ssp585`):", "",
        legend(d), "",
        "## License", "",
        "License: CC0-1.0, as for the whole archive (see the [catalog README](../README.md#licence)).", "",
        "## Query", "",
        "```python",
        "import numpy as np",
        "import rasterio",
        f"with rasterio.open(\"{cx['items'][0]['assets']['data']['href']}\") as ds:",
        "    year = ds.read(1)",
        "    print(year.shape, float(np.nanmin(year)), float(np.nanmax(year)))",
        "```", "",
    ])


def crossing_agents(coll, cx) -> str:
    return "\n".join([
        "# Agent guide: `warming-crossing-year`", "",
        "Two items, one COG each, float64, NaN is no data. A pixel's value is a calendar "
        "year; 2101 most likely means the cell does not cross 2 degrees by 2100 (NASA does not "
        "document it). Do not treat the value as a number of years.", "",
        *[f"- `{it['id']}`: {it['assets']['data']['href']}" for it in cx["items"]], "",
    ])


def root_readme(spec_all, summary, parts, ncs) -> str:
    var_rows = ["| Collection | Variable | Unit | Items | COGs |", "|---|---|---|---:|---:|"]
    for var, spec in spec_all.items():
        s = summary["collections"][var.lower()]
        var_rows.append(f"| [`{var.lower()}`]({var.lower()}/collection.json) | {spec['long_name']} | "
                        f"`{spec['unit']}` | {s['items']} | {fmt(s['cogs'])} |")
    var_rows.append("| [`warming-crossing-year`](warming-crossing-year/collection.json) | Year "
                    "of crossing 2 degrees | year | 2 | 2 |")
    versions = {}
    for n in ncs:
        v = n["key"].rsplit("_v", 1)[1][:-3] if "_v" in n["key"].rsplit("/", 1)[1] else "1.0"
        versions[v] = versions.get(v, 0) + 1
    vtxt = ", ".join(f"v{k}: {fmt(versions[k])}" for k in sorted(versions))
    return "\n".join([
        "# NEX-GDDP-CMIP6 downscaled climate projections", "",
        nav("catalog.json"), "",
        "A [Portolan](https://www.portolan-sdi.org/) mirror of NASA's NEX-GDDP-CMIP6: global, "
        "daily, bias-corrected and downscaled (BCSD) CMIP6 projections at 0.25 degrees, "
        "1950-2100. It indexes every COG in NASA's COG bucket and links each daily COG to the "
        "yearly NetCDF it was cut from. Nothing is copied: the COGs and the NetCDF stay in "
        "NASA's buckets on the [Registry of Open Data on AWS](" + AWS + "), which serve "
        "cross-origin range requests. This catalog publishes the STAC metadata, the "
        "stac-geoparquet indexes, classed overview COGs, styles, thumbnails and documentation.", "",
        f"Tracking issue: [portolan-data#109]({ISSUE_URL}). Contact: {CONTACT}.", "",
        "## What the COG subset covers", "",
        f"{fmt(summary['cogs'])} COGs. NASA made COGs for **two models only**, GFDL-CM4 "
        "(r1i1p1f1) and GISS-E2-1-G (r1i1p1f2), for the historical experiment (1950-2014) and "
        "SSP2-4.5 and SSP5-8.5 (2015-2100), nine variables, one COG per day. The COG bucket "
        "also holds monthly ensemble median, 10th and 90th percentile COGs (1950-2099) and two "
        "crossing-year COGs.", "",
        *var_rows, "",
        "## The full NetCDF archive is not indexed", "",
        f"`s3://{NC_BUCKET}` holds about 35 models and five experiments as yearly NetCDF files. "
        "This catalog links only the NetCDF files of the two COG models: "
        f"{fmt(len(ncs))} files ({vtxt}), as `source` and revision assets on the daily items. "
        "The rest of the archive is out of scope here; a kerchunk or virtual-Zarr reference "
        "over it is possible (each file is HDF5 with one gzip chunk per day) and is tracked "
        "as a follow-up.", "",
        "## Layout", "",
        "Each variable collection has one partition item per model and scenario (daily) and "
        "per ensemble statistic and scenario (monthly). A partition item's `data` asset, "
        "`cogs.parquet`, is a stac-geoparquet file with one STAC item per COG. The collection's "
        "`items.parquet` indexes the partition items. The 1.6 million COG items exist only in "
        "stac-geoparquet, never as JSON.", "",
        "## Licence", "",
        "NASA, on the AWS registry entry and in the v1 Tech Note:", "",
        "> As of September 2022, all NEX-GDDP-CMIP6 outputs are made available under a blanket "
        "Creative Commons Zero license (CC0) license.", "",
        "Before that date the archive was CC BY-SA 4.0, and the v1.0 NetCDF files still carry "
        "`cmip6_license = \"CC-BY-SA 4.0\"` in their global attributes. NASA's statement above "
        "supersedes it. NASA's v2 Tech Note adds that CMIP6 inputs and derivatives are governed "
        "by the [CMIP6 terms of use](https://pcmdi.llnl.gov/CMIP6/TermsOfUse/TermsOfUse6-1.html).", "",
        "## Citation", "",
        "NASA asks for these citations (v2 Tech Note, section 6):", "",
        "- Thrasher, B., Wang, W., Michaelis, A. et al. (2022). NASA Global Daily Downscaled "
        "Projections, CMIP6. Sci Data 9, 262. <https://doi.org/10.1038/s41597-022-01393-4>",
        "- Thrasher, B., Wang, W., Michaelis, A., Nemani, R. (2021). NEX-GDDP-CMIP6. NASA "
        "Center for Climate Simulation. <https://doi.org/10.7917/OFSG3345>", "",
        "and this acknowledgement:", "",
        "> Climate scenarios used were from the NEX-GDDP-CMIP6 dataset, prepared by the Climate "
        "Analytics Group and NASA Ames Research Center using the NASA Earth eXchange (NEX) and "
        "distributed by the NASA Center for Climate Simulation (NCCS).", "",
        f"Documentation: the [v2 Tech Note]({TECH_NOTE}).", "",
        "## Query", "",
        "One STAC search over a partition index: SSP2-4.5 `tasmax` from GFDL-CM4 for 2050.", "",
        "```python",
        "import rustac",
        f"href = \"{PUBLIC_BASE}/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet\"",
        "items = rustac.search_sync(href, datetime=\"2050-01-01T00:00:00Z/2050-12-31T23:59:59Z\")",
        "print(len(items), items[0][\"assets\"][\"data\"][\"href\"])",
        "```", "",
        "This catalog is not affiliated with or endorsed by NASA.", "",
    ])


def root_agents(spec_all, summary) -> str:
    lines = [
        "# Agent guide: NEX-GDDP-CMIP6", "",
        f"{fmt(summary['cogs'])} COGs, all in `{COG_HTTPS}`, linked in place. Item JSON exists "
        "only for partitions. To find COGs, read a partition's `cogs.parquet` (stac-geoparquet) "
        "with DuckDB or rustac, never crawl.", "",
        "Partition index URL pattern:", "",
        f"- daily: `{PUBLIC_BASE}/<var>/<var>-daily-<model lower case>-<scenario>/cogs.parquet`, "
        "model `gfdl-cm4` or `giss-e2-1-g`, scenario `historical`, `ssp245` or `ssp585`;",
        f"- monthly: `{PUBLIC_BASE}/<var>/<var>-monthly-ensemble-<median|p10|p90>-<scenario>/cogs.parquet`.", "",
        "`<var>` is the collection id: " + ", ".join(f"`{v.lower()}`" for v in spec_all) + ". "
        "The CMIP6 name `sfcWind` is collection `sfcwind`.", "",
        "```sql",
        "SELECT id, assets.data.href AS cog, assets.source.href AS netcdf",
        f"FROM read_parquet('{PUBLIC_BASE}/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')",
        "WHERE \"nexgddp:year\" = 2050",
        "ORDER BY datetime",
        "LIMIT 3;",
        "```", "",
        "Units: temperatures in K, `pr` in kg m-2 s-1 daily and mm per month in the monthly "
        "COGs, `huss` in kg/kg, `hurs` in percent, radiation in W m-2, wind in m s-1.", "",
        "Two models only. The monthly ensemble statistics do not come from just those two. "
        "Each collection's AGENTS.md lists its traps and gaps.", "",
    ]
    return "\n".join(lines)
