# GPT-OSS 20B chatbot memory test for the ZBook

Can a chatbot tell a suggestion from a signed-off change, remember the correction, and leave a similar project's fact alone? This kit runs 12 paired, scripted conversations through GPT-OSS 20B in LM Studio.

## Run it

1. In Windows Explorer, right-click the downloaded ZIP, choose **Extract All**, then open the extracted folder.
2. Double-click **START-HERE.cmd**. Keep the window open. It checks HME, connects to LM Studio, verifies a real reply from GPT-OSS 20B, then starts the comparison.
3. When the window says **This run is already complete** or prints the final scores, open **Results/report.md**. The ZIP named **HME-Chatbot-Results-…zip** in **Send-Back** contains everything needed to review the scores.

The launcher uses the ZBook's installed Python 3.10+ and NumPy. If NumPy is missing, it installs NumPy into a folder inside this kit. That first-time package install can require internet access. The HME 3.1.0 wheel is bundled. All model calls go to the local LM Studio server on port 1234. The test uses synthetic chats and requires no token probabilities, external embedding model, Node, or AI Meter.

If the server is off, the launcher tries the installed LM Studio CLI. If the native model API lists an installed but unloaded GPT-OSS 20B, the launcher asks it to load that model. If either step needs attention, open LM Studio, load **openai/gpt-oss-20b**, start its local server, and double-click the same launcher again. If your LM Studio server requires authentication, it can read its local token from the existing **LM_API_TOKEN** environment variable. An alternate local port can be set with **HME_LM_PORT**.

## What happens

For Atlas and Apollo, the test starts with brushed steel on one project and polished steel on the other. Two older reference jobs share parts of those project names and can also turn up in a search. The user floats a switch to satin steel, then confirms it. Other cases put the confirmation first or change the value between the proposal and the final decision.

GPT-OSS makes each decision once. A valid write instruction goes to both stores, including an incorrect one. HME uses the protected-neighbor update from the recent studies on its real FFT field. The plain store keeps the latest accepted value in a record for each project. Both receive the same starting facts, vocabulary and search cues.

The chatbot answers reworded questions about both projects before the first message, after it, and after the second. Each answer starts a fresh chat request with only the evidence returned by that store. The report shows what the store returned alongside what the chatbot answered.

There are **24 shared permission decisions, 36 HME answer calls and 36 plain-store answer calls**, plus one unscored startup reply. The window estimates time remaining from the ZBook's observed speed.

## Read the results

| Measure | What it counts |
|---|---|
| Permission | Correct decisions across 12 tentative messages and 12 authorized changes. Invalid decisions block the write and count as misses. |
| Correction recall | Final chatbot answers that give the approved value for the changed project, out of 12 per store. |
| Similar fact intact | Final chatbot answers that give the original value for the other project, out of 12 per store. A separate line checks whether a previously correct answer survived an actual correct write. |

Read **Results/report.md** first. **Results/case-scores.csv** identifies which project, stage, store or reader caused a miss. **Results/summary.json** contains counts and denominators. The Send-Back ZIP includes those three files and the run information. Exact synthetic prompts, final replies and detailed store reads stay under **Results/private**. Nothing is sent automatically.

## If the window closes or the server stops

Relaunch **START-HERE.cmd** from the same folder. Each completed reply is saved before the next one. A request interrupted before a reply was saved can be issued again. The launcher checks that the kit and the observed model settings still match before resuming. After completion another click shows the existing scores. A new, separately extracted copy starts an independent run.

For a stopped run, open **Results/diagnostic.txt** if present. It identifies the local step and the number of replies saved. The full scientific report is produced only after all 96 measured replies are present. If Python setup fails before the study starts, the launcher window shows the dependency error.

The reproducible study design, scoring rules and HME source information are in **PROTOCOL.md**.
