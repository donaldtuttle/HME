# Which engine does each result describe?

| Report | Tested implementation | Meaning |
|---|---|---|
| [Local GPT-OSS 20B project corrections](../experiments/HME-CHAT-PERMISSION-01/published-results/report.md) · [Case scores](../experiments/HME-CHAT-PERMISSION-01/published-results/case-scores.csv) | Experimental protected edit on the HME 3.1.0 consolidated field and a plain record store, with shared write decisions and synthetic conversations | Both final answers correct in 2/12 cases with HME and 10/12 with records. Both stores recovered both facts with the original project keys in all 12 cases. |
| [Protected-neighbor studies 07–09](../experiments/protected_neighbor_v1/README.md) | Three-write ordinary and protected editors, paired synthetic banks, audited dense and FFT readouts | 07 measured the cost to the ten unprotected words. In 08, even a one-bit edit cost 22.02 points of clean recall at cosine 0.99. In 09, a key estimate with cosine 0.99 to the actual neighbor preserved perfect clean neighbor recall but reduced noisy neighbor recall from 95.32% to 64.39% at target–neighbor cosine 0.99. |
| [Shift structure](../experiments/shift_structure_v1/README.md) · [Cost comparison](../experiments/shift_structure_v1/results/cost_comparisons.csv) | Experimental REC-2B pooling and position-preserving HME patterns, one reference per labeled patch, with matched FFT controls | Pooling erased the reference origin. The cached position-preserving field and conventional absolute FFT matcher each recovered all 17,408 primary labels and shifts. The field used 242,608 bytes versus 5,936. No field met the cost rule. |
| [Recall after cell loss](../experiments/damage_recall_v1/README.md) · [Measured limits](../experiments/damage_recall_v1/frontier_study/frontiers.csv) | Exploratory centered HME with an intercept, packed real and erasure-coded packed real | At 172 writes, HME and uncoded packed real failed the combined 90% exact-recall target. Coded packed real passed with 1% and 5% fixed whole-cell erasures and a protected header. The formal HOLO-1 study remains separate. |
| [Keyboard recall v1](../experiments/keyboard_recall_v1/README.md) · [Paired counts](DECEMBER_2026.md) | HME 3.1.0, storage source at `38b1686`, highest-scoring take at one position | Eight varied takes per phrase, 960 simulated cues. Intact grid 723 correct, cleared grid with records retained 791, raw signed cosine 823. The five practice conditions reuse the cues. |
| [Meaningful overlap](../experiments/meaningful_overlap_v1/RECOVERY_REPORT.md) | HME-MO-1 development replay, 12 previously used validation datasets | After excluding the target, related items filled 25.055% of the top five slots with similarity placement and 25.104% with matched random placement. Confirmatory evaluation remains pending. |
| [Raw-vector and Hann ablation](../experiments/raw_vector_baseline_v1/REPORT.md) | Unchanged pinned core; evaluator frozen at `7ef2789` after protocol `8a3f942` | Thirty seeds; default HME 42.21%, no-window HME 65.65%, experimental no-window signed HME 73.93%, raw signed NN 74.11% at sigma 1; all cells and raw predictions published |
| [Public-API cross-check](../evidence/review_crosscheck_2026_09_25.json) | Registered HME-NN-3 first seed, verified after publication in a separate Python/NumPy environment | All 640 direct HME predictions and 128 scalar raw-cosine predictions match the published first-seed high-noise data; verification, not a new efficacy study |
| [Conversation-memory development status](../experiments/conversation_memory_v1/STATUS.md) | New Ollama harness plus existing Stage 2 experimental readout | 128 active tests pass; no real-model or held-out conversation results; runtime registration remains pending |
| [Candidate-specific field retrieval](../experiments/field_retrieval_v1/REPORT.md) | Pinned default encoder/writer and new experimental readout; frozen at `6d83732` | Thirty fresh seeds and five layouts; primary hybrid 50.29% versus signed NN 52.03%; controls pass, practical gain and Stage 3 gate fail |
| [Preregistered sign ablation](../experiments/sign_ablation_v1/REPORT.md) | Default core and one-expression experimental signed variant; protocol frozen at `ca25cc3` | Thirty fresh seeds; sign change adds 9.79 points; signed HME versus NN +0.83 points; noninferiority supported, equivalence and superiority not established |
| [Preregistered NN comparison](../experiments/nn_baseline_v1/REPORT.md) | Unchanged v3.1 memory core; protocol/evaluator frozen at `88520eb` before execution | Ten seeds; HME 47.73% versus signed-cosine NN 57.27% in the primary high-noise condition; all conditions, paired intervals, costs and raw observations published |
| [Current release](../evidence/current_release_v3_1.json) | v3.1 engine files at `935b0d0`, hash-checked against that commit | Fresh 94-test active run; five-seed memory retrieval experiment; 20 current-runtime traces; separate 11-test historical check |
| [Runtime restoration](../evidence/runtime_restoration_validation.json) | v3.1 controllers/dynamics, pinned by source hashes | Numerical comparisons with the archived implementation, event integrity, bridge and packaging checks |
| [Standalone validation](../evidence/standalone_validation.json) | v3.0 extraction, pinned by source hashes | Original 21-test standalone run, separate archived tests, and extraction checks |
| [Earlier v3 retrieval audit](../evidence/hme_audit_v3.json) | `hme_engine.py` from v3.0 | Actual single-seed execution of the extracted core; not copied v2.2 measurements |
| [Archived evidence](../archive/v2.2/evidence/) | v2.2 and its pinned historical protocols | Historical results, retained unchanged |

