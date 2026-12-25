# Agent guide: `sfcwind`

`sfcWind` (Daily-Mean Near-Surface Wind Speed): `m s-1` daily, `m s-1` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## sfcWind traps

- The CMIP6 name is `sfcWind`, the collection id `sfcwind`; file names and `nexgddp:variable` keep `sfcWind`.
- Absent dates in `sfcwind-daily-giss-e2-1-g-historical` (29 days), `sfcwind-daily-giss-e2-1-g-ssp245` (1 day); each item lists them in `nexgddp:missing`.

## Recipe: one GFDL-CM4 day in m s-1

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/sfcWind/sfcWind_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `tas`.
