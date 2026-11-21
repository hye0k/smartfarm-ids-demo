"""Shared adapter signature. Implementations must follow the JSON schemas."""
from typing import Protocol

class ModelAdapter(Protocol):
    manifest: dict

    def predict_batch(self, observations: list[dict]) -> list[dict]:
        """Return one validated Prediction per input, preserving order and IDs.

        Check the locked feature profile and manifest before preprocessing.
        Input includes no ground-truth labels. Never silently pad missing columns.
        Unsupported/failed inputs produce explicit failure predictions, not Normal.
        """
        ...
