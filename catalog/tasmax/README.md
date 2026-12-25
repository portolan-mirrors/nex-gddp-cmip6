# Daily Maximum Near-Surface Air Temperature (`tasmax`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

CF standard name `air_temperature`, cell methods `area: mean time: maximum`, unit `K` (subtract 273.15 for degrees C), as the NetCDF variable attributes give them. This collection indexes 173,009 daily and 8,460 monthly tasmax COGs in `s3://nex-gddp-cmip6-cog`, linked in place.

## Coverage: two models, not the full ensemble

NASA cut daily COGs for two CMIP6 models only, GFDL-CM4 and GISS-E2-1-G. The other models and the SSP1-2.6 and SSP3-7.0 runs of the archive are NetCDF only, in `s3://nex-gddp-cmip6`, and this collection does not index them. See the [catalog README](../README.md) for the full archive.

## Items

Each item is one partition. Its `data` asset is a stac-geoparquet file with one row per COG; daily items also carry the yearly NetCDF files the COGs were cut from.

| Item | Frequency | Model or statistic | Scenario | Years | COGs | Missing |
|---|---|---|---|---|---:|---:|
| `tasmax-daily-gfdl-cm4-historical` | daily | GFDL-CM4 | historical | 1950-2014 | 23,725 | 0 |
| `tasmax-daily-gfdl-cm4-ssp245` | daily | GFDL-CM4 | ssp245 | 2015-2100 | 31,390 | 0 |
| `tasmax-daily-gfdl-cm4-ssp585` | daily | GFDL-CM4 | ssp585 | 2015-2100 | 31,390 | 0 |
| `tasmax-daily-giss-e2-1-g-historical` | daily | GISS-E2-1-G | historical | 1950-2014 | 23,724 | 1 |
| `tasmax-daily-giss-e2-1-g-ssp245` | daily | GISS-E2-1-G | ssp245 | 2015-2100 | 31,390 | 0 |
| `tasmax-daily-giss-e2-1-g-ssp585` | daily | GISS-E2-1-G | ssp585 | 2015-2100 | 31,390 | 0 |
| `tasmax-monthly-ensemble-median-historical` | monthly | ensemble median | historical | 1950-2014 | 780 | 0 |
| `tasmax-monthly-ensemble-median-ssp245` | monthly | ensemble median | ssp245 | 2015-2099 | 1,020 | 0 |
| `tasmax-monthly-ensemble-median-ssp585` | monthly | ensemble median | ssp585 | 2015-2099 | 1,020 | 0 |
| `tasmax-monthly-ensemble-p10-historical` | monthly | ensemble 10th percentile | historical | 1950-2014 | 780 | 0 |
| `tasmax-monthly-ensemble-p10-ssp245` | monthly | ensemble 10th percentile | ssp245 | 2015-2099 | 1,020 | 0 |
| `tasmax-monthly-ensemble-p10-ssp585` | monthly | ensemble 10th percentile | ssp585 | 2015-2099 | 1,020 | 0 |
| `tasmax-monthly-ensemble-p90-historical` | monthly | ensemble 90th percentile | historical | 1950-2014 | 780 | 0 |
| `tasmax-monthly-ensemble-p90-ssp245` | monthly | ensemble 90th percentile | ssp245 | 2015-2099 | 1,020 | 0 |
| `tasmax-monthly-ensemble-p90-ssp585` | monthly | ensemble 90th percentile | ssp585 | 2015-2099 | 1,020 | 0 |

## Gaps in NASA's bucket

- `tasmax-daily-giss-e2-1-g-historical`: 1 days absent from NASA's bucket: 1998-11-01.

## Overviews

### Daily Maximum Near-Surface Air Temperature, 1985-2014 mean (°C)

The 1985-2014 mean of NASA's monthly ensemble-median tasmax COGs (historical experiment, 360 months). Asset `overview-baseline`, style `styles/baseline.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below -15 °C | `#3A54A4` |
| 2 | -15 to -5 °C | `#5C90C2` |
| 3 | -5 to 0 °C | `#90C3DD` |
| 4 | 0 to 5 °C | `#C5E6F0` |
| 5 | 5 to 10 °C | `#F0F9DB` |
| 6 | 10 to 15 °C | `#FFF0A8` |
| 7 | 15 to 20 °C | `#FDC778` |
| 8 | 20 to 25 °C | `#F88C51` |
| 9 | 25 to 30 °C | `#E54E35` |
| 10 | 30 °C and above | `#BD1726` |

### Change in daily maximum near-surface air temperature, 2070-2099 SSP5-8.5 minus 1985-2014 (K)

The 2070-2099 SSP5-8.5 mean of NASA's monthly ensemble-median tasmax COGs minus their 1985-2014 historical mean, in K. Asset `overview-change`, style `styles/change.json`.

| Class | Range | Colour |
|---:|---|---|
| 1 | below 2 K | `#FFF7B9` |
| 2 | 2 to 3 K | `#FFE793` |
| 3 | 3 to 4 K | `#FED06C` |
| 4 | 4 to 5 K | `#FEAE4A` |
| 5 | 5 to 6 K | `#FD8C3C` |
| 6 | 6 to 7 K | `#FC552C` |
| 7 | 7 to 8 K | `#E9261F` |
| 8 | 8 to 9 K | `#C90823` |
| 9 | 9 K and above | `#9B0026` |

## Query

The GFDL-CM4 SSP2-4.5 (2015-2100) COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day's values with rasterio (the COG is float32, NaN outside land):

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA's blanket CC0 statement of September 2022; see the [catalog README](../README.md#licence)). See the [catalog README](../README.md#citation) for the citations and the acknowledgement NASA asks for.
