"""No external data or unpublished research is used in this example."""
import numpy as np
import pandas as pd
from hydroclimatetools import daily_to_pentad, climatological_anomaly, missing_daily

dates = pd.date_range("2019-01-01", "2022-12-31", freq="D")
rng = np.random.default_rng(42)
rain = pd.Series(rng.gamma(2, 2, len(dates)), index=dates, name="rain_mm")
pentads = daily_to_pentad(rain, aggregation="sum")
print(pentads.head())
print(climatological_anomaly(pentads, 2019, 2021).tail())
print(missing_daily(rain.drop(dates[10])))
