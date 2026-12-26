# HydroClimateTools

An independent, lightweight Python toolbox for routine hydroclimate preprocessing.
It is intended for researchers and students working with daily environmental
observations and regular latitude–longitude gridded climate products.

**Status:** initial 0.1.0 release candidate. No unpublished research, proprietary
datasets, or flash-drought detection algorithms are included. Examples use
synthetic data only. This is not an operational drought warning system.

## Install locally

Python 3.10 or newer:

```bash
python -m pip install .
# Include NetCDF and plotting options
python -m pip install ".[all]"
```

## Features

| Utility | Function |
|---|---|
| Gregorian calendar pentads | `pentad_index`, `daily_to_pentad` |
| Baseline anomalies and z-scores | `climatological_anomaly` |
| Missing dates and values | `missing_daily` |
| Rectilinear interpolation | `regrid_regular` |
| NetCDF merge and extraction | `merge_netcdf`, `extract_netcdf` |
| ERA5, ERA5-Land and GLDAS coordinate normalization | `prepare_product` |
| Time-series visualization | `plot_series` |

## Quick start

```python
import pandas as pd
from hydroclimatetools import daily_to_pentad, climatological_anomaly

dates = pd.date_range("2019-01-01", "2022-12-31", freq="D")
daily = pd.Series(2.0, index=dates, name="synthetic_rain_mm")
pentads = daily_to_pentad(daily, aggregation="sum")
anomalies = climatological_anomaly(pentads, 2019, 2021)
print(anomalies.head())
```

Run a reproducible example: `python examples/synthetic_daily.py`.

### Calendar conventions

There are 73 calendar pentads per Gregorian year. February 29 is assigned to
pentad 12, making it six days in leap years. Dates after February 29 align
with non-leap-year pentads. Missing observations are not filled; the default
minimum coverage is 100% of expected calendar days, including partial
start/end pentads. Using a lower coverage threshold for totals can
underestimate totals. The input must contain unique midnight timestamps
without timezone information. Non-Gregorian calendars are unsupported.
Choose sum for daily accumulated totals, mean for daily states, as appropriate.
Climatology uses an explicit inclusive baseline, grouping by pentad; standardized
anomalies use sample standard deviation and return NaN for zero variance.

### Gridded data

```python
import xarray as xr
from hydroclimatetools import prepare_product, merge_netcdf, extract_netcdf

with xr.open_dataset("input.nc") as ds:
    normalized = prepare_product(ds, "ERA5-Land")
    print(normalized.coords)
# With compatible input files on identical grids:
merge_netcdf(["year1.nc", "year2.nc"], "merged.nc")
extract_netcdf("merged.nc", "subset.nc", bounds=(70, 10, 90, 30))
```

Product helpers normalize common coordinate names and sort coordinates, not
physical units or accumulation conventions. Inspect metadata; ERA5 and GLDAS
variables can have different units, layer definitions, timestamp conventions and
flux/accumulation semantics. No automatic rainfall, radiation or soil-layer
conversion is performed. NetCDF merging is memory-based and deletes no input
files. Interpolation supports regular geographic grids, not curvilinear grids
or conservative remapping. Both grids must share a CRS and longitude convention;
outside-domain values are missing. Avoid non-conservative interpolation where
area-integrated water or energy budgets must be preserved.

### Tests

```bash
python -m unittest discover -s tests -v
```

Optional NetCDF tests require xarray and a NetCDF backend; install the
`netcdf` extra. The included CI configuration is intended to run tests on
Python 3.10 and 3.12 after the repository is hosted.

## License & contributions

MIT (code only). External datasets retain their original licenses.
See CONTRIBUTING.md for guidelines. Please report reproducible issues with
synthetic examples instead of sensitive or restricted research assets.
