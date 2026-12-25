# Precipitation (`pr`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/pr/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

Precipitation, rain and snow together, as a mass flux at the surface averaged over the day. CF standard name `precipitation_flux`, cell methods `area: time: mean`, unit `kg m-2 s-1` (multiply by 86400 for mm per day), from the NetCDF variable attributes. Monthly COGs differ (measured: they hold monthly totals in mm, matching the sum of daily pr x 86400 over the month).

NASA wrote these 173,007 daily and 8,460 monthly pr COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`tas`](../tas/README.md), [`hurs`](../hurs/README.md).

## Partitions

One item per row and scenario, id `pr-daily-<model>-<scenario>` or `pr-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,722 (3 absent) | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,725 | 31,390 | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- `pr-daily-gfdl-cm4-historical`: 3 days absent from NASA's bucket: 1965-10-15, 1988-07-27, 1988-08-30.

## Overviews

### Precipitation, 1985-2014 mean (mm/month)

The 1985-2014 mean of NASA's monthly ensemble-median pr COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 38.57 mm/month, and 90% of cells lie between 2.154 and 175.813 mm/month. Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 10 mm/month | `#F7FCC7` |
| 2 | 10 to 25 mm/month | `#E1F3B2` |
| 3 | 25 to 50 mm/month | `#B7E3B6` |
| 4 | 50 to 75 mm/month | `#78CBBC` |
| 5 | 75 to 100 mm/month | `#40B5C4` |
| 6 | 100 to 150 mm/month | `#2195C0` |
| 7 | 150 to 200 mm/month | `#216AAD` |
| 8 | 200 to 300 mm/month | `#24419A` |
| 9 | 300 mm/month and above | `#152772` |

### Change in precipitation, 2070-2099 SSP5-8.5 relative to 1985-2014 (%)

The 2070-2099 SSP5-8.5 mean of NASA's monthly ensemble-median pr COGs relative to their 1985-2014 historical mean, in percent; cells with a baseline at or below 0.1 mm/month are no data. Over its 258,755 land cells (not area-weighted) the median is 12.016 %, and 90% of cells lie between -22.366 and 65.969 %. Asset `overview-change`, style `styles/change.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below -40 % | `#734208` |
| 2 | -40 to -20 % | `#AD7021` |
| 3 | -20 to -10 % | `#D8B46C` |
| 4 | -10 to -5 % | `#F3E4BB` |
| 5 | -5 to 5 % | `#F4F5F5` |
| 6 | 5 to 10 % | `#BFE7E1` |
| 7 | 10 to 20 % | `#70C1B6` |
| 8 | 20 to 40 % | `#23867E` |
| 9 | 40 % and above | `#015349` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) pr COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/pr/pr-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of pr with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/pr/pr_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
