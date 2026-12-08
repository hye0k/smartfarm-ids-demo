
import numpy as np
import pandas as pd

from input_normalization import normalize_protocol
from tcp_flag_normalization import normalize_tcp_flags


def prepare_input(
    features,
    input_spec,
    input_profile="nf"
):

    if input_profile not in ("nf", "farm"):
        raise ValueError("Unsupported input profile")

    if not isinstance(features, dict):
        raise ValueError("Features must be an object")

    feature_order = input_spec["feature_order"]

    missing = [
        f for f in feature_order
        if f not in features
    ]

    if missing:
        raise ValueError(
            f"Missing required features: {missing}"
        )

    selected = {
        f: features[f]
        for f in feature_order
    }

    for name, value in selected.items():

        if value is None:
            raise ValueError(f"Null feature: {name}")

        if isinstance(value, (bool, list, dict)):
            raise ValueError(f"Invalid feature type: {name}")

    X = pd.DataFrame(
        [selected],
        columns=feature_order
    )

    # PROTOCOL normalization
    X["PROTOCOL"] = normalize_protocol(
        X["PROTOCOL"]
    )

    protocol = str(X["PROTOCOL"].iloc[0])

    known_protocols = input_spec[
        "protocol_policy"
    ]["accepted_categories"]

    if protocol not in known_protocols:
        raise ValueError(
            f"Unknown protocol: {protocol}"
        )

    # Numeric feature validation
    numeric_features = [
        f for f in feature_order
        if f != "PROTOCOL"
    ]

    for feature in numeric_features:

        X[feature] = pd.to_numeric(
            X[feature],
            errors="raise"
        )

    values = X[numeric_features].to_numpy(
        dtype=float
    )

    if not np.isfinite(values).all():
        raise ValueError("Nonfinite numeric value")

    if (values < 0).any():
        raise ValueError("Negative numeric value")

    # Farm-specific TCP flag alignment
    if input_profile == "farm":
        X = normalize_tcp_flags(X)

    # TCP flag validation
    flag_features = [
        "TCP_FLAGS",
        "CLIENT_TCP_FLAGS",
        "SERVER_TCP_FLAGS"
    ]

    flags = X[flag_features].to_numpy(
        dtype=float
    )

    if (flags != np.trunc(flags)).any():
        raise ValueError("Noninteger TCP flag")

    maximum = input_spec[
        "tcp_flag_policy"
    ]["maximum"]

    if (flags > maximum).any():
        raise ValueError(
            "TCP flag exceeds provisional runtime range"
        )

    return X
