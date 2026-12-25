# Agent guide: `warming-crossing-year`

Two items, one COG each, float64, NaN is no data. A pixel's value is a calendar year; 2101 most likely means the cell does not cross 2 degrees by 2100 (NASA does not document it). Do not treat the value as a number of years.

- `tas-crossing-year-ssp245`: https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/crossing/tas_CrossingYear_CMIP6_ssp245.tif
- `tas-crossing-year-ssp585`: https://nex-gddp-cmip6-cog.s3.us-west-2.amazonaws.com/crossing/tas_CrossingYear_CMIP6_ssp585.tif
