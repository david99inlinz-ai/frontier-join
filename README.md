# Frontier Join

Compare two sets of measurements at the same operating point. The tool finds the highest relative gain over the range both series actually cover. When their ranges meet at exactly one point, it reports that measurement. A gap stays a gap.

For example, a benchmark publishes throughput at different per-user speeds. The baseline ends at speed 50 with throughput 400 and the candidate starts at speed 50 with throughput 520. They have one fair comparison: **+30% at 50**, with neither value interpolated. Those numbers are synthetic.

## Run offline

Use Python 3.11 or later. Only the standard library is required.

```sh
python -B frontier_join.py touch.csv
python -B frontier_join.py overlap.csv
python -B frontier_join.py - < touch.csv
python -B -m unittest -v test_frontier_join
python -B crosscheck.py
```

Supply a UTF-8 CSV (optional BOM) with the exact header below. Interleaved series and unsorted rows work.

```csv
series,x,y
baseline,40,600
baseline,50,400
candidate,50,520
candidate,60,420
```

Both axes must be positive, finite, and **higher is better**. Use the same units and comparable conditions in both series. Decimals use a period with no exponent, spaces or thousands separators, up to 100 characters per number. Each series needs at least one input row. Bad data exits with status 2 and a diagnostic on stderr. Valid input produces JSON and exits with status 0.

## Read the result

| Status | Meaning |
| --- | --- |
| `point` | Exactly one shared endpoint. Both values are measured. |
| `interval` | A common range of positive length. |
| `disjoint` | Neither curve reaches the other. |
| `insufficient` | Fewer than two retained points in either series. |

For each series, the highest y at each x survives. A point with an equally good or better y at a strictly larger x makes the lower-x point redundant. The remaining points form the trade-off curve. Aggregate replicates before exporting if you need a mean instead of the best observed value.

The output lists each retained x from either series in the closed intersection. For a missing y, it linearly interpolates between adjacent retained points. The `*_measured` fields distinguish retained samples from estimates. No extrapolation or tolerance-based matching occurs. Each `gain_percent` is 100 × (candidate − baseline) / baseline. `best` selects the largest value, even if negative, with ties going to the smallest x. Empty comparisons have `best: null`.

Values in JSON rows are exact rational strings such as `"30"` or `"500/37"`. In [overlap.csv](overlap.csv) the best result occurs at x=50. An interpolated baseline of 555 and a measured 630 yield 500/37 percent, about 13.51%. The status describes the retained curves, which may cover narrower ranges than the raw input.

## Python

```python
from frontier_join import compare

r = compare([(40, 600), (50, 400)], [("50.0", 520), (60, 420)])
assert r["status"] == "point"
assert r["best"]["gain_percent"] == 30
```

The library returns `fractions.Fraction` values. Supply integers or decimal strings. Floats and booleans are rejected. On any shared linear segment the ratio of the two affine functions is monotone or constant because the denominator is positive. Testing the union of the knots therefore captures its extremum. Sorting and searching take O(n log n) comparisons with O(n) storage. Exact arithmetic costs depend on digit length.

## Scope and credit

This calculator accepts precomputed pairs. It does not run workloads, establish measurement quality, compute confidence intervals, or establish real-world speedups. A single shared point says nothing about the rest of either range.

See [reproduction and patch](REPRO.md) for the upstream TensorRT-LLM example, [NOTICE](NOTICE) for credits and [LICENSE](LICENSE) for Apache 2.0 terms.
