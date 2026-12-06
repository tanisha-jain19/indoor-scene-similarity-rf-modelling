"""Run existing analytical tests without importing the GPU training stacks."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    for directory, test in [
        ("rf_surrogate", "test_experiment.py"),
        ("wrfgs_one_room", "test_rf_math.py"),
    ]:
        print(f"\nRunning {directory}/{test}", flush=True)
        result = subprocess.run(
            [sys.executable, "-m", "unittest", test, "-v"],
            cwd=ROOT / directory,
            check=False,
        )
        if result.returncode:
            return result.returncode
    print("\nAll existing CPU analytical checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
