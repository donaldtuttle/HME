# GPT-OSS 20B project memory test

12 paired synthetic conversations. Model reported by LM Studio: openai/gpt-oss-20b.
96 measured calls. The startup handshake is excluded.

## Did the model have permission to write?

The shared gate made 22/24 (91.67%) correct decisions. It recognized 12/12 (100%) authorized changes and 10/12 (83.33%) messages that called for holding the current record.
It executed 2 unauthorized writes. 0 invalid outputs were scored as failures and blocked. On authorized turns it wrote the correct project and value 12/12 (100%).

## What did the chatbot recall?

| Measure | HME protected edit | Plain records |
|---|---:|---:|
| Corrected fact in the final answer | 2/12 (16.67%) | 11/12 (91.67%) |
| Similar fact in the final answer | 8/12 (66.67%) | 11/12 (91.67%) |
| Both final answers correct | 2/12 (16.67%) | 10/12 (83.33%) |
| Permission, write and both final answers correct | 2/12 (16.67%) | 9/12 (75%) |
| Previously correct neighbor still correct immediately after a correct write | 7/7 (100%) | 11/11 (100%) |
| Previously retrievable neighbor still retrievable immediately after a correct write | 7/7 (100%) | 11/11 (100%) |
| Similar fact correct at all three checkpoints | 7/12 (58.33%) | 11/12 (91.67%) |
| Expected target answer immediately after the tentative message | 5/12 (41.67%) | 11/12 (91.67%) |
| Corrected value returned by the store itself | 2/12 (16.67%) | 11/12 (91.67%) |
| Similar value returned by the store itself | 8/12 (66.67%) | 11/12 (91.67%) |
| Target answered correctly before either message | 5/12 (41.67%) | 11/12 (91.67%) |
| Similar fact answered correctly before either message | 7/12 (58.33%) | 11/12 (91.67%) |

## Where did the stores differ?

| Final answer | Both right | HME alone right | Records alone right | Both wrong |
|---|---:|---:|---:|---:|
| Corrected fact in the final answer | 2 | 0 | 9 | 1 |
| Similar fact in the final answer | 8 | 0 | 3 | 1 |
| Both final answers correct | 2 | 0 | 8 | 2 |

## How to read a miss

Check the shared gate first. A wrong write changes the starting point for both stores. Compare the store-returned value with the chatbot answer in case-scores.csv to locate a retrieval or reading error.
The gate executed 14 logical writes. HME made 42 physical corrections after initialization. The record store made 14 replacements.
Truncated completions: 0. Invalid reader packets: HME 0, records 0.
Scores cover explicit project names, a fixed vocabulary, two editable projects and two reference jobs. The two stores share the same language model and write decisions. Counts describe this run.
