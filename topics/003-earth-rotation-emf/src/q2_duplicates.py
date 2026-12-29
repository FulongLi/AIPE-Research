"""Are any two series in the open data the same? Full stored precision. Writes results/q2_duplicates.json."""
import itertools
import json
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]


def series(fig):
    """{orientation: [(dT, reading, error), ...]} with complete rows only, and the dropped count."""
    ws = openpyxl.load_workbook(ROOT / "data" / f"dataset_Fig{fig}.xlsx", data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    out, dropped = {}, {}
    for j in range(0, len(rows[0]), 3):
        name = str(rows[0][j]).replace(",", "").replace("DT", "").strip()
        cells = [r[j:j + 3] for r in rows[1:]]
        ok = [c for c in cells if all(isinstance(v, (int, float)) for v in c)]
        out[name], dropped[name] = ok, sum(any(v is not None for v in c) for c in cells) - len(ok)
    return out, dropped


if __name__ == "__main__":
    allser = {(f, k): v for f in range(3, 8) for k, v in series(f)[0].items()}
    found = []
    for (a, x), (b, y) in itertools.combinations(allser.items(), 2):
        same = sum(p[1] == q[1] and p[2] == q[2] for p in x for q in y)
        if same >= 3:
            found.append({"a": f"Fig. {a[0]}, {a[1]}", "b": f"Fig. {b[0]}, {b[1]}", "identical_reading_and_error": same,
                          "rows_a": len(x), "rows_b": len(y)})
    out = {"pairs": found, "dropped_incomplete_rows": {str(f): series(f)[1] for f in range(3, 8)}}
    (ROOT / "results" / "q2_duplicates.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
