# December 2026 evidence review

Reviewed on December 15 against [the December 11 merge](https://github.com/donaldtuttle/HME/commit/72eca4267ef21fccf912a6ec7e3e2b03da1895aa).
The package is 3.1.0. Its memory component still identifies itself as
`hme-3.0.0` because its source is unchanged. See [source provenance](../SOURCE_PROVENANCE.json).

## What did the grid change?

The [keyboard study](../experiments/keyboard_recall_v1/README.md) asks which
ending belongs to a three-note opening. Each of 24 simulated sessions supplied
40 new cues. All five practice conditions used those same 960 cues, producing
4,800 rows. The comparison below uses eight varied practice takes per phrase,
the only condition that also cleared the field while retaining the records.

| Result on the same cue | Count |
|---|---:|
| Both grid settings correct | 703 |
| Only intact grid correct | 20 |
| Only cleared grid correct | 88 |
| Both missed | 149 |
| Total | 960 |

The intact grid scored **723**, the cleared grid **791** and raw signed cosine
**823**. Clearing the grid increased accuracy by 7.08 percentage points
(exploratory 95% interval from +3.96 to +10.31 points, resampling whole sessions).
The comparison against raw cosine also changes how the inputs are processed and
scored. Only the paired clearing experiment isolates the grid contribution here.

Why can a stored take get a head start? In [default retrieval](ARCHITECTURE.md#retrieval),
the grid score compares the take's stored pattern with the field at its position.
It stays fixed while the field and record stay fixed. The separate content score
changes with each cue. The [experimental query-dependent reader](../experiments/field_retrieval_v1/REPORT.md)
uses a different comparison.

### Check the counts

From the repository root, use Python 3.10 or later to count the
[original trials](../evidence/keyboard_recall_v1/trials.csv).

```python
import csv
from collections import Counter
from pathlib import Path

with Path("evidence/keyboard_recall_v1/trials.csv").open(newline="") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 4800
assert all(bool(r["erased"]) == (r["condition"] == "eight_varied_each") for r in rows)
paired = [r for r in rows if r["erased"]]
assert len(paired) == len({(r["session"], r["cue"]) for r in paired}) == 960
counts = Counter((r["hme"] == r["target"], r["erased"] == r["target"]) for r in paired)
assert counts == {(True, True): 703, (True, False): 20, (False, True): 88, (False, False): 149}
assert sum(r["nn"] == r["target"] for r in paired) == 823
print(counts)
```

For a full replay, use the [study instructions](../experiments/keyboard_recall_v1/README.md#reproduce-the-study)
or run the [keyboard tests](../tests/test_keyboard_recall.py). The standalone ZIP
test compares all four regenerated evidence files byte for byte.

## What does placement tell us?

The earlier [meaningful overlap study](../experiments/meaningful_overlap_v1/RECOVERY_REPORT.md)
tested whether putting similar items near each other helped retrieve **other**
items from the same family. The scorer excluded the target before counting
the top five. Across 12 validation datasets, family members filled 25.055%
of those slots with similarity placement and 25.104% with
matched random placement. See the [validation summary](../experiments/meaningful_overlap_v1/recovery_validation/validation/summary.json).
Those datasets were already used in development. Replaying them verifies
reproducibility. The original development ZIP remains missing, as recorded in
the recovery report. This test leaves open whether different spacing helps
identify two overlapping musical performances.

## Boundaries for follow-up work

- Compare single-take selection and averaging separately. Keep the vote rule
  fixed when measuring the grid's contribution.
- For overlapping performances, report timing alignment and correct identities
  separately. Record the positions, codebook, gains, query access to stored
  performances, retained bytes and time per query.
- For a memory-assisted agent, score whether it requested memory, received the
  right evidence, applied the correction, cited it and left the other project
  intact. The [decision fixture](../experiments/decision_revision_v1/README.md)
  uses a placeholder hybrid. The [conversation evaluation](../experiments/conversation_memory_v1/STATUS.md)
  still awaits its real-model run.

Add a result to the [evidence index](EVIDENCE.md) with its source revision,
protocol, inputs or generation seeds, raw decisions, scoring rule and a replay
command. Label retrospective rescoring and new trials separately.

## December 16 addendum · What changed when the feature counts matched?

In a separate [synthetic recall study](../experiments/matched_features_v1/README.md),
each method wrote every key and value. We tuned one ridge multiplier per
configuration on 32 banks and compared all five on 128 new banks. Reducing the
real control from 201 to 97 features narrowed its lead over the 97-feature HME
configuration from 103 to 7 memories at the 90% noisy recall threshold.

The closest comparison in storage used 194 real columns per method and the
same real decoder. The product features still led the phase components by
12 memories. This result concerns the feature maps and readouts tested.
No language model or KV cache was evaluated.

## December 16 follow-up · Can the field match the expanded phase readout?

The [revised write](../experiments/revised_write_v1/README.md) reached 171
memories with noisy cues and 203 with clean cues. Reading only the original
part of the same field reached 86 and 102. The new layout stores the missing
products inside the existing 266,304 bytes. It uses no record ledger.

On 2,048 additional banks, the revised field and packed real control each
recovered 90.31% of complete words at 171 memories and 89.52% at 172.
The packed control used 15,648 fewer bytes and ran faster in the CPU test.
The [report](../experiments/revised_write_v1/report.pdf) covers the tradeoff
and the limits of this synthetic recall result.
