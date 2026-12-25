# Surface Downwelling Shortwave Radiation (`rsds`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/rsds/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

Shortwave (solar) radiation reaching the surface, direct and diffuse, a daily mean in W m-2 over the full 24 hours, night included. CF standard name `surface_downwelling_shortwave_flux_in_air`, cell methods `area: time: mean`, unit `W m-2`, from the NetCDF variable attributes.

NASA wrote these 173,004 daily and 8,460 monthly rsds COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`rlds`](../rlds/README.md), [`tas`](../tas/README.md).

## Partitions

One item per row and scenario, id `rsds-daily-<model>-<scenario>` or `rsds-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,725 | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,725 | 31,384 (6 absent) | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- `rsds-daily-giss-e2-1-g-ssp245`: 6 days absent from NASA's bucket: 2050-07-01, 2050-07-20, 2050-08-01, 2050-08-02, 2050-08-07, 2050-09-21.

## Overviews

### Surface Downwelling Shortwave Radiation, 1985-2014 mean (W m-2)

The 1985-2014 mean of NASA's monthly ensemble-median rsds COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 200.475 W m-2, and 90% of cells lie between 126.354 and 276.602 W m-2. Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 120 W m-2 | `#09061F` |
| 2 | 120 to 140 W m-2 | `#320A5E` |
| 3 | 140 to 160 W m-2 | `#62146E` |
| 4 | 160 to 180 W m-2 | `#8F2469` |
| 5 | 180 to 200 W m-2 | `#BC3754` |
| 6 | 200 to 220 W m-2 | `#E05536` |
| 7 | 220 to 240 W m-2 | `#F68013` |
| 8 | 240 to 260 W m-2 | `#FBB61A` |
| 9 | 260 W m-2 and above | `#F1EC6D` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) rsds COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/rsds/rsds-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of rsds with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/rsds/rsds_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
