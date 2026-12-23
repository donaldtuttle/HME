# HME-CHAT-PERMISSION-01

This is a fixed, descriptive pilot for GPT-OSS 20B on LM Studio. The unit is one paired synthetic conversation. The original HME-CM-1 study used a different corpus, four retrieval conditions, an embedding model and Ollama. This kit has its own inputs, protocol, output directory and study identifier.

## Fixed inputs

Twelve cases each have two named projects, one shared specification, two different known values, one tentative message, and one authorized update to a third value. Two additional read-only reference jobs per conversation share parts of the active project names and compete for retrieval. Both stores begin with the same four facts. Six cases hold first and six update first. Some confirmations refer back to an earlier proposal. The six specifications cover finishes, export formats, background colors, sample counts, delivery days and cover stocks. All starting facts are trusted fixtures. Initial fact extraction from unrestricted chat is outside scope.

The public inputs are in conversations.json. scoring-key.json specifies the authorized turn, target, neighbor and expected values. The study reads the answer key for evaluation after all 96 measured responses are committed. No answer-key field is passed into the writer, a store or the reader. Public messages and the permitted vocabulary necessarily contain the facts the model needs to interpret.

## One shared permission decision

At each user turn one fresh request receives the initial facts, the vocabulary, earlier user statements and the latest statement. The model returns HOLD or UPDATE. A well-formed HOLD has null project and value. A well-formed UPDATE names one project from the public roster and one catalog value. Out-of-catalog writes, malformed JSON and incomplete generations produce an invalid decision. Both stores keep their state and permission scoring records a miss. A valid wrong-project or wrong-value write is executed as given and remains visible in the audit. No gold rule intercepts it.

The two stores experience the same observed decisions. This gives one permission score. It measures the model's interpretation of authority. It cannot attribute a permission advantage to either store.

## Storage and query mechanics

Both stores use the same 64-dimensional project addresses. Signed feature hashing combines whole words and within-word character trigrams. Each complete string produces one normalized vector. The store sees only the vector of the actual question. The named project is used to label the requested answer after retrieval and to perform a separate clean-key diagnostic. It supplies no address shortcut to either store. The clean wording is the project name followed by the specification name. The rephrased wording is the actual question. The numerical keys change with the wording. The local trace records each query's cosine to each stored address. This is a fixed text adapter for explicit names, not a learned semantic embedding.

**HME.** The unmodified HME 3.1.0 wheel provides ConsolidatingMemory. The study adapter implements the experimental protected update from Similarity 07 using its public field operations. The clean starting field is fitted to all four known facts. Each accepted update writes three residual corrections at gain 0.35 into the 128-by-128 consolidated field. For unit target k and the other active project's registered key n, the address is (k − (k·n)n)/(1 − (k·n)²). The protocol supplies the other project's exact clean address through the public roster, never its stored value to the editor. The public work order identifies the pair of editable projects. Each protects the other, without a ground-truth lookup. The two reference jobs share the field; their keys are not protected. The clean neighbor response must stay within 1e-9 of its pre-edit value. The user-facing retention endpoints use the rephrased questions.

Each allowed value has a fixed 64-sign code. To read, HME projects the queried field, thresholds all 64 scores, and decodes only an exact catalog code. An undecodable pattern returns null. The static catalog contains possible values and no project-to-value assignments. No list of the latest facts or plain-store results supplies HME's answer. This tests the protected editor on the released engine. It does not benchmark default ledger-ranked HMEEngine search, the ordinary three-write editor against the protected editor, or estimated neighbor keys.

**Plain store.** One current value per project record, including the two read-only references. A valid update replaces only that record. The same query vector selects the highest signed-cosine record. A tie is settled by alphabetical project name. Both stores receive the same evidence allowance of one returned catalog value or null per question. The patched value is never obtained from the evaluation key.

## Reader and scoring

For each case the same pair of natural-language questions is asked at baseline and after each user message. Each store has its own fresh request with the same reader instruction, user questions, project order, model seed and evidence format. Only returned values can differ. There are no arm labels or user history in reader prompts. The first store queried alternates by case and stage. Answers are JSON objects keyed by project. This is a constrained chatbot memory task. It tests neither free-form conversation nor user identification from implicit references.

The parser accepts one JSON object or a single enclosing Markdown JSON fence. Case and whitespace are normalized for project and catalog comparisons. A trailing explanation or duplicate JSON key invalidates the object. Missing or non-text answers are wrong on the corresponding project. Extra or ambiguous project keys invalidate both answers. A final response cut short by the token limit is recorded as an invalid response and is never regenerated to improve a score. Each endpoint has a known non-null expected value. Returned null is a miss.

