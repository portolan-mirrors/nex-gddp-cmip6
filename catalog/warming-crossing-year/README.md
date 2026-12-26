# Year of crossing 2 degrees of warming

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/warming-crossing-year/collection.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

NASA's `crossing/` product in the NEX-GDDP-CMIP6 COG bucket: one float64 COG per scenario. The AWS registry describes it as "a single data product for each ssp, that indicates the number of years until the average daily temperature is expected to pass the 2 degree limit from the Paris Agreement, at each position on earth". The values are calendar years (measured: 2005 to 2101), not a count of years. NASA documents neither the reference period nor the models used, nor the meaning of 2101: possibly cells that do not cross by 2100, but that is unconfirmed, and the legend says so. Agents: read [AGENTS.md](AGENTS.md). Related: [`tas`](../tas/README.md), the daily mean temperature the product is about.

| Item | Scenario | COG |
|---|---|---|
| `tas-crossing-year-ssp245` | ssp245 | [tas_CrossingYear_CMIP6_ssp245.tif](https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/crossing/tas_CrossingYear_CMIP6_ssp245.tif) |
| `tas-crossing-year-ssp585` | ssp585 | [tas_CrossingYear_CMIP6_ssp585.tif](https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/crossing/tas_CrossingYear_CMIP6_ssp585.tif) |

## Overviews

Each COG classed by decade, as a uint8 COG on the same 0.25 degree grid (`overview-ssp245`, `overview-ssp585`):

| Class | Range | Colour |
|---:|---|---|
| 1 | before 2020 | `#FDE3A5` |
| 2 | 2020 to 2029 | `#FEB078` |
| 3 | 2030 to 2039 | `#F9795D` |
| 4 | 2040 to 2049 | `#E24D66` |
| 5 | 2050 to 2059 | `#B5367A` |
| 6 | 2060 to 2069 | `#882781` |
| 7 | 2070 to 2079 | `#5C167F` |
| 8 | 2080 to 2089 | `#2C115F` |
| 9 | 2090 to 2100 | `#08071E` |
| 10 | 2101 (meaning unconfirmed) | `#D9D9D9` |

## License

License: CC0-1.0, as for the whole archive (see the [catalog README](../README.md#licence)).

## Query

```python
import numpy as np
import rasterio
with rasterio.open("https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/crossing/tas_CrossingYear_CMIP6_ssp245.tif") as ds:
    year = ds.read(1)
    print(year.shape, float(np.nanmin(year)), float(np.nanmax(year)))
```
