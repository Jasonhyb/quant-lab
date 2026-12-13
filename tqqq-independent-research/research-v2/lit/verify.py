"""Check the last response for each URL key, including archived HTTP error bodies."""
import csv
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parent
with (root / 'downloads.tsv').open() as f:
    rows = list(csv.DictReader(f, delimiter='\t'))
last_response = {r['id']: r for r in rows}
archives = 0
for name, row in last_response.items():
    filename = root / (name + ('.json' if 'api.crossref.org' in row['url'] else '.raw'))
    if not filename.exists():
        assert int(row['bytes']) == 0 and row['http'] == '000', filename
        continue
    payload = filename.read_bytes()
    assert len(payload) == int(row['bytes']), filename
    assert hashlib.sha256(payload).hexdigest() == row['sha256'], filename
    archives += 1
print(f'{len(rows)} HTTP attempts, {archives} saved response bodies verified')
