# NEX-GDDP-CMIP6 downscaled climate projections: Portolan mirror

The build tools and the tracked metadata of a [Portolan](https://www.portolan-sdi.org/)
catalog of NASA's [NEX-GDDP-CMIP6](https://registry.opendata.aws/nex-gddp-cmip6/):
global, daily, bias-corrected and downscaled CMIP6 projections at 0.25
degrees, 1950-2100.

- Published catalog: <https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/catalog.json>
  ([data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/catalog.json),
  [Source Cooperative](https://source.coop/portolan-mirrors/nex-gddp-cmip6))
- Source: `s3://nex-gddp-cmip6-cog` (COGs) and `s3://nex-gddp-cmip6` (NetCDF),
  public, us-west-2, on the Registry of Open Data on AWS
- Tracking issue: [portolan-data#109](https://github.com/portolan-sdi/portolan-data/issues/109)
- Contact: nissim@radiant.earth

## What it publishes

NASA's COG bucket holds a subset of the archive: **two models only**
(GFDL-CM4 and GISS-E2-1-G), the historical experiment and SSP2-4.5 and
SSP5-8.5, nine variables, one COG per day, plus monthly ensemble statistics
and two crossing-year layers: 1,633,105 COGs, 1.81 TB. This catalog indexes
every one of them, linked in place, and links each daily COG to the yearly
NetCDF v1.0 file it was cut from, with NASA's later revisions beside it.

| Collection | What |
|---|---|
| `hurs`, `huss`, `pr`, `rlds`, `rsds`, `sfcwind`, `tas`, `tasmax`, `tasmin` | One per variable: 6 daily partition items (model x scenario) and 9 monthly ones (statistic x scenario), two classed overviews for the temperatures and `pr`, one for the others |
| `warming-crossing-year` | NASA's two crossing-year COGs (SSP2-4.5, SSP5-8.5) |

Each partition item's `data` asset is a stac-geoparquet file, `cogs.parquet`,
with one STAC item per COG (URL, size, MD5 from the single-part ETag,
datetime, model, scenario). The 1.6 million COG items are never written as
JSON, so the tree stays at about 150 STAC documents. Each collection also has
`items.parquet` (its partition items as stac-geoparquet), classed uint8
overview COGs at the data's own 0.25 degree grid with colour classes and a
render, MapLibre styles and a framed thumbnail. The upload is about 86 MB.

Both of NASA's buckets answer a cross-origin range request with
`Access-Control-Allow-Origin: *` and `206 Partial Content`, checked
2026-12-25 on a daily COG, a monthly COG, a crossing COG, a v1.0 NetCDF and a
v2.0 NetCDF, so every linked file can be read from a browser.

### The full NetCDF archive

`s3://nex-gddp-cmip6` holds about 35 models and five experiments. Only the
13,608 NetCDF files of the two COG models are linked here. A kerchunk or
virtual-Zarr reference over the whole archive is feasible: each file is HDF5
(NetCDF4) with one gzip chunk of 600 x 1440 per day, and one kerchunk scan
took 2.4 s and wrote 63 KB of references (365 chunks). NASA's v2.0 index
lists 115,246 files, so a scan of the current version of every file would be
about 5 hours at 16 workers and about 7 GB of JSON references before
compression (Parquet references are much smaller). It is not built here.

## Query

The Done-when search: the SSP2-4.5 `tasmax` items of GFDL-CM4 for 2050.

```sql
SELECT id, datetime, assets.data.href AS cog, assets.source.href AS netcdf
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Run on 2026-12-25 (365 rows; the first three, `id | datetime | cog | netcdf`):

```text
tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050_01_01 | 2050-01-01T00:00:00Z | https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050_01_01.tif | https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com/NEX-GDDP-CMIP6/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050.nc
tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050_01_02 | 2050-01-02T00:00:00Z | https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050_01_02.tif | https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com/NEX-GDDP-CMIP6/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050.nc
tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050_01_03 | 2050-01-03T00:00:00Z | https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050_01_03.tif | https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com/NEX-GDDP-CMIP6/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2050.nc
```

The same search with rustac:

```python
import rustac
href = "https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet"
items = rustac.search_sync(href, datetime="2050-01-01T00:00:00Z/2050-12-31T23:59:59Z")
print(len(items))  # 365
```

## Build

Prerequisites: Python 3.12, the GDAL command-line tools (`gdal_translate`,
`gdalwarp`), and Node.js for the STAC validator.

```bash
uv venv -p 3.12 .venv
uv pip install -p .venv -r requirements.txt 'rashid>=0.5.2,<0.6.0'
npm install --global stac-node-validator@2.0.0
export PATH=$PWD/.venv/bin:$PATH
env -u AWS_PROFILE python tools/upstream.py list       # both listings, about 2 minutes
env -u AWS_PROFILE python tools/make_overview.py       # 30-year means of the monthly COGs, about 10 minutes
python tools/build_catalog.py                          # the tree, about 4 minutes
python tools/make_thumbnail.py                         # after a first build, which writes the classes
python tools/build_catalog.py                          # records the thumbnails' size and MD5
python tests/run_all.py
DOCS_BASE=catalog python tests/test_doc_queries.py
```

To rebuild from the published state instead (no listing, no reads of NASA's
files): `python tools/build_catalog.py --from-published`.

| Tool | Does |
|---|---|
| `tools/upstream.py` | Lists both buckets anonymously (`list`), or probes them cheaply for a change (`probe`) |
| `tools/make_overview.py` | Builds the classed overview COGs from NASA's monthly ensemble-median COGs and the crossing COGs |
| `tools/make_thumbnail.py` | Renders each collection's 3:2 thumbnail over Esri World Light Gray |
| `tools/build_catalog.py` | Writes every STAC object, index and style; `tools/docs.py` writes the READMEs and agent guides |
| `tools/sync.py` | Probe, then list, rebuild overviews and thumbnails that changed, and rebuild the tree |
| `tools/preflight.py` | Refuses a publish of an unbuilt tree, or a local file that does not match its metadata |
| `tools/publish.py`, `tools/publish_state.py` | Upload the catalog, then the state |
| `tools/compare_published.py` | Compares every tracked catalog file with its published copy |

## How this mirror stays current

`.github/workflows/sync.yml` runs every Monday and on the 1st of each month,
with no agent or person in the loop. NASA's registry entry says "No future
updates planned", but the NetCDF archive has had three revisions since 2022,
so the sync follows new files in both buckets.

1. It downloads the state the published catalog was built from (`sync/` in
   the bucket: the two listings and the probe state). The overview records
   and the `updated` stamps are tracked in git (`tools/overviews.json`,
   `tools/updated.json`).
2. Weekly, it probes: it lists the COG bucket's folders, asks each folder for
   one key after its last known key, and compares the ETags of NASA's NetCDF
   md5 index files, about 250 requests. It never lists the 1.6 million COGs.
   On the 1st of the month it lists both buckets in full instead (about 1,700
   list requests), which also catches a replaced object.
3. When nothing changed, it stops and publishes nothing. When only the
   probe state moved (for example a NetCDF index revised for another model),
   it publishes the new state only.
4. Otherwise it lists in full, rebuilds the overviews whose source COGs
   changed (and those collections' thumbnails), rebuilds the tree, gates it
   with the same tests as CI, and publishes the catalog and then the state.
   A second job, with no cloud credentials, commits the tracked files that
   changed. A third checks that the tree rebuilt from the published state
   equals main and runs the documented queries. A fourth opens an issue on
   failure, closes it after a clean run, and leaves a notice when a run
   published a change.

Credentials come from the org's OIDC role
(`arn:aws:iam::939788573396:role/source-coop-portolan-mirrors`); the
repository stores no secret. `publish.yml` publishes main after every push.
`docs-check.yml` runs the documented queries weekly. GitHub disables a
scheduled workflow after 60 days without repository activity, so check the
Actions tab if NASA announces new data.

## Licence and citation

NASA, on the AWS registry entry and in the v1 Tech Note: "As of September
2022, all NEX-GDDP-CMIP6 outputs are made available under a blanket Creative
Commons Zero license (CC0) license." NASA asks users to cite Thrasher et al.
(2022), <https://doi.org/10.1038/s41597-022-01393-4>, and the dataset,
<https://doi.org/10.7917/OFSG3345>; the [catalog README](catalog/README.md)
has the full citations and the acknowledgement text. The code in this
repository is under the [LICENSE](LICENSE). This catalog is not affiliated
with or endorsed by NASA.
