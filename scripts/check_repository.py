"""Inspect local evidence without executing notebooks or deserializing models."""
import argparse
import ast
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-hashes", action="store_true")
    args = parser.parse_args()
    manifest = ROOT / "docs/inventory/upload_manifest.csv"
    require(manifest.is_file(), "File inventory is missing.")
    with manifest.open(encoding="utf-8", newline="") as stream:
        files = list(csv.DictReader(stream))
    require(len(files) > 100, "Upload manifest is empty or incomplete.")
    require(len({row["path"] for row in files}) == len(files), "Duplicate inventory paths.")
    def inspect_file(item):
        own_python = notebooks = checked_hashes = 0
        relative = Path(item["path"])
        path = ROOT / relative
        require(path.resolve().is_relative_to(ROOT), "Unsafe inventory path.")
        require(path.is_file(), f"Missing included file: {relative}")
        # Git can normalize line endings on checkout; compare canonical text
        # content for text assets and exact bytes for binary assets.
        if args.verify_hashes and item["sha256"]:
            if item["hash_mode"] == "lf_text":
                digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            else:
                digest = sha256(path)
            require(digest == item["sha256"], f"Hash differs: {relative}")
            checked_hashes += 1
        is_own = "vendor" not in relative.parts and "archive" not in relative.parts
        if path.suffix == ".py" and is_own:
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(relative))
            own_python += 1
        if path.suffix == ".ipynb" and is_own:
            notebook = json.loads(path.read_text(encoding="utf-8-sig"))
            require(notebook.get("nbformat") == 4, f"Invalid notebook: {relative}")
            require(isinstance(notebook.get("cells"), list), f"Missing cells: {relative}")
            notebooks += 1
        return own_python, notebooks, checked_hashes

    with ThreadPoolExecutor(max_workers=16) as pool:
        counts = list(pool.map(inspect_file, files))
    own_python, notebooks, checked_hashes = map(sum, zip(*counts))

    comparison = ROOT / "rf_surrogate_followup_20261004/saved_results/main_comparison.csv"
    with comparison.open(encoding="utf-8-sig", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["room"] == "ALL"]
    values = {(r["model"], r["target"]): float(r["mae"]) for r in rows}
    require(math.isclose(values["original_fast", "path_gain_db"], 2.664111295366287, abs_tol=1e-12), "Original gain evidence differs.")
    require(values["followup", "path_gain_db"] < values["original_fast", "path_gain_db"], "Gain improvement not supported.")
    require(values["followup", "rms_delay_ns"] > values["original_fast", "rms_delay_ns"], "Delay regression not supported.")

    pilot = json.loads((ROOT / "rf3dgs_dichasus/pilot_metrics.json").read_text())
    metrics = pilot["metrics"]["test"]
    require(metrics["position_mlp"]["mse_normalized_db"] < metrics["conditional_gaussians"]["mse_normalized_db"], "Pilot MLP comparison differs.")
    demo = json.loads((ROOT / "rf3dgs_dichasus/full_dcxx/demo_results.json").read_text())
    require(demo["condition"] == "empty_58dB", "Demo condition differs.")
    require(demo["training"]["state"] == "complete" and demo["training"]["evaluation_complete"], "Demo completion evidence missing.")
    require(demo["training"]["steps"] == demo["training"]["total_steps"] == 148088, "Demo step count differs.")
    require(demo["test_metrics"]["conditional_gaussians"]["records"] == 8347, "Demo test count differs.")
    require(demo["inference"]["stored_prediction_max_abs"] <= demo["inference"]["tolerance"], "Demo inference comparison failed.")
    cleanup = json.loads((ROOT / "room_dataset_framework/capture_cleanup/cleanup.json").read_text())
    require(cleanup["metric_scale_verified"] is False, "Captured-mesh scale status changed; review documentation.")
    vectors = ROOT / "Fourier-20260911T075117Z-1-001/Fourier/SceneVectors"
    require(len(list(vectors.glob("*_vector.csv"))) == 11, "Expected 11 scene vectors.")
    print(f"PASS: {len(files)} included paths; {own_python} project Python files parsed; {notebooks} notebooks checked.")
    print("PASS: saved surrogate, DICHASUS and mesh-scale evidence agrees with documented findings.")
    if args.verify_hashes:
        print(f"PASS: {checked_hashes} content hashes verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
