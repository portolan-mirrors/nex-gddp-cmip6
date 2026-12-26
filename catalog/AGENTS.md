# Agent guide: NEX-GDDP-CMIP6

1,633,105 COGs, all in `https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com`, linked in place. Item JSON exists only for partitions. To find COGs, read a partition's `cogs.parquet` (stac-geoparquet) with DuckDB or rustac, never crawl.

## Partition indexes

- daily: `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/<var>/<var>-daily-<model lower case>-<scenario>/cogs.parquet`, model `gfdl-cm4` or `giss-e2-1-g`, scenario `historical`, `ssp245` or `ssp585`;
- monthly: `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/<var>/<var>-monthly-ensemble-<median|p10|p90>-<scenario>/cogs.parquet`.

`<var>` is the collection id: `hurs`, `huss`, `pr`, `rlds`, `rsds`, `sfcwind`, `tas`, `tasmax`, `tasmin`. The CMIP6 name `sfcWind` is collection `sfcwind`.

Columns: `id`, `datetime`, `start_datetime`, `end_datetime`, `nexgddp:variable`, `nexgddp:scenario`, `nexgddp:frequency`, `nexgddp:year`; daily rows also `nexgddp:model`, `nexgddp:member` and `nexgddp:grid_label`, monthly rows `nexgddp:statistic`; `assets.data.href` (COG URL) with `file:size` and `file:checksum`; daily rows `assets.source.href` (the v1.0 yearly NetCDF) and its band number in `assets.source.description`.

```sql
SELECT id, assets.data.href AS cog, assets.source.href AS netcdf
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime
LIMIT 3;
```

Compare variables by joining two partitions on `datetime` (same model and scenario):

```sql
SELECT x.datetime, x.assets.data.href AS tasmax, n.assets.data.href AS tasmin
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet') x
JOIN read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmin/tasmin-daily-gfdl-cm4-ssp245/cogs.parquet') n
  USING (datetime)
WHERE x."nexgddp:year" = 2050
ORDER BY x.datetime
LIMIT 3;
```

## Grid and files

- COGs: EPSG:4326, 0.25 degree, 1440 x 600 cells, -180 to 180 and -60 to 90, north up, float32 with NaN outside land. Cells are not equal-area: weight by cos(latitude) for regional means.
- NetCDF: one year per file, longitudes 0 to 360, latitudes south to north, calendar `365_day` (no 29 February; band numbers count that calendar).

## Traps

- Daily COGs and index rows follow the 365-day calendar: no year has a 29 February, and `nexgddp:missing` does not list it.
- Only GFDL-CM4 and GISS-E2-1-G have daily COGs. Do not report results as a CMIP6 ensemble.
- Monthly `ensemble-*` COGs: the [AWS registry entry](https://registry.opendata.aws/nex-gddp-cmip6/) calls them "monthly aggregations across both models" (GFDL-CM4 and GISS-E2-1-G). Measured for July 2000 `tas` over one block (check below), the median is neither the median of the two models' monthly means nor the median of their 62 pooled daily values; other methods and months are untested. The inputs and method are undocumented: treat them as NASA's product, not as a statistic you can recompute from the daily COGs. Their SSP series stop in 2099.
- Daily COGs were cut from NetCDF v1.0. NASA has since published v1.1, v1.2 and v2.0 revisions of some files (`netcdf-<year>-v<version>` assets on the partition items); values can differ.
- `overview-*` assets are classed pictures (uint8, 0 is no data): read values from the COGs, never from an overview.
- Units: temperatures in K, `pr` in kg m-2 s-1 daily and mm per month monthly, `huss` in kg/kg, `hurs` in percent, radiation in W m-2, wind in m s-1.

## Check: the monthly median against the two models

Reads one 512 x 512 block (longitude -52 to 76, latitude -38 to 90) of the 62 July 2000 daily `tas` COGs and of the monthly median. It prints the land cells compared and the mean absolute difference in K between NASA's median and (a) the median of the two models' monthly means, (b) the median of the 62 pooled daily values. On 2026-12-26 it printed `107138 0.51 0.53`.

```python
import numpy as np
import rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.windows import Window
COG = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com"
W = Window(512, 0, 512, 512)
def read(key):
    with rasterio.open(f"{COG}/{key}") as ds:
        return ds.read(1, window=W).astype("float64")
runs = {"GFDL-CM4": ("r1i1p1f1", "gr1"), "GISS-E2-1-G": ("r1i1p1f2", "gn")}
days = []
for model, (member, grid) in runs.items():
    keys = [f"daily/{model}/historical/{member}/tas/tas_day_{model}_historical_{member}_{grid}_2000_07_{d:02d}.tif"
            for d in range(1, 32)]
    with ThreadPoolExecutor(8) as ex:
        days.append(np.stack(list(ex.map(read, keys))))
of_means = np.median([d.mean(axis=0) for d in days], axis=0)
pooled = np.median(np.concatenate(days), axis=0)
med = read("monthly/CMIP6_ensemble_median/tas/tas_month_ensemble-median_historical_200007.tif")
ok = np.isfinite(med) & np.isfinite(of_means) & np.isfinite(pooled)
print(int(ok.sum()), round(float(np.abs(med - of_means)[ok].mean()), 2),
      round(float(np.abs(med - pooled)[ok].mean()), 2))
```

Provenance: CMIP6 model runs, bias-corrected and spatially disaggregated by NASA NEX (Thrasher et al. 2022), written as NetCDF v1.0 and cut into COGs by NASA (S3 dates of the COGs: October 2022). Each collection's AGENTS.md adds its own traps.
