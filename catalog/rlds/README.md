# Surface Downwelling Longwave Radiation (`rlds`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/rlds/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

Longwave (thermal infrared) radiation reaching the surface from the atmosphere and clouds, a daily mean in W m-2. CF standard name `surface_downwelling_longwave_flux_in_air`, cell methods `area: time: mean`, unit `W m-2`, from the NetCDF variable attributes.

NASA wrote these 173,010 daily and 8,460 monthly rlds COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`rsds`](../rsds/README.md), [`tas`](../tas/README.md).

## Partitions

One item per row and scenario, id `rlds-daily-<model>-<scenario>` or `rlds-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,725 | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,725 | 31,390 | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- None: every rlds partition has a COG for every day (365-day calendar) or month in its range.

## Overviews

### Surface Downwelling Longwave Radiation, 1985-2014 mean (W m-2)

The 1985-2014 mean of NASA's monthly ensemble-median rlds COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 288.459 W m-2, and 90% of cells lie between 189.059 and 406.205 W m-2. Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 200 W m-2 | `#09061F` |
| 2 | 200 to 225 W m-2 | `#320A5E` |
| 3 | 225 to 250 W m-2 | `#62146E` |
| 4 | 250 to 275 W m-2 | `#8F2469` |
| 5 | 275 to 300 W m-2 | `#BC3754` |
| 6 | 300 to 325 W m-2 | `#E05536` |
| 7 | 325 to 350 W m-2 | `#F68013` |
| 8 | 350 to 375 W m-2 | `#FBB61A` |
| 9 | 375 W m-2 and above | `#F1EC6D` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) rlds COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/rlds/rlds-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of rlds with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/rlds/rlds_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
