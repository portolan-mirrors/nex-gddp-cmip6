# NEX-GDDP-CMIP6 downscaled climate projections

[Open in the data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/nex-gddp-cmip6/catalog.json) · [Source repository](https://github.com/portolan-mirrors/nex-gddp-cmip6) · [Report a problem](https://github.com/portolan-mirrors/nex-gddp-cmip6/issues) · [Hosting page](https://source.coop/portolan-mirrors/nex-gddp-cmip6)

A [Portolan](https://www.portolan-sdi.org/) mirror of NASA's NEX-GDDP-CMIP6: global, daily, bias-corrected and downscaled (BCSD) CMIP6 projections at 0.25 degrees, 1950-2100. It indexes every COG in NASA's COG bucket and links each daily COG to the yearly NetCDF it was cut from. Nothing is copied: the COGs and the NetCDF stay in NASA's buckets on the [Registry of Open Data on AWS](https://registry.opendata.aws/nex-gddp-cmip6/), which serve cross-origin range requests. This catalog publishes the STAC metadata, the stac-geoparquet indexes, classed overview COGs, styles, thumbnails and documentation.

Tracking issue: [portolan-data#109](https://github.com/portolan-sdi/portolan-data/issues/109). Contact: nissim@radiant.earth.

## What the COG subset covers

1,633,105 COGs. NASA made COGs for **two models only**, GFDL-CM4 (r1i1p1f1) and GISS-E2-1-G (r1i1p1f2), for the historical experiment (1950-2014) and SSP2-4.5 and SSP5-8.5 (2015-2100), nine variables, one COG per day. The COG bucket also holds monthly ensemble median, 10th and 90th percentile COGs (1950-2099) and two crossing-year COGs.

| Collection | Variable | Unit | Items | COGs |
|---|---|---|---:|---:|
| [`hurs`](hurs/collection.json) | Near-Surface Relative Humidity | `%` | 15 | 181,464 |
| [`huss`](huss/collection.json) | Near-Surface Specific Humidity | `1` | 15 | 181,462 |
| [`pr`](pr/collection.json) | Precipitation | `kg m-2 s-1` | 15 | 181,467 |
| [`rlds`](rlds/collection.json) | Surface Downwelling Longwave Radiation | `W m-2` | 15 | 181,470 |
| [`rsds`](rsds/collection.json) | Surface Downwelling Shortwave Radiation | `W m-2` | 15 | 181,464 |
| [`sfcwind`](sfcwind/collection.json) | Daily-Mean Near-Surface Wind Speed | `m s-1` | 15 | 181,440 |
| [`tas`](tas/collection.json) | Daily Near-Surface Air Temperature | `K` | 15 | 181,434 |
| [`tasmax`](tasmax/collection.json) | Daily Maximum Near-Surface Air Temperature | `K` | 15 | 181,469 |
| [`tasmin`](tasmin/collection.json) | Daily Minimum Near-Surface Air Temperature | `K` | 15 | 181,433 |
| [`warming-crossing-year`](warming-crossing-year/collection.json) | Year of crossing 2 degrees | year | 2 | 2 |

## The full NetCDF archive is not indexed

`s3://nex-gddp-cmip6` holds about 35 models and five experiments as yearly NetCDF files. This catalog links only the NetCDF files of the two COG models: 13,608 files (v1.0: 5,814, v1.1: 1,636, v1.2: 344, v2.0: 5,814), as `source` and revision assets on the daily items. The rest of the archive is out of scope here; a kerchunk or virtual-Zarr reference over it is possible (each file is HDF5 with one gzip chunk per day) and is tracked as a follow-up.

## Layout

Each variable collection has one partition item per model and scenario (daily) and per ensemble statistic and scenario (monthly). A partition item's `data` asset, `cogs.parquet`, is a stac-geoparquet file with one STAC item per COG. The collection's `items.parquet` indexes the partition items. The 1.6 million COG items exist only in stac-geoparquet, never as JSON.

## Licence

NASA, on the AWS registry entry and in the v1 Tech Note:

> As of September 2022, all NEX-GDDP-CMIP6 outputs are made available under a blanket Creative Commons Zero license (CC0) license.

Before that date the archive was CC BY-SA 4.0, and the v1.0 NetCDF files still carry `cmip6_license = "CC-BY-SA 4.0"` in their global attributes. NASA's statement above supersedes it. NASA's v2 Tech Note adds that CMIP6 inputs and derivatives are governed by the [CMIP6 terms of use](https://pcmdi.llnl.gov/CMIP6/TermsOfUse/TermsOfUse6-1.html).

## Citation

NASA asks for these citations (v2 Tech Note, section 6):

- Thrasher, B., Wang, W., Michaelis, A. et al. (2022). NASA Global Daily Downscaled Projections, CMIP6. Sci Data 9, 262. <https://doi.org/10.1038/s41597-022-01393-4>
- Thrasher, B., Wang, W., Michaelis, A., Nemani, R. (2021). NEX-GDDP-CMIP6. NASA Center for Climate Simulation. <https://doi.org/10.7917/OFSG3345>

and this acknowledgement:

> Climate scenarios used were from the NEX-GDDP-CMIP6 dataset, prepared by the Climate Analytics Group and NASA Ames Research Center using the NASA Earth eXchange (NEX) and distributed by the NASA Center for Climate Simulation (NCCS).

Documentation: the [v2 Tech Note](https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com/NEX-GDDP-CMIP6-v2-Tech_Note.pdf).

## Query

One STAC search over a partition index: SSP2-4.5 `tasmax` from GFDL-CM4 for 2050.

```python
import rustac
href = "https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/tasmax/tasmax-daily-gfdl-cm4-ssp245/cogs.parquet"
items = rustac.search_sync(href, datetime="2050-01-01T00:00:00Z/2050-12-31T23:59:59Z")
print(len(items), items[0]["assets"]["data"]["href"])
```

This catalog is not affiliated with or endorsed by NASA.
