# Near-Surface Relative Humidity (`hurs`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/hurs/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

Relative humidity near the surface: the water vapour in the air as a percentage of what the air could hold at saturation at its temperature. It is a daily mean. CF standard name `relative_humidity`, cell methods `area: time: mean`, unit `%`, from the NetCDF variable attributes.

NASA wrote these 173,004 daily and 8,460 monthly hurs COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`huss`](../huss/README.md), [`tas`](../tas/README.md).

## Partitions

One item per row and scenario, id `hurs-daily-<model>-<scenario>` or `hurs-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,725 | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,719 (6 absent) | 31,390 | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- `hurs-daily-giss-e2-1-g-historical`: 6 days absent from NASA's bucket: 2006-07-25, 2006-07-28, 2006-08-01, 2006-08-03, 2006-08-09, 2006-08-25.

## Overviews

### Near-Surface Relative Humidity, 1985-2014 mean (%)

The 1985-2014 mean of NASA's monthly ensemble-median hurs COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 79.176 %, and 90% of cells lie between 29.615 and 90.042 %. Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 30 % | `#734208` |
| 2 | 30 to 40 % | `#AD7021` |
| 3 | 40 to 50 % | `#D8B46C` |
| 4 | 50 to 60 % | `#F3E4BB` |
| 5 | 60 to 70 % | `#F4F5F5` |
| 6 | 70 to 75 % | `#BFE7E1` |
| 7 | 75 to 80 % | `#70C1B6` |
| 8 | 80 to 85 % | `#23867E` |
| 9 | 85 % and above | `#015349` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) hurs COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/hurs/hurs-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of hurs with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/hurs/hurs_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
