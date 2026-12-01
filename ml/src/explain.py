from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[2]


def quantile_frame(df: pd.DataFrame, feature: str, q: float) -> pd.DataFrame:
    return df.groupby(feature)["price"].quantile(q).rename("value").reset_index()
