# Agent guide: NEX-GDDP-CMIP6

1,633,105 COGs, all in `https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com`, linked in place. Item JSON exists only for partitions. To find COGs, read a partition's `cogs.parquet` (stac-geoparquet) with DuckDB or rustac, never crawl.

Partition index URL pattern:

- daily: `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/<var>/<var>-daily-<model lower case>-<scenario>/cogs.parquet`, model `gfdl-cm4` or `giss-e2-1-g`, scenario `historical`, `ssp245` or `ssp585`;
- monthly: `https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/<var>/<var>-monthly-ensemble-<median|p10|p90>-<scenario>/cogs.parquet`.

`<var>` is the collection id: `hurs`, `huss`, `pr`, `rlds`, `rsds`, `sfcwind`, `tas`, `tasmax`, `tasmin`. The CMIP6 name `sfcWind` is collection `sfcwind`.

```sql
SELECT id, assets.data.href AS cog, assets.source.href AS netcdf
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime
LIMIT 3;
```

Units: temperatures in K, `pr` in kg m-2 s-1 daily and mm per month in the monthly COGs, `huss` in kg/kg, `hurs` in percent, radiation in W m-2, wind in m s-1.

Two models only. The monthly ensemble statistics do not come from just those two. Each collection's AGENTS.md lists its traps and gaps.
