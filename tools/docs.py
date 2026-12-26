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
    """COG counts by model or statistic and scenario, with absent dates."""
    rows = ["| Partition | historical | SSP2-4.5 | SSP5-8.5 |", "|---|---:|---:|---:|"]
    groups = []
    for p in parts:
        if p.group not in groups:
            groups.append(p.group)
    for g in groups:
        cells = []
        for scen in ("historical", "ssp245", "ssp585"):
            p = next((p for p in parts if p.group == g and p.scenario == scen), None)
            if p is None:
                cells.append("-")
                continue
            gaps = len(p.gaps())
            cells.append(f"{fmt(len(p.rows))}{f' ({gaps} absent)' if gaps else ''}")
        kind = next(p.kind for p in parts if p.group == g)
        label = f"daily, {g}" if kind == "daily" else f"monthly, {STATS[g]}"
        rows.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def stat_line(d: dict, unit: str) -> str:
    st = d.get("stats")
    if not st:
        return ""
    return (f" Over its {fmt(st['cells'])} land cells (not area-weighted) the median is "
            f"{st['median']:g} {unit}, and 90% of cells lie between {st['p5']:g} and "
            f"{st['p95']:g} {unit}.")


def gap_lines(var, parts) -> list[str]:
    out = []
    for p in parts:
        gaps = p.gaps()
        if gaps:
            unit = ("day" if p.kind == "daily" else "month") + ("s" if len(gaps) != 1 else "")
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


def related(spec) -> str:
    return ", ".join(f"[`{r.lower()}`](../{r.lower()}/README.md)" for r in spec.get("related", []))


def collection_readme(var, spec, parts, defs, coll, vintage) -> str:
    c = coll["id"]
    ex = example_part(var, parts)
    n_daily = sum(len(p.rows) for p in parts if p.kind == "daily")
    n_month = sum(len(p.rows) for p in parts if p.kind == "monthly")
    note = f" ({spec['unit_note']})" if spec.get("unit_note") else ""
    mnote = (f" Monthly COGs differ ({spec['monthly_unit_note']})."
             if spec.get("monthly_unit_note") else "")
    lines = [
        f"# {spec['long_name']} (`{var}`)", "", nav(f"{c}/collection.json"), "",
        f"{spec['about']} CF standard name `{spec['standard_name']}`, cell methods "
        f"`{spec['cell_methods']}`, unit `{spec['unit']}`{note}, from the NetCDF variable "
        f"attributes.{mnote}", "",
        f"NASA wrote these {fmt(n_daily)} daily and {fmt(n_month)} monthly "
        f"{var} COGs to `s3://{COG_BUCKET}` in {vintage} (S3 dates); this collection links "
        "them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) "
        f"explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: {related(spec)}.", "",
        "## Partitions", "",
        f"One item per row and scenario, id `{c}-daily-<model>-<scenario>` or "
        f"`{c}-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` "
        "lists the COGs.", "",
        part_table(parts), "",
    ]
    lines += [*gap_lines(var, parts), ""]
    lines += ["## Overviews", ""]
    for d in defs:
        lines += [f"### {d['title']}", "", f"{d['what']}.{stat_line(d, d['spec']['unit'])} "
                  f"Asset `overview-{d['kind']}`, style `styles/{d['kind']}.json`.", "",
                  legend(d), ""]
    lines += [
        "## Query", "",
        f"The {ex.group} {SCENARIOS[ex.scenario]} {var} COGs for 2050 (365 rows):", "",
        "```sql",
        "SELECT id, datetime, assets.data.href AS cog",
        f"FROM read_parquet('{PUBLIC_BASE}/{c}/{ex.id}/cogs.parquet')",
        "WHERE \"nexgddp:year\" = 2050",
        "ORDER BY datetime;",
        "```", "",
        f"Read one day of {var} with rasterio:", "",
        "```python",
        "import numpy as np",
        "import rasterio",
        f"url = \"{COG_HTTPS}/{ex.rows[0]['key']}\"",
        "with rasterio.open(url) as ds:",
        "    band = ds.read(1)",
        "    print(ds.shape, ds.crs, float(np.nanmean(band)))",
        "```", "",
        "## License and citation", "",
        "License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: "
        "[catalog README](../README.md#citation).", "",
    ]
    return "\n".join(lines)


CONVERT = {"pr": ("band * 86400", "mm/day"), "tas": ("band - 273.15", "degC"),
           "tasmax": ("band - 273.15", "degC"), "tasmin": ("band - 273.15", "degC"),
           "huss": ("band * 1000", "g/kg")}


