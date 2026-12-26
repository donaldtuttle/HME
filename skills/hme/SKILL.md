---
name: hme
description: Use Holographic Memory Engine for standalone numeric or symbolic item storage, similarity-ranked retrieval, artifact provenance, lineage inspection, noise tests, and field-versus-ledger ablations with the hme_engine Python API.
metadata:
  version: "3.1.0"
---

# Holographic Memory Engine

Use the standalone `hme_engine` module and `HMEEngine` class. Require Python 3.10+ and NumPy. Respect the repository's proprietary evaluation license; see `LICENSE.txt`. Read [Architecture](references/architecture.md) before interpreting results.

## Set up HME 3.1.0

This skill includes all five Python modules. The [evaluation license](LICENSE.txt) permits non-commercial testing and evaluation only. Keep copies private with their notices. Exclude this skill from shared project commits. Do not deploy it in production or redistribute it.

Use Python 3.10+ and activate a virtual environment outside the skill folder. Start in the installed directory containing SKILL.md and [pyproject.toml](pyproject.toml). Use a fresh build copy for each install or upgrade. This keeps build files out of the skill and prevents a previous copy from shadowing an update.

In a POSIX shell, run

```sh
(
  set -e
  build_dir=$(mktemp -d "${VIRTUAL_ENV:?Activate your virtual environment}/hme-src.XXXXXXXX")
  cp -R . "$build_dir/"
  cd "$build_dir"
  python -m pip install .
  python -m pip check
  python -m hme_engine --self-test
)
```

In PowerShell, run

```powershell
if (-not $env:VIRTUAL_ENV) { throw "Activate your virtual environment first" }
$buildDir = Join-Path $env:VIRTUAL_ENV ("hme-src." + [guid]::NewGuid().ToString("N"))
Copy-Item -LiteralPath . -Destination $buildDir -Recurse -ErrorAction Stop
python -m pip install "$buildDir"
if ($LASTEXITCODE -ne 0) { throw "Package installation failed" }
python -m pip check
if ($LASTEXITCODE -ne 0) { throw "Dependency check failed" }
python -m hme_engine --self-test
```

Pip resolves NumPy 1.24+ and the build tools.

Run examples with the same interpreter in a separate work directory. If package installation is unavailable, use the bundled scripts directory with an interpreter that already has NumPy. Run `python scripts/hme_engine.py --self-test` from the skill folder and put the absolute scripts directory on the Python import path for the example. Report missing dependencies if the check fails.

## Run a memory task

```python
from hme_engine import HMEEngine

engine = HMEEngine(memory_size=64, encoding_resolution=16)
artifact = engine.encode_memory(
    [0.1, 0.4, 0.9, 0.2], (20, 22),
    tag="reading-001", metadata={"source": "sensor-A"},
)
result = engine.retrieve_memory((20, 22), query=[0.12, 0.39, 0.88, 0.21], top_k=1)
```

That snippet preserves the released defaults for compatibility.

## Choose the configuration by task

HME-NN-3 found that disabling the Hann window recovered 73.5% of the
default-to-raw-NN high-noise gap at sigma 1.0. Top-1 accuracy was 42.21% for
default HME, 65.65% with Hann disabled, 73.93% for the experimental no-window
signed HME arm, and 74.11% for raw signed-cosine NN. The experimental signed
no-window arm differed from raw signed NN by -0.18 percentage points with a
reported 95% interval of [-0.57, +0.21]. The observed difference stayed within
+/-0.6 pp; equivalence was not established.

- General HME exploration or compatibility with earlier results: use the default `HMEEngine(...)`.
- Numeric identity-retrieval benchmarks: use exact signed-cosine NN as the reference method; do not present default HME as the retrieval baseline.
- HME numeric experiments: consider `HMEConfig(use_hann_window=False)`. Signed HME scoring remains an experimental ablation, not a supported API option.

See the [repository README](https://github.com/donaldtuttle/HME#readme) HME-NN-3 section and the raw-vector report before running a retrieval comparison.

- Use `operation="write"` by default. Use `strength` and `write_weight` to control the stored gain.
- Inspect `result.outcome`, `result.rejected`, `result.hits`, and `result.relevance_score` together.
- Treat `relevance_score` as the selected hit's uncalibrated base score. Never report it as probability of correctness.
- Treat `MATCH` as threshold eligibility, not proof of identity. Set an evaluated `HMEConfig.relevance_threshold` for rejection experiments.
- Use `engine.lineage.to_dict()` for insertion lineage and `engine.hme.snapshot()` for field/record metadata.
- Supply numeric embeddings for semantic similarity tasks. String encoding hashes exact strings into random vectors and does not preserve paraphrase similarity.
- Use caller metadata `write_salience` with `SalienceConfig` only for explicitly requested experiments. All salience switches default off. Keep base relevance eligibility separate from reranking and salience rejection.

## Inspect or evaluate

For keyboard recall v1, select the single best stored take. To isolate the grid,
compare intact and cleared fields with the same records, cues, scoring and vote
rule. Only the balanced varied condition includes that control. Report raw signed
cosine separately. Count the 960 distinct cues once across the five conditions.

For experimental readers, record every address, codebook and cache available at
query time. Verify any claim of zero payload reads. Report record selection,
payload reconstruction and citation-supported decisions separately.

Pin the source, environment, dimensions, seeds, and input corpus. Use the installed self-test above. The full test suite and independent audit require a separate [research checkout](https://github.com/donaldtuttle/HME) with test dependencies. Distinguish a historical saved report from a rerun.

For comparisons, give all methods identical queries, preprocessing, positional information, and storage budgets, including cached vectors and patterns. Fit any probability calibration on separate data before evaluating held-out correctness.

Explain the current implementation as spatial FFT-pattern superposition plus retained-vector ranking. Do not call it standard HRR binding, field-only identity recovery, a Merkle DAG, an append-only tamper-proof ledger, or a complete restartable database.

Use `archive/v2.2/` only when reproducing that historical version. Keep its schema, artifact IDs, pins, and results separate from `hme-v3`. No companion framework skill is required.
