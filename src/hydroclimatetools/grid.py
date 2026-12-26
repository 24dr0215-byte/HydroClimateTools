"""Rectilinear spatial interpolation, independent of data providers."""
import numpy as np
from scipy.interpolate import RegularGridInterpolator


def regrid_regular(values, lat, lon, target_lat, target_lon, method="linear"):
    """Interpolate (..., lat, lon) arrays onto a new rectilinear grid.

    Coordinates must use the same longitude convention and CRS. Supports
    ascending or descending axes. Outside-domain targets are NaN. This
    is not conservative remapping; do not use for water-budget totals.
    """
    if method not in {"linear", "nearest"}:
        raise ValueError("Only linear and nearest are supported")
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    tl, to = np.asarray(target_lat, float), np.asarray(target_lon, float)
    for axis in (lat, lon, tl, to):
        if axis.ndim != 1 or not len(axis) or not np.isfinite(axis).all():
            raise ValueError("Expected finite one-dimensional coordinates")
    if any(not (np.all(np.diff(a) > 0) or np.all(np.diff(a) < 0))
           for a in (lat, lon)):
        raise ValueError("Source axes must be strictly monotonic")
    if method == "linear" and min(len(lat), len(lon)) < 2:
        raise ValueError("Linear interpolation needs at least two points per axis")
    v = np.asarray(values, float)
    if v.shape[-2:] != (len(lat), len(lon)):
        raise ValueError("Last dimensions must match lat and lon")
    points = np.stack(np.meshgrid(tl, to, indexing="ij"), axis=-1)
    f = RegularGridInterpolator((lat, lon), np.moveaxis(v, (-2, -1), (0, 1)),
                                method=method, bounds_error=False, fill_value=np.nan)
    return np.moveaxis(f(points), (0, 1), (-2, -1))
