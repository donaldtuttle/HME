# Holographic Memory Engine (HME)

[![skills.sh](https://skills.sh/b/donaldtuttle/HME)](https://skills.sh/donaldtuttle/hme)
[![Tests](https://github.com/donaldtuttle/HME/actions/workflows/test.yml/badge.svg)](https://github.com/donaldtuttle/HME/actions/workflows/test.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Version 3.1.0](https://img.shields.io/badge/version-3.1.0-2563EB)
![Status: alpha](https://img.shields.io/badge/status-alpha-F59E0B)

HME is a Python research tool for studying a practical memory problem. Suppose the finish on the Atlas project changes to satin steel, while the similar Apollo project stays polished. Can a program update Atlas, leave Apollo alone, and give both answers when someone asks in different words?

## Install the agent skill with skills.sh

From your agent project directory, run:

```sh
npx skills add https://github.com/donaldtuttle/HME/tree/main/skills/hme --skill hme
```

**Proprietary, non-commercial evaluation only.** The [license](LICENSE) travels with the skill. Keep local installs out of published projects. Commercial use, production use and redistribution are outside the evaluation license.

The [portable skill](skills/hme/SKILL.md) contains the HME 3.1.0 Python package. You can use it without another checkout. The skills CLI copies the code. Pip installs it into your Python environment.

Use Python 3.10+ from your agent project. In a POSIX shell, adjust the sample skill path to match the install location. See the [skill setup](skills/hme/SKILL.md) for PowerShell.

```sh
(
  set -e
  python -m venv .venv-hme
  . .venv-hme/bin/activate
  build_dir=$(mktemp -d "$VIRTUAL_ENV/hme-src.XXXXXXXX")
  cp -R "./.agents/skills/hme/." "$build_dir/"
  python -m pip install "$build_dir"
  python -m pip check
  python -m hme_engine --self-test
)
```

The commands run in a subshell. For subsequent work, activate the environment with `. .venv-hme/bin/activate`.

For maintainers, edit the canonical package first, then run `python scripts/sync_skill.py` to refresh the portable copy. The test suite checks the files and the version against the source. Regenerate the payload inventory with `python scripts/update_manifest.py` after staging.

## How it works

The default engine turns a sequence of numbers into a pattern and adds it to a shared grid called the **field**. Many items can contribute to the same region. A separate **ledger** keeps each item's ID, processed values, pattern and position. When you ask for a match, the engine ranks the ledger entries using the clue, the requested position and each entry's agreement with the field. You can erase the field and ask again with exactly the same records. That lets you count which answers the shared pattern helped and which it hurt.

The chatbot experiment used a different path. It stored the relationship between a project and its value in the field. To change Atlas, it made three small corrections in a direction chosen to preserve Apollo's response at its known key. To answer a question, it converted the wording into numbers, read the field and checked whether the result matched one of the allowed values. The comparison store used the same question to find the closest project record, then returned the value in that record. Both ran outside the language model. [Chatbot protocol](experiments/HME-CHAT-PERMISSION-01/PROTOCOL.md) · [Default engine details](#how-hme-chooses-a-match)

[Play Scratch the Plate](https://donaldtuttle.github.io/HME/scratch-the-plate/) · [Listen to the keyboard study](https://donaldtuttle.github.io/HME/keyboard-recall/) · [Try the field in your browser](https://donaldtuttle.github.io/HME/) · [Run HME locally](#quick-start)

## What the experiments tell us

| Question | What happened |
|---|---|
| Can a chatbot recall a correction and keep a similar fact straight? | In 12 scripted conversations, GPT-OSS 20B answered both final questions correctly in **2/12 with HME** and **10/12 with plain records**. Both stores received the same write decisions. [Study and launcher](experiments/HME-CHAT-PERMISSION-01/) |
| Can an edit protect a nearby memory? | At a target–neighbor similarity of 0.82, the protected edit recovered the designated neighbor on **16,384/16,384 noisy probes**. The ordinary three-write edit recovered it on **0**. Errors on ten other memories rose from **16 to 2,236** across 163,840 probes. A conventional matrix matched every audited field decision. [Protected-edit studies](experiments/protected_neighbor_v1/) |
| Does the default grid help identify a keyboard phrase? | On 960 simulated openings, HME chose the correct ending **723** times. Clearing the grid and keeping the same ledger raised that to **791**. Directly comparing the original inputs scored **823**. [Keyboard study](#keyboard-recall-listening-study) |
| Can a field fill in missing measurements? | With half the values hidden in structured synthetic signals, the experimental field reduced error **81.47%** versus copying the closest example. A direct matrix reached the same error using less memory and time. [Reconstruction study](experiments/reconstruction_v1/REPORT.md) |
| How much can a shared field remember? | A revised write raised noisy capacity from **86 to 171** associations at the study's 90% exact-recall threshold. A packed matrix also reached **171**. Under the same byte ceiling a list stored **1,008** pairs and recovered every noisy test word. The task used distinct random keys with modest noise. [Capacity and storage comparison](#recall-without-a-list-of-records) |

**Where did the chatbot lose the correction?** After the last message, both stores returned the correct target and neighbor with the original project keys in all 12 cases. When asked the rephrased target question, HME returned the correct value twice. In the other ten cases its output matched no allowed value. Plain records returned the corrected value 11 times. HME needed all 64 output bits to identify a value. This pilot leaves open how much of the gap came from that exact-match rule and how much came from the way the question addressed the field. [Case scores](experiments/HME-CHAT-PERMISSION-01/published-results/case-scores.csv) · [Run report](experiments/HME-CHAT-PERMISSION-01/published-results/report.md)

## What is distinctive about HME?

Distributed memory, storing associations in a matrix, and adjusting a prediction by its error all have long research histories. Plate's holographic memory uses circular convolution to bind items. HME places transformed patterns on a grid. Its corrective writes use the Widrow–Hoff rule. Delta3R's work on streaming 3D reconstruction inspired the edit experiments, and AlphaEdit provides a precedent for choosing edit directions that preserve selected knowledge. [Research credits and primary papers](docs/RELATED_WORK.md)

HME's contribution is a working implementation and a set of measurements that let you follow the consequences of a memory edit. For example, an update can preserve the exact project you meant to protect while making ten unrelated items harder to recover. An edited value can also remain accessible by its original key while an ordinary question fails to find it. Those are different failures with different fixes.

For an application that must remember a named project's current specification, the local chatbot pilot favors plain records. For investigating how shared storage changes recall, HME lets you change one part at a time and inspect the effect. The published comparisons do not establish an overall ranking against production AI memory systems or a general advantage from the Fourier field. [Evidence by implementation](docs/EVIDENCE.md) · [December research update](docs/DECEMBER_2026.md)

## Quick start

You need Git and Python 3.10 or newer. The core uses NumPy. Choose the commands for your system
and start in the directory where you want the `HME` folder.

### Windows PowerShell

Check that `py -3 --version` reports Python 3.10 or newer. If you use `python` instead of the
`py` launcher, check `python --version` and use `python -m venv .venv` on the third line.

```powershell
git clone https://github.com/donaldtuttle/HME.git
Set-Location HME
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m hme_engine --self-test
```

Running the environment's Python directly avoids activation scripts and changes to your
PowerShell execution policy. For the example below, start Python with `.\.venv\Scripts\python.exe`.

### Linux, macOS or WSL

```bash
git clone https://github.com/donaldtuttle/HME.git
cd HME
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
hme --self-test
```

Start Python with `python` in the activated environment. On either platform, the self-test should
report `"status": "PASS"`. That checks basic operation. [Full regression checks](#running-the-tests)
have additional requirements.

### Which reading comes back?

Paste this block into Python. Both readings go to the same location, so position gives neither
an advantage. One reading peaks late and the other peaks early. Each query changes the values a little.

```python
from hme_engine import HMEEngine

memory = HMEEngine(memory_size=64, encoding_resolution=16)
position = (20, 22)
late = memory.encode_memory([0.1, 0.4, 0.9, 0.2], position, tag="late")
early = memory.encode_memory([0.2, 0.9, 0.4, 0.1], position, tag="early")
labels = {late.artifact_id: "late", early.artifact_id: "early"}

def compare(cue):
    hits = memory.retrieve_memory(position, query=cue, top_k=2).hits
    print(" > ".join(f"{labels[h.artifact_id]} ({h.final_score:.4f})" for h in hits))

compare([0.12, 0.39, 0.88, 0.21])
compare([0.21, 0.88, 0.39, 0.12])
```

The best match appears first. Changing the clue reverses the order.

```text
late (0.9542) > early (0.8985)
early (0.9542) > late (0.8985)
```

Now clear just the grid in this example and repeat the first query in the same session.

```python
memory.hme.clear(keep_records=True)
compare([0.12, 0.39, 0.88, 0.21])
```

You should see `late (0.7661) > early (0.7104)`. Both scores fell, yet the same reading won.
To judge whether the grid helps, check how often it changes a wrong answer to a right one,
and how often it does the reverse.

Type `exit()` to return to your shell before running the commands below.

## Optional three-write key/value memory

Use `CorrectiveAssociations` when you want to edit the value attached to a numeric key. Each call to `write` reads the current prediction and applies three corrections to HME's consolidated FFT field, each at gain 0.35. It needs no validation cues. The existing `HMEEngine` example above continues to use ledger-ranked retrieval.

```python
from hme_associations import CorrectiveAssociations

memory = CorrectiveAssociations(width=2)
memory.write([1, 0], [1, -1])
memory.write([1, 0], [-1, -1])  # revise the same key
scores = memory.predict([1, 0])
assert (scores < 0).all()
assert memory.write_count == 6  # two edits, three physical writes each
```

Keys and values are equal-length real vectors. Keys are normalized internally and must be nonzero. An empty memory predicts zeros. `predict` returns continuous scores; for sign-word recall, decode scores ≥ 0 as +1. Edits to similar keys can change each other's predictions. The three-write rule was evaluated on immediate recall of synthetic 64-bit associations. Use `save(path)` and `CorrectiveAssociations.load(path)` to continue editing. Loading an existing native checkpoint assumes it was written with the same equal-width key/value layout, with Hann windowing and decay disabled.

The three corrections use the Widrow–Hoff delta rule. Yang Liu, Zhenwei Wang, and the Delta3R team’s work on updating memory during streaming 3D reconstruction prompted this experiment. In a separate HME sweep, an experimental edit protected one known neighbor by changing the direction of each correction. At cosine similarity 0.82, the neighbor still had 100% exact recall on noisy queries, while the other ten words lost 1.35 percentage points of recall relative to the three-write rule above. [Final paper, two companion reports, and replay bundles](experiments/protected_neighbor_v1/README.md) · [Research credits](docs/RELATED_WORK.md#protected-neighbor-similarity-sweep)

## Keyboard recall listening study

[Listen to the guided MP3](demos/keyboard-recall/guided.mp3) or [open the listening page](https://donaldtuttle.github.io/HME/keyboard-recall/).
Only the opening notes, including timing, duration and touch, went into the search.
The experiment held back the final note for scoring and playback.

After eight varied practice takes per phrase, each method chose one stored take for each new opening.
The comparison method, **signed cosine**, looks for the most similar pattern of values
while ignoring differences in overall scale.

| Method | Correct endings out of 960 |
|---|---:|
| HME with the grid intact | 723 |
| HME with the grid cleared and the same records | 791 |
| Nearest neighbor using signed cosine on the original inputs | 823 |

Across the same cues, the grid corrected 20 mistakes and caused 88, a net loss of 68 correct answers.
Clearing the grid improved accuracy by **7.08 percentage points**. The exploratory 95% interval
was +3.96 to +10.31 points across 24 simulated sessions. The comparison with nearest neighbor
also changes how the inputs are processed and scored. Only the two HME rows isolate the grid.

All five practice conditions reused the same 960 cues. The 4,800 rows include a grid-cleared
comparison only for balanced, varied practice. The [December review](docs/DECEMBER_2026.md)
shows how to count the wins and losses from the [original trials](evidence/keyboard_recall_v1/trials.csv).

Run `python examples/keyboard_recall.py` in the activated environment or
`.\.venv\Scripts\python.exe .\examples\keyboard_recall.py` in PowerShell to print the predictions
for both examples in the recording. Use the MP3 for audio.

[Study and reproduction steps](experiments/keyboard_recall_v1/) · [Example](examples/keyboard_recall.py) · [Evidence](evidence/keyboard_recall_v1/) · [Tests](tests/test_keyboard_recall.py)

## How HME chooses a match

HME resizes each sequence to a common length, optionally tapers the ends and normalizes it.
It uses a fast Fourier transform (FFT) to build a two-dimensional pattern.
It adds that pattern to one area of a grid of complex numbers called the **field**.
Patterns can overlap. A separate list called the **ledger** keeps the item IDs, processed values, patterns, positions,
hashes and metadata for a limited number of records.

The default search checks every retained record. Three questions determine each record's base score.

| Question | Weight |
|---|---:|
| How closely do the stored values match the clue? | 42% |
| How close is the record to the requested position? | 38% |
| How closely does its stored pattern match the grid at its location? | 20% |

The last score stays fixed while the record and the grid stay fixed. Only the first score
responds to a change in the query values. The optional importance settings can reorder
eligible records or reject a match. They are off by default.

- **Scores.** `relevance_score` reports the chosen record's base score. A `MATCH` only means
  a record passed the threshold, which defaults to zero. Even an unrelated clue can return
  a high score. Treat scores as rankings, never as probabilities.
- **Text.** HME uses SHA-256 to turn exact strings into repeatable vectors. Similar wording can map to very
  different numbers. For meaning-based search, supply and evaluate external text embeddings.
- **Identity.** Exact IDs require the ledger. Removing old records can leave their patterns
  in the field. The insertion history can outlive those records and has no tamper protection.
- **Recovery.** The default `decoded_vector` is a weighted average of saved vectors. The `decoded_surface`
  comes from an inverse FFT of a field window. The standard NPZ export omits data needed
  for a complete restart. HME offers no production database guarantees.

See [architecture](docs/ARCHITECTURE.md) for the formulas and [known limitations](docs/KNOWN_LIMITATIONS.md)
for details on storage, scoring and reproducibility.

## Evidence and limitations

These studies use synthetic data. Results can change with the number of items, the kind of
signal or the location of a record. The [evidence index](docs/EVIDENCE.md) identifies the
version of HME used in each study. The December 16 experiments below are opt-in research
implementations, not changes to HME 3.1.0 or its default field-plus-ledger retrieval.

### Recall without a list of records

Can a field remember which value goes with a clue after the individual records have been
discarded? The December 16 studies wrote every pair of a random 64-number key and an independent
64-bit value, then attempted to recover all 64 bits from a clean or noisy key. Any wrong
bit made the whole answer wrong. The experimental readers use ridge regression (a fitted
linear readout with a penalty to stabilize its weights), not the default search described above.
The reported capacities refer to the largest continuous range of tested loads meeting a
90% pooled exact-word recall threshold. They are not production memory limits.

**What happens when the comparison uses similar feature counts?**
The [matched-feature study](experiments/matched_features_v1/README.md) tuned each configuration
on 32 banks of pairs, then evaluated on 128 disjoint banks.

| Experimental representation | Retained bytes | Noisy capacity (95% bank interval) |
|---|---:|---:|
| Original HME phase readout, 97 complex features | 266,304 | 86 (86–87) |
| 97 real product features | 87,696 | 93 (93–93) |
| 201 real product features | 265,328 | 189 (189–190) |
| Same 97 phases as 194 real components, real readout | 250,656 | 171 (170–172) |
| 194 real product features, same real readout | 250,656 | 183 (182–183) |

Reducing the real comparison from 201 to 97 feature entries narrowed its lead from 103
memories to 7. This also changed the features and their tuned penalty, so feature count
alone is not established as the cause. At the same 194 real columns, decoder and byte
budget, the product map led the phase components by 12 memories (paired interval 11–13).
These are properties of the tested feature maps, not evidence for or against all FFT methods.

**Can the field retain the information missing from its original write?**
The [revised-write study](experiments/revised_write_v1/README.md) added complementary products
to previously unused degrees of freedom in the same 129 × 129 complex128 patch (266,304 bytes including its
48-byte control). It kept the original moment readable and retained no list of individual
records. The complementary write uses direct cell indexing, not an additional FFT operation.
Old snapshots do not contain these products; obtaining the new result requires replaying
the original associations through the opt-in writer.

| Readout | Retained bytes | Noisy capacity | Clean capacity |
|---|---:|---:|---:|
| Original projection of the field | 266,304 | 86 | 102 |
| Revised HME field | 266,304 | 171 | 203 |
| Packed real ridge | 250,656 | 171 | 203 |

The two full sweeps (128 prior and 256 fresh banks) found the same capacities. On 2,048
additional banks, revised HME and packed real recovered exactly 316,266 of 350,208 noisy
words at 171 memories (**90.31%**, 95% bank interval 90.19–90.42%) and 89.52% at 172
(89.40–89.64%). They matched all 25,933,824 complete-word decisions across the sweeps
and follow-up. This is decision parity under these encodings and solvers, not proof of
identical floating-point scores or an FFT advantage.

Packed real used 15,648 fewer retained bytes. In the study's paired CPU benchmark,
writing 171 pairs took a median 290.61 ms for revised HME versus 56.91 ms for packed
real; fitting once and scoring 171 noisy cues took 4.60 ms versus 2.30 ms.
The retained-byte counts exclude temporary arrays and Python overhead; the field also
preserves an older output moment that packed ridge does not store. See the
[derivation](experiments/revised_write_v1/DESIGN.md) and [two-page report](experiments/revised_write_v1/report.pdf).

Try the published snapshot from the repository root with NumPy installed:

```bash
python experiments/revised_write_v1/replay.py
```

The first fresh bank at 171 memories returns 154/171 noisy words and 171/171 clean
words. That single example is not the average capacity result.

**What if we simply keep every key and value?**
The [equal-byte list comparison](experiments/revised_write_v1/README.md#plain-lists-at-the-same-byte-limit)
used the same 266,304-byte ceiling. Each list scans stored keys using signed cosine
and returns the selected word. The key contains 64 numbers and the value needs only
eight bytes when its 64 signs are packed into bits.

| Plain list format | Retained bytes including count | Entries at byte limit | Exact noisy words recovered |
|---|---:|---:|---:|
| FP64 keys and FP64 values | 266,248 | 260 | 66,560/66,560 |
| FP64 keys and packed signs | 266,248 | 512 | 131,072/131,072 |
| FP32 keys and packed signs | 266,120 | 1,008 | 258,048/258,048 |

All three lists recovered 100% of noisy and clean words at their respective storage
limits across 256 extended banks. At the common 171-memory load on the 2,048 follow-up
banks, the list recovered 350,208/350,208 noisy queries. Revised HME and packed ridge
each recovered 316,266/350,208. The list's smallest noisy cosine margin at 1,008
exceeded 0.33. The largest list stopped because it ran out of bytes, not because
retrieval failed. The field was not evaluated at those extended loads.
The list retains individual associations; the field and ridge comparison aggregate
them. The random keys and small amount of noise make this a favorable list task.
This is a retrospective control plus an extension with new generated pairs, not a
proof of universal list superiority or a list-versus-field latency comparison.

### Recall after damage

The [exploratory damage study](experiments/damage_recall_v1/README.md) tested a
centered field with an unpenalized intercept (a bias term that restores the effect of
the feature mean) and matching real statistics. The earlier apparent Fourier advantage
under random cell loss reversed after centering: at 64 writes and 10% loss, Fourier
minus packed recall moved from +10.93 to −13.78 percentage points. Centering changes
more than one numerical property, so this does not isolate a single cause. The study
withdraws the claim of intrinsic Fourier damage tolerance.

The target was at least 90% exact 64-bit recall at 172 writes, both intact and
after 1% and 5% fixed cell loss, using one unchanged decoder. On 128 development
banks, uncoded centered HME and uncoded packed real with ridge each reached 172
intact, but failed the joint target with damage. Some cutoff rules handled modest
damage at lower loads; they did not pass the combined 172-write target. The centered
field fit an intercept and count inside the same 266,304 bytes without a ledger.

Within the same byte cap, the packed real control used 846 additional 16-byte
erasure-code cells to repair detectable zeroed whole cells. It passed the combined
target: 90.116% recall (95% bank interval 89.68–90.56%) at 172 on development banks
with byte-exact repairs for the tested fixed losses. A separate 2,048-bank replay
scored 90.186% (90.074–90.298%). The code assumes a protected header and detectable
whole-cell erasures; it does not guarantee repair of partial writes, arbitrary nonzero
corruption or header loss. Fixed 5% loss erased 832 cells; independent 5% loss
exceeds the 846-cell budget in about 30.23% of snapshots. Under the study's
independent-loss model, 4.57846% per cell gives 99.9% probability of complete repair,
not 99.9% word accuracy.

This is development evidence, not a formal HOLO-1 evaluation. The historical
zero-eigenvalue cutoff was sensitive to solver versions; a separate tolerance check
changed some scores but left capacity maxima and every 172-write result unchanged.
The [study](experiments/damage_recall_v1/README.md) preserves both rules, the tuning
correction, source-backed reload checks, and manual Linux/GCC replay instructions.

### Recognizing a pattern and finding its shift

The [FFT shift study](experiments/shift_structure_v1/README.md) asked two separate
questions: can a reader identify a pattern when it moves, and can it recover the
exact signed displacement? Each of eight labels had its own patch with one reference;
there was no anonymous shared superposition to decode. The primary condition used
128 banks of independent motifs, 17 legal query starts and noise 0.35.

| Position-preserving reader | Correct label and shift | Retained bytes | Median query time |
|---|---:|---:|---:|
| Cached HME field | 17,408/17,408 | 242,608 | 21.05 µs |
| Conventional absolute FFT matcher | 17,408/17,408 | 5,936 | 21.03 µs |

The field used **40.87×** the retained bytes at similar speed. The paired time ratio
was 1.002 (95% bank interval 0.996–1.009). Both cached readers score using the spectra;
the HME cache makes its larger retained field unnecessary for these queries.
The pooled REC-2B writer identified 17,407/17,408 patterns but erased the reference
origin: its 5.882% joint/shift score came from always predicting zero, not from
recovering displacement. Pooling also made reversal indistinguishable in the paired
pattern control.

No field met the privately frozen practical cost rule: at least 90% accuracy and
a paired 95% lower bound on accuracy difference of at least −1 percentage point
versus the best conventional control, plus at least 20% fewer bytes or lower query
time with at most a 5% increase in the other measure against every qualifying control.
The time gates use the upper endpoint of the paired latency-ratio interval. The protocol and code were frozen
privately before drawing banks and published after evaluation. Perfect accuracy on
these finite queries does not guarantee perfect population recall. Times are warm
single-query CPU timings and do not include writes, loading or construction. Retained
bytes exclude transient buffers and object overhead.

The comparison is closed for these layouts and tasks. Larger loads, multidimensional
or overlapping patterns and a separately specified binding hypothesis remain different
questions. None of these December 16 studies measures transformer attention, KV-cache
performance, language-model memory, or production recovery. They leave the released
engine unchanged.

### Reconstruction and placement

**Can the grid fill in missing values?** [HME-REC-1](experiments/reconstruction_v1/REPORT.md)
hid half the values in new signals with a known structure. The experimental grid reader
reduced error by 81.47% versus copying the closest signal and 66.41% versus blending several.
The paired 95% intervals were 80.27% to 82.56% and 64.34% to 68.38%, respectively.
A simpler method stored the relationships between values directly in a matrix. Both scored
0.031211 in normalized squared error (lower is better). The matrix was faster and smaller.

**Does the calculation still work in separate areas of the grid?**
[HME-REC-2](experiments/rec2_v1/REPORT.md) gave each method the correct area to read.
Separate grid patches and direct matrices both scored 0.145563. An experimental way of
shifting writes also reproduced the expected pattern of similarity at different offsets
(biased autocorrelation). Choosing the area without help remains an open question.

Both studies followed published plans and left the released engine unchanged. Neither
establishes a reconstruction advantage specific to the FFT.

**Does grouping similar items help?** [HME-MO-1](experiments/meaningful_overlap_v1/RECOVERY_REPORT.md)
excluded the target and counted related items in the first five results. Related items filled
25.055% of those slots with similar records placed together and 25.104% with random placement.
Replaying 12 previously used datasets reproduced this development result. A separate
confirmation study remains pending.

## Raw-input retrieval check

How often did the correct record rank first? The [HME-NN-3](experiments/raw_vector_baseline_v1/REPORT.md)
protocol and evaluation code were public before testing. Each of 30 fixed random seeds produced
128 records of 16 Gaussian values each at one location. All 120 planned combinations of seed
and noise level ran. Higher σ means more noise.

| Method | σ = 0.5 | σ = 1.0 |
|---|---:|---:|
| Direct signed cosine on the original values | 99.43% | 74.11% |
| Default HME | 92.14% | 42.21% |
| HME with the Hann window off | 99.01% | 65.65% |
| Experimental signed HME with the window off | 99.32% | 73.93% |

Two settings matter. The **Hann window** reduces the weight of values near the ends of a stored
sequence. Default HME applies it only when writing. **Signed cosine** distinguishes a pattern from
its opposite. Default HME takes the absolute value, so reversing the sign or global phase can
give the same match.

With the window off and signed scoring, HME trailed direct search by 0.18 percentage points
at σ = 1.0 (95% interval −0.57 to +0.21). The study could not show that the
methods were equivalent or that the experimental method was better.
For this task, use direct signed cosine with the same record history as the reference.

<details>
<summary>How to turn off the window and interpret the controls</summary>

```python
from hme_engine import HMEConfig, HMEEngine

memory = HMEEngine(hme_config=HMEConfig(use_hann_window=False))
```

This changes preprocessing only. Signed HME scoring remains experimental. At high noise,
disabling the window closed 73.5% of the observed gap to raw cosine. This describes the size
of the change without assigning a cause. Tapering queries too reduced accuracy to 28.78%.
With the window off and the field erased, all rankings matched absolute cosine.

You can switch the window off for your own runs. Changing the released default would require
a versioned migration to preserve compatibility.
See the [review response](docs/REVIEW_2026_09_25.md) and [evaluation plan](docs/EVALUATION_PLAN.md).

</details>

<details>
<summary>Earlier retrieval studies, uncertainty and cost</summary>

All three studies used plans published before testing. Each method kept the same record
history. Direct search used the same processed values as HME. All runs finished as planned
within the 4 MiB storage limit. Each main comparison used 128 records of 16 numbers each,
the usual query settings and high noise (σ = 1). The layouts vary, so compare methods
within each study. Differences below are percentage points, with paired 95% intervals
across random seeds unless marked otherwise.

- **[HME-NN-1](experiments/nn_baseline_v1/REPORT.md) · Does the grid help?**
  At one location across 10 seeds, HME scored 47.73% and signed cosine scored 57.27%.
  The difference was −9.53 points (−10.70 to −8.28). Clearing the field reproduced
  absolute-cosine rankings. Adding the field back gained 0.70 points (−1.02 to +2.34).
  That range includes a possible loss.
- **[HME-NN-2A](experiments/sign_ablation_v1/REPORT.md) · Does the sign matter?**
  Across 30 new seeds, changing only the sign rule raised HME from 44.01% to 53.80%,
  a gain of 9.79 points (+8.85 to +10.73). Signed cosine scored 52.97%.
  Signed HME's lead of 0.83 points had a 90% interval of +0.08 to +1.56.
  The lower end ruled out a loss greater than one point under the study's rule
  (noninferiority). The upper end exceeded +1, so the study could not show the two
  methods were within one point of each other. The 95% interval (−0.05 to +1.69)
  also leaves open which method is better. In a secondary test that applied the same window
  to queries and records, direct search led by 1.33 points (+0.70 to +2.01).
- **[HME-NN-2B](experiments/field_retrieval_v1/REPORT.md) · Can the clue guide the grid search?**
  A [new reader](docs/FIELD_RETRIEVAL_DESIGN.md) used the clue to score each candidate's
  patch. With 50% overlap between adjacent patches, signed cosine scored 52.03%, adding
  the reader scored 50.29%, and the reader with only a position-to-ID map scored 24.04%.
  The difference versus direct search was −1.74 points (−2.42 to −1.09). Thirty seeds covered five layouts,
  four noise levels, two ways of processing inputs and a separate sign-reversal test.
  Checks for isolated patches, shared positions, sign and caching all passed.

NN-1 and NN-2B both required the entire interval to exceed a two-point gain. Neither
cleared that bar. Under the study plan, the NN-2B result did not justify automatically starting an encoder redesign.

| Study | HME storage compared with direct search | Median paired query time relative to direct search |
|---|---:|---:|
| NN-1, default | 4.48× | 68.9× |
| NN-2A, signed | 834,232 vs 186,230 bytes | 70.4× |
| NN-2B, combined | 9.34× with cache | 4.21× with cache, 29.35× without |

These figures describe the test machine and the data retained by each method. In the
first two studies HME also built decoded outputs. NN-2B timed only rankings and scores
for every method. The reports include raw observations and reproduction commands.

</details>

## Browser demos and conversation studies

- **[Scratch the Plate](https://donaldtuttle.github.io/HME/scratch-the-plate/)** lets you erase
  parts of nine synth waves and hear what the remaining cells can reconstruct. Compare
  scattered damage with a deep scratch, then overlap the tiles. HME wrote the fields.
  A [custom browser reader](demos/scratch-the-plate/) knows the tile positions and missing
  cells and works without the ledger.
- **[HME Plate](https://donaldtuttle.github.io/HME/)** runs the memory calculations in your browser.
  Store a pattern, add noise and try removing the grid or the records. The [browser code](demos/hme-plate/README.md)
  matched Python on [26 numeric cases](demos/hme-plate/verification.md) and passed automated
  interaction tests. Desktop and mobile rendering still need visual checks. This demo runs
  without a chatbot. Its own probe is separate from the studies and omits consolidation and SAL-1.
- **[Decision Revision Bench](demos/decision-revision/README.md)** asks whether to keep, revise
  or defer a decision after a fact changes, while leaving a second project alone.
  [HME-CM-REV-1](experiments/decision_revision_v1/README.md) has 32 illustrative histories,
  a rule-based solver and scoring that checks supporting evidence. Word matching stands in for
  semantic search. The hybrid remains a placeholder (`MECHANISM_NOT_TESTED`). No model calls
  or registered results exist for this design. [Try the walkthrough](experiments/decision_revision_v1/USER_GUIDE.md).
- **[HME-CM-1](experiments/conversation_memory_v1/PROTOCOL.md)** is a separate synthetic
  conversation study covering corrections, missing facts, project boundaries and resuming work.
  It compares a summary plus the last four messages, search using full or shortened numeric
  representations of each message, and the same shortened search with the HME grid reader.
  The [local Ollama instructions](experiments/conversation_memory_v1/RUN_LOCAL.md) require
  registering the model and runtime versions before evaluation. No real-model or held-out
  results are available. This study runs independently of LongMemEval.

## Optional experiments

<details>
<summary>How a changing field can affect later writes</summary>

Version 3.1 restores the optional runtime. `FieldRuntime` advances the field one step
at a time. `AgentRuntime` adds symbols and explicit adapters. The runtime can use the field
state before each write to assign importance, called **salience**. A caller can also supply it.

```python
from hme_engine import SalienceConfig
from hme_runtime import AgentRuntime

runtime = AgentRuntime(
    salience_config=SalienceConfig(influence_write_gain=True), seed=7,
)
tick = runtime.step_symbol("sensor-update", position=(20, 22))
print(tick.meta.write_salience)
print(tick.meta.event_triggered)
```

Run `python examples/runtime_demo.py` with NumPy. The [runtime guide](docs/RUNTIME.md)
covers phase changes, events, history and measurements. `hme_dynamics.FieldDynamics` models
diffusion, damping and periodic input, and can turn a field into a memory signature.
Install `.[dynamics]` for text rendering or `.[visualization]` for plots and GIFs.

</details>

<details>
<summary>What remains after removing the records</summary>

The experimental [consolidation adapter](docs/CONSOLIDATION.md) can discard its own records,
cached vectors and patterns, and history. It releases the full grid and keeps the active patch
for later writes. Fixed-size weight information lets it save and restore this state and
reconstruct numeric values. Reconstruction requires the Hann window to be off, the adapter's
default. The initial checks verify those operations. The [revised-write and damage studies](#recall-without-a-list-of-records)
use separate experimental layouts and readers; their results do not change this adapter's
contract or establish semantic recall or general damage tolerance.

The [study plan](experiments/consolidation_plan/README.md) separates
[SAL-1](experiments/salience_v1/README.md) (importance weighting), HOLO-1 (damage),
REC-3 (quality for a given storage size) and CONT-1 (retaining consequences over time).
[Weighting a record](experiments/consolidation_plan/README.md#sal-1-weighting-is-not-automatically-correction)
alone cannot establish that a system handles corrections.

</details>

HME adds FFT patterns at different positions. Holographic Reduced Representations (HRR)
use circular convolution to bind items and a corresponding operation to retrieve them.
HME lacks that pair of operations. See [related work](docs/RELATED_WORK.md) for how these
approaches fit into research on vector symbolic architectures.

## Running the tests

Use Linux or Windows Subsystem for Linux (WSL) for the full suite. One
[study evaluator](experiments/meaningful_overlap_v1/evaluate.py#L14) imports the Unix-only
[`resource` module](https://docs.python.org/3/library/resource.html) during test collection.
The quick start is written for native Windows as well as Unix-like systems; native
Windows execution was not verified for this documentation revision. In WSL, clone the
repository inside Linux and create a fresh Linux environment using the Linux quick start.

From the repository root with that environment active, run the integrity checks and current tests.

```bash
sha256sum --check MANIFEST.sha256
sha256sum --check SOURCE_PINS.sha256
sha256sum --check archive/v2.2.sha256
cmp LICENSE skills/hme/LICENSE.txt
python -m pip install -e ".[test,legacy-test,visualization]"
hme --self-test
python -m pytest -q
```

The [GitHub workflow](.github/workflows/test.yml) also runs the runtime demo, an independent
retrieval audit, and the archived tests and bridge with Pillow 12.3.0. At
[`6bd9f3f`](https://github.com/donaldtuttle/HME/actions/runs/49580042852), **465 current tests
and 11 archived tests** passed on each of Python 3.10, 3.12 and 3.13.
After the December 16 merges, the [main workflow at `a4cccb6`](https://github.com/donaldtuttle/HME/actions/runs/49906364904)
also passed on all three Python versions. The earlier counts describe the pinned run, not
the current test count. The root suite does not collect every study's manual tests; use the
linked study instructions for independent replay, especially the damage and shift studies.
[See the latest main checks](https://github.com/donaldtuttle/HME/actions/workflows/test.yml?query=branch%3Amain).

<details>
<summary>Reproduce the release measurements and check older results</summary>

Run the small audit first. The final command reruns both suites and collects a fresh release
report. Use Pillow 12.3.0 for the archived image checks. The engine files must match the checked-out
commit and their [source pins](docs/REPRODUCIBILITY.md).

```bash
python tests/hme_independent_audit.py --engine ./hme_engine.py --output outputs/hme_audit.json
python -m pip install "Pillow==12.3.0"
python scripts/collect_current_evidence.py --output outputs/current_release_v3_1.json
```

The [3.1 release run](evidence/current_release_v3_1.json) at `935b0d0` used five fixed seeds
and 128 random Gaussian records per seed at one position. The correct record ranked first
640/640 times at each noise level of 0, 0.05, 0.10 and 0.25, then 596/640 (93.1%) at 0.50
and 282/640 (44.1%) at 1.00. Twenty runtime runs recorded importance, write strength, events,
state hashes and exact queries. Write strength reached its ceiling under this input.
This confirms the feature ran. Selective prioritization and a retrieval benefit remain unproven.

The pinned run passed 94 current and 11 archived tests. Later stages passed 109, 117, 128
and 138 current tests respectively after NN-2A, NN-2B, conversation development and NN-3.
On September 27, 2026, `8bda7aa` passed 233 current and 11 archived tests.

The [3.0 extraction](evidence/standalone_validation.json) preserved numerical encoding
and ranking from [v2.2](archive/README.md). The [new schema](docs/MIGRATION_V3.md) changed
field names and item IDs. The package and optional runtime are 3.1.0. The unchanged storage
module still identifies itself as `hme-3.0.0`. The [evidence index](docs/EVIDENCE.md) links
each report to its source, including the [3.0 audit](evidence/hme_audit_v3.json) and
[3.1 runtime checks](evidence/runtime_restoration_validation.json).

</details>

## Rights and maintenance

HME is source-available proprietary software. The [license](LICENSE) permits local installation
and use of unmodified copies for non-commercial evaluation, testing and reproduction of published
results. Other rights are reserved.

The owner maintains this repository. Use [GitHub Issues](https://github.com/donaldtuttle/HME/issues)
for defects and reproduction reports. See [contributing](CONTRIBUTING.md) and the
[portable HME agent instructions](skills/hme/SKILL.md).
