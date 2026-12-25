# Agent guide: `sfcwind`

`sfcWind`: Daily-Mean Near-Surface Wind Speed, unit `m s-1` in the daily COGs and NetCDF, `m s-1` in the monthly ensemble COGs. NaN is no data (ocean, and south of 60 S).

## Find a COG

Never crawl. Read the partition's `cogs.parquet` (stac-geoparquet). The partition ids follow `sfcwind-daily-<model>-<scenario>` and `sfcwind-monthly-ensemble-<statistic>-<scenario>`, with the model in lower case:

- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-gfdl-cm4-historical/cogs.parquet` (23,725 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-gfdl-cm4-ssp245/cogs.parquet` (31,390 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-gfdl-cm4-ssp585/cogs.parquet` (31,390 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-giss-e2-1-g-historical/cogs.parquet` (23,696 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-giss-e2-1-g-ssp245/cogs.parquet` (31,389 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-giss-e2-1-g-ssp585/cogs.parquet` (31,390 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-median-historical/cogs.parquet` (780 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-median-ssp245/cogs.parquet` (1,020 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-median-ssp585/cogs.parquet` (1,020 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-p10-historical/cogs.parquet` (780 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-p10-ssp245/cogs.parquet` (1,020 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-p10-ssp585/cogs.parquet` (1,020 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-p90-historical/cogs.parquet` (780 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-p90-ssp245/cogs.parquet` (1,020 rows)
- `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-monthly-ensemble-p90-ssp585/cogs.parquet` (1,020 rows)

Columns: `id`, `datetime`, `start_datetime`, `end_datetime`, `nexgddp:variable`, `nexgddp:scenario`, `nexgddp:frequency`, `nexgddp:year`, daily rows also `nexgddp:model`, `nexgddp:member` and `nexgddp:grid_label`, monthly rows `nexgddp:statistic`; `assets.data.href` (COG URL), `assets.data`'s `file:size` and `file:checksum`, and on daily rows `assets.source.href` (the v1.0 yearly NetCDF).

```sql
SELECT count(*) AS cogs, min(datetime) AS first, max(datetime) AS last
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050;
```

## Traps

- The calendar has 365 days: there is never a 29 February.
- Only GFDL-CM4 and GISS-E2-1-G have daily COGs. Do not report results as a CMIP6 ensemble.
- The monthly `ensemble-*` COGs are not statistics of these two models: measured for July 2000, the median differs from the two-model mean. NASA does not say which ensemble they summarise, and their SSP series stop in 2099.
- Daily COGs were cut from NetCDF v1.0. NASA has since published v1.1, v1.2 and v2.0 revisions of some files (`netcdf-<year>-v<version>` assets on the partition items); values can differ.
- Each NetCDF holds one year; the COG for a day is the band at that day's index on the file's 365-day time axis. NetCDF longitudes run 0 to 360 and latitudes south to north (calendar `365_day`); the COGs run -180 to 180, north up.
