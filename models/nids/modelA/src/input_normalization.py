import numpy as np
import pandas as pd


def normalize_protocol(series):

    numeric = pd.to_numeric(series, errors="raise")

    values = numeric.to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("Invalid protocol value")

    if ((values < 0) | (values > 255)).any():
        raise ValueError("Protocol out of range")

    if (values != np.trunc(values)).any():
        raise ValueError("Protocol must be integer")

    return numeric.astype("int64").astype("string")