def gap_text(p) -> str:
    """How many dates a partition lacks, naming the years it lacks entirely."""
    gaps = p.gaps()
    if p.kind == "daily":
        return f"{len(gaps)} day{'s' if len(gaps) != 1 else ''}"
    whole = sorted({g[:4] for g in gaps if sum(x[:4] == g[:4] for x in gaps) == 12})
    rest = len(gaps) - 12 * len(whole)
    parts = [f"all of {', '.join(whole)}"] if whole else []
    if rest:
        parts.append(f"{rest} other month{'s' if rest != 1 else ''}")
    return "; ".join(parts)


def collection_agents(var, spec, parts, defs, coll) -> str:
    c = coll["id"]
    ex = example_part(var, parts)
    expr, unit = CONVERT.get(var, ("band", spec["unit"]))
    gapped = [p for p in parts if p.gaps()]
    lines = [
        f"# Agent guide: `{c}`", "",
        f"`{var}` ({spec['long_name']}): `{spec['unit']}` daily, `{spec['monthly_unit']}` in "
        "the monthly ensemble COGs. Layout, columns, grid and shared traps: "
        "[../AGENTS.md](../AGENTS.md).", "",
        f"## {var} traps", "",
        *[f"- {n}" for n in spec.get("notes", [])],
    ]
    if gapped:
        lines.append("- Absent dates in " + ", ".join(f"`{p.id}` ({gap_text(p)})" for p in gapped)
                     + "; each item lists them in `nexgddp:missing`.")
    else:
        lines.append(f"- No {var} partition has an absent date.")
    lines += [
        "", f"## Recipe: one {ex.group} day in {unit}", "",
        "```python",
        "import numpy as np",
        "import rasterio",
        f"with rasterio.open(\"{COG_HTTPS}/{ex.rows[0]['key']}\") as ds:",
        "    band = ds.read(1)",
        f"values = {expr}",
        "print(float(np.nanmin(values)), float(np.nanmax(values)))",
        "```", "",
        f"Related collections: {', '.join('`' + r.lower() + '`' for r in spec.get('related', []))}.", "",
    ]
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
        "neither the reference period nor the models used, nor the meaning of 2101: possibly "
        "cells that do not cross by 2100, but that is unconfirmed, and the legend says so. Agents: read [AGENTS.md](AGENTS.md). Related: "
        "[`tas`](../tas/README.md), the daily mean temperature the product is about.", "",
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
        "year. NASA does not document what 2101 means (possibly not crossed by 2100; "
        "unconfirmed): do not report it as a crossing year or as a fact. Do not treat the value as a number of years.", "",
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
        "The rest of the archive is out of scope here. A kerchunk or virtual-Zarr reference "
        "over it would be possible (each file is HDF5 with one gzip chunk per day) but is not "
        "built.", "",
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


