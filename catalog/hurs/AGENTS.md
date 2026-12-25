# Agent guide: `hurs`

`hurs` (Near-Surface Relative Humidity): `%` daily, `%` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## hurs traps

- `hurs` and `huss` are separate files: do not assume one can be recomputed exactly from the other and `tas`.
- Absent dates in `hurs-daily-giss-e2-1-g-historical` (6 days); each item lists them in `nexgddp:missing`.

## Recipe: one GFDL-CM4 day in %

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/hurs/hurs_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `huss`, `tas`.
