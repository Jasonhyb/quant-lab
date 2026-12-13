"""Download the six public HTTP inputs used by the base run and independent audits."""
import csv
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
raw = root / "raw"
raw.mkdir(exist_ok=True)
required = {"query2_TQQQ.json", "query2_QQQ.json", "query2_BIL.json", "proshares_nav.txt",
            "totalrealreturns.txt", "nasdaq_qqq.txt"}
with (root / "access.csv").open() as f:
    for row in csv.DictReader(f):
        if row["file"] in required:
            out = raw / row["file"]
            if out.exists():
                continue
            temp = out.with_suffix(out.suffix + ".part")
            subprocess.run(["curl", "-fLsS", "--max-time", "45", "-A", "Mozilla/5.0",
                            "-o", str(temp), row["url"]], check=True)
            temp.replace(out)
