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

from __future__ import annotations  # allows modern type hints (e.g. "-> None") on older Python versions

import sys
import urllib.request  # standard library HTTP client, so no extra package (like requests) is needed
import zipfile
from pathlib import Path

# Project root = the folder above src/. Building paths from this file's location
# means the script works no matter which folder you run it from.
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"  # everything is saved under data/raw/ (ignored by .gitignore)

# Base URL of NHTSA's flat-file download server
NHTSA = "https://static.nhtsa.gov/odi/ffdd"

# Every file to download: (url, subfolder under data/raw/, unzip after download?)
FILES = [
    # NHTSA recalls since 2010: one tab-delimited text file inside the zip (~250k rows)
    (f"{NHTSA}/rcl/FLAT_RCL_POST_2010.zip", "nhtsa", True),
    # NHTSA owner complaints received 2020-2024: one tab-delimited text file inside the zip (~420k rows)
    (f"{NHTSA}/cmpl/COMPLAINTS_RECEIVED_2020-2024.zip", "nhtsa", True),
    # The flat files have no header row; these documents list the column names in order
    (f"{NHTSA}/rcl/RCL.txt", "nhtsa", False),
    (f"{NHTSA}/cmpl/CMPL.txt", "nhtsa", False),
    # Transport Canada recalls: a plain CSV with a header row, used as the second market (Q5)
    ("https://opendatatc.tc.canada.ca/vrdb_full_monthly.csv", "transport_canada", False),
]


def download(url: str, dest: Path) -> None:
    """Download one file from `url` and save it to `dest`."""
    print(f"Downloading {url}")
    # Some servers reject requests that have no User-Agent header, so send a generic one
    req = urllib.request.Request(url, headers={"User-Agent": "course-project-downloader"})
    # Long timeout (10 min) because the complaint file is several hundred MB
    with urllib.request.urlopen(req, timeout=600) as resp, open(dest, "wb") as out:
        # Stream the response in 1 MB chunks (1 << 20 bytes) instead of loading the
        # whole file into memory; the loop ends when read() returns an empty chunk
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    # Report the saved path (relative to the project root) and its size in MB
    print(f"  saved {dest.relative_to(ROOT)} ({dest.stat().st_size / 1e6:,.1f} MB)")


def main() -> int:
    """Download (and unzip where needed) every file in FILES. Returns 0 on success."""
    for url, folder, unzip in FILES:
        # Create data/raw/<folder>/ if it does not exist yet
        target_dir = RAW / folder
        target_dir.mkdir(parents=True, exist_ok=True)

        # Keep the server's file name: the last part of the URL
        dest = target_dir / url.rsplit("/", 1)[-1]
        download(url, dest)

        if unzip:
            # Extract the text file(s) next to the zip, then delete the zip to save space
            with zipfile.ZipFile(dest) as zf:
                zf.extractall(target_dir)
                print(f"  extracted {', '.join(zf.namelist())}")
            dest.unlink()
    print("Done.")
    return 0


# Run main() only when this file is executed directly (python src/download_data.py),
# not when it is imported from another script; its return value becomes the exit code
if __name__ == "__main__":
    sys.exit(main())
