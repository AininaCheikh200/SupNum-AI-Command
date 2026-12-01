#!/usr/bin/env python3
"""Consistent SQLite backups for the SUPNUM bridge while it is running.

Uses `VACUUM INTO`, which is safe with concurrent readers and produces a compact,
consistent snapshot (better than copying a WAL-mode database file).

Usage:
    python scripts/backup_bridge.py --db services/bridge/data/bridge.db --out backups/
    python scripts/backup_bridge.py --db ... --out backups/ --keep 24
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


def backup(db: Path, out_dir: Path, keep: int) -> Path:
    if not db.is_file():
        raise FileNotFoundError(f"database not found: {db}")
    out_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = out_dir / f"bridge-{stamp}.db"
    if target.exists():
        target.unlink()

    # VACUUM INTO writes a consistent snapshot in one statement.
    with sqlite3.connect(str(db)) as conn:
        conn.execute("VACUUM INTO ?", (str(target),))

    # Prune old backups, keeping the newest `keep`.
    backups = sorted(out_dir.glob("bridge-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[keep:]:
        old.unlink()

    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True, help="Path to bridge.db")
    parser.add_argument("--out", default="backups", help="Backup directory")
    parser.add_argument("--keep", type=int, default=24, help="Number of backups to keep")
    args = parser.parse_args()

    try:
        target = backup(Path(args.db), Path(args.out), max(1, args.keep))
    except Exception as exc:  # noqa: BLE001 - CLI
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print(f"Backup written: {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
