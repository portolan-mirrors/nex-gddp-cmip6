# Agent guide: `tas`

`tas` (Daily Near-Surface Air Temperature): `K` daily, `K` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## tas traps

- The monthly SSP5-8.5 series lacks 2096 (all three statistics).
- Absent dates in `tas-monthly-ensemble-median-ssp585` (12), `tas-monthly-ensemble-p10-ssp585` (12), `tas-monthly-ensemble-p90-ssp585` (12); each item lists them in `nexgddp:missing`.

## Recipe: one GFDL-CM4 day in degC

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tas/tas_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band - 273.15
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `tasmax`, `tasmin`, `warming-crossing-year`.
