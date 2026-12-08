"""Explicit Farm export adapter; does not modify source data or fitted models."""
import numpy as np
import pandas as pd

from archive.legacy_code.team_ids.network import FEATURES

FLAG_COLUMNS = ['TCP_FLAGS', 'CLIENT_TCP_FLAGS', 'SERVER_TCP_FLAGS']
ADAPTER_VERSION = 'farm-tcp-low8-v1'


def normalize_farm_tcp_flags(frame):
    """Return a copy, row validity and audit for the reviewed 9-bit Farm export.

    Validate before masking: arbitrary large/negative/fractional values must not
    become valid flags. The ninth on-wire bit is deliberately omitted to match
    the nProbe one-byte input representation. Do not apply to unknown schemas.
    """
    missing = set(FLAG_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError('Missing Farm flag columns: ' + ', '.join(sorted(missing)))
    result = frame.copy(deep=True)
    valid = pd.Series(True, index=frame.index)
    changed = pd.Series(False, index=frame.index)
    fields = {}
    for name in FLAG_COLUMNS:
        values = pd.to_numeric(frame[name], errors='coerce').astype(float)
        ok = np.isfinite(values) & values.between(0, 511) & values.mod(1).eq(0)
        high = ok & values.gt(255)
        # Temporary zero is only for safe integer arithmetic. Invalid entries
        # are restored to NaN and remain rejected; no fabricated model input.
        masked = values.where(ok, 0).astype('int64') & 0xFF
        result[name] = masked.astype(float).where(ok, np.nan)
        valid &= ok
        changed |= high
        fields[name] = {'normalized_values': int(high.sum()),
                        'invalid_values': int((~ok).sum())}
    return result, valid, {
        'adapter_version': ADAPTER_VERSION,
        'rule': 'validate integer 0..511, then flags & 0xFF; model range 0..255 inclusive',
        'rows': len(frame), 'normalized_rows': int(changed.sum()),
        'invalid_flag_rows': int((~valid).sum()), 'fields': fields,
        'raw_source_modified': False,
    }


def prepare_farm_inputs(frame):
    """Return NF/Farm13 inputs, validity mask and audit. Score inputs.loc[mask] only."""
    missing = set(FEATURES) - set(frame.columns)
    if missing:
        raise ValueError('Missing required Farm features: ' + ', '.join(sorted(missing)))
    numeric = frame[FEATURES].apply(pd.to_numeric, errors='coerce').astype(float)
    result, good, audit = normalize_farm_tcp_flags(numeric)
    good &= np.isfinite(numeric.to_numpy()).all(axis=1)
    good &= (numeric.to_numpy() >= 0).all(axis=1)
    good &= numeric.PROTOCOL.between(0, 255) & numeric.PROTOCOL.mod(1).eq(0)
    # Match the frozen encoder's string categories. Invalid rows are never sent
    # to predict_proba and cannot crash int(NaN) during protocol conversion.
    result['PROTOCOL'] = numeric.PROTOCOL.where(good).map(
        lambda v: str(int(v)) if pd.notna(v) else None)
    audit['invalid_input_rows'] = int((~good).sum())
    return result, good, audit
