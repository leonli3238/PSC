"""Effect of the privacy budget: average relative error vs ε for PSC, GT-PSC, GT-DSL and CertiCount.

Panels follow the PSC paper's Figure 2: one row per dataset (CU, Do), one column per task
(triangle, degree, 2-star, 3-star). Error bars are 95% intervals: over runs for PSC / GT-PSC / GT-DSL,
over designs for CertiCount (runs of a design are averaged first, as in plot_psc_comparison.py).

Inputs (all pure JSONL, no model service needed):
  --psc-dir   psc/results/exp2/<tag>            PSC runs.jsonl (method/dataset/task/eps/estimate/truth)
  --code-dir  results/execution/<tag>           GT-PSC + GT-DSL from run_execution_compare.py
  --cc-dir    results/execution/<tag>           CertiCount replay from replay_certicount_eps.py

    ../.venv/bin/python scripts/plot_eps_sweep.py \
        --psc-dir ../psc/results/exp2/cudo_psc_qwen3_eps_sweep_r10 \
        --code-dir results/execution/cudo_code_eps5_r1000 \
        --cc-dir results/execution/cc_replay_cudo_eps5_r100

Missing (dataset, task, eps, method) combinations are reported and skipped instead of aborting.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "psc"))

from certicount import DATA_DIR  # noqa: E402
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402

DATASETS = ("CU", "Do")
TASKS = ("triangle", "degree", "2-star", "3-star")
METHODS = ("PSC", "GT-PSC", "GT-DSL", "CertiCount")
STYLE = {"PSC": ("#1f77b4", "o", "-"), "GT-PSC": ("#ff7f0e", "s", "--"),
         "GT-DSL": ("#2ca02c", "^", "-."), "CertiCount": ("#d62728", "D", "-")}


def jsonl(path: Path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def mean_ci(values):
    v = np.asarray(values, dtype=float)
    if len(v) == 0:
        return None, None
    m = float(v.mean())
    ci = float(1.96 * v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else 0.0
    return m, ci


def collect(args):
    """data[method][(dataset, task)][eps] -> (mean, ci95, n_units)."""
    data = {m: defaultdict(dict) for m in METHODS}
    missing = []
    sizes = {}
    for ds in DATASETS:
        recs = load_dataset(DATA_DIR, ds)
        for task in TASKS:
            sizes[(ds, task)] = recs[task].vertex_num

    def add_runs(method, path, mode=None):
        if not path.exists():
            missing.append(f"{method}: {path} not found")
            return
        vals = defaultdict(list)
        for r in jsonl(path):
            key = (r["dataset"], r["task"])
            if key[0] not in DATASETS or key[1] not in TASKS:
                continue
            if mode is not None and r.get("method") != mode:
                continue
            if r.get("estimate") is None or r.get("truth") is None:
                continue
            vals[(key, r["eps"])].append(relative_error(r["estimate"], r["truth"], sizes[key]))
        for (key, eps), v in vals.items():
            m, ci = mean_ci(v)
            data[method][key][eps] = (m, ci, len(v))

    if args.psc_dir:
        add_runs("PSC", Path(args.psc_dir) / "runs.jsonl", mode="PSC")
    if args.code_dir:
        code = Path(args.code_dir) / "runs.jsonl"
        add_runs("GT-PSC", code, mode="GT-PSC")
        add_runs("GT-DSL", code, mode="GT-DSL")
    if args.cc_dir:
        path = Path(args.cc_dir) / "runs.jsonl"
        if not path.exists():
            missing.append(f"CertiCount: {path} not found")
        else:
            per_design = defaultdict(list)
            for r in jsonl(path):
                key = (r["dataset"], r["task"])
                if key[0] not in DATASETS or key[1] not in TASKS:
                    continue
                per_design[(key, r["eps"], r["design"])].append(r["relative_error"])
            vals = defaultdict(list)
            for (key, eps, _), v in per_design.items():
                vals[(key, eps)].append(float(np.mean(v)))
            for (key, eps), v in vals.items():
                m, ci = mean_ci(v)
                data["CertiCount"][key][eps] = (m, ci, len(v))
    return data, missing


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--psc-dir", default=None)
    ap.add_argument("--code-dir", default=None)
    ap.add_argument("--cc-dir", default=None)
    ap.add_argument("--out", default=str(ROOT / "results" / "figures" / "eps_sweep"))
    ap.add_argument("--no-plot", action="store_true")
    args = ap.parse_args()

    data, missing = collect(args)
    for m in missing:
        print(f"[warn] {m}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    lines = ["# Effect of the privacy budget (average relative error)", "",
             "| dataset | task | method | eps | mean | ci95 | units |", "|---|---|---|---|---|---|---|"]
    payload = {}
    for ds in DATASETS:
        for task in TASKS:
            for method in METHODS:
                for eps, (m, ci, n) in sorted(data[method][(ds, task)].items()):
                    lines.append(f"| {ds} | {task} | {method} | {eps} | {m:.4f} | {ci:.4f} | {n} |")
                    payload[f"{ds}/{task}/{method}/{eps}"] = {"mean": m, "ci95": ci, "units": n}
    (out / "table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "data.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if not args.no_plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(len(DATASETS), len(TASKS), figsize=(16, 6.5), sharex=True)
        for i, ds in enumerate(DATASETS):
            for j, task in enumerate(TASKS):
                ax = axes[i][j]
                for method in METHODS:
                    pts = sorted(data[method][(ds, task)].items())
                    if not pts:
                        continue
                    eps = [p[0] for p in pts]
                    mean = [p[1][0] for p in pts]
                    ci = [p[1][1] for p in pts]
                    color, marker, ls = STYLE[method]
                    ax.errorbar(eps, mean, yerr=ci, color=color, marker=marker, linestyle=ls,
                                linewidth=1.6, markersize=4, capsize=3, label=method)
                ax.set_title(f"{ds} / {task}")
                ax.set_xlabel(r"privacy budget $\varepsilon$")
                if j == 0:
                    ax.set_ylabel("avg relative error")
                ax.grid(alpha=0.3)
        handles, labels = axes[0][0].get_legend_handles_labels()
        if handles:
            fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False)
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        fig.savefig(out / "fig_eps_sweep.pdf", bbox_inches="tight")
        fig.savefig(out / "fig_eps_sweep.png", dpi=200, bbox_inches="tight")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
