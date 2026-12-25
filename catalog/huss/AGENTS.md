# Agent guide: `huss`

`huss` (Near-Surface Specific Humidity): `1` daily, `1` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## huss traps

- Unit `1` is kg/kg; multiply by 1000 for g/kg.
- Absent dates in `huss-daily-giss-e2-1-g-historical` (8 days); each item lists them in `nexgddp:missing`.

## Recipe: one GFDL-CM4 day in g/kg

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/huss/huss_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band * 1000
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `hurs`, `tas`.
