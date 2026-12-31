import argparse
import csv
import io
import json
import re
import sys
from bisect import bisect_left
from fractions import Fraction
from pathlib import Path

NUMBER = re.compile(r"\+?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def positive(value):
    if type(value) is int:
        value = str(value)
    if not isinstance(value, str) or len(value) > 100 or not NUMBER.fullmatch(value):
        raise ValueError("expected a positive decimal with at most 100 characters")
    number = Fraction(value)
    if number <= 0:
        raise ValueError("coordinates must be positive")
    return number


def envelope(points):
    highest = {}
    for pair in points:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError("expected pairs of x and y")
        x, y = map(positive, pair)
        if x not in highest or highest[x] < y:
            highest[x] = y
    keep = []
    for x in sorted(highest, reverse=True):
        if not keep or highest[x] > keep[-1][1]:
            keep.append((x, highest[x]))
    return keep[::-1]


def at(points, x):
    i = bisect_left(points, x, key=lambda p: p[0])
    if i < len(points) and points[i][0] == x:
        return points[i][1], True
    if i == 0 or i == len(points):
        raise ValueError("outside the measured range")
    a, ya = points[i - 1]
    b, yb = points[i]
    return ((b - x) * ya + (x - a) * yb) / (b - a), False


def compare(left, right):
    a, b = envelope(left), envelope(right)
    report = {
        "status": "insufficient",
        "baseline_vertices": len(a),
        "candidate_vertices": len(b),
        "rows": [],
        "best": None,
    }
    if min(len(a), len(b)) < 2:
        return report
    low, high = max(a[0][0], b[0][0]), min(a[-1][0], b[-1][0])
    if low > high:
        report["status"] = "disjoint"
        return report
    report["status"] = "point" if low == high else "interval"
    rows = []
    for x in sorted({x for x, _ in a + b if low <= x <= high}):
        baseline, m1 = at(a, x)
        candidate, m2 = at(b, x)
        rows.append({
            "x": x, "baseline": baseline, "candidate": candidate,
            "gain_percent": (candidate - baseline) * 100 / baseline,
            "baseline_measured": m1, "candidate_measured": m2,
        })
    report["rows"] = rows
    report["best"] = max(rows, key=lambda r: r["gain_percent"])
    return report


def read_csv(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["series", "x", "y"]:
        raise ValueError("expected header series,x,y")
    samples = {"baseline": [], "candidate": []}
    for row in reader:
        if len(row) != 3 or row[0] not in samples:
            raise ValueError(f"invalid series or field count at line {reader.line_num}")
        samples[row[0]].append(row[1:])
    if not all(samples.values()):
        raise ValueError("supply both baseline and candidate measurements")
    return compare(samples["baseline"], samples["candidate"])


def main():
    parser = argparse.ArgumentParser(
        description="Compare two higher-is-better trade-off curves on their shared range.")
    parser.add_argument("csv", nargs="?", default="-", help="UTF-8 series,x,y CSV or - for stdin")
    args = parser.parse_args()
    try:
        if args.csv == "-":
            if isinstance(sys.stdin, io.TextIOWrapper):
                sys.stdin.reconfigure(encoding="utf-8-sig", newline="")
            result = read_csv(sys.stdin)
        else:
            with Path(args.csv).open(encoding="utf-8-sig", newline="") as stream:
                result = read_csv(stream)
        print(json.dumps(result, indent=2, default=str))
    except (ValueError, csv.Error, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
