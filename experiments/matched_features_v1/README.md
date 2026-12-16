# How much did feature count change individual recall?

**Matching the feature count reduced the real control’s lead from 103 memories to 7.**
With noisy cues, the HME phase experiment recalled at least 90% of complete values through
86 memories. The real control reached 93 at the same count of 97 features and 189 with
201 features. All five configurations had separately tuned ridge penalties.

This is an experimental readout on the [development consolidation adapter](../../docs/CONSOLIDATION.md).
It leaves the engine, default retrieval, release benchmarks and adapter contract unchanged.

## What counts as one memory?

A random 64-dimensional key was paired with 64 independent random bits. The test wrote
every pair and later asked for the bits from either the original key direction or a slightly
perturbed one. Every bit had to match. The readout had no list of stored examples, answer
choices or identifiers. An external evaluator kept the answers for scoring.

The table gives the last number of memories at which at least 90% of queries still succeeded
at every tested load up to that point. Higher is better. The intervals resample entire test
banks. Bytes count the persistent arrays and counters of one bank.

| Encoder and readout | Ridge multiplier | Bytes | Noisy capacity (95% interval) | Clean capacity |
|---|---:|---:|---:|---:|
| HME field, 97 complex phases | 0.007943 | 266,304 | **86** (86–87) | 102 |
| 97 real features | 0.012589 | 87,696 | **93** (93–93) | 103 |
| 201 real features | 0.015849 | 265,328 | **189** (189–190) | 214 |
| Same 97 phases split into 194 real components, real decoder | 0.008913 | 250,656 | **171** (170–172) | 203 |
| 194 real features | 0.015849 | 250,656 | **183** (182–183) | 206 |

![Noisy exact recall by load. At 97 entries the control leads by seven memories. At 194 real input columns the product map leads by twelve.](recall.png)

## What the controls tell us

**Count the feature entries.** All three real product maps start with the same 64
coordinates. The 97-feature version adds 33 pairwise products. The 201-feature version
keeps those features and adds 104 more products. Dropping them and retuning reduced noisy
capacity by 96 memories (95% interval 96–97). This removed 96 of the 103 memories in the
original lead, or **93.2%**. The remaining real advantage was 7 (6–7) with noise and 1
(0–1) on clean cues. The percentage describes these particular added products and the
retuned readouts. It cannot assign a causal share to feature count alone.

**Count real input columns.** A complex feature has a real and an imaginary component.
A complex linear decoder couples how the two components affect paired outputs. We
separated the same phases into 97 cosines and 97 sines, then gave each of the 64 outputs
its own real weights. This direct control stored ordinary matrix sums outside HME.
It reached 171, up from 86 for the original field configuration. That comparison changes
both storage and decoder constraints. It does not show that removing the FFT caused the gain.

With the same real ridge decoder and exactly 250,656 bytes each, the 194-column product
map reached 183 versus 171 for the phase components. Its paired advantage was **12**
(11–13). Both maps share the same input directions, but their features have different
dependencies. No assumption of 194 independent coordinates is needed.

## How this extends the earlier experiments

Earlier exploratory work used a length threshold to select a small set of marked keys.
The current test removes that advantage by giving every key the same length and writing
every item. A previous independently tuned comparison had found 86 versus 189 with
unequal feature counts. The new banks reproduced those two noisy capacities and added
the matched controls. Only the new trials contribute to this report’s estimates.

All methods accumulate uncentered second moments of transformed features and
value–feature cross-products. The readout recovers signs by ridge regression. The field
does not restore per-record retrieval after consolidation. The experiment measures
association recovery under synthetic cues. It does not measure text recall, KV-cache
quality, latency, peak RAM, real-model accuracy or an advantage over a raw list.
All 256 uncompressed FP64 key/value pairs would fit in 262,144 bytes. Widening this
specific HME layout to 201 complex features plus 32 value pairs would require
868,672 bytes, above the 266,304-byte cap.

## Reproduce and audit

Tested on 16 December 2026 with Python 3.12.16 and NumPy 2.3.5 against
[commit 6bd9f3f](https://github.com/donaldtuttle/HME/tree/6bd9f3f8637cd147513417c28ae089ace5be329b).
The [local protocol](PROTOCOL.md) sets the search and scoring rules. We searched
37 multipliers per configuration on 32 tuning banks. The [locked choices](evidence/lock.json)
preceded the 128 fresh test banks. Each bank supplied every prefix from 32 to 256 and
two cue types. Ten thousand paired bootstrap resamples preserve dependencies across
loads and methods. Intervals condition on the selected penalties.

From this directory with NumPy installed, run the following commands. The verification
scripts use a separate sample-space calculation. Omit `--all` for quick spot checks.

```bash
python verify_tuning.py evidence --all --jobs 4
python verify.py evidence --all --jobs 4
python analyze.py evidence --out ../../outputs/matched-rescore
```

To rerun the entire experiment in a fresh output directory, use the following commands
from the same directory. The evaluator checks the two HME source hashes before loading
the adapter. In a standalone copy, supply `--hme` followed by the pinned checkout path
to `evaluate.py`. The optional figure command requires Matplotlib.

```bash
python tune.py --out ../../outputs/matched-run --jobs 4
python evaluate.py ../../outputs/matched-run --jobs 4
python analyze.py ../../outputs/matched-run --out ../../outputs/matched-run
python verify.py ../../outputs/matched-run --all --jobs 4
python plot.py --out ../../outputs/matched-rescore.png
```

On Windows the same commands work with `py -3.12` in place of `python`. Tiny numerical
differences across linear algebra libraries can change a decoded sign close to zero.

## Evidence

- [Candidate ranking](evidence/candidates.csv) and [tuning hit counts](evidence/tuning_hits.csv.gz)
  give the two-stage grid, scores and per-bank counts. The log-grid index j corresponds
  to a multiplier of 10 raised to j/100.
- [Capacity table](evidence/summary.csv), [paired differences](evidence/paired.csv) and
  [per-load rates](evidence/rates.csv) report both cue types. The shifted-label control
  scored near 50% per bit. No curve regained 90% once it fell below the threshold.
- [Raw exact decisions](evidence/decisions.bin.gz) cover all 41,472,000 query results.
  The gzip stream is ordered by bank, model in protocol table order, increasing load,
  then clean and noisy cues. Each block starts with two little-endian unsigned 16-bit
  counts for correct and shifted-label bits. The following ceil(n/8) bytes give one
  success bit per item, most significant bit first, with zero padding.
- [Prediction hashes](evidence/predictions.sha256) cover all decoded signs. Each line
  hashes the concatenated binary SHA-256 digests of the packed prediction matrices
  in the same order. A live run also writes its expanded per-cell audit CSV locally.
  The repository stores the compact decisions and hashes. The sample-space verifier
  uses examples only for independent replay.
