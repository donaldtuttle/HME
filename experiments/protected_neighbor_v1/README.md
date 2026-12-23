# Protecting one neighbor during a memory edit

When HME revised one word and protected a similar word, the other ten words could become harder to recall. Three paired studies measured where the errors went, how the cost changed with edit size, and how precisely the writer needed to know the neighbor's key.

| Study | Research question | Final report | Study materials |
|---|---|---|---|
| 07 · Similarity sweep | What does it cost to protect one known neighbor? | [Paper (PDF)](07/HME-Similarity-Sweep-Paper.pdf) | [Protocol](07/HME-Similarity-07-Protocol.md) · [Grid](07/HME-Similarity-07-Grid.csv) · [Replay bundle](07/HME-Similarity-07-Evidence.zip) |
| 08 · Smaller edits | How does the cost change when fewer target bits flip? | [Companion report (PDF)](08/HME-Smaller-Edits-08-Results.pdf) | [Protocol](08/HME-Smaller-Edits-08-Protocol.md) · [Grid](08/HME-Smaller-Edits-08-Grid.csv) · [Replay bundle](08/HME-Smaller-Edits-08-Evidence.zip) |
| 09 · Approximate key | What happens when the writer receives an imperfect estimate of the neighbor key? | [Companion report (PDF)](09/HME-Approximate-Key-09-Results.pdf) | [Protocol](09/HME-Approximate-Key-09-Protocol.md) · [Grid](09/HME-Approximate-Key-09-Grid.csv) · [Replay bundle and assembly instructions](09/evidence/README.md) |

## What the studies found

Each study used 4,096 fresh synthetic banks of twelve 64-bit words. Both editors applied three residual corrections at gain 0.35. The ordinary editor wrote along the target key. The experimental editor changed the write direction to preserve the score at the supplied neighbor key. A recall counted only when all 64 bits matched. A clean cue used the stored key itself. A noisy cue perturbed that key. Cost is the ordinary editor's recall minus the protected editor's recall on the ten other words, in percentage points.

- **07. Protection can move errors elsewhere.** At target–neighbor cosine 0.82, protection recovered the neighbor on all 16,384 noisy probes. The ordinary editor recovered it on none. Across the same 163,840 noisy probes of the other ten words, errors rose from 16 to 2,236. The ordinary editor recovered every clean probe of the other ten across all 35 similarities. Under protection, their clean recall fell to 55.84% at cosine 0.99.
- **08. Changing even one bit can damage clean recall.** The first tested cosine where the adjusted lower bound on noisy cost cleared one point moved from 0.82 for a 32-bit edit to 0.91 for a one-bit edit. At cosine 0.99 the one-bit edit still cost 22.02 points of clean recall on the other ten words.
- **09. A perfect score on the clean neighbor can hide a noisy-cue failure.** At true target–neighbor cosine 0.99, the exact key gave 95.32% noisy neighbor recall. Giving the writer an estimate with cosine 0.99 to the actual neighbor reduced that recall to 64.39%, even though clean neighbor recall stayed at 100%. The noisy cost on the other ten words fell from 50.85 to 38.89 points. Every test cue addressed the actual stored words.

The results concern one immediate revision under a fixed load and cue-noise distribution. Study 09 supplied estimates with controlled angular error. Estimating a key from observed cues remains a separate question. The dense calculation and the audited HME FFT fields agreed on the tested bit decisions. The contribution is the measured trade-off for these workloads. [Methods and research credits](../../docs/RELATED_WORK.md#protected-neighbor-similarity-sweep)

## Replay a study

Extract each replay bundle into its own directory. The archive includes the recorded seed, bank-level evidence, validation records and pinned HME sources. Use Python 3.12 with NumPy and SciPy, matching the environment recorded in the selected bundle. Run the corresponding commands from the extracted directory.

**07 · Similarity sweep**

```bash
python study.py replay --replay 7339ef4eea31c5bbf7fb390b39ea4d96
OPENBLAS_NUM_THREADS=1 python score.py replay
```

Compare `replay/grid.csv` and `replay/validation.json` with the archived files under `complete/`.

**08 · Smaller edits**

```bash
python replay.py --workers 8
```

**09 · Approximate key**

[Assemble and extract the three-part bundle](09/evidence/README.md), then run:

```bash
python replay09.py --workers 8
```

The companion replay scripts verify the frozen source hashes, regenerate the paired banks from the recorded seed, and check the bank-level counts and every grid row.
