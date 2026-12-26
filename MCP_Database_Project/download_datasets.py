#!/usr/bin/env python3
"""Download the public datasets for the MCP database project.

Kaggle datasets require a Kaggle account and configured Kaggle CLI credentials.
Direct public files are downloaded with Python's standard library.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATASETS = ROOT / "datasets"

KAGGLE_DATASETS = {
    "ecommerce_olist": "olistbr/brazilian-ecommerce",
    "hr_analytics": "pavansubhasht/ibm-hr-analytics-attrition-dataset",
    "financial_transactions": "ealaxi/paysim1",
    "customer_support": "tobiasbueck/multilingual-customer-support-tickets",
}

DIRECT_FILES = {
    "adventureworks": [
        (
            "AdventureWorks2022.bak",
            "https://github.com/Microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorks2022.bak",
        ),
    ],
    "nyc_taxi": [
        (
            "yellow_tripdata_2025-01.parquet",
            "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet",
        ),
        (
            "taxi_zone_lookup.csv",
            "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv",
        ),
    ],
}


def download_kaggle(folder: str, dataset_slug: str) -> tuple[bool, str]:
    target = DATASETS / folder
    target.mkdir(parents=True, exist_ok=True)
    kaggle = shutil.which("kaggle")
    if not kaggle:
        return False, "Kaggle CLI not found. Install it with: python -m pip install kaggle"
    cmd = [kaggle, "datasets", "download", "-d", dataset_slug, "-p", str(target), "--unzip"]
    print(f"\n[KAGGLE] {dataset_slug} -> {target}")
    result = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode == 0:
        return True, (result.stdout.strip()[-1500:] or "Downloaded and extracted.")
    return False, result.stdout.strip()[-3000:] or f"Kaggle CLI exited with code {result.returncode}"


def download_url(folder: str, filename: str, url: str) -> tuple[bool, str]:
    target_dir = DATASETS / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    destination = target_dir / filename
    if destination.exists() and destination.stat().st_size > 0:
        return True, f"Already exists ({destination.stat().st_size:,} bytes); skipped."
    partial = destination.with_suffix(destination.suffix + ".part")
    print(f"\n[DIRECT] {url}\n       -> {destination}")
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "MCP-Database-Project-Dataset-Downloader/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out)
        if partial.stat().st_size == 0:
            partial.unlink(missing_ok=True)
            return False, "The server returned an empty file."
        partial.replace(destination)
        return True, f"Downloaded {destination.stat().st_size:,} bytes."
    except Exception as exc:  # keep partial file out of the final dataset directory
        partial.unlink(missing_ok=True)
        return False, f"Download failed: {type(exc).__name__}: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Download all MCP project practice datasets.")
    parser.add_argument(
        "--skip-large",
        action="store_true",
        help="Skip PaySim and the AdventureWorks .bak backup to reduce download size.",
    )
    args = parser.parse_args()

    for folder in [*KAGGLE_DATASETS, *DIRECT_FILES]:
        (DATASETS / folder).mkdir(parents=True, exist_ok=True)

    results: list[tuple[str, bool, str, str]] = []
    for folder, slug in KAGGLE_DATASETS.items():
        if args.skip_large and folder == "financial_transactions":
            results.append((folder, False, "Skipped by --skip-large.", slug))
            continue
        ok, detail = download_kaggle(folder, slug)
        results.append((folder, ok, detail, slug))

    for folder, files in DIRECT_FILES.items():
        if args.skip_large and folder == "adventureworks":
            results.append((folder, False, "Skipped by --skip-large.", "Microsoft AdventureWorks 2022"))
            continue
        for filename, url in files:
            ok, detail = download_url(folder, filename, url)
            results.append((f"{folder}/{filename}", ok, detail, url))

    report = ROOT / "DOWNLOAD_REPORT.txt"
    lines = [
        "MCP DATABASE PROJECT - DATASET DOWNLOAD REPORT",
        "=" * 52,
        f"Project folder: {ROOT}",
        "",
    ]
    for name, ok, detail, source in results:
        lines.extend([f"{'SUCCESS' if ok else 'NOT DOWNLOADED'}: {name}", f"  Source: {source}", f"  Detail: {detail}", ""])
    report.write_text("\n".join(lines), encoding="utf-8")

    print("\n" + "=" * 64)
    print(f"Download report written to: {report}")
    print(f"Dataset root: {DATASETS}")
    print(f"Succeeded: {sum(1 for _, ok, _, _ in results if ok)} / {len(results)} items")
    print("=" * 64)
    return 0 if all(ok for _, ok, _, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
