# Daily-Mean Near-Surface Wind Speed (`sfcWind`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

Wind speed near the surface (usually 10 m), the daily mean of the wind's magnitude, in m s-1. No direction is published. CF standard name `wind_speed`, cell methods `time: mean`, unit `m s-1`, from the NetCDF variable attributes.

NASA wrote these 172,980 daily and 8,460 monthly sfcWind COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`tas`](../tas/README.md).

## Partitions

One item per row and scenario, id `sfcwind-daily-<model>-<scenario>` or `sfcwind-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,725 | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,696 (29 absent) | 31,389 (1 absent) | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- `sfcwind-daily-giss-e2-1-g-historical`: 29 days absent from NASA's bucket: 2008-12-29, 2009-02-13, 2009-12-17, 2009-12-18, 2009-12-22, 2009-12-23, 2009-12-25, 2009-12-26, 2009-12-29, 2010-01-23 ....
- `sfcwind-daily-giss-e2-1-g-ssp245`: 1 day absent from NASA's bucket: 2025-02-03.

## Overviews

### Daily-Mean Near-Surface Wind Speed, 1985-2014 mean (m s-1)

The 1985-2014 mean of NASA's monthly ensemble-median sfcWind COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 3.208 m s-1, and 90% of cells lie between 1.247 and 5.692 m s-1. Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 1 m s-1 | `#F7F0F7` |
| 2 | 1 to 1.5 m s-1 | `#E3E0EE` |
| 3 | 1.5 to 2 m s-1 | `#C6CCE3` |
| 4 | 2 to 2.5 m s-1 | `#A1BBDA` |
| 5 | 2.5 to 3 m s-1 | `#73A9CF` |
| 6 | 3 to 3.5 m s-1 | `#3D93C2` |
| 7 | 3.5 to 4 m s-1 | `#1077B4` |
| 8 | 4 to 5 m s-1 | `#046198` |
| 9 | 5 m s-1 and above | `#03476F` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) sfcWind COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/sfcwind/sfcwind-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of sfcWind with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/sfcWind/sfcWind_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
