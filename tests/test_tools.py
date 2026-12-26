import unittest
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from hydroclimatetools import (
    pentad_index, daily_to_pentad, climatological_anomaly, missing_daily,
    regrid_regular, prepare_product, merge_netcdf, extract_netcdf,
)

try:
    import xarray as xr
except ImportError:
    xr = None


class TestTime(unittest.TestCase):
    def test_leap_alignment(self):
        dates = ["2020-02-28", "2020-02-29", "2020-03-01", "2021-03-01",
                 "2020-03-02", "2020-12-31"]
        self.assertEqual(list(pentad_index(dates)), [12, 12, 12, 12, 13, 73])

    def test_pentad_totals(self):
        idx = pd.date_range("2020-01-01", "2020-12-31")
        data = pd.Series(1., index=idx)
        result = daily_to_pentad(data, "sum")
        self.assertEqual(len(result), 73)
        self.assertEqual(result.loc[(2020, 12)], 6)
        self.assertEqual(result.sum(), 366)
        self.assertTrue(np.isnan(daily_to_pentad(data.drop(idx[0]), "sum").iloc[0]))
        self.assertEqual(daily_to_pentad(data.drop(idx[0]), "sum", .8).iloc[0], 4)

    def test_anomaly(self):
        idx = pd.MultiIndex.from_tuples([(2000,1),(2001,1),(2002,1)], names=["year","pentad"])
        data = pd.Series([2.,4.,6.], index=idx)
        np.testing.assert_allclose(climatological_anomaly(data, 2000, 2001), [-1,1,3])
        np.testing.assert_allclose(climatological_anomaly(data, 2000, 2001, True),
                                   np.array([-1,1,3])/np.sqrt(2))

    def test_missing(self):
        data = pd.Series([1.,np.nan], index=pd.to_datetime(["2020-01-01","2020-01-03"]))
        report = missing_daily(data)
        self.assertEqual(len(report["absent_dates"]), 1)
        self.assertEqual(report["missing_values"].iloc[0], 2)

    def test_duplicate_rejected(self):
        data = pd.Series([1.,2.], index=pd.to_datetime(["2020-01-01"]*2))
        with self.assertRaises(ValueError):
            daily_to_pentad(data)


class TestGrid(unittest.TestCase):
    def test_linear(self):
        values = np.array([[1.,2.],[0.,1.]])
        result = regrid_regular(values, [1,0], [0,1], [.5,2], [.5])
        self.assertAlmostEqual(result[0,0], 1.)
        self.assertTrue(np.isnan(result[1,0]))

    def test_batch(self):
        a = np.arange(8.).reshape(2,2,2)
        out = regrid_regular(a,[0,1],[0,1],[.5],[.5])
        np.testing.assert_allclose(out[:,0,0],[1.5,5.5])


@unittest.skipIf(xr is None, "Optional xarray dependency not installed")
class TestNetCDF(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            files=[]
            for i in range(2):
                ds = xr.Dataset({"rain": (("valid_time","latitude","longitude"),
                                           np.ones((1,2,2))*i, {"units":"mm"})},
                     coords={"valid_time": [pd.Timestamp(2020,1,i+1)],
                             "latitude":[2.,1.], "longitude":[4.,5.]})
                ds = prepare_product(ds, "ERA5")
                path=d/f"{i}.nc"
                ds.to_netcdf(path)
                files.append(path)
            merged=merge_netcdf(files,d/"merged.nc")
            subset=extract_netcdf(merged,d/"subset.nc",["rain"],(4,1,4,2))
            with xr.open_dataset(subset) as ds:
                self.assertEqual(ds.rain.shape,(2,2,1))
                np.testing.assert_allclose(ds.rain.values[:,0,0],[0,1])


if __name__ == "__main__":
    unittest.main()