The HME-CM-1 conversation-memory development row is implementation validation, not an accuracy report.
It must not be used as evidence that HME prevents forgetting or unsupported answers.

The package and optional runtime are version 3.1.0. The memory component's
`ENGINE_ID` still says `hme-3.0.0` because its source is byte-identical to 3.0.
The fresh report records both identities explicitly. New runs can reproduce old
numbers when the numerical code, inputs and environment are unchanged.

## Raw inputs versus matched processed inputs

HME-NN-1 and HME-NN-2A compared methods using the same Hann-processed stored
vectors. Their results answer that registered question, not how HME compares
with raw-input NN. [HME-NN-3](../experiments/raw_vector_baseline_v1/REPORT.md)
adds the missing raw-input baseline without rewriting those reports. At sigma
1.0, default HME minus raw signed NN is -31.90 percentage points (95% interval
[-33.26, -30.44]). Turning Hann off improves HME by 23.44 points; tapering queries
too worsens it by 13.44 points. These decomposition contrasts are descriptive.
The no-window signed variant is close to raw NN, but the study does not register
an equivalence claim or demonstrate a field advantage. No speed or storage
claim is made. Ten regression tests brought the active suite to 138 at that
stage. Counts in this index describe their original runs and remain unchanged;
the [README](../README.md) records the current suite count.

## Preregistered baseline comparison

[HME-NN-1](../experiments/nn_baseline_v1/REPORT.md) is the first default-engine
comparison. It uses new seeds rather than relabelling the earlier HME-only sweep.
The primary accuracy difference is -9.53 percentage points, with a paired-seed
95% bootstrap interval of [-10.70, -8.28]. The frozen +2-point practical-advantage
criterion was not met. Actual accounted storage and measured online API latency
also favored exact NN at this task size. The baseline retains the same artifact
records and lineage, so retaining provenance is not exclusive to the HME arm.

The field's primary top-1 contribution relative to an absolute-cosine/field-erased
control was +0.70 points, interval [-1.02, +2.34]; it does not establish a reliable
benefit. The comparison covers synthetic vectors at one load, dimension and
shared position. All ten seeds and all registered conditions are available in
the report; no protocol deviations occurred. The nine added correctness tests
brought the active suite to 103 at that stage. Earlier test counts below describe their original
runs and remain unchanged.

## Preregistered sign ablation

[HME-NN-2A](../experiments/sign_ablation_v1/REPORT.md) follows with thirty new
seeds and a one-point equivalence margin fixed before execution. It changes
only absolute to signed item/query similarity, retaining the original field
bias and all other scoring behavior. The default package engine is unchanged.

