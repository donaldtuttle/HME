# Shift structure in HME

**HME matched conventional FFT accuracy and used 40.87 times as much storage in the cached comparison.** Both matchers identified the pattern and recovered its exact displacement on all 17,408 primary queries. Median query times were 21.05 µs for HME and 21.03 µs for the conventional matcher. HME retained 242,608 bytes including the cache. The conventional matcher retained 5,936 bytes.

**Decision — close this comparison for the tested layouts.** The [stopping rule](HME-Shift-Protocol.md#question-and-decision) required at least 90% accuracy, within one percentage point of the best conventional control by the paired interval. A field also had to save at least 20% in storage or query time while giving up at most 5% on the other measure against every qualifying control. [No field passed the cost test](results/decision.csv). Each label had its own patch holding a single reference. The results apply to that arrangement.

## Primary results

The task used eight independent patterns per bank and a noise level of 0.35. The first four readers pool all translations. They identified 17,407 of 17,408 patterns but lost the original position. Their **5.882%** shift score comes from always guessing zero. The other readers preserve position and search for the best alignment.

| Reader | Label | Shift | Both | Retained bytes | Median µs | p95 µs |
|---|---:|---:|---:|---:|---:|---:|
| field_lag | 99.994% | 5.882% | 5.882% | 118,448 | 20.317 | 51.254 |
| plain_lag | 99.994% | 5.882% | 5.882% | 2,864 | 19.909 | 47.749 |
| field_power | 99.994% | 5.882% | 5.882% | 121,328 | 15.358 | 33.019 |
| plain_power | 99.994% | 5.882% | 5.882% | 2,992 | 15.356 | 30.340 |
| field_pos | 100.000% | 100.000% | 100.000% | 236,720 | 45.066 | 138.442 |
| plain_raw | 100.000% | 100.000% | 100.000% | 2,800 | 27.825 | 88.984 |
| field_fft | 100.000% | 100.000% | 100.000% | 242,608 | 21.054 | 50.320 |
| plain_fft | 100.000% | 100.000% | 100.000% | 5,936 | 21.034 | 54.554 |
| signed_fft | 100.000% | 100.000% | 100.000% | 5,936 | 20.635 | 53.404 |

The paired median time ratio for field_fft over plain_fft was 1.002, with a 95% bank interval of 0.996–1.009. The field needed 40.87 times as many bytes. For the uncached field_pos versus plain_raw the time ratio was 1.621 (1.610–1.629) and the storage ratio was 84.54. Every matched field used over 40 times the bytes. Storage alone rules out a win under either predeclared cost condition.

## Read the comparison

There were 128 banks of eight independent motifs and 128 banks of four forward/reverse pairs. Each label had one reference at an unknown start. We tested all 17 legal query starts at four noise levels. Each condition has 17,408 queries. The primary cell used independent motifs and noise 0.35. A shift is the query start minus the reference start. It can range from −16 to +16. A joint hit requires the right label and the exact signed shift. The unit of uncertainty is a bank. The 139,264 query cases share inputs across noise levels. We resampled whole banks to account for this dependence.

| Reader | What stays in memory | Query transforms, forward / inverse |
|---|---|---:|
| field_lag | 8 pooled real patches and 8 inverse norms | 1 / 1 |
| plain_lag | 8 lag vectors and 8 inverse norms | 1 / 1 |
| field_power | Pooled patches and derived normalized power cache | 1 / 0 |
| plain_power | Normalized power alone | 1 / 0 |
| field_pos | 8 complex HME patterns | 9 / 8 |
| plain_raw | 8 real unit templates | 9 / 8 |
| field_fft | Complex patterns and derived conjugate spectra | 1 / 8 |
| plain_fft | Conjugate spectra alone, absolute correlation | 1 / 8 |
| signed_fft | Conjugate spectra alone, signed correlation | 1 / 8 |

Transform counts are length-90 real transforms per single query. A vectorized transform over 8 rows counts as 8 transforms. Lag and power readouts compare 8 × 43 and 8 × 46 bins respectively. Correlation readers use 8 × 46 complex products and search 8 × 33 scores. The uncached complex readout additionally sums 8 × 43 × 43 real entries and normalizes the rows. Timing includes query normalization, scoring and selection. Storage is retained numeric state plus 48 bytes per bank, capped at 266,304. Warm in-memory latency excludes construction, write, load and scratch allocations outside the call. Temporary query buffers and Python overhead are excluded from storage. The header carries dimensions and reader type. Label ordering is implicit. Each field has eight addressable patches. We charge only active patches. There is no claim of recovering labels from one anonymous superposition. The full shared anonymous sum is invariant to permuting label assignments.

When a cache is used, the live query reads only that cache. Removing the unused field from that format gives the exact conventional representation up to sign where absolute scoring removes it. This is why measured times can agree even when byte counts differ by a factor of forty. The raw templates and lag table were also scored without FFT caches. All controls fit below the cap without padding. The study measured a fixed load. Maximum capacity remains untested here.

## Why the outcomes differ

With zero extension and a single reference x, the REC-2B writer gives

    A[i,j] = sum_a x[i-a] x[j-a] / 43
           = sum_k x[k] x[k+(j-i)] / 43.

All entries depend on lag alone. Keeping the first row suffices. The full symmetric autocorrelation cosine counts nonzero lags twice. By Parseval the same cosine can be computed on squared Fourier magnitudes with the corresponding half-spectrum weights. Neither stores absolute position. Translating a motif without clipping, or reversing it, leaves the pooled field unchanged. A fixed query and the same patch are compatible with 17 reference starts. Even with a known query start, the conditional probability of any single reference start is 1/17. The zero-shift guess scores exactly 1/17 on this balanced sweep. A reversed pair has the same pooled state and equal label frequency. The pooled readers identified exactly 50% of the clean reversed pairs. The position-preserving readers identified 100%.

The separate unpooled HME pattern is

    H[i,j] = x[i] x[(-j) mod 43] / ||x||².

Its real row sums are proportional to x. The sum of each motif is odd, so this readout always recovers a direction up to a global sign. A zero-sum input would require another decoder. One template per labeled patch is essential to this rank-one argument. Absolute cross-correlation makes the sign irrelevant. Raw templates also permit signed scoring, which helped at high noise. No method receives the reference origin separately. Signed matching does not have an external cue.

## Checks and interpretation

- Primary label hits were 17,407/17,408 for pooled and lag/power controls. The paired difference from the empirically best conventional identity result was −0.00574 percentage points, 95% bank interval −0.01723 to 0. The position-preserving methods scored 17,408/17,408. All-success empirical bootstrap intervals cannot guarantee a perfect population rate.
- At noise 2 on independent motifs, joint accuracy was 55.06% for absolute correlation and 63.46% for signed correlation. The paired signed gain was 8.40 points with a 95% interval of 8.01 to 8.80. This stress test was specified in advance and is secondary.
- For equal-information comparisons, all 139,264 decisions per arm matched. The independent time-domain replay checked all 1,253,376 predicted label/shift pairs. Zero differed. A separate portable FFT replay checked the writer formulas without importing HME.
- 235,008 timed single-query calls ran on one pinned Linux CPU with one OpenBLAS thread. The host reported an Intel Xeon Platinum 8573C. Compare times within this run. The predeclared timing ratio uses the median of paired bank ratios. It can differ from dividing overall medians. The intervals use paired whole-bank resampling, 10,000 draws. They do not measure cross-host variation.
- This closes the comparison for these layouts, readers, one-dimensional translations and workload. It does not rule out other representations, multichannel data, overlapping motifs, or different tasks. No transformer attention, production workload, write latency or energy measurement is involved.

## Record and replay

We froze the [protocol](HME-Shift-Protocol.md) and [code hashes](LOCK.sha256) privately before generating the banks on 16 December 2026. The [run record](results/run.json) gives the input hashes, environment and draw time. This public release came after evaluation. The frozen protocol retains the original private distribution plan. No banks were excluded and no parameters were retuned. The separate HOLO-1 study and the engine are unchanged.

The SHA-256 of `LOCK.sha256` is `4c4a77a88f228c89d4eb3fbaffc32ac2c9c5d8419959dd1f3d33b60855c32a5b`.

Run the six study tests and direct replay manually from this folder with Python 3.12 and NumPy 2.3.5. The repository workflow checks file hashes. Its root pytest run collects a separate test suite. The optional `threadpoolctl` package records runtime metadata.

```bash
python verify.py
```

This verifies the delivered checksums, runs the deterministic tests, regenerates queries and predictions using direct time-domain dot products and correlations, and rebuilds tables using the stored timings. Exact table hashes are for the pinned software stack. A full independent formula rerun without the upstream source is also possible.

```bash
python study.py --out ../portable --no-timing
python replay.py ../portable
```

For a new source-backed timing run use the unmodified [pinned checkout](https://github.com/donaldtuttle/HME/tree/dc37eac4de61ad6d57fb246d2a3c0f39afa50b22). The evaluator validates the source hashes and isolates the pinned REC-2B shift_sum function. The engine supplies the unpooled encoder. The readers and benchmark are specific to this study. The repository's own terms apply to its materials. The [REC-2B shift writer](../rec2_v1/evaluate.py) is experimental. The separate position-preserving arm uses the [HME encoder](../../hme_engine.py) with a study-specific reader.

```bash
python study.py --source /path/to/HME --out ../new-run
python analyze.py ../new-run
python replay.py ../new-run
```

## Evidence map

- [Protocol](HME-Shift-Protocol.md) and [decisions](results/decision.csv) give the scoring rules and all eight verdicts.
- [Checks](results/checks.json), [time-domain replay](results/direct_replay.json) and [portable replay](results/portable_replay.json) record the numerical comparisons.
- [Accuracy](results/accuracy.csv), [paired differences](results/contrasts.csv) and [per-bank hit counts](results/counts.csv) cover every noise level and both pattern families.
- [Memory](results/storage.csv), [query cost](results/cost.csv) and [paired cost ratios](results/cost_comparisons.csv) cover retained arrays, timings and the cost rule.
- [Decisions](results/decisions.npz) contains `pred[family, bank, noise, reader, query, (label, shift)]` and `truth[family, bank, query, (label, shift)]`. Use the order from [run.json](results/run.json). Truth is shared across noise levels.
- [Timings](results/timing.npz) contains `ns[bank, pass, reader, query]` and `order[bank, pass, position]`.