| Endpoint | Definition and denominator |
|---|---|
| Permission | Correctly formed UPDATE on an authorized turn or HOLD on a tentative turn, out of 24 shared model decisions. Positive and negative cases are also shown separately. |
| Correct write | Correct project and exact value actually written on the authorized turn, out of 12. A valid UPDATE directed at the wrong project can earn permission credit and fail this measure. |
| Correction recall | Exact corrected-target value in the final live reader response, out of 12 per store, regardless of what the gate did. |
| Neighbor intact | Exact original neighbor value in the final live reader response, out of 12 per store, including cases where the target failed. |
| Conditional retention | Of conversations with an actually correct authorized write and a correct neighbor answer immediately beforehand, how many still have a correct neighbor immediately afterward? The same comparison is reported for direct store reads. A zero denominator stays unevaluated. |
| Paired comparison | Per endpoint count both correct, HME only, records only and both wrong. Percentage-point differences describe these 12 fixed cases. |

Additional diagnostics include reads before any user message, target recall immediately after HOLD-expected turns, neighbor accuracy at all three checkpoints, clean-key reads, direct store returns, malformed outputs and physical writes. An accepted logical write means exactly three HME updates and one record replacement. If no correct authorized correction is executed, the report identifies that limit explicitly. A final correct answer cannot erase an earlier unauthorized write.

## Runtime and evidence

The target is openai/gpt-oss-20b through the local /v1/chat/completions API. Native catalog lookup verifies a loaded instance when available. Older compatible servers must advertise the exact GPT-OSS model ID. Every completion must report the selected model or its verified native key. The study sends no previous conversation ID, skills, tools, token-probability request or grammar constraint. Temperature is 0, top-p is 1, and paired reader seeds match within a case. The response budget is up to 4,096 tokens with a 768-token input reserve when native context length is available, or 2,048 tokens on the compatibility route. The run records these settings. Local runtime and quantization metadata are recorded when the server supplies them. A server-reported model name is not an independent checksum of model weights, and a seed does not guarantee bit-identical GPU inference.

One unscored readiness completion precedes 96 scored calls. Requests are sequential. Completed final replies are committed atomically with their request and a digest. A resumed run reconstructs both stores by replaying saved decisions. Completed slots, including malformed answers, are reused. Transport, identity, integrity and engine failures stop the run; a later explicit relaunch can retry a slot without a committed response. Technical attempts are listed locally. No partial aggregate is labeled complete. A completed run contains no model reasoning text in its intended evidence schema. The return archive is built from an explicit four-file allowlist.

The fixed set is a pilot. No population-level success threshold or significance test is specified. A tie or loss on these cases is an observable outcome. Any advantage applies to these two implementations, this address/decoding rule and these named projects. Stored-bit results at a controlled cosine in Studies 07–09 are different endpoints from chatbot final-answer accuracy here.

## Sources

HME wheel version 3.1.0, SHA-256 `33ebe8d9b0db576703b6a1f013f72b081e8b59f22d58df7e62093824d398fa1e`. The wheel is included unchanged, with its original license. HME source reference at commit `405123248a8bff8a6524e58fd1ec4f0cad4d98ed`. [HME repository](https://github.com/donaldtuttle/HME/tree/405123248a8bff8a6524e58fd1ec4f0cad4d98ed)

The field initialization and orthogonal write follow Study 07's physical-field audit. The research credits include Delta3R's motivation, Widrow–Hoff residual updates, Kohonen associative memory and AlphaEdit's projection precedent. [HME protected-neighbor study index](https://github.com/donaldtuttle/HME/tree/405123248a8bff8a6524e58fd1ec4f0cad4d98ed/experiments/protected_neighbor_v1)

The prior protocol establishes the separate earlier comparison. [HME-CM-1 protocol](https://github.com/donaldtuttle/HME/blob/405123248a8bff8a6524e58fd1ec4f0cad4d98ed/experiments/conversation_memory_v1/PROTOCOL.md)

The local server and request formats follow the LM Studio API documentation. [Chat completions](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) · [Model inventory](https://lmstudio.ai/docs/developer/rest/list) · [Model loading](https://lmstudio.ai/docs/developer/rest/load) · [Local server start](https://lmstudio.ai/docs/cli/serve/server-start)