Primary top-1 accuracies were current HME 44.01%, signed HME 53.80% and signed
NN 52.97%. The sign change added 9.79 points (95% interval [8.85, 10.73]).
Signed HME minus NN was +0.83 points: the 90% interval [0.08, 1.56] supports
noninferiority within one point, but extends outside the equivalence band.
The 95% interval [-0.05, 1.69] does not establish superiority. Under the
secondary symmetric-preprocessing, high-noise condition, signed HME trailed
NN by 1.33 points (descriptive 95% interval [0.70, 2.01]).

All seeds, conditions and costs are published without deviations. The six new
correctness tests brought the active suite to 109 at that stage. This is evidence for a
specific experimental sign change, not for a query-dependent field readout or
an encoder redesign. Those require separate registration and evaluation.

## Candidate-specific field retrieval

[HME-NN-2B](../experiments/field_retrieval_v1/REPORT.md) uses thirty fresh seeds,
five overlap layouts and a query-dependent field patch at each candidate's
independently assigned position. All searches scan every candidate without the
target address. The encoder/writer is unchanged, and every arm retains the
same provenance and address map.

The registered primary hybrid scored 50.29% versus signed NN's 52.03%, a paired
difference of -1.74 points (95% interval [-2.42, -1.09]); field-only scored 24.04%.
The +2-point practical-gain criterion failed. At zero overlap the hybrid exactly
reproduced signed NN and field-only reproduced absolute NN, as predicted. At
the shared position, hybrid ranks again matched NN and field-only tied all
identities. All cached/uncached and antipodal-ceiling checks passed.

Costs were measured for compact experimental snapshots with the same ranked-output
contract: cached hybrid used 9.34 times NN's accounted storage and 4.21 times its
query latency at the primary layout. These ratios describe different readout
implementations and outputs from the earlier default-API experiments, so they
must not be presented as directly comparable speedups over those reports.

All forty ordinary-data conditions, ten polarity-stress conditions, per-query
outcomes, reconstruction diagnostics and costs are published without deviations.
The eight new correctness tests bring the active suite to 117. The registered
Stage 3 accuracy gate did not pass; no encoder redesign was performed.

## Fresh v3.1 retrieval data

Five seeds were specified in the collector before execution: 7312026 through
7312030. Each run stores 128 independent Gaussian vectors of dimension 16 at
position (32, 32) in a 64-by-64 memory field. Query noise is additive Gaussian
noise with the reported sigma. Scores use the current default memory policy.

| Sigma | Correct per seed, out of 128 | Pooled accuracy | Approximate 95% interval for mean across seeds |
|---|---|---:|---|
| 0, 0.05, 0.10, 0.25 (each) | 128, 128, 128, 128, 128 | 100% | All five runs correct; no population guarantee |
| 0.50 | 119, 117, 120, 122, 118 | 93.1% | 91.3–95.0% |
| 1.00 | 59, 60, 49, 60, 54 | 44.1% | 39.4–48.7% |

The intervals use a Student-t estimate over five per-seed accuracies, with four
degrees of freedom. Five seeds provide limited precision; items sharing a field
are not treated as independent experiment replicates. Zero observed seed
variance at low noise produces a zero-width computed interval, not proof of
perfect population accuracy. Full audit outputs retain determinism checks,
field/ledger ablations, exact-string probes and unrelated-query probes.

These results are for synthetic numeric inputs at one load and position. They
do not demonstrate semantic retrieval, field-only identification, or superiority
to nearest-neighbor retrieval. The scores remain uncalibrated, so no Brier/ECE
result is presented as if they were correctness probabilities.

## Fresh runtime observations

Both `FieldRuntime` and `AgentRuntime` execute 16-write sequences for every seed,
with write weighting off and on: 20 runs and 320 observed ticks. Every run records
salience at measurement and write time, gain, event flags, event pre/post hashes,
state/memory hashes and final exact-query identification counts.

