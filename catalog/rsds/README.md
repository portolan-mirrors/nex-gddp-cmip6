# Surface Downwelling Shortwave Radiation (`rsds`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/rsds/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

CF standard name `surface_downwelling_shortwave_flux_in_air`, cell methods `area: time: mean`, unit `W m-2`, as the NetCDF variable attributes give them. This collection indexes 173,004 daily and 8,460 monthly rsds COGs in `s3://nex-gddp-cmip6-cog`, linked in place.

## Coverage: two models, not the full ensemble

NASA cut daily COGs for two CMIP6 models only, GFDL-CM4 and GISS-E2-1-G. The other models and the SSP1-2.6 and SSP3-7.0 runs of the archive are NetCDF only, in `s3://nex-gddp-cmip6`, and this collection does not index them. See the [catalog README](../README.md) for the full archive.

## Items

Each item is one partition. Its `data` asset is a stac-geoparquet file with one row per COG; daily items also carry the yearly NetCDF files the COGs were cut from.

| Item | Frequency | Model or statistic | Scenario | Years | COGs | Missing |
|---|---|---|---|---|---:|---:|
| `rsds-daily-gfdl-cm4-historical` | daily | GFDL-CM4 | historical | 1950-2014 | 23,725 | 0 |
| `rsds-daily-gfdl-cm4-ssp245` | daily | GFDL-CM4 | ssp245 | 2015-2100 | 31,390 | 0 |
| `rsds-daily-gfdl-cm4-ssp585` | daily | GFDL-CM4 | ssp585 | 2015-2100 | 31,390 | 0 |
| `rsds-daily-giss-e2-1-g-historical` | daily | GISS-E2-1-G | historical | 1950-2014 | 23,725 | 0 |
| `rsds-daily-giss-e2-1-g-ssp245` | daily | GISS-E2-1-G | ssp245 | 2015-2100 | 31,384 | 6 |
| `rsds-daily-giss-e2-1-g-ssp585` | daily | GISS-E2-1-G | ssp585 | 2015-2100 | 31,390 | 0 |
| `rsds-monthly-ensemble-median-historical` | monthly | ensemble median | historical | 1950-2014 | 780 | 0 |
| `rsds-monthly-ensemble-median-ssp245` | monthly | ensemble median | ssp245 | 2015-2099 | 1,020 | 0 |
| `rsds-monthly-ensemble-median-ssp585` | monthly | ensemble median | ssp585 | 2015-2099 | 1,020 | 0 |
| `rsds-monthly-ensemble-p10-historical` | monthly | ensemble 10th percentile | historical | 1950-2014 | 780 | 0 |
| `rsds-monthly-ensemble-p10-ssp245` | monthly | ensemble 10th percentile | ssp245 | 2015-2099 | 1,020 | 0 |
| `rsds-monthly-ensemble-p10-ssp585` | monthly | ensemble 10th percentile | ssp585 | 2015-2099 | 1,020 | 0 |
| `rsds-monthly-ensemble-p90-historical` | monthly | ensemble 90th percentile | historical | 1950-2014 | 780 | 0 |
| `rsds-monthly-ensemble-p90-ssp245` | monthly | ensemble 90th percentile | ssp245 | 2015-2099 | 1,020 | 0 |
| `rsds-monthly-ensemble-p90-ssp585` | monthly | ensemble 90th percentile | ssp585 | 2015-2099 | 1,020 | 0 |

## Gaps in NASA's bucket

- `rsds-daily-giss-e2-1-g-ssp245`: 6 days absent from NASA's bucket: 2050-07-01, 2050-07-20, 2050-08-01, 2050-08-02, 2050-08-07, 2050-09-21.

## Overviews

### Surface Downwelling Shortwave Radiation, 1985-2014 mean (W m-2)

The 1985-2014 mean of NASA's monthly ensemble-median rsds COGs (historical experiment, 360 months). Asset `overview-baseline`, style `styles/baseline.json`.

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

The GFDL-CM4 SSP2-4.5 (2015-2100) COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/rsds/rsds-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day's values with rasterio (the COG is float32, NaN outside land):

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/rsds/rsds_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA's blanket CC0 statement of September 2022; see the [catalog README](../README.md#licence)). See the [catalog README](../README.md#citation) for the citations and the acknowledgement NASA asks for.
