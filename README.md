# Holographic Memory Engine (HME)

[![Tests](https://github.com/donaldtuttle/HME/actions/workflows/test.yml/badge.svg)](https://github.com/donaldtuttle/HME/actions/workflows/test.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Version 3.1.0](https://img.shields.io/badge/version-3.1.0-2563EB)
![Status: alpha](https://img.shields.io/badge/status-alpha-F59E0B)

Two keyboard phrases start with C, E and D. One ends on a high G and the other on a low A.
Can the timing of those first three notes help a program recall the right ending?

HME is an experimental Python library for studying how memory works with imperfect clues.
It stores numeric data, such as the timing of a performance, as a pattern on a shared grid.
It also keeps a separate record of each item. Clear the grid, keep the records and ask the
same question again. You can then measure what the shared patterns contributed.

[Listen to the keyboard study](https://donaldtuttle.github.io/HME/keyboard-recall/) · [Try HME Plate in your browser](https://donaldtuttle.github.io/HME/) · [Run it locally](#quick-start) · [December research update](docs/DECEMBER_2026.md)

## What the experiments tell us

- **Finding an item.** For the noisy numeric records tested here, start with ordinary nearest-neighbor
  search. It compares the clue directly with each saved record. Adding the grid showed no
  reliable improvement in these tests. In the [keyboard study](#keyboard-recall-listening-study),
  the grid fixed 20 mistakes and caused 88.
- **Filling in missing values.** With half the values hidden in structured synthetic signals, an
  [experimental HME method](experiments/reconstruction_v1/REPORT.md) reduced reconstruction error
  by **81.47%** compared with copying the closest example. A simpler calculation matched its accuracy
  while using less memory and time.
- **Remembering a conversation.** The [conversation study](experiments/conversation_memory_v1/STATUS.md)
  has passed offline checks. Whether it helps a language model remember corrections or keep projects
  separate remains open.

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
version of HME used in each study.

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
default. The initial checks verify those operations. Resistance to damage and recall of
meaning remain open questions.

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
Native Windows can run the quick start above. In WSL, clone the repository inside Linux
and create a fresh Linux environment using the Linux quick start.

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
