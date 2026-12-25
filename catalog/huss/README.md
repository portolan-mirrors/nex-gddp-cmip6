# Near-Surface Specific Humidity (`huss`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/huss/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

Specific humidity near the surface: the mass of water vapour per mass of moist air, a daily mean. The unit `1` means kg/kg; the overview shows g/kg (x 1000). CF standard name `specific_humidity`, cell methods `area: time: mean`, unit `1` (kg kg-1 (dimensionless mass fraction)), from the NetCDF variable attributes.

NASA wrote these 173,002 daily and 8,460 monthly huss COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`hurs`](../hurs/README.md), [`tas`](../tas/README.md).

## Partitions

One item per row and scenario, id `huss-daily-<model>-<scenario>` or `huss-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,725 | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,717 (8 absent) | 31,390 | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- `huss-daily-giss-e2-1-g-historical`: 8 days absent from NASA's bucket: 1957-06-08, 1957-06-11, 1957-06-13, 1957-06-19, 1957-07-09, 1957-07-15, 1966-04-03, 1966-04-24.

## Overviews

### Near-Surface Specific Humidity, 1985-2014 mean (g/kg)

The 1985-2014 mean of NASA's monthly ensemble-median huss COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 5.493 g/kg, and 90% of cells lie between 1.706 and 18.817 g/kg. Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 1 g/kg | `#734208` |
| 2 | 1 to 2 g/kg | `#AD7021` |
| 3 | 2 to 3 g/kg | `#D8B46C` |
| 4 | 3 to 4 g/kg | `#F3E4BB` |
| 5 | 4 to 6 g/kg | `#F4F5F5` |
| 6 | 6 to 8 g/kg | `#BFE7E1` |
| 7 | 8 to 12 g/kg | `#70C1B6` |
| 8 | 12 to 16 g/kg | `#23867E` |
| 9 | 16 g/kg and above | `#015349` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) huss COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/huss/huss-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of huss with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/huss/huss_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
