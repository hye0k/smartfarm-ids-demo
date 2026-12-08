
import json
import hashlib
import logging

from pathlib import Path

import joblib
import numpy as np

from input_validation import prepare_input


LOGGER = logging.getLogger(__name__)


def load_json(path):

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):

    sha = hashlib.sha256()

    with open(path, "rb") as f:

        for chunk in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            sha.update(chunk)

    return sha.hexdigest()


class NIDSModelA:

    def __init__(
        self,
        package_dir,
        input_profile="nf"
    ):

        if input_profile not in ("nf", "farm"):
            raise ValueError("Unsupported input profile")

        self.input_profile = input_profile
        self.package_dir = Path(package_dir)

        # ----------------------------------
        # 1. Existing binary configuration
        # ----------------------------------

        self.input_spec = load_json(
            self.package_dir
            / "specs"
            / "input_spec.json"
        )

        self.policy = load_json(
            self.package_dir
            / "models"
            / "individual_decision_policy.json"
        )

        self.training_config = load_json(
            self.package_dir
            / "models"
            / "training_config.json"
        )

        binary_path = (
            self.package_dir
            / "models"
            / "model_A_final.joblib"
        )

        expected_hash = self.training_config[
            "model_sha256"
        ]

        if sha256_file(binary_path) != expected_hash:
            raise RuntimeError("Binary model hash mismatch")

        self.model = joblib.load(binary_path)

        self.attack_idx = list(
            self.model.named_steps["model"].classes_
        ).index(1)

        self.threshold = float(
            self.policy["threshold"]
        )

        # ----------------------------------
        # 2. Attack type model configuration
        # ----------------------------------

        self.attack_type_policy = load_json(
            self.package_dir
            / "models"
            / "attack_type_policy.json"
        )

        attack_type_path = (
            self.package_dir
            / "models"
            / "attack_type_model.joblib"
        )

        expected_type_hash = (
            self.attack_type_policy["model_sha256"]
        )

        if sha256_file(attack_type_path) != expected_type_hash:
            raise RuntimeError(
                "Attack type model hash mismatch"
            )

        self.attack_type_bundle = joblib.load(
            attack_type_path
        )

        self.type_preprocessor = (
            self.attack_type_bundle["preprocessor"]
        )

        self.type_model = (
            self.attack_type_bundle["model"]
        )

        self.type_encoder = (
            self.attack_type_bundle["label_encoder"]
        )

        self.attack_types = list(
            self.type_encoder.classes_
        )

        if self.attack_types != (
            self.attack_type_policy["classes"]
        ):
            raise RuntimeError(
                "Attack type class mismatch"
            )

        LOGGER.info(
            "Both NIDS models loaded successfully"
        )

    # --------------------------------------
    # 3. Attack type prediction
    # --------------------------------------

    def predict_attack_type(self, X):

        transformed = self.type_preprocessor.transform(X)

        probabilities = self.type_model.predict_proba(
            transformed
        )

        if probabilities.shape != (
            1, len(self.attack_types)
        ):
            raise ValueError(
                "Invalid attack type probability shape"
            )

        if not np.isfinite(probabilities).all():
            raise ValueError(
                "Nonfinite attack type probabilities"
            )

        if not np.isclose(
            probabilities.sum(axis=1)[0],
            1.0,
            atol=1e-5
        ):
            raise ValueError(
                "Invalid probability distribution"
            )

        predicted_idx = int(
            np.argmax(probabilities[0])
        )

        predicted_type = str(
            self.type_encoder.inverse_transform(
                np.array([predicted_idx])
            )[0]
        )

        if predicted_type not in self.attack_types:
            raise ValueError(
                "Unknown attack type"
            )

        return predicted_type

    # --------------------------------------
    # 4. Record inference
    # --------------------------------------

    def predict_record(self, record):

        result = {
            "event_id": record["event_id"],
            "observation_id": record["observation_id"],
            "status": "error",
            "attack_score": None,
            "attack_type": None
        }

        if record.get("observation_available") is False:

            result["status"] = "unavailable"
            return result

        # Input validation
        try:

            X = prepare_input(
                record.get("features"),
                self.input_spec,
                input_profile=self.input_profile
            )

        except (
            ValueError,
            TypeError,
            OverflowError
        ) as exc:

            LOGGER.warning(
                "Invalid input: event_id=%s, reason=%s",
                record["event_id"],
                exc
            )

            result["status"] = "invalid_input"
            return result

        except Exception:

            LOGGER.exception(
                "Input processing failure: %s",
                record["event_id"]
            )

            return result

        # Stage 1: Binary classification
        try:

            score = float(
                self.model.predict_proba(X)[
                    0, self.attack_idx
                ]
            )

            if not np.isfinite(score):
                raise ValueError("Nonfinite score")

            if not 0.0 <= score <= 1.0:
                raise ValueError("Score out of range")

            result["attack_score"] = score

        except Exception:

            LOGGER.exception(
                "Binary inference failure: %s",
                record["event_id"]
            )

            return result

        # Normal: Skip stage 2
        if score < self.threshold:

            result["status"] = "ok"
            result["attack_type"] = None

            return result

        # Stage 2: Attack type classification
        try:

            attack_type = self.predict_attack_type(X)

            result["attack_type"] = attack_type
            result["status"] = "ok"

        except Exception:

            LOGGER.exception(
                "Attack type inference failure: %s",
                record["event_id"]
            )

            result["status"] = "error"
            result["attack_type"] = None

        return result

    # --------------------------------------
    # 5. Batch inference
    # --------------------------------------

    def predict_batch(self, batch, system_sha256):

        if not isinstance(batch, dict):
            raise ValueError("Batch must be an object")

        for field in [
            "evaluation_id",
            "split",
            "records"
        ]:

            if field not in batch:
                raise ValueError(
                    f"Missing batch field: {field}"
                )

        for field in ["evaluation_id", "split"]:

            if (
                not isinstance(batch[field], str)
                or not batch[field].strip()
            ):
                raise ValueError(
                    f"Invalid batch field: {field}"
                )

        if not isinstance(batch["records"], list):
            raise ValueError("Records must be a list")

        event_ids = set()

        for record in batch["records"]:

            if not isinstance(record, dict):
                raise ValueError("Invalid record object")

            event_id = record.get("event_id")

            if (
                not isinstance(event_id, str)
                or not event_id.strip()
            ):
                raise ValueError(
                    "Missing or invalid event_id"
                )

            if "observation_id" not in record:
                raise ValueError("Missing observation_id")

            observation_id = record["observation_id"]

            if (
                not isinstance(observation_id, str)
                or not observation_id.strip()
            ):
                raise ValueError(
                    "Invalid observation_id"
                )

            if event_id in event_ids:
                raise ValueError(
                    f"Duplicate event_id: {event_id}"
                )

            event_ids.add(event_id)

        records = [
            self.predict_record(record)
            for record in batch["records"]
        ]

        return {
            "contract_version": "output-fusion-v1",
            "evaluation_id": batch["evaluation_id"],
            "split": batch["split"],
            "modality": "nids",
            "system_sha256": system_sha256,
            "records": records
        }
