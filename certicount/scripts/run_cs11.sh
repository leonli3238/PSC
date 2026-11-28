#!/usr/bin/env bash
# CS11: two unsaturated 4-node counts, diamond (chordal 4-cycle) and tailed-triangle (paw). The CS9 extension
# tasks triangle-node (<= n) / triangle-edge (<= m) are saturated: answering about n or about the number of noisy
# edges is already close, so Naive (LLM) can beat CertiCount by guessing. diamond / tailed-triangle grow faster
# than n and m (truth / n from 0.6 to 1200 over the six datasets), Guess-n / Guess-m' are far off everywhere
# (scripts/summarize_cs11.py section 0).
#
# Settings = CS9 (scripts/run_cs9.sh): Qwen3-8B thinking curator, temperature 0.6, per-node architecture α = 5,
# generic prompt core (leak-checked, shows no program of these tasks), simulated choice, own-row check, tighten 1,
# ε = 2, 100 runs per accepted design. The design run uses --sim-useless 0 (every certified candidate is kept as
# usable); the CS9 release rule (simulated score < 1, else answer 0) is then re-applied exactly from the recorded
# scores by scripts/apply_release_threshold.py (stage release, no model call). Main reading = CS9 rule; the raw
# design run is the "always release" reading.
#
#   scripts/run_cs11.sh serve    vLLM Qwen3-8B on port 8003 (32k) in the foreground (= run_cs9.sh serve)
#   scripts/run_cs11.sh all      every stage below serially; waits for the server
#
# Stages:
#   check    offline tests of the task code
#   dry      planned model calls
#   design   generic x diamond, tailed-triangle x PM,CU,Do,ML,CS,EE x 20 designs   (LLM, ~4 h)
#   release  the CS9 release rule on the design run (apply_release_threshold.py --useless 1, CPU only)
#   code     GT-Naive / GT-Rows / GT-DSL-node / GT-Select (--sim-useless 1), 1000 runs, CPU only
#   naive    Naive (LLM) on the noisy edge list, CU,Do,ML,CS,EE x 20 runs (PM exceeds the 32k context)
#   summary  results/reports/cs11_summary.md
#
# Resumable as run_cs9.sh: finished stages are skipped, an interrupted design stage continues with --resume.
# Stops (exit 3) on an unsound certificate. Every command is appended to results/logs/cscwd_commands.log.
# Environment: PY, URL_8B, WORKERS, NAIVE_CONFIG.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=${PY:-../.venv/bin/python}
URL_8B=${URL_8B:-http://127.0.0.1:8003/v1}
WORKERS=${WORKERS:-64}
NAIVE_CONFIG=${NAIVE_CONFIG:-../psc/config.vllm.toml}
LOG=$PWD/results/logs/cscwd_commands.log
mkdir -p results/logs results/reports
export VLLM_CURATOR_BASE_URL=$URL_8B VLLM_NODE_BASE_URL=$URL_8B

EPS=2.0
MAXLEN=32768
CFG_DESIGN=configs/vllm_qwen3-8b-think_design.toml
ALPHA_FILE=results/execution/cs0_alpha_selection.json
DATASETS=PM,CU,Do,ML,CS,EE
NAIVE_DATASETS=CU,Do,ML,CS,EE
TASKS=diamond,tailed-triangle

T_DESIGN=cs11_node_generic_sim_4node
T_GT=cs11_gt_select_r1000_u1
T_REL=cs11_release_u1
T_NAIVE=naive_qwen3-8b_cs11_r20

run() {
  local rev; rev=$(git rev-parse --short HEAD)$(git -C "$(git rev-parse --show-toplevel)" diff --quiet HEAD || echo "-dirty")
  printf '%s git=%s cwd=%s VLLM_CURATOR_BASE_URL=%s %s\n' "$(date -u +%FT%TZ)" "$rev" "$(pwd)" "$VLLM_CURATOR_BASE_URL" "$*" >> "$LOG"
  echo "+ $*"
  "$@"
}
done_or_reset() {  # $1 dir, $2 file written last: 0 if finished; a partial dir is moved aside (return 1)
  [ -f "$1/$2" ] && return 0
  if [ -d "$1" ]; then
    local aside; aside="$1.incomplete-$(date -u +%Y%m%dT%H%M%SZ)"
    echo "incomplete $1 -> $aside" >&2
    mv "$1" "$aside"
  fi
  return 1
}
alpha() {
  [ -f "$ALPHA_FILE" ] || { echo "missing $ALPHA_FILE (run_cscwd.sh cs0-alpha)" >&2; exit 1; }
  "$PY" -c "import json; print(json.load(open('$ALPHA_FILE'))['alpha'])"
}
maxlen() {
  curl -sf -m 5 "$URL_8B/models" 2>/dev/null \
    | "$PY" -c 'import json, sys; print(json.load(sys.stdin)["data"][0].get("max_model_len") or "")' 2>/dev/null || true
}
wait_server() {
  local k=0 l
  until [ "$(maxlen)" = "$MAXLEN" ]; do
    l=$(maxlen)
    if [ $((k % 30)) = 0 ]; then
      if [ -n "$l" ]; then echo "[cs11] $URL_8B serves max_model_len $l, need $MAXLEN (start it with: scripts/run_cs11.sh serve)" >&2
      else echo "[cs11] $(date +%T) waiting for $URL_8B"; fi
    fi
    k=$((k + 1)); sleep 10
  done
}
privacy_guard() {
  "$PY" - "$1" <<'EOF' || { echo "PRIVACY CHECK FAILED in $1: stop and report this directory" >&2; exit 3; }
import json, sys
from pathlib import Path
cert = Path(sys.argv[1]) / "certification_ablation" / "summary.json"
bad = sum(row.get("certificate_unsound") or 0 for row in json.loads(cert.read_text())["table"]) if cert.exists() else 0
print(f"privacy guard {sys.argv[1]}: {bad} problem(s)")
sys.exit(1 if bad else 0)
EOF
}
server_errors() {
  [ -f "$1/errors.jsonl" ] || { echo 0; return; }
  grep -cE 'APIConnectionError|Connection error|InternalServerError|ServiceUnavailable|Connection refused' "$1/errors.jsonl" || true
}
design_args() {  # the CS9 command line (run_cs9.sh design_args generic) plus --sim-useless 0
  echo --runs 100 --eps "$EPS" --seed 0 --noisy-gate --design-concurrency 8 \
    --provider vllm --config "$CFG_DESIGN" --curator-model Qwen3-8B --temperature 0.6 \
    --node-bounds --clip-alpha "$(alpha)" --prompt generic --select simulated --own-row-check --tighten 1 \
    --sim-useless 0
}
design_stage() {
  local t=$T_DESIGN d="results/dsl_eval/$T_DESIGN" n crash=0
  for attempt in 1 2; do
    until [ -f "$d/table.md" ]; do
      wait_server
      if [ -f "$d/manifest.json" ]; then
        # shellcheck disable=SC2046
        run "$PY" scripts/run_dsl_design_eval.py $(design_args) --tag "$t" --datasets "$DATASETS" --tasks "$TASKS" \
          --designs 20 --resume && continue
      else
        done_or_reset "$d" table.md || true
        # shellcheck disable=SC2046
        run "$PY" scripts/run_dsl_design_eval.py $(design_args) --tag "$t" --datasets "$DATASETS" --tasks "$TASKS" \
          --designs 20 && continue
      fi
      crash=$((crash + 1))
      [ "$crash" -ge 3 ] && { echo "[cs11] $t crashed $crash times: stop" >&2; exit 7; }
      echo "[cs11] $(date -u +%FT%TZ) $t crashed (attempt $crash); resuming in 60 s" >&2
      sleep 60
    done
    echo "done: $t"
    n=$(server_errors "$d")
    if [ "$n" -gt 0 ]; then
      [ "$attempt" = 2 ] && { echo "[cs11] $t lost the server again ($n errors): stop, see $d/errors.jsonl" >&2; exit 6; }
      echo "[cs11] $t lost the server ($n connection errors): moving it aside and redoing it" >&2
      mv "$d" "$d.serverdown-$(date -u +%Y%m%dT%H%M%SZ)"
      continue
    fi
    break
  done
  if [ ! -f "$d/certification_ablation/table.md" ]; then
    if "$PY" - "$d" <<'EOF'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
designs, transcripts = p / "designs.jsonl", p / "transcripts.jsonl"
need = sum(int(json.loads(line)["llm_calls"]) for line in designs.open(encoding="utf-8")) if designs.exists() else 0
have = sum(1 for line in transcripts.open(encoding="utf-8") if line.strip()) if transcripts.exists() else 0
sys.exit(0 if have >= need else 1)
EOF
    then
      run "$PY" scripts/analyze_design_certification.py "$d"
    else
      run "$PY" scripts/analyze_design_certification.py "$d" --allow-missing
    fi
  fi
  privacy_guard "$d"
}

cmd=${1:-}
case $cmd in
  serve) exec bash scripts/run_cs9.sh serve ;;

  check)
    run "$PY" -m pytest tests/test_extension.py tests/test_dsl.py tests/test_selection.py tests/test_design_checks.py \
      -q -p no:cacheprovider ;;

  dry)
    # shellcheck disable=SC2046
    {
      run "$PY" scripts/run_dsl_design_eval.py $(design_args) --datasets "$DATASETS" --tasks "$TASKS" --designs 20 --dry-run
      run "$PY" scripts/run_naive_llm.py --datasets "$NAIVE_DATASETS" --tasks "$TASKS" --runs 20 --eps "$EPS" --dry-run
    } ;;

  design) design_stage ;;

  code)
    if done_or_reset "results/execution/$T_GT" table.md; then echo "done: $T_GT"; exit 0; fi
    export OMP_NUM_THREADS=1
    run "$PY" scripts/run_gt_select.py --runs 1000 --workers "$WORKERS" --eps "$EPS" --seed 0 --sim-useless 1 \
      --clip-alpha "$(alpha)" --datasets "$DATASETS" --tasks "$TASKS" --tag "$T_GT" ;;

  release)
    [ -f "results/dsl_eval/$T_DESIGN/table.md" ] || { echo "[cs11] run the design stage first" >&2; exit 1; }
    if done_or_reset "results/execution/$T_REL" summary.json; then echo "done: $T_REL"; exit 0; fi
    export OMP_NUM_THREADS=1
    run "$PY" scripts/apply_release_threshold.py "results/dsl_eval/$T_DESIGN" --useless 1.0 --workers "$WORKERS" \
      --tag "$T_REL" ;;

  naive)
    if done_or_reset "results/execution/$T_NAIVE" table.md; then echo "done: $T_NAIVE"; exit 0; fi
    wait_server
    run "$PY" scripts/run_naive_llm.py --provider vllm --config "$NAIVE_CONFIG" --curator-model Qwen3-8B \
      --node-model Qwen3-8B --datasets "$NAIVE_DATASETS" --tasks "$TASKS" --runs 20 --eps "$EPS" --seed 0 \
      --tag "$T_NAIVE" ;;

  summary)
    "$0" release
    "$0" code
    run "$PY" scripts/summarize_cs11.py --design "$T_DESIGN" --release "$T_REL" --gt "$T_GT" --naive "$T_NAIVE" \
      --out results/reports/cs11_summary.md > /dev/null
    echo "wrote results/reports/cs11_summary.md" ;;

  all)
    echo "[cs11] $(date -u +%FT%TZ) start"
    for stage in check dry design release code naive summary; do
      echo "[cs11] $(date -u +%FT%TZ) $stage"
      "$0" "$stage"
    done
    echo "[cs11] $(date -u +%FT%TZ) done"
    echo "  summary: results/reports/cs11_summary.md" ;;

  *)
    sed -n '2,28p' "$0"; exit 2 ;;
esac
