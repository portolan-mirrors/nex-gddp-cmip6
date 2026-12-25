# Agent guide: `rlds`

`rlds` (Surface Downwelling Longwave Radiation): `W m-2` daily, `W m-2` in the monthly ensemble COGs. Layout, columns, grid and shared traps: [../AGENTS.md](../AGENTS.md).

## rlds traps

- Downwelling only: this is not net radiation.
- No rlds partition has an absent date.

## Recipe: one GFDL-CM4 day in W m-2

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/daily/GFDL-CM4/ssp245/r1i1p1f1/rlds/rlds_day_GFDL-CM4_ssp245_r1i1p1f1_gr1_2015_01_01.tif") as ds:
    band = ds.read(1)
values = band
print(float(np.nanmin(values)), float(np.nanmax(values)))
```

Related collections: `rsds`, `tas`.
