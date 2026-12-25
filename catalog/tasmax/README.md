# Daily Maximum Near-Surface Air Temperature (`tasmax`)

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

The daily maximum of near-surface (usually 2 m) air temperature, in K. CF standard name `air_temperature`, cell methods `area: mean time: maximum`, unit `K` (subtract 273.15 for degrees C), from the NetCDF variable attributes.

NASA wrote these 173,009 daily and 8,460 monthly tasmax COGs to `s3://nex-gddp-cmip6-cog` in October 2022 (S3 dates); this collection links them in place. Daily COGs exist for two CMIP6 models only (the [catalog README](../README.md) explains the coverage). Agents: read [AGENTS.md](AGENTS.md). Related: [`tas`](../tas/README.md), [`tasmin`](../tasmin/README.md), [`warming-crossing-year`](../warming-crossing-year/README.md).

## Partitions

One item per row and scenario, id `tasmax-daily-<model>-<scenario>` or `tasmax-monthly-ensemble-<statistic>-<scenario>`; its `data` asset `cogs.parquet` lists the COGs.

| Partition | historical | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|---:|
| daily, GFDL-CM4 | 23,725 | 31,390 | 31,390 |
| daily, GISS-E2-1-G | 23,724 (1 absent) | 31,390 | 31,390 |
| monthly, ensemble median | 780 | 1,020 | 1,020 |
| monthly, ensemble 10th percentile | 780 | 1,020 | 1,020 |
| monthly, ensemble 90th percentile | 780 | 1,020 | 1,020 |

- `tasmax-daily-giss-e2-1-g-historical`: 1 day absent from NASA's bucket: 1998-11-01.

## Overviews

### Daily Maximum Near-Surface Air Temperature, 1985-2014 mean (°C)

The 1985-2014 mean of NASA's monthly ensemble-median tasmax COGs (historical experiment, 360 months). Over its 265,272 land cells (not area-weighted) the median is 15.146 °C, and 90% of cells lie between -12.537 and 34.245 °C. Asset `overview-baseline`, style `styles/baseline.json`.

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

The 2070-2099 SSP5-8.5 mean of NASA's monthly ensemble-median tasmax COGs minus their 1985-2014 historical mean, in K. Over its 265,272 land cells (not area-weighted) the median is 5.361 K, and 90% of cells lie between 3.283 and 8.558 K. Asset `overview-change`, style `styles/change.json`.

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

The GFDL-CM4 SSP2-4.5 (2015-2100) tasmax COGs for 2050 (365 rows):

```sql
SELECT id, datetime, assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet')
WHERE "nexgddp:year" = 2050
ORDER BY datetime;
```

Read one day of tasmax with rasterio:

```python
import numpy as np
import rasterio
url = "https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif"
with rasterio.open(url) as ds:
    band = ds.read(1)
    print(ds.shape, ds.crs, float(np.nanmean(band)))
```

## License and citation

License: CC0-1.0 (NASA, September 2022). Citations and acknowledgement: [catalog README](../README.md#citation).
