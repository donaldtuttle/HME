# Centering reversed the Fourier lead. Erasure coding preserved recall.

**Exploratory development record · 16 December 2026.** The centered HME field stored the sums needed for an unpenalized intercept in 266,304 bytes without a ledger. **It failed the combined target** of 90% exact recall at 172 writes with the same decoder intact and after 1% and 5% fixed cell loss. **Coded packed real passed** at the same byte limit under detectable whole-cell zero erasures with a protected header. The earlier Fourier advantage reversed after centering. We withdraw the interpretation that it showed intrinsic Fourier damage tolerance.

## What survived

Every hit required all 64 signs for a noisy key to be correct. The sweep tested 32–192 writes on 128 development banks. A damaged load must also pass intact and at every smaller tested loss, with that decoder unchanged. The 90% gate uses unrounded pooled recall as a point estimate. Each row below fixes a decoder across the three columns. Entries are the highest passing loads for HME / packed real. A dash means no tested load passed.

| Fixed rule | Intact | 1% loss | 5% loss |
|---|---:|---:|---:|
| Ridge | 172 / 172 | — | — |
| Drop negative eigenvalues¹ | 172 / 172 | — | — |
| Cutoff 0.003 × n | 168 / 168 | — | — |
| Cutoff 0.01 × n | 155 / 155 | 108 / 105 | — |
| Cutoff 0.03 × n | 132 / 132 | 114 / 115 | 58 / 56 |
| Cutoff 0.1 × n | 95 / 95 | 95 / 94 | 74 / 75 |
| Coded packed real, ridge | 172 | 172 | 172 |

The coded control was tested at 172. Its remaining curve follows from byte-exact recovery. The maxima at different loss levels for the uncoded systems use different cutoffs. Neither one-write gap supports a reliable ranking. Paired bootstrap ranges for the difference between the best HME and best packed load were −1 to +2 at 1% and −2 to +1 at 5%. One row, packed at 1% with cutoff 0.01, failed at 102 then passed again at 103–105. [All rows](frontier_study/frontiers.csv) · [Curves](frontier_study/sweep_curves.csv) · [Chart](frontier_study/HME-Recall-Frontier.png) · [172-write intervals](frontier_study/sweep_172.csv)

¹ **The historical zero cutoff is sensitive to solver and library versions.** At 64 writes and 1% loss, packed real recall ranged from about 23% to 24% across two setups. Four solvers gave 22.81–23.35% on the original setup and 23.58–23.94% in a separate replay. The two setups differed in 3,468 of 123,648 bank, load, layout and loss combinations for this decoder.

**A separate cutoff of 10⁻⁹ × n gave 31.49% on both setups** at that load and loss. All four solvers agreed on each setup. The replay reported zero differences across the 123,648 combinations with this cutoff. Against the historical row, the tolerance changed 4,580 whole-word counts on the original setup and 4,562 on the replay setup. Every capacity maximum and every 172-write result stayed unchanged. We retain the historical row and report the tolerance as a separate decoder.

The original run used NumPy 2.3.5 and SciPy 1.17.0. Figures for NumPy 2.5.3 and SciPy 1.18.1 come from an independent review. The linked records contain the original setup’s measurements. [Solver check](publication_gate/solver_check.csv) · [Tolerance sweep](publication_gate/cutoff_summary.csv)

## What changed the interpretation

- **Feature offset.** On 128 earlier banks at 64 writes and 10% random loss, Fourier minus packed went from +10.93 points to −13.78 after centering. The normalized-key mean is 0.453485. Using the Gaussian approximation 0.457833 gave the same direction. Centering also changes the spectrum and cutoff. The contrast does not establish a single causal mechanism. [Paired results](center_check/contrasts.csv)
- **Storage-only correction.** Subtracting the mean outer product per write and adding it back using the count preserves the original intact estimator. With 10% loss, direct / packed / Fourier scored 48.52% / 49.83% / 48.82%. This test used a truncated decoder at 64 writes. It cannot be combined with intact scores at 172 to claim simultaneous success. [Summary](center_check/damage_summary.csv)
- **Correction history.** The initial regularization selection wrongly pooled both methods and picked winners per load. The [corrected script](retune_audit/retune_corrected.py) sums over banks and loads. Both maps chose ρ = 0.01 on 128 separate tuning banks. [Original selection and fix](retune_audit/selection.patch)
- **Intercept.** Without an intercept, sphere centering reduced recall at 171 by 0.294 percentage points on 2,048 previously inspected banks. With an unpenalized intercept, a fixed translation is absorbed by the bias. Raw and centered affine scores agreed within 3.45 × 10⁻¹⁴ across 1,050,624 noisy queries. The affine rule reached 90.186% at 172. [Retuning results](retune_audit/results.csv)
- **Field storage and count.** The 194 feature sums and 64 target sums use 129 of the 399 remaining complex degrees of freedom in mirrored pairs. The field keeps the Hermitian output block, unlike packed ridge. Reusing the remaining 270 pairs alone cannot fit this 846-cell code. Other layouts remain possible. Eight research-format AF1 snapshots restored all 60,416 scores exactly. Four resumed streams matched uninterrupted writes and all 512 single-bit count faults were rejected. The [new reload test](publication_gate/test_af1_reload.py) checks intact files. Damage scoring used numerical projections with a protected count. In a separate simulation that bypassed validation, reading 163 instead of 171 reduced recall from 90.43% to 87.41% when both restoration and penalty used the wrong count. [Count simulation](retune_audit/count_effect.csv)