Each run produces one automatically triggered field event. Weighting changes the
total stored gain from 1.6 to 2.4 under this input drive; all enabled writes reach
the gain ceiling. Exact-query recall after the sequence is 16, 16, 14, 15 and 16
out of 16 across the five seeds for each controller/weight setting. Even clean
queries are not guaranteed to identify the originating record at this dimension
and preprocessing. This probe confirms execution and wiring, not a retrieval
improvement or selective prioritization effect. The conditions have different
stored gains and are not an equal-budget efficacy comparison.

## Reproduce and inspect

```bash
python -m pip install -e ".[test,legacy-test,visualization]"
python scripts/collect_current_evidence.py --output outputs/current_release_v3_1.json
```

The collector runs the active and archived suites separately, records the tested
commit and exact engine/harness hashes, and saves raw observations. It does not
rewrite previous evidence. Source changes must be committed and source pins
updated before release evidence is collected.

Every CI run also retains its own JUnit reports, single-seed retrieval audit,
runtime example output and historical bridge output as `hme-results-*` artifacts.
CI success establishes that the checks completed; quantitative outcomes belong
to the associated result files and source commit.

## HME-REC-1: partial-observation reconstruction

See [protocol](../experiments/reconstruction_v1/PROTOCOL.md), [report](../experiments/reconstruction_v1/REPORT.md), [raw predictions](../experiments/reconstruction_v1/raw_records.jsonl.gz) and [results](../experiments/reconstruction_v1/results.json). The official run checks fresh canonical-origin visibility before evaluation. Direct second moments are an explicit algebraic control, not an omitted baseline.

## HME-REC-2: aligned banks and shift pooling

See [protocol](../experiments/rec2_v1/PROTOCOL.md), [report](../experiments/rec2_v1/REPORT.md), [raw predictions](../experiments/rec2_v1/raw_records.jsonl.gz) and [results](../experiments/rec2_v1/results.json). The official run checks fresh canonical-origin visibility before evaluation. The primary comparison is an identity check against direct local moments, not an accuracy claim. The shift writer is experimental and is not the shipped engine.

## Matched feature counts and ridge tuning

The [16 December 2026 development study](../experiments/matched_features_v1/README.md)
tested the aligned consolidation adapter at
[6bd9f3f](https://github.com/donaldtuttle/HME/tree/6bd9f3f8637cd147513417c28ae089ace5be329b).
On 128 fresh banks, noisy 64-bit recall held at or above 90% through 86
memories for HME with 97 complex features, 93 for a 97-feature real control
and 189 for a 201-feature real control. A second comparison matched 194 real
columns and retained bytes. The product map reached 183 and the phase
components reached 171. All items were written. The study uses synthetic
associations and leaves release and identity benchmarks unchanged.

See the [protocol and seeds](../experiments/matched_features_v1/PROTOCOL.md),
[raw decisions](../experiments/matched_features_v1/evidence/decisions.bin.gz),
[paired results](../experiments/matched_features_v1/evidence/paired.csv)
and [replay commands](../experiments/matched_features_v1/README.md#reproduce-and-audit).

## Revised write and widely linear recall

The [December 16 follow-up](../experiments/revised_write_v1/README.md)
extends the aligned development adapter at
[6bd9f3f](https://github.com/donaldtuttle/HME/tree/6bd9f3f8637cd147513417c28ae089ace5be329b)
with an experimental writer. It tested 128 earlier banks and 256 fresh banks
at every load from 32 to 256. Revised HME and the packed real reference
both reached 171 memories at 90% exact noisy recall and 203 with clean cues.
A [separate threshold check](../experiments/revised_write_v1/evidence/boundary.json)
used 2,048 additional banks. The methods agreed on all 25,933,824 word
decisions across those tests. The packed control was smaller and faster.

See the [plan](../experiments/revised_write_v1/PLAN.md),
[math](../experiments/revised_write_v1/DESIGN.md),
[sweep results](../experiments/revised_write_v1/evidence/summary.csv)
and [replay instructions](../experiments/revised_write_v1/README.md#reproduce-from-this-checkout).
The experiment tests synthetic sign recall. It leaves the release, the
original study, identity lookup and language-model evaluation unchanged.
