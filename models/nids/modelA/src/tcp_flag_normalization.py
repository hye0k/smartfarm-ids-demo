
import numpy as np
import pandas as pd


TCP_FLAG_FEATURES = [
    "TCP_FLAGS",
    "CLIENT_TCP_FLAGS",
    "SERVER_TCP_FLAGS"
]


def normalize_tcp_flags(X):

    result = X.copy()

    missing = [
        col for col in TCP_FLAG_FEATURES
        if col not in result.columns
    ]

    if missing:
        raise ValueError(
            f"Missing TCP flag features: {missing}"
        )

    for col in TCP_FLAG_FEATURES:

        if result[col].map(
            lambda x: isinstance(x, (bool, np.bool_))
        ).any():
            raise ValueError(f"Boolean TCP flag: {col}")

        numeric = pd.to_numeric(
            result[col],
            errors="raise"
        )

        values = numeric.to_numpy(
            dtype=float,
            na_value=np.nan
        )

        if not np.isfinite(values).all():
            raise ValueError(
                f"Nonfinite TCP flag: {col}"
            )

        if (values != np.trunc(values)).any():
            raise ValueError(
                f"Noninteger TCP flag: {col}"
            )

        if ((values < 0) | (values > 511)).any():
            raise ValueError(
                f"TCP flag out of 9-bit range: {col}"
            )

        result[col] = (
            values.astype(np.int64) & 0xFF
        )

    return result
