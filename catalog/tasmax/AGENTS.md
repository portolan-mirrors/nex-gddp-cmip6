# Agent guide: `tasmax`

`tasmax` (Daily Maximum Near-Surface Air Temperature): `K` daily, `K` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## tasmax traps

- NASA publishes `tasmax`, `tasmin` and `tas` as separate variables; check `tasmin <= tas <= tasmax` before relying on it.
- Absent dates in `tasmax-daily-giss-e2-1-g-historical` (1 day); each item lists them in `nexgddp:missing`.

## Recipe: one GFDL-CM4 day in degC

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/tasmax/tasmax_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band - 273.15
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `tas`, `tasmin`, `warming-crossing-year`.
