# Revised HME matches packed real at 171 memories. A plain list recalls more.

**A 266,304-byte field matched the packed real control at 171 memories. A plain list with FP32 keys and packed signs recalled all 1,008 entries within the same limit.** See the [list comparison](#plain-lists-at-the-same-byte-limit).

**Passed the 171-memory target.** The prototype preserved both the old HME moment and the complementary products in one 129 × 129 complex128 field with the original 48-byte control. No ledger or separate per-bank statistics were retained. The revised field matched the packed real reference. The packed implementation used less memory and ran faster here.

This is an opt-in research extension to the [HME development adapter](https://github.com/donaldtuttle/HME/tree/6bd9f3f8637cd147513417c28ae089ace5be329b). It runs against the original engine and adapter in this checkout, with both source hashes verified. The extension uses private layout details. Legacy snapshots lack the extra products. Their original associations must be written again to obtain the new result.

[Read the two-page report](report.pdf) · [How the write works](DESIGN.md) · [Protocol](PLAN.md) · [Implementation](field.py) · [All load results](evidence/curves.csv)

This study follows the [matched-feature comparison](../matched_features_v1/README.md). It tests whether preserving the missing phase products during each write can recover the capacity of the 194-real-component readout.

## Start with a real snapshot

With NumPy installed, run this from the repository root. The example reads a [266,304-byte field](evidence/bank-102530000.wl1) and fits its decoder before generating any cues or labels.

```bash
python experiments/revised_write_v1/replay.py
```

The first fresh bank at load 171 returns **154 of 171 noisy words** and **171 of 171 clean words**. The benchmark below averages across banks.

## Outcome

A hit requires all 64 signs to match. Capacity is the last prefix before pooled word recall first falls below 90%. Each sweep tested every integer load from 32 through 256, with all items equally weighted. There was no later return to 90% after the first failure.

| Readout | Retained bytes | Noisy capacity, 128 prior banks | Noisy capacity, 256 fresh banks | Clean capacity, both sweeps | Noisy words correct at 171, fresh |
|---|---:|---:|---:|---:|---:|
| Original projection of the field | 266,304 | 86 | 86 | 102 | 6 / 43,776 |
| Revised HME | 266,304 | 171 | 171 | 203 | 39,495 / 43,776 |
| Packed real | 250,656 | 171 | 171 | 203 | 39,495 / 43,776 |

At 171 the revised field and packed control scored 90.36% on the prior banks and 90.22% on the fresh banks. The fresh paired capacity gain over the old projection was 85 memories (95% bootstrap interval 84–85). The fresh noisy capacity interval for the revision was 170–171. The packed and revised curves coincided. All 8,294,400 individual decisions for each historical readout agreed with the corresponding archived HME trial records.

The 95% intervals for the noisy rate at 171 in both sweeps included 90%. A separate, fixed follow-up used 2,048 additional banks at just three loads. These results are reported separately from the full sweeps.

| Load | Exact noisy hits for each implementation | Recall | 95% bank bootstrap interval |
|---:|---:|---:|---:|
| 170 | 316,884 / 348,160 | 91.02% | 90.91–91.13% |
| 171 | 316,266 / 350,208 | 90.31% | 90.19–90.42% |
| 172 | 315,347 / 352,256 | 89.52% | 89.40–89.64% |

Across the two sweeps and the follow-up the methods agreed on 25,933,824 complete-word decisions. SHA-256 digests of predicted sign bits matched bank by bank. Numerical real-valued scores need not be bit-identical. The largest difference against packed scores across the 80 spot checks across eight independent banks was under 1e-12. Every interval resamples whole banks 10,000 times with the same indices for paired comparisons. The independent unit is the bank.

## Plain lists at the same byte limit

**A plain list stored and recalled more associations on this task.** At the same 171-memory load, signed-cosine nearest-neighbor lookup recovered all 350,208 noisy queries across the 2,048 follow-up banks. Revised HME and packed real ridge each recovered [316,266 (90.31%)](evidence/boundary.json). At 256 memories on the 256 fresh banks, each list recovered 65,536 of 65,536 noisy words. The two ridge methods each recovered [1,808 (2.76%)](evidence/curves.csv).

| Plain list format | Bytes per pair | Largest list within 266,304 bytes | Bytes used including count | Complete noisy words recovered at that load |
|---|---:|---:|---:|---:|
| FP64 keys and FP64 signs | 1,024 | 260 | 266,248 | 66,560 / 66,560 |
| FP64 keys and bit-packed signs | 520 | 512 | 266,248 | 131,072 / 131,072 |
| FP32 keys and bit-packed signs | 264 | 1,008 | 266,120 | 258,048 / 258,048 |

Each row counts a 64-component key, a 64-sign value and one eight-byte counter per list. A packed word needs eight bytes because these values contain exactly 64 bits. No stored norms, candidate index or identifier are needed. Each list reached its storage limit with 100% clean and noisy recall. Those limits describe the formats. The experiment did not measure where cosine retrieval would fail given more storage.

**Method.** This retrospective comparison reuses the [existing seeds and cues](PLAN.md) for both full-sweep cohorts at 171 and 256, and all three noisy loads in the separate threshold study. The extended test preserves the 256 original associations in each fresh bank, then appends 752 independent pairs and cues generated with seeds 152530000 through 152530255, using the same distribution. Each list reads its first 260, 512 or 1,008 items. These extended loads were tested only for lists. They are separate from the original field sweep.

The list compares each query with every stored key using signed cosine in FP64 after reading the key at the stated precision. The first row wins an exact tie. It returns the selected stored word. The evaluator scores all 64 signs and records the smallest difference between the target cosine and the best competing cosine. That margin exceeded 0.33 even in the largest lists. Random directions with this small amount of noise are easy to distinguish. The lists keep individual pairs and scan them at query time. The field uses aggregate statistics without individual records. This result measures the cost of that restriction for the tested workload. It makes no claim about attention or language-model performance.

[Source](list_control.py) · [All 39 measurements](evidence/plain_lists.csv) · [Regression tests](../../tests/test_revised_write_lists.py)

From the repository root, the following command prints the comparison CSV without overwriting any tracked files.

```bash
python experiments/revised_write_v1/list_control.py
```

## What changed

The [derivation](DESIGN.md) gives the slot mapping and normal equations. **The complementary write uses direct array indexing.** The original FFT path updates the ordinary moment. The extension computes the extra products and writes them into fixed pairs of cells. The original aligned HME write produces a Hermitian matrix M after reversing the patch columns. The extension accumulates an additional anti-Hermitian term iS in the same physical cells. The ordinary Hermitian projection recovers M. The complementary projection recovers S and hence P and D. Learning from both the phase vector and its conjugate therefore has all necessary training statistics.

The two old collision tests now separate. In the 171-key example, the ordinary projections of the two histories differ by only 3.10e-16 in relative norm, while the revised patches differ by 0.307. The revised field recovers every clean word in both histories. The second example confirms that a complementary Gram change of 4i also survives.

The prototype retained no original engine, record, payload, pattern list or lineage. The exact cap counts numeric state and the raw snapshot, following the prior protocol. Python object overhead takes the field instance to 266,616 bytes in this environment. Temporary FFT, matrix and query arrays, caller data, constants and evidence files are separate. This is not a peak process memory bound. The snapshot has a layout tag and count check. It has no embedded integrity digest.

## Costs and limits

| Median of 20 paired CPU trials | Revised HME | Packed real |
|---|---:|---:|
| Write 171 pairs | 290.61 ms | 56.91 ms |
| Fit once and score 171 noisy queries | 4.60 ms | 2.30 ms |

The packed reference saves 15,648 retained bytes. These timings cover the tested Python paths with single-threaded BLAS, two warmup banks and alternating method order. They include input handling, FFT and layout operations where applicable. They exclude object creation and scoring the predictions. Runtime depends on implementation and hardware. Neither speed nor recall shows a unique FFT advantage here. The field preserves the old uncentered output second moment as well, which packed ridge omits.

The task concerns synthetic paired recall. It does not test a language model, attention outputs or positional interference. All 256 FP64 pairs could also fit as a list in 262,144 bytes. The field uses no such list. The result establishes a representation and decoder equivalence under this setup.

## Reproduce from this checkout

The reference run used Python 3.12.16 and NumPy 2.3.5. The supplied requirements file pins the research environment. The project’s normal tests use the project dependencies. Run from the repository root. The first command verifies the local manifest, works in a temporary copy, rescores the saved decisions, checks the original benchmark and exercises both collision examples. The second runs the regression tests.

```bash
python experiments/revised_write_v1/run.py
python -m unittest discover -s tests -p "test_revised_write*.py"
```

To regenerate all trials from seeds, supply a new output directory. This starts with code and the plan only. It refuses to replace an existing result directory. The default is seven CPU workers. Set the JOBS environment variable to adjust that number.

```bash
python experiments/revised_write_v1/run.py --rerun outputs/revised-write-run
```

The runner sets HME_SOURCE to this repository's root and verifies both [pinned sources](evidence/lock.json). It keeps the archived scripts and evaluation settings unchanged. For direct use of the module, enter the study folder and point HME_SOURCE at the checkout.

```powershell
Set-Location experiments/revised_write_v1
$env:HME_SOURCE = (Resolve-Path ../..).Path
```

Or in bash

```bash
cd experiments/revised_write_v1
export HME_SOURCE="$(cd ../.. && pwd)"
```

Then try one association from that directory.

```python
import numpy as np
from field import RevisedField

rng = np.random.default_rng(42)
k = rng.normal(size=64)
v = 2 * rng.integers(2, size=64) - 1
memory = RevisedField()
memory.write(k, v)
snapshot = memory.to_bytes()
assert len(snapshot) == 266304
restored = RevisedField.from_bytes(snapshot)
assert np.array_equal(restored.predict(k), v)
```

## Evidence

- PLAN.md and evidence/lock.json describe the fixed full-sweep method and source hashes. Both readouts use the same expanded-reference multiplier. Nothing was tuned on these evaluation banks.
- evidence/archive.npz and fresh.npz contain counts, packed exact decisions, predicted sign digests, seeds and storage checks. Count axes are bank, method (revised, packed, original projection), cue (noisy, clean), load (32–256), metric (exact words, correct bits, shifted correct bits). Decision bytes use most-significant bit first and zero padding.
- evidence/summary.csv, curves.csv, comparisons.csv and parity.csv give the full-sweep statistics. CSV rates are fractions.
- evidence/boundary_plan.json, boundary.npz and boundary.json record the separate three-load follow-up. Axes are bank, method (revised, packed), load (170–172), metric or decision bytes.
- evidence/validation.json covers the collision tests, 80 operator checks, invalid writes and a save/restore continuation from write 119 to 256. evidence/reference_check.json covers the archived decisions. evidence/timing.csv and timing.json supply individual trials and medians.
