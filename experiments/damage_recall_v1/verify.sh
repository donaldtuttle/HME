#!/usr/bin/env bash
# Run inside a temporary copy, so checks leave the recorded results intact.
set -eu
cd "$(dirname "$0")"
: "${HME_SOURCE:?Point HME_SOURCE to the HME checkout root}"
export HME_SOURCE="$(cd "$HME_SOURCE" && pwd)"
export WL1_DIR="$HME_SOURCE/experiments/revised_write_v1"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
if [ -e SHA256SUMS ]; then sha256sum --quiet -c SHA256SUMS; fi
work=$(mktemp -d "$PWD/.verify.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cp -R damage_dev center_check retune_audit frontier_study publication_gate "$work"
cd "$work"
python -B publication_gate/test_af1_reload.py
python -B publication_gate/independent_rate.py
python -B retune_audit/count_header.py
python -B center_check/check.py
python -B damage_dev/summarize.py
(cd frontier_study && python -B -m unittest -q test_erasure test_storage)
python -B frontier_study/check_field.py
python -B frontier_study/frontier_analysis.py > analysis.txt
python -B frontier_study/sensitivity.py
python -B publication_gate/cutoff.py --report
