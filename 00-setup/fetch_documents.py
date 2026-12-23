#!/usr/bin/env python3
"""Collect the source documents for 01-rag in corpus/. Standard library only.

    python3 00-setup/fetch_documents.py --pdf-dir ~/Downloads

The regulation is downloaded from eCFR as it stood on a fixed date. The FRA site
refuses scripted downloads, so save the two manuals with your browser first.
"""

import argparse
import gzip
import hashlib
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CORPUS = Path(__file__).resolve().parent.parent / "corpus"
ECFR_DATE = "2026-12-01"
PARTS = {"215": 43, "231": 34, "232": 60}  # part -> sections and appendices expected
FRA = "https://railroads.dot.gov/sites/fra.dot.gov/files/"
MANUALS = {
    "Motive_Power_and_Equipment_Compliance_Manual_2026.pdf": (
        FRA + "2026-05/Motive_Power_and_Equipment_Compliance_Manual_2026.pdf",
        "241d6e5114d5eaa4ac7099dbb8b500ceba5ccd6a7fe17e8bfcc92e194b80f53d"),
    "MPEComplianceManual2013.pdf": (
        FRA + "2020-05/MPEComplianceManual2013.pdf",
        "3d35329d342b0c4f035e17c56d8155c725ac48caafc02cbbd7f5e18c1246d540"),
}


def fetch_part(part: str) -> None:
    target = CORPUS / f"cfr-49-{part}.xml"
    if not target.exists():
        url = f"https://www.ecfr.gov/api/versioner/v1/full/{ECFR_DATE}/title-49.xml?part={part}"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept-Encoding": "gzip"}), timeout=90) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
        target.write_bytes(body)
    found = sum(1 for n in ET.parse(target).iter() if n.tag in ("DIV8", "DIV9"))
    if found != PARTS[part]:
        sys.exit(f"{target} has {found} sections, expected {PARTS[part]}. Delete it and run this again.")
    print(f"ok  49 CFR Part {part}: {found} sections as of {ECFR_DATE}")


def collect_manual(name: str, pdf_dir: Path) -> bool:
    url, sha = MANUALS[name]
    target = CORPUS / name
    if not target.exists() and (pdf_dir / name).exists():
        shutil.copyfile(pdf_dir / name, target)
    if not target.exists():
        print(f"--  {name} not found in {pdf_dir}\n    Save it from {url}")
        return False
    if hashlib.sha256(target.read_bytes()).hexdigest() != sha:
        print(f"--  {target} is not the edition this exercise was written for. Results may differ.")
    else:
        print(f"ok  {name}")
    return True


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pdf-dir", type=Path, default=Path.home() / "Downloads", help="folder with the two manuals")
    a = p.parse_args()
    CORPUS.mkdir(exist_ok=True)
    for part in PARTS:
        fetch_part(part)
    if not all([collect_manual(name, a.pdf_dir.expanduser()) for name in MANUALS]):
        sys.exit("\nSave the missing PDFs, then run this again.")
    print(f"\nAll documents are in {CORPUS}")


if __name__ == "__main__":
    main()
