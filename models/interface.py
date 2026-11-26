"""Optional interface; any implementation producing ids_output batches is accepted."""
from typing import Protocol


class IDSAdapter(Protocol):
    def predict_batch(self, observations: list[dict], evaluation_id: str, split: str) -> dict:
        """Return one ids_output.schema.json batch, preserving reviewed case IDs.

        Internal feature/model/storage choices are independent of the fusion layer.
        Never read ground truth while predicting. Report unavailable/error explicitly.
        """
        ...
