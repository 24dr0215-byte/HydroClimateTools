"""Calendar and climatology functions for Gregorian daily observations."""
import numpy as np
import pandas as pd


def _daily_index(index):
    idx = pd.DatetimeIndex(index)
    if idx.hasnans or idx.tz is not None or not idx.equals(idx.normalize()):
        raise ValueError("Expected valid, timezone-naive dates at midnight.")
    if idx.has_duplicates:
        raise ValueError("Duplicate daily dates are not supported.")
    return idx


def pentad_index(dates):
    """Return 1..73 pentads; February 29 belongs to pentad 12.

    The leap day is grouped with February 25–March 1. After February 29,
    subtract one from day-of-year so the calendar aligns between years.
    """
    idx = pd.DatetimeIndex(dates)
    doy = idx.dayofyear.to_numpy()
    after = idx.is_leap_year & (idx.month > 2)
    doy = doy - after.astype(int)
    # February 29 has day-of-year 60 and therefore belongs to pentad 12.
    return pd.Index((doy - 1) // 5 + 1, name="pentad")


def daily_to_pentad(data, aggregation="mean", min_coverage=1.0):
    """Aggregate a daily Series or DataFrame by year and calendar pentad.

    Missing days are counted against the full calendar pentad (six days
    for leap-year pentad 12). A result is NaN below min_coverage.
    Use sum for daily depth totals and mean for daily state variables.
    """
    if aggregation not in {"mean", "sum", "min", "max"}:
        raise ValueError("aggregation must be mean, sum, min, or max")
    if not 0 < min_coverage <= 1:
        raise ValueError("min_coverage must be in (0, 1]")
    idx = _daily_index(data.index)
    if len(idx) == 0:
        raise ValueError("Empty input")
    series = isinstance(data, pd.Series)
    frame = data.to_frame() if series else data.copy()
    frame.index = idx
    full = pd.date_range(idx.min().replace(month=1, day=1),
                         idx.max().replace(month=12, day=31), freq="D")
    frame = frame.reindex(full)
    keys = [full.year.rename("year"), pentad_index(full)]
    grouped = frame.groupby(keys)
    result = grouped.sum(min_count=1) if aggregation == "sum" else getattr(grouped, aggregation)()
    coverage = grouped.count().div(grouped.size(), axis=0)
    result = result.where(coverage >= min_coverage)
    if series:
        out = result.iloc[:, 0]
        out.name = data.name
        return out
    return result


def climatological_anomaly(data, baseline_start, baseline_end, standardized=False):
    """Calculate calendar-pentad anomalies against inclusive year bounds.

    Input index must be a (year, pentad) MultiIndex. Standardized anomalies
    use sample standard deviation; zero/undefined deviations become NaN.
    """
    if not isinstance(data.index, pd.MultiIndex) or data.index.names != ["year", "pentad"]:
        raise ValueError("Expected MultiIndex named year, pentad")
    if data.index.has_duplicates:
        raise ValueError("Duplicate year/pentad observations")
    if baseline_start > baseline_end:
        raise ValueError("Invalid baseline range")
    years = data.index.get_level_values("year")
    p = data.index.get_level_values("pentad")
    base = data[(years >= baseline_start) & (years <= baseline_end)]
    if len(base) == 0:
        raise ValueError("No data in baseline")
    mean = base.groupby(level="pentad").mean().reindex(p)
    mean.index = data.index
    result = data - mean
    if standardized:
        std = base.groupby(level="pentad").std(ddof=1).reindex(p)
        std.index = data.index
        result = result / std.where(std > 0)
    return result


def missing_daily(data):
    """Return absent dates and per-column missing-value counts over observed span."""
    idx = _daily_index(data.index)
    if len(idx) == 0:
        raise ValueError("Empty input")
    full = pd.date_range(idx.min(), idx.max(), freq="D")
    frame = data.to_frame() if isinstance(data, pd.Series) else data.copy()
    frame.index = idx
    return {"absent_dates": full.difference(idx),
            "missing_values": frame.reindex(full).isna().sum()}
