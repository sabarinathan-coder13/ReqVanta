"""Safe exports for ReqVanta analysis results."""
import csv
import json
from io import StringIO
from typing import Iterable


def build_checklist_csv(requirements: Iterable[dict]) -> bytes:
    rows = list(requirements or [])
    fields = list(dict.fromkeys(key for row in rows for key in row.keys()))
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
    if fields:
        writer.writeheader()
    for row in rows:
        safe_row = {}
        for key in fields:
            value = row.get(key, "")
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            safe_row[key] = value
        writer.writerow(safe_row)
    return buffer.getvalue().encode("utf-8-sig")
