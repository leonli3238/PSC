#!/usr/bin/env bash
# Naive (Qwen3-8B, THINKING mode) on the comparison tasks degree / 2-star / 3-star / triangle and the extension
# tasks open-wedge / degree-ge3 / tailed-triangle; CU, Do, ML, CS, EE x 20 runs (PM exceeds the 32k context).
# Sampling = CertiCount's curator (temperature 0.6, top_p 0.95, top_k 20; configs/vllm_qwen3-8b-think_naive.toml);
# every call has 17500 output tokens with Qwen3's thinking budget of 13000 (reasoning still open is halted with
# the official stop-thinking instruction, the answer gets the rest); only the text after </think> is parsed.
#
#   scripts/run_naive_think.sh run       start (or continue an interrupted run with --resume)
#   scripts/run_naive_think.sh summary   results/reports/naive_think_summary.md
#
# Environment: PY, URL_8B, PARALLEL (calls in flight, default 20), MAX_TOKENS (17500), THINK_BUDGET (13000).
set -euo pipefail
cd "$(dirname "$0")/.."

PY=${PY:-../.venv/bin/python}
URL_8B=${URL_8B:-http://127.0.0.1:8003/v1}
PARALLEL=${PARALLEL:-20}
MAX_TOKENS=${MAX_TOKENS:-17500}
THINK_BUDGET=${THINK_BUDGET:-13000}
LOG=$PWD/results/logs/cscwd_commands.log
export VLLM_CURATOR_BASE_URL=$URL_8B VLLM_NODE_BASE_URL=$URL_8B
TAG=naive_qwen3-8b-think_r20
TASKS=degree,2-star,3-star,triangle,open-wedge,degree-ge3,tailed-triangle
DATASETS=CU,Do,ML,CS,EE

run() {
  local rev; rev=$(git rev-parse --short HEAD)$(git -C "$(git rev-parse --show-toplevel)" diff --quiet HEAD || echo "-dirty")
  printf '%s git=%s cwd=%s VLLM_CURATOR_BASE_URL=%s %s\n' "$(date -u +%FT%TZ)" "$rev" "$(pwd)" "$VLLM_CURATOR_BASE_URL" "$*" >> "$LOG"
  echo "+ $*"
  "$@"
}

case ${1:-} in
  run)
    d=results/execution/$TAG
    [ -f "$d/table.md" ] && { echo "done: $TAG"; exit 0; }
    resume=()
    [ -f "$d/manifest.json" ] && resume=(--resume)
    for attempt in 1 2 3; do
      if run "$PY" scripts/run_naive_llm.py --provider vllm --config configs/vllm_qwen3-8b-think_naive.toml \
          --curator-model Qwen3-8B --node-model Qwen3-8B --datasets "$DATASETS" --tasks "$TASKS" --runs 20 \
          --eps 2.0 --seed 0 --max-tokens "$MAX_TOKENS" --think-budget "$THINK_BUDGET" --timeout 3600 \
          --parallel-runs "$PARALLEL" --concurrency "$PARALLEL" --tag "$TAG" ${resume[@]+"${resume[@]}"}; then
        break
      fi
      echo "[naive-think] $(date -u +%FT%TZ) crashed (attempt $attempt); resuming in 120 s" >&2
      sleep 120
      resume=(--resume)
    done
    [ -f "$d/table.md" ] || { echo "[naive-think] not finished" >&2; exit 1; } ;;

  summary)
    run "$PY" scripts/summarize_naive_think.py --think "$TAG" --out results/reports/naive_think_summary.md > /dev/null
    echo "wrote results/reports/naive_think_summary.md" ;;

  *) sed -n '2,11p' "$0"; exit 2 ;;
esac
