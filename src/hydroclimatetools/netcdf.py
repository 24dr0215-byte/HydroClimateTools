"""Optional xarray-based NetCDF and climate-product utilities."""
from pathlib import Path


def _xr():
    try:
        import xarray as xr
    except ImportError as exc:
        raise ImportError("Install hydroclimatetools[netcdf]") from exc
    return xr


def prepare_product(ds, product):
    """Standardize common coordinate names; retain native variables and units.

    No assumed conversion of accumulated radiation, rainfall, fluxes,
    soil layers, or timestamps. Inspect product metadata first.
    """
    if product.lower() not in {"era5", "era5-land", "gldas"}:
        raise ValueError("Supported products: ERA5, ERA5-Land, GLDAS")
    mapping = {}
    for old, new in [("latitude", "lat"), ("longitude", "lon"), ("valid_time", "time")]:
        if old in ds.coords or old in ds.dims:
            if new in ds.coords or new in ds.dims:
                raise ValueError(f"Ambiguous coordinates: {old} and {new}")
            mapping[old] = new
    ds = ds.rename(mapping)
    for name in ("lat", "lon", "time"):
        if name not in ds.coords or ds[name].ndim != 1:
            raise ValueError(f"Expected one-dimensional {name} coordinate")
        if ds.get_index(name).has_duplicates:
            raise ValueError(f"Duplicate {name} coordinates")
        ds = ds.sortby(name)
    return ds


def merge_netcdf(paths, output, time="time"):
    """Merge chronological files with identical non-time grids and variables.

    Strictly rejects duplicate timestamps; loads inputs into memory, so use
    modest files or pre-subset large archives. Original files are untouched.
    """
    xr = _xr()
    paths = [Path(p) for p in paths]
    output = Path(output)
    if not paths or output.resolve() in {p.resolve() for p in paths}:
        raise ValueError("Provide inputs and a distinct output")
    if output.exists():
        raise FileExistsError(output)
    datasets = []
    for path in paths:
        with xr.open_dataset(path) as ds:
            if time not in ds.dims:
                raise ValueError(f"Missing time dimension: {path}")
            datasets.append(ds.load())
    first = datasets[0]
    for ds in datasets[1:]:
        if set(ds.data_vars) != set(first.data_vars):
            raise ValueError("Inputs must contain identical variables")
        for var in first.data_vars:
            if ds[var].attrs.get("units") != first[var].attrs.get("units"):
                raise ValueError(f"Inconsistent units for {var}")
    merged = xr.concat(datasets, dim=time, join="exact", data_vars="minimal",
                       coords="minimal", compat="equals").sortby(time)
    if merged.get_index(time).has_duplicates:
        raise ValueError("Duplicate timestamps in merged dataset")
    merged.to_netcdf(output)
    return output


def extract_netcdf(path, output, variables=None, bounds=None, time_range=None):
    """Subset a NetCDF by variable, (west,south,east,north) and inclusive time.

    Uses existing lat/lon or latitude/longitude coordinates. Bounds must
    match native longitude convention; dateline-crossing boxes are rejected.
    """
    xr = _xr()
    path, output = Path(path), Path(output)
    if path.resolve() == output.resolve() or output.exists():
        raise FileExistsError(output)
    with xr.open_dataset(path) as ds:
        if variables is not None:
            ds = ds[list(variables)]
        if bounds is not None:
            w, s, e, n = bounds
            if w > e or s > n:
                raise ValueError("Invalid or dateline-crossing bounds")
            lat = "lat" if "lat" in ds.coords else "latitude"
            lon = "lon" if "lon" in ds.coords else "longitude"
            ds = ds.sortby(lat).sortby(lon).sel({lat: slice(s,n), lon: slice(w,e)})
        if time_range is not None:
            name = "time" if "time" in ds.coords else "valid_time"
            ds = ds.sortby(name).sel({name: slice(*time_range)})
        if any(size == 0 for size in ds.sizes.values()):
            raise ValueError("Selection is empty")
        ds.to_netcdf(output)
    return output
