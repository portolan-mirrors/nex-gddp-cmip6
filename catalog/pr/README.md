# Precipitation (`pr`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/pr/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

CF standard name `precipitation_flux`, cell methods `area: time: mean`, unit `kg m-2 s-1` (multiply by 86400 for mm per day), as the NetCDF variable attributes give them. This collection indexes 173,007 daily and 8,460 monthly pr COGs in `s3://nex-gddp-cmip6-cog`, linked in place.

The monthly COGs are not in the daily unit: measured: the monthly ensemble COGs hold monthly totals in mm (their magnitude matches the sum of daily pr x 86400 over the month), not the daily COGs' kg m-2 s-1.

## Coverage: two models, not the full ensemble

NASA cut daily COGs for two CMIP6 models only, GFDL-CM4 and GISS-E2-1-G. The other models and the SSP1-2.6 and SSP3-7.0 runs of the archive are NetCDF only, in `s3://nex-gddp-cmip6`, and this collection does not index them. See the [catalog README](../README.md) for the full archive.

## Items

Each item is one partition. Its `data` asset is a stac-geoparquet file with one row per COG; daily items also carry the yearly NetCDF files the COGs were cut from.

| Item | Frequency | Model or statistic | Scenario | Years | COGs | Missing |
|---|---|---|---|---|---:|---:|
| `pr-daily-gfdl-cm4-historical` | daily | GFDL-CM4 | historical | 1950-2014 | 23,722 | 3 |
| `pr-daily-gfdl-cm4-ssp245` | daily | GFDL-CM4 | ssp245 | 2015-2100 | 31,390 | 0 |
| `pr-daily-gfdl-cm4-ssp585` | daily | GFDL-CM4 | ssp585 | 2015-2100 | 31,390 | 0 |
| `pr-daily-giss-e2-1-g-historical` | daily | GISS-E2-1-G | historical | 1950-2014 | 23,725 | 0 |
| `pr-daily-giss-e2-1-g-ssp245` | daily | GISS-E2-1-G | ssp245 | 2015-2100 | 31,390 | 0 |
| `pr-daily-giss-e2-1-g-ssp585` | daily | GISS-E2-1-G | ssp585 | 2015-2100 | 31,390 | 0 |
| `pr-monthly-ensemble-median-historical` | monthly | ensemble median | historical | 1950-2014 | 780 | 0 |
| `pr-monthly-ensemble-median-ssp245` | monthly | ensemble median | ssp245 | 2015-2099 | 1,020 | 0 |
| `pr-monthly-ensemble-median-ssp585` | monthly | ensemble median | ssp585 | 2015-2099 | 1,020 | 0 |
| `pr-monthly-ensemble-p10-historical` | monthly | ensemble 10th percentile | historical | 1950-2014 | 780 | 0 |
| `pr-monthly-ensemble-p10-ssp245` | monthly | ensemble 10th percentile | ssp245 | 2015-2099 | 1,020 | 0 |
| `pr-monthly-ensemble-p10-ssp585` | monthly | ensemble 10th percentile | ssp585 | 2015-2099 | 1,020 | 0 |
| `pr-monthly-ensemble-p90-historical` | monthly | ensemble 90th percentile | historical | 1950-2014 | 780 | 0 |
| `pr-monthly-ensemble-p90-ssp245` | monthly | ensemble 90th percentile | ssp245 | 2015-2099 | 1,020 | 0 |
| `pr-monthly-ensemble-p90-ssp585` | monthly | ensemble 90th percentile | ssp585 | 2015-2099 | 1,020 | 0 |

## Gaps in NASA's bucket

- `pr-daily-gfdl-cm4-historical`: 3 days absent from NASA's bucket: 1965-10-15, 1988-07-27, 1988-08-30.

## Overviews

### Precipitation, 1985-2014 mean (mm/month)

The 1985-2014 mean of NASA's monthly ensemble-median pr COGs (historical experiment, 360 months). Asset `overview-baseline`, style `styles/baseline.json`.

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

The 2070-2099 SSP5-8.5 mean of NASA's monthly ensemble-median pr COGs relative to their 1985-2014 historical mean, in percent; cells with a baseline at or below 0.1 mm/month are no data. Asset `overview-change`, style `styles/change.json`.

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

The GFDL-CM4 SSP2-4.5 (2015-2100) COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/pr/pr-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day's values with rasterio (the COG is float32, NaN outside land):

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/pr/pr_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA's blanket CC0 statement of September 2022; see the [catalog README](../README.md#licence)). See the [catalog README](../README.md#citation) for the citations and the acknowledgement NASA asks for.
