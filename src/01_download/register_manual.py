"""Register files obtained manually (saved by hand from the source website) into data/raw/ + MANIFEST.csv.
Usage: python register_manual.py <source> <local_file> <original_url> <terms> <method>"""
import shutil
import sys
from pathlib import Path

from dl import RAW, record

source, src, url, terms, method = sys.argv[1:6]
src = Path(src)
dest = RAW / source / src.name
dest.parent.mkdir(parents=True, exist_ok=True)
if dest.exists():
    print("exists", dest)
else:
    shutil.copy2(src, dest)
    row = record(source, url, dest, terms, method=method)
    print("OK registered", row["file_name"], row["sha256"])
