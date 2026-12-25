# Agent guide: `pr`

`pr` (Precipitation): `kg m-2 s-1` daily, `mm/month` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## pr traps

- Daily `pr` is kg m-2 s-1 (x 86400 = mm/day); the monthly ensemble COGs are mm per month (measured).
- Absent dates in `pr-daily-gfdl-cm4-historical` (3 days); each item lists them in `nexgddp:missing`.

## Recipe: one GFDL-CM4 day in mm/day

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/pr/pr_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band * 86400
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `tas`, `hurs`.
