# File accounting

The inventory records the workspace before GitHub preparation and the exact proposed upload. No original files are deleted.

- `original_file_ledger.csv`: every original file outside Git metadata, its disposition, upload destination if any, and reason for local-only retention.
- `upload_manifest.csv`: every proposed Git file, size and SHA-256. Text hashes normalize CRLF to LF so verification works across operating systems; binary hashes use exact bytes.
- `archive_members.csv`: individual members of retained ZIP packages, with uncompressed size and ZIP CRC-32. CRC is archive metadata, not a cryptographic authenticity claim.
- `summary.json`: overall counts and original-file dispositions.

The inventory files themselves are excluded from their own hashes. The upload manifest also leaves its own byte-size field empty. Git records these files normally.

## What stays local

Installed package trees (`node_modules`, `_deps`), Python caches, vendor build products, repeated temporary renders, browser consent screenshots, old recovery notebooks and private project-planning state are accounted for rather than uploaded as research deliverables. Eighteen original temporary authoring scripts/sources are copied under `archive/build_sources` so report/presentation code is retained.

All available project datasets, models, scene assets and final deliverables selected for upload remain in their original directories. Retained ZIPs are preserved byte-for-byte; they may themselves contain historical build or recovery material. Their member catalogue permits review without silently rewriting source archives.

## Refresh after changes

```bash
python scripts/build_inventory.py
python scripts/check_repository.py --verify-hashes
```

During initial preparation, the original inventory and source-copy mapping are passed from the local temporary audit directory. Subsequent refreshes preserve the original-file ledger. This records local completeness, not the completeness of remote Google Drive archives or data hosts.
