"""Generate the upload manifest and account for the original workspace files.

Run after intentional content edits. This uses Git's ignore rules to select files.
Inventories do not hash themselves, avoiding recursive/self-referential hashes.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/inventory"
BINARY = {".blend", ".ply", ".npz", ".npy", ".pkl", ".joblib", ".zip", ".pdf", ".pptx", ".db", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".woff", ".woff2", ".ttf", ".ico", ".gz"}


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    if path.suffix.lower() not in BINARY:
        data = path.read_bytes()
        if b"\0" not in data:
            # Git normalizes legacy-encoded C/C++ text too. Hash raw bytes
            # with LF normalization; decoding as UTF-8 would misclassify it.
            return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest(), "lf_text"
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest(), "exact_bytes"


def reason(path):
    parts = Path(path).parts
    if "node_modules" in parts or "_deps" in parts:
        return "Installed third-party dependency; reinstall from package definitions"
    if "__pycache__" in parts or Path(path).suffix in (".pyc", ".pyo"):
        return "Regenerable Python bytecode cache"
    if parts[0] == "tmp":
        return "Temporary authoring/render/recovery material; original retained locally"
    if "consent" in path.lower() or "screenshot" in path.lower():
        return "Account-consent/browser screenshot; personal UI details retained locally"
    if Path(path).suffix in (".aux", ".out", ".toc", ".fls", ".log"):
        return "Generated compilation/runtime byproduct retained locally"
    if any(s in parts for s in ("build", "dist")) or Path(path).suffix in (".o", ".so", ".pyd", ".dll", ".lib", ".exp", ".whl"):
        return "Platform-specific compiled artifact; rebuild from included source"
    return "Historical planning/session/recovery state or machine settings; retained locally"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-inventory", type=Path)
    parser.add_argument("--relocations", type=Path)
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    # Make generated inventories visible to Git's file selection on the first run.
    for name in ("upload_manifest.csv", "original_file_ledger.csv", "archive_members.csv", "summary.json"):
        (DEST / name).touch(exist_ok=True)
    # Walk through nested upstream clones as source snapshots. `git ls-files
    # --others` would otherwise return only their directories as gitlinks.
    candidates = []
    print("Scanning project files (including vendored source snapshots)...", flush=True)
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "_deps", "__pycache__", ".venv", "venv")]
        # Local temporary work is accounted for by the original ledger, and
        # must not recursively enter a preparation/publishing workspace.
        if Path(base) == ROOT:
            dirs[:] = [d for d in dirs if d != "tmp"]
        for filename in files:
            if filename == ".git":
                continue
            candidates.append((Path(base) / filename).relative_to(ROOT).as_posix())
    print(f"Applying ignore rules to {len(candidates)} paths...", flush=True)
    result = subprocess.run(["git", "check-ignore", "--no-index", "--stdin", "-z"], cwd=ROOT, input=b"\0".join(s.encode("utf-8") for s in candidates) + b"\0", capture_output=True)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.decode(errors="replace"))
    ignored = {x.decode("utf-8") for x in result.stdout.split(b"\0") if x}
    names = sorted(set(candidates) - ignored)
    print(f"Hashing {len(names)} selected files...", flush=True)
    rows = []
    members = []
    def inspect_file(name):
        path = ROOT / name
        if not path.is_file():
            raise ValueError(f"Missing Git file: {name}")
        checksum, mode = ("", "inventory_self_excluded") if name.startswith("docs/inventory/") else digest(path)
        row = {"path": name, "bytes": path.stat().st_size, "sha256": checksum, "hash_mode": mode}
        archive_rows = []
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                for info in archive.infolist():
                    if not info.is_dir():
                        archive_rows.append({"archive": name, "member": info.filename, "bytes": info.file_size, "crc32": f"{info.CRC:08x}"})
        return row, archive_rows
    with ThreadPoolExecutor(max_workers=16) as pool:
        for index, (row, archive_rows) in enumerate(pool.map(inspect_file, names), 1):
            rows.append(row)
            members.extend(archive_rows)
            if index % 1000 == 0:
                print(f"Integrity audit: {index}/{len(names)}", flush=True)
    if args.original_inventory:
        originals = json.loads(args.original_inventory.read_text(encoding="utf-8"))
        relocations = json.loads(args.relocations.read_text()) if args.relocations else {}
        included = set(names)
        ledger = []
        for item in originals:
            name = item["path"]
            destination = name if name in included else relocations.get(name, "")
            ledger.append({"original_path": name, "original_bytes": item["bytes"], "disposition": "included" if name in included else "copied_source" if destination else "local_only", "upload_path": destination, "reason": "Original path retained" if name in included else "Historical source preserved in archive/build_sources" if destination else reason(name)})
        write_csv(DEST / "original_file_ledger.csv", ["original_path", "original_bytes", "disposition", "upload_path", "reason"], ledger)
    else:
        with (DEST / "original_file_ledger.csv").open(encoding="utf-8", newline="") as stream:
            ledger = list(csv.DictReader(stream))
    write_csv(DEST / "archive_members.csv", ["archive", "member", "bytes", "crc32"], members)
    summary = {"audit_date": "2026-12-06", "original_file_count": len(ledger), "original_dispositions": dict(Counter(x["disposition"] for x in ledger)), "upload_file_count": len(rows), "upload_non_inventory_bytes": sum(x["bytes"] for x in rows if not x["path"].startswith("docs/inventory/")), "zip_member_count": len(members), "hashed_files": sum(bool(x["sha256"]) for x in rows), "hash_convention": "Text files without NUL bytes use LF-normalized SHA-256 regardless of encoding; binary assets use exact-byte SHA-256; inventory files excluded from their own hashes"}
    (DEST / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    # Record final inventory sizes only after all other inventory files are written.
    manifest_path = DEST / "upload_manifest.csv"
    for row in rows:
        if row["path"].startswith("docs/inventory/"):
            row["bytes"] = (ROOT / row["path"]).stat().st_size
        if row["path"] == manifest_path.relative_to(ROOT).as_posix():
            row["bytes"] = ""
    write_csv(manifest_path, ["path", "bytes", "sha256", "hash_mode"], rows)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
