from fractions import Fraction as Q
from random import Random
from collections import Counter
from frontier_join import compare


def prune(points):
    return sorted((x, y) for x, y in set(points)
                  if not any(u >= x and v >= y and (u, v) != (x, y) for u, v in points))


def value(line, x):
    for (s, start), (t, stop) in zip(line, line[1:]):
        if s <= x <= t:
            return start + Q(stop - start, t - s) * (x - s)
    raise AssertionError(x)


def exercise(count=2500):
    rng = Random(25035)
    cases = Counter()
    for _ in range(count):
        left, right = [[(rng.randint(1, 13), rng.randint(1, 30))
                        for _ in range(rng.randint(2, 16))] for _ in range(2)]
        result = compare(left, right)
        a, b = prune(left), prune(right)
        assert len(a) == result["baseline_vertices"] and len(b) == result["candidate_vertices"]
        if min(len(a), len(b)) < 2:
            expected, xs = "insufficient", []
        else:
            common = set(range(a[0][0], a[-1][0] + 1)) & set(range(b[0][0], b[-1][0] + 1))
            expected = "interval" if len(common) > 1 else "point" if common else "disjoint"
            xs = sorted(common & {x for x, _ in a + b})
        assert expected == result["status"]
        cases[expected] += 1
        assert xs == [row["x"] for row in result["rows"]]
        if not xs:
            assert result["best"] is None
            continue
        for row in result["rows"]:
            x = row["x"]
            assert value(a, x) == row["baseline"] and value(b, x) == row["candidate"]
            assert row["baseline_measured"] == ((x, row["baseline"]) in a)
            assert row["candidate_measured"] == ((x, row["candidate"]) in b)
            assert row["gain_percent"] == 100 * value(b, x) / value(a, x) - 100
        grid = [Q(i, 2) for i in range(2 * xs[0], 2 * xs[-1] + 1)]
        peak = max(grid, key=lambda x: value(b, x) / value(a, x))
        assert result["best"]["x"] == peak
    return dict(cases)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("run without -O or -OO")
    print(exercise())
