
import argparse
import json
import hashlib
import logging

from pathlib import Path

from inference import NIDSModelA, sha256_file


PACKAGE_DIR = Path(__file__).resolve().parent.parent


def calculate_system_hash(package_dir):

    included_files = [
        "models/model_A_final.joblib",
        "models/individual_decision_policy.json",
        "models/training_config.json",
        "models/attack_type_model.joblib",
        "models/attack_type_policy.json",
        "specs/input_spec.json",
        "specs/output_spec.json",
        "specs/runtime_environment.json",
        "src/input_normalization.py",
        "src/input_validation.py",
        "src/tcp_flag_normalization.py",
        "src/inference.py",
        "src/predict.py",
        "requirements.txt"
    ]

    file_hashes = {
        name: sha256_file(package_dir / name)
        for name in included_files
    }

    canonical = json.dumps(
        file_hashes,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    return hashlib.sha256(
        canonical
    ).hexdigest()


def reject_nonfinite(value):

    raise ValueError(
        f"Nonstandard JSON constant: {value}"
    )


def main():

    logging.basicConfig(
        level=logging.WARNING
    )

    parser = argparse.ArgumentParser(
        description="NIDS Model A inference"
    )

    parser.add_argument(
        "--input",
        required=True
    )

    parser.add_argument(
        "--output",
        required=True
    )

    parser.add_argument(
        "--input-profile",
        choices=["nf", "farm"],
        default="nf"
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    system_sha256 = calculate_system_hash(
        PACKAGE_DIR
    )

    model = NIDSModelA(
        PACKAGE_DIR,
        input_profile=args.input_profile
    )

    with open(
        input_path,
        encoding="utf-8"
    ) as f:

        batch = json.load(
            f,
            parse_constant=reject_nonfinite
        )

    output = model.predict_batch(
        batch,
        system_sha256
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            output,
            f,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

    print(
        f"Prediction completed: "
        f"{len(output['records'])} records"
    )

    print(f"Output: {output_path}")


if __name__ == "__main__":
    main()
