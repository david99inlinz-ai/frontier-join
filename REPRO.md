# Endpoint reproduction

[NVIDIA/TensorRT-LLM issue 25035](https://github.com/NVIDIA/TensorRT-LLM/issues/25035) reports a missing comparison. The [pinned analyzer](https://github.com/NVIDIA/TensorRT-LLM/blob/75f552368beb3318963c051109596e27f3193225/examples/models/core/deepseek_v4/dspark_benchmark/analyze.py#L87-L124) takes the intersection of the two speed ranges and requires positive width. The [benchmark description](https://github.com/NVIDIA/TensorRT-LLM/blob/75f552368beb3318963c051109596e27f3193225/examples/models/core/deepseek_v4/CONFIDENCE_REPRODUCTION.md#L312-L319) calls for comparisons where both curves exist, without extrapolation. A measured point shared by two valid curves meets that condition. [Upstream PR 25038](https://github.com/NVIDIA/TensorRT-LLM/pull/25038) proposes the same boundary correction.

## What was tested

At commit `75f552368beb3318963c051109596e27f3193225`, we isolated the reviewed rounding, frontier, interpolation and gain functions (lines 29–32 and 87–124). Each pair below maps to `tps_user` and `tps_gpu`. Each series was passed through `frontier`, then both through `iso_gain`. Only the endpoint condition was changed. The same inputs were run again.

Use A = (40,600), (50,400) and B = (50,520), (60,420).

| Baseline and candidate | Original gain at shared x values | Patched gain |
| --- | --- | --- |
| A and B | empty | 50 → +30.0% |
| B and A | empty | 50 → −23.1% |
| A and (51,520), (60,420) | empty | empty |
| A and (45,550), (55,450) | 45 → +10.0%, 50 → +25.0% | unchanged |
| A and (50,520) alone | empty | empty |

The single-point input remains insufficient. This differs from two complete curves sharing one endpoint. No model, GPU, live service, model configuration or benchmark runner was involved. This was a numerical regression test, with synthetic data only.

## Optional upstream patch

The [patch](endpoint.patch) is separate from the standalone calculator. It changes only the test for an empty intersection. No upstream repository was modified. The original LF source SHA-256 was `06e4a082041df118f1111ce990388fe5f6e6b3299180b16d73e6766e4ad60014`. On a disposable copy of the pinned tree, use an absolute path to the patch.

```sh
git -c core.autocrlf=false apply --check /path/to/endpoint.patch
git -c core.autocrlf=false apply /path/to/endpoint.patch
git -c core.autocrlf=false apply --reverse /path/to/endpoint.patch
```

We applied and reversed the patch against the pinned file, matched the patched functions to the tested excerpt, and verified the restored file hash. The full upstream suite was not run.

## Independent checks

Frontier Join works on arbitrary two-series CSVs. It uses exact rational arithmetic, reports the reason for an empty result and marks interpolated values. In contrast, the upstream helper rounds percentages to one decimal. The reverse case here is exactly −300/13 percent.

`python -B crosscheck.py` uses a deterministic seed and 2,500 synthetic datasets. It compares the efficient frontier against pairwise dominance tests and checks interpolation, measured flags and the best point against an independent half-step grid. All input x values in this check are integers, so the grid includes every knot. The 10 unit tests also cover noninteger measurements and narrow gaps.