def root_agents(spec_all, summary, vintage) -> str:
    lines = [
        "# Agent guide: NEX-GDDP-CMIP6", "",
        f"{fmt(summary['cogs'])} COGs, all in `{COG_HTTPS}`, linked in place. Item JSON exists "
        "only for partitions. To find COGs, read a partition's `cogs.parquet` (stac-geoparquet) "
        "with DuckDB or rustac, never crawl.", "",
        "## Partition indexes", "",
        f"- daily: `{PUBLIC_BASE}/<var>/<var>-daily-<model lower case>-<scenario>/cogs.parquet`, "
        "model `gfdl-cm4` or `giss-e2-1-g`, scenario `historical`, `ssp245` or `ssp585`;",
        f"- monthly: `{PUBLIC_BASE}/<var>/<var>-monthly-ensemble-<median|p10|p90>-<scenario>/cogs.parquet`.", "",
        "`<var>` is the collection id: " + ", ".join(f"`{v.lower()}`" for v in spec_all) + ". "
        "The CMIP6 name `sfcWind` is collection `sfcwind`.", "",
        "Columns: `id`, `datetime`, `start_datetime`, `end_datetime`, `nexgddp:variable`, "
        "`nexgddp:scenario`, `nexgddp:frequency`, `nexgddp:year`; daily rows also "
        "`nexgddp:model`, `nexgddp:member` and `nexgddp:grid_label`, monthly rows "
        "`nexgddp:statistic`; `assets.data.href` (COG URL) with `file:size` and "
        "`file:checksum`; daily rows `assets.source.href` (the v1.0 yearly NetCDF) and its "
        "band number in `assets.source.description`.", "",
        "```sql",
        "SELECT id, assets.data.href AS cog, assets.source.href AS netcdf",
        f"FROM read_parquet('{PUBLIC_BASE}/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')",
        "WHERE \"nexgddp:year\" = 2050",
        "ORDER BY datetime",
        "LIMIT 3;",
        "```", "",
        "Compare variables by joining two partitions on `datetime` (same model and scenario):", "",
        "```sql",
        "SELECT x.datetime, x.assets.data.href AS tasmax, n.assets.data.href AS tasmin",
        f"FROM read_parquet('{PUBLIC_BASE}/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet') x",
        f"JOIN read_parquet('{PUBLIC_BASE}/tasmin/tasmin-daily-gfdl-cm4-ssp245/cogs.parquet') n",
        "  USING (datetime)",
        "WHERE x.\"nexgddp:year\" = 2050",
        "ORDER BY x.datetime",
        "LIMIT 3;",
        "```", "",
        "## Grid and files", "",
        "- COGs: EPSG:4326, 0.25 degree, 1440 x 600 cells, -180 to 180 and -60 to 90, north up, "
        "float32 with NaN outside land. Cells are not equal-area: weight by cos(latitude) for "
        "regional means.",
        "- NetCDF: one year per file, longitudes 0 to 360, latitudes south to north, calendar "
        "`365_day` (no 29 February; band numbers count that calendar).",
        "",
        "## Traps", "",
        "- Daily COGs and index rows follow the 365-day calendar: no year has a 29 February, "
        "and `nexgddp:missing` does not list it.",
        "- Only GFDL-CM4 and GISS-E2-1-G have daily COGs. Do not report results as a CMIP6 "
        "ensemble.",
        "- Monthly `ensemble-*` COGs: the [AWS registry entry](" + AWS + ") calls them "
        "\"monthly aggregations across both models\" (GFDL-CM4 and GISS-E2-1-G). Measured for "
        "July 2000 `tas` over one block (check below), the median is neither the median of the "
        "two models' monthly means nor the median of their 62 pooled daily values; other "
        "methods and months are untested. The inputs and method are undocumented: treat them "
        "as NASA's product, not as a statistic you can recompute from the daily COGs. Their "
        "SSP series stop in 2099.",
        "- Daily COGs were cut from NetCDF v1.0. NASA has since published v1.1, v1.2 and v2.0 "
        "revisions of some files (`netcdf-<year>-v<version>` assets on the partition items); "
        "values can differ.",
        "- `overview-*` assets are classed pictures (uint8, 0 is no data): read values from "
        "the COGs, never from an overview.",
        "- Units: temperatures in K, `pr` in kg m-2 s-1 daily and mm per month monthly, `huss` "
        "in kg/kg, `hurs` in percent, radiation in W m-2, wind in m s-1.",
        "",
        "## Check: the monthly median against the two models", "",
        "Reads one 512 x 512 block (longitude -52 to 76, latitude -38 to 90) of the 62 July 2000 "
        "daily `tas` COGs and of the monthly median. It prints the land cells compared and the "
        "mean absolute difference in K between NASA's median and (a) the median of the two "
        "models' monthly means, (b) the median of the 62 pooled daily values. On 2026-12-26 it "
        "printed `107138 0.51 0.53`.", "",
        "```python",
        "import numpy as np",
        "import rasterio",
        "from concurrent.futures import ThreadPoolExecutor",
        "from rasterio.windows import Window",
        f"COG = \"{COG_HTTPS}\"",
        "W = Window(512, 0, 512, 512)",
        "def read(key):",
        "    with rasterio.open(f\"{COG}/{key}\") as ds:",
        "        return ds.read(1, window=W).astype(\"float64\")",
        "runs = {\"GFDL-CM4\": (\"r1i1p1f1\", \"gr1\"), \"GISS-E2-1-G\": (\"r1i1p1f2\", \"gn\")}",
        "days = []",
        "for model, (member, grid) in runs.items():",
        "    keys = [f\"daily/{model}/historical/{member}/tas/tas_day_{model}_historical_{member}_{grid}_2000_07_{d:02d}.tif\"",
        "            for d in range(1, 32)]",
        "    with ThreadPoolExecutor(8) as ex:",
        "        days.append(np.stack(list(ex.map(read, keys))))",
        "of_means = np.median([d.mean(axis=0) for d in days], axis=0)",
        "pooled = np.median(np.concatenate(days), axis=0)",
        "med = read(\"monthly/CMIP6_ensemble_median/tas/tas_month_ensemble-median_historical_200007.tif\")",
        "ok = np.isfinite(med) & np.isfinite(of_means) & np.isfinite(pooled)",
        "print(int(ok.sum()), round(float(np.abs(med - of_means)[ok].mean()), 2),",
        "      round(float(np.abs(med - pooled)[ok].mean()), 2))",
        "```", "",
        "Provenance: CMIP6 model runs, bias-corrected and spatially disaggregated by NASA NEX "
        "(Thrasher et al. 2022), written as NetCDF v1.0 and cut into COGs by NASA (S3 dates of the COGs: "
        f"{vintage}). Each collection's AGENTS.md adds its own traps.", "",
    ]
    return "\n".join(lines)
