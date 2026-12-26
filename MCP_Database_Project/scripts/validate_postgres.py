#!/usr/bin/env python3
"""Validate PostgreSQL raw tables against profiling/profile_summary.json."""
from __future__ import annotations

import sys
from pathlib import Path

# Reuse helper functions from ingest_to_postgres.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest_to_postgres import ENV_FILE, SQL_DIR, find_psql, load_dotenv, run_psql


def main() -> int:
    load_dotenv(ENV_FILE)
    psql = find_psql()
    val_sql = SQL_DIR / "05_validation_queries.sql"
    print(f"Running validation suite: {val_sql}\n")
    out = run_psql(psql, sql_file=val_sql)
    if out:
        print(out)
    else:
        # Print readable tabular output (without -q)
        import os, subprocess
        cmd = [psql, "-v", "ON_ERROR_STOP=1", "-X", "-f", str(val_sql)]
        res = subprocess.run(cmd, env=os.environ.copy())
        return res.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