## What erasure protection buys

The packed payload occupies 15,795 cells of 16 bytes, including padding. A systematic Cauchy code adds 846 cells. Together with a protected 48-byte control this is 266,304 bytes. The low-level decoder accepts known positions. The scored wrapper receives **no external mask**. It reserves a zero cell by a reversible XOR transformation, with detection metadata included in those 48 bytes. It detects zeroed whole cells. Partial overwrite, unmarked nonzero corruption and header loss lie outside the guarantee.

[Actual repairs at 172](frontier_study/coded_summary.csv) reproduced every byte at each fixed loss fraction. Recall held at 90.116% on 128 development banks, with a 95% bank interval of 89.68–90.56%. The 96-bank replay scored 90.219%. The separate 2,048-bank replay scored 317,684 / 352,256 (90.186%, interval 90.074–90.298%). The decoder rejects over-limit patterns. Falling back to surviving payload cells could match zero-filled storage on the same damaged data positions. No fallback was tested.

The 5% fixed test erases 832 cells. Independent 5% loss exceeds the 846-cell limit in 30.227% of snapshots. A binomial calculation gives **4.57846% independent loss per cell for 99.9% complete repair**. This is a model calculation about snapshot recovery, distinct from word accuracy. [Code and assumptions](frontier_study/notes_erasure.md) · [Probability calculation](publication_gate/independent_rate.py)

## Decision before the shift study

Give both approaches optimized transforms, equal boundary conditions and the same information. Measure identity under translation separately from estimating the displacement itself. Set the accuracy target, cost metric and meaningful improvement margin in advance. If the field ties in accuracy and shows no material cost advantage against an equivalent conventional statistic, close this representation comparison as a negative result. Any future binding experiment needs a separate hypothesis and test.

## Scope and replay

The separate pilot on unseen keys from a hidden low-rank map remains unpublished.

The data are synthetic. The field sweep used batch equivalents verified against incremental FFT writes, with shared intact scores where the equations agreed. These results do not establish production recovery or transformer inference performance. All cohorts are development data. The original plans and script comments describe the private pilot stage and are preserved as written. The [HOLO-1 design](https://github.com/donaldtuttle/HME/blob/828d55fcae4037e72e7de2084dbfd12637627b41/experiments/consolidation_plan/README.md) remains separate. Publish its complete protocol, frozen code and tests before generating or evaluating fresh banks.

**Run the 12 study tests manually on Linux with GCC.** The root pytest configuration collects only `tests/`. The repository workflow checks the file hashes, while `bash verify.sh` runs two field reload tests and ten erasure-code and storage tests alongside the numerical checks.

Use a [pinned HME checkout](https://github.com/donaldtuttle/HME/tree/828d55fcae4037e72e7de2084dbfd12637627b41), Python 3.12, NumPy 2.3.5 and GCC on Linux. Run the compact checks from this study folder with `HME_SOURCE` pointing to the checkout root. They use a temporary copy. The complete rerun below recomputes reported outputs and should be run in a working copy. Additional solver comparisons use SciPy 1.17.0.

```bash
export HME_SOURCE="$(cd ../.. && pwd)"
export WL1_DIR="$HME_SOURCE/experiments/revised_write_v1"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash verify.sh
```

<details>
<summary>Recompute the development cohorts in a working copy</summary>

```bash
set -e
python -B damage_dev/damage.py
python -B damage_dev/followup.py
python -B damage_dev/dc_control.py
python -B damage_dev/summarize.py
python -B center_check/centered.py
python -B center_check/intact.py
python -B center_check/check.py
RETUNE_RECORD=retune_audit/trials.npz python -B retune_audit/retune_corrected.py damage_dev center_check
python -B retune_audit/verify.py
python -B retune_audit/diagnostics.py
python -B retune_audit/count_header.py
python -B frontier_study/check_field.py
python -B frontier_study/probe.py
python -B frontier_study/sweep.py
python -B frontier_study/coded.py
python -B frontier_study/frontier_analysis.py
python -B frontier_study/sensitivity.py
python -B publication_gate/test_af1_reload.py
python -B publication_gate/cutoff.py
python -B publication_gate/solver_check.py
python -B publication_gate/independent_rate.py
```

The NPZ arrays retain per-bank counts. The term “fresh” in earlier filenames describes those banks at the time of the original study. Those banks have since been inspected. Check original hashes before regenerating. Numerical reproducibility need not imply byte identity across platforms.
</details>
