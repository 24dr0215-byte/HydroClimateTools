"""Generic hydroclimate preprocessing; no drought detection models."""
from .time import pentad_index, daily_to_pentad, climatological_anomaly, missing_daily
from .grid import regrid_regular
from .netcdf import merge_netcdf, extract_netcdf, prepare_product
from .plot import plot_series

__version__ = "0.1.0"
