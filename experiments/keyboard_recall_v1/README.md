# Keyboard recall with varied practice

Two phrases start with C4, E4 and D4. One usually plays the first gap shorter and ends on a high G5 (phrase A). The other usually plays the second gap shorter and ends on a low A3 (phrase B). The question is whether practicing several slightly different takes helps HME recognize a new opening, and what happens when one phrase gets more practice.

## Recorded results

Each phrase had 480 held-out cues. Every row uses the same 960 cues.

| Practice takes per phrase | HME high correct | HME low correct | Nearest neighbor high correct | Nearest neighbor low correct |
|---|---:|---:|---:|---:|
| One each | 319 | 378 | 416 | 348 |
| Eight exact copies each | 319 | 378 | 416 | 348 |
| Eight varied takes each | 296 | 427 | 412 | 411 |
| One high, eight copies of low | 123 | 441 | 416 | 348 |
| One high, eight varied low | 28 | 476 | 291 | 457 |

With balanced varied practice, HME scored 723/960 and nearest neighbor scored 823/960. HME gained 49 correct low endings and lost 23 correct high endings compared with one take each. Its net gain of 26 was uneven across the 24 practice sets, with 10 improving, two tying and 12 declining. Clearing HME's shared field while keeping the same eight records per phrase produced 348 correct high and 443 correct low endings (791/960).

| Paired change | Difference in percentage points | Exploratory 95% interval |
|---|---:|---:|
| HME, eight varied versus one each | +2.71 | −5.42 to +11.56 |
| Nearest neighbor, eight varied versus one each | +6.15 | +1.67 to +11.46 |
| HME versus nearest neighbor, eight varied each | −10.42 | −14.38 to −6.77 |
| HME with its field cleared versus intact, eight varied each | +7.08 | +3.96 to +10.31 |

The intervals resample whole paired practice sets, using 25,000 draws and seed 20261212. They describe the simulated performances in this experiment.

## What each method saw

1. Each of 24 sessions generated eight practice takes per phrase and a separate set of 20 new performances per phrase. Tempo, relative timing, note length, and strike velocity varied. Independent random streams used the master seed 20261211 and the session number. The five practice conditions shared their practice bank and held-out cues.
2. Only the three-note opening was encoded for storage and retrieval. Five Gaussian timing bins per gap (centers from 150 to 710 ms, width 90 ms), three relative durations and three normalized velocities gave 16 features. The third duration used a fixed nominal beat. The fourth note and the target label were reserved for playback and scoring.
3. Both methods ranked the same records. HME used its default field and ledger scoring, a 64 × 64 field, encoding resolution 16 and the clearing at (20, 22). Nearest neighbor used signed cosine similarity on the same input vectors. An equal best score across phrases within 1e−12 counted as a miss. No cross-phrase ties occurred.
4. The guide plays the selected stored performances. In the eight-varied condition, the first jointly correct trial was session 0, cue 1 (both low A). The first disagreement was session 0, cue 0 (target high G, HME low A, nearest neighbor high G). The MP3 plays them in that order. Both are simulated keyboard performances.

## Reproduce the study

The recorded run used NumPy 2.3.5 and HME v3.1 from commit `38b1686f7a9d2b4471eef543cd3886294bd807a8`. The evaluator verifies the engine's SHA-256 before the full run. [Pinned engine](https://github.com/donaldtuttle/HME/blob/38b1686f7a9d2b4471eef543cd3886294bd807a8/hme_engine.py)

From the repository root, run the example to replay the two cues, then run the full study to a fresh output folder.

```sh
python examples/keyboard_recall.py
python -m experiments.keyboard_recall_v1.keyboard_takes --out outputs/keyboard-recall
```

The download includes the evaluator and pinned engine. From the extracted folder with Python and NumPy installed, run `python keyboard_takes.py --out rerun`.

| Evidence file | Contents |
|---|---|
| `trials.csv` | One row per session, cue and condition, with the target and each selection. The five conditions produce 4,800 rows. The field-cleared column applies only to balanced varied practice. |
| `session_results.csv` | Correct high and low endings for each method, condition and session. |
| `summary.json` | Totals per phrase, tie counts, and the session and cue IDs used for the MP3. |
| `audio_input.json` | Both reference performances, three-note cues, and the takes each method actually selected. Each event contains MIDI pitch, onset in seconds, duration in seconds and velocity. |

The committed copies are under `evidence/keyboard_recall_v1/`. The runner also prints the paired intervals above. To rebuild the narration and music, run the command below from the repository root with FFmpeg built with flite and libmp3lame. [Evaluator](keyboard_takes.py) · [Guide renderer](render_guide.py)

```sh
python experiments/keyboard_recall_v1/render_guide.py evidence/keyboard_recall_v1/audio_input.json guided.mp3
```

To rebuild the study download after editing its source, run `python -m experiments.keyboard_recall_v1.package_study` from the repository root. The keyboard regression tests unpack that ZIP, run it, and compare all four output files with the recorded evidence.
