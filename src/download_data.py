"""Download the raw datasets used by this project into data/raw/.

The raw files are large (about 850 MB unzipped), so they are not stored in Git.
Run this once before executing notebooks/01_cleaning.ipynb:

    python src/download_data.py

Sources (all public, no login required):
  * NHTSA Office of Defects Investigation flat files  https://www.nhtsa.gov/nhtsa-datasets-and-apis
      - Recalls, campaigns filed 2010 onward  (FLAT_RCL_POST_2010.zip)
      - Consumer complaints received 2020-2024 (COMPLAINTS_RECEIVED_2020-2024.zip)
      - Field definitions for both files      (RCL.txt, CMPL.txt)
  * Transport Canada Motor Vehicle Safety Recalls Database (open data)
      https://open.canada.ca/data/en/dataset/1ec92326-47ef-4110-b7ca-959fab03f96d
"""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

NHTSA = "https://static.nhtsa.gov/odi/ffdd"
FILES = [
    # (url, target folder, unzip?)
    (f"{NHTSA}/rcl/FLAT_RCL_POST_2010.zip", "nhtsa", True),
    (f"{NHTSA}/cmpl/COMPLAINTS_RECEIVED_2020-2024.zip", "nhtsa", True),
    (f"{NHTSA}/rcl/RCL.txt", "nhtsa", False),
    (f"{NHTSA}/cmpl/CMPL.txt", "nhtsa", False),
    ("https://opendatatc.tc.canada.ca/vrdb_full_monthly.csv", "transport_canada", False),
]


def download(url: str, dest: Path) -> None:
    print(f"Downloading {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "course-project-downloader"})
    with urllib.request.urlopen(req, timeout=600) as resp, open(dest, "wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    print(f"  saved {dest.relative_to(ROOT)} ({dest.stat().st_size / 1e6:,.1f} MB)")


def main() -> int:
    for url, folder, unzip in FILES:
        target_dir = RAW / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        dest = target_dir / url.rsplit("/", 1)[-1]
        download(url, dest)
        if unzip:
            with zipfile.ZipFile(dest) as zf:
                zf.extractall(target_dir)
                print(f"  extracted {', '.join(zf.namelist())}")
            dest.unlink()
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
