"""CS11 summary: two 4-node counts whose answer is not tied to n or m (diamond, tailed-triangle).

Why CS11: the CS9 extension tasks triangle-node (<= n) and triangle-edge (<= m) are saturated on most
datasets, so a Naive answer of about n (or about the number of edges it sees) is already close and
"Naive (LLM)" can beat CertiCount by guessing. Section 0 measures this with two answers that need no counting:
``Guess-n`` (answer n) and ``Guess-m'`` (answer the edge count of the RR noisy graph the Naive model receives).

Every method answers every query (end-to-end, the main reading):

* ``CertiCount``: the design runs of ``--design`` (made with ``--sim-useless 0``) under the CS9 release rule
  (threshold 1.0 on the design-time simulated score), re-applied exactly by ``apply_release_threshold.py``
  (``--release``). A design without a usable certified program returns the data-independent answer 0, which
  needs no privacy budget (relative error 1); so does a design whose curator wrote no certified program.
* ``GT-Select``: the same rule with the reference programs (``--gt``, run_gt_select.py --sim-useless 1).
* ``Naive (Qwen3-8B)``: run_naive_llm.py; a reply without a usable number is scored as the answer 0.
* ``GT-Naive``: the exact count on the same RR noisy graph.

Section 3 gives the conditional readings (released designs only, answered Naive runs only, always release).

    ../.venv/bin/python scripts/summarize_cs11.py --out results/reports/cs11_summary.md
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import certicount  # noqa: E402,F401
from certicount import DATA_DIR  # noqa: E402
from certicount.artifacts import markdown_table  # noqa: E402
from certicount.dsl.quality import task_record  # noqa: E402
from psc.dp import build_noisy_graph, naive_budget  # noqa: E402
from psc.experiments import run_rng  # noqa: E402
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402
from summarize_cs9 import Arm, cluster_se, load_json, load_jsonl, verdict  # noqa: E402

RES = ROOT / "results"
DATASETS = ("PM", "CU", "Do", "ML", "CS", "EE")
TASKS = ("diamond", "tailed-triangle")
SCREEN_TASKS = ("triangle-node", "triangle-edge", "degree-ge3", "open-wedge", "triangle", *TASKS)


# ------------------------------------------------------------------ section 0
def saturation_rows(eps: float, seed: int, runs: int) -> list[dict]:
    out = []
    for ds in DATASETS:
        recs = load_dataset(str(DATA_DIR), ds)
        g = next(iter(recs.values())).graph()
        noisy_m = [build_noisy_graph(g, naive_budget(eps).eps1, run_rng(seed, i)).m for i in range(runs)]
        for task in SCREEN_TASKS:
            truth = float(task_record(recs, ds, task).answer)
            out.append({"task": task, "dataset": ds, "n": g.n, "m": g.m, "truth": truth,
                        "truth_per_n": truth / g.n, "truth_per_m": truth / g.m,
                        "Guess-n": relative_error(float(g.n), truth, g.n),
                        "Guess-m'": float(np.mean([relative_error(float(x), truth, g.n) for x in noisy_m]))})
    return out


def screen_verdict(rows: list[dict], task: str, cut: float = 0.5) -> dict:
    sub = [r for r in rows if r["task"] == task]
    sat = [r["dataset"] for r in sub if min(r["Guess-n"], r["Guess-m'"]) < cut]
    return {"task": task, "datasets": len(sub), f"guess_within_{cut:g}": len(sat), "saturated_on": ",".join(sat) or "-",
            "min_guess_RE": min(min(r["Guess-n"], r["Guess-m'"]) for r in sub),
            "median_truth_per_n": float(np.median([r["truth_per_n"] for r in sub]))}


# ------------------------------------------------------------------ loading
def by_cell(rows: list[dict]) -> dict[tuple, list[dict]]:
    out: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        out[(r["dataset"], r["task"])].append(r)
    return out


def mean(v) -> float | None:
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None


def paired(cc: list[dict], ref: dict[int, float]) -> tuple[float | None, float | None]:
    """Mean of RE(CertiCount) - RE(reference) over (design, run) pairs, two-way clustered se."""
    pairs = [(r, ref[r["run"]]) for r in cc if r["run"] in ref]
    if not pairs:
        return None, None
    d = np.array([a["relative_error"] - b for a, b in pairs])
    return float(d.mean()), cluster_se(d, [a["design"] for a, _ in pairs], [a["run"] for a, _ in pairs])


def wide(idx: dict, methods: list[tuple[str, str]], tasks: tuple[str, ...], fmt: str = "{:.4f}") -> str:
    lines = ["| Task | Method | " + " | ".join(DATASETS) + " | Avg. |", "|" + "---|" * (len(DATASETS) + 3)]
    for task in tasks:
        for label, col in methods:
            vals = [idx.get((ds, task), {}).get(col) for ds in DATASETS]
            fin = [v for v in vals if isinstance(v, (int, float)) and math.isfinite(v)]
            if not fin:
                continue
            cells = [("-" if v is None else fmt.format(v)) if not isinstance(v, str) else v for v in vals]
            lines.append(f"| {task} | {label} | " + " | ".join(cells) + f" | {fmt.format(np.mean(fin))} |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", default="cs11_node_generic_sim_4node", help="dsl_eval tag (made with --sim-useless 0)")
    ap.add_argument("--release", default="cs11_release_u1", help="apply_release_threshold.py tag (threshold 1.0)")
    ap.add_argument("--gt", default="cs11_gt_select_r1000_u1", help="run_gt_select.py tag (--sim-useless 1)")
    ap.add_argument("--naive", default="naive_qwen3-8b_cs11_r20", help="comma separated run_naive_llm.py tags")
    ap.add_argument("--eps", type=float, default=2.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--screen-runs", type=int, default=20)
    ap.add_argument("--out", default=str(RES / "reports" / "cs11_summary.md"))
    a = ap.parse_args()

    screen = saturation_rows(a.eps, a.seed, a.screen_runs)
    arm = Arm((a.design,))
    rel = by_cell(load_jsonl(RES / "execution" / a.release / "runs.jsonl"))
    rel_designs = by_cell(load_jsonl(RES / "execution" / a.release / "designs.jsonl"))
    gt_runs = by_cell(load_jsonl(RES / "execution" / a.gt / "runs.jsonl"))
    gt_main = {(r["dataset"], r["task"]): r for r in (load_json(RES / "execution" / a.gt / "summary.json") or {}).get("main", [])}
    naive_tags = [t for t in a.naive.split(",") if t]
    naive = by_cell([r for t in naive_tags for r in load_jsonl(RES / "execution" / t / "runs.jsonl")])
    missing = [t for t, p in ((a.design, RES / "dsl_eval" / a.design / "table.md"),
                              (a.release, RES / "execution" / a.release / "summary.json"),
                              (a.gt, RES / "execution" / a.gt / "table.md"),
                              *((t, RES / "execution" / t / "table.md") for t in naive_tags)) if not p.exists()]

    rows = []
    for task in TASKS:
        for ds in DATASETS:
            key = (ds, task)
            sc = next(s for s in screen if s["task"] == task and s["dataset"] == ds)
            truth, n = sc["truth"], sc["n"]
            zero = relative_error(0.0, truth, n)
            r = {"dataset": ds, "task": task, "n": n, "truth": truth, "truth_per_n": sc["truth_per_n"],
                 "Guess-n": sc["Guess-n"], "Guess-m'": sc["Guess-m'"], "Answer-0": zero}
            # GT references, refused GT-Select -> 0
            g = sorted(gt_runs.get(key, []), key=lambda x: x["run"])
            if g:
                gn = {x["run"]: x["GT-Naive"]["relative_error"] for x in g}
                gs = {x["run"]: (x["GT-Select"]["relative_error"] if x["GT-Select"] else zero) for x in g}
                r.update({"GT-Naive": mean(gn.values()), "GT-Select": mean(gs.values()),
                          "gt_choice": gt_main.get(key, {}).get("design_choice"),
                          "GT-Rows": gt_main.get(key, {}).get("GT-Rows"),
                          "GT-DSL-node": gt_main.get(key, {}).get("GT-DSL-node")})
            # CertiCount end-to-end
            cc = rel.get(key, [])
            if cc:
                dsg = rel_designs.get(key, [])
                r.update({"CertiCount": mean(x["relative_error"] for x in cc),
                          "CertiCount (released only)": mean(x["relative_error"] for x in cc if x["released"]),
                          "release_rate": float(np.mean([d["released"] for d in dsg])) if dsg else None,
                          "designs": len(dsg),
                          "certified_rate": float(np.mean([d["candidates"] > 0 for d in dsg])) if dsg else None})
                if g:
                    r["cc_minus_naive"], r["se_naive_cl"] = paired(cc, gn)
                    r["cc_minus_select"], r["se_select_cl"] = paired(cc, gs)
                    r["vs_naive"] = verdict(r["cc_minus_naive"], r["se_naive_cl"])
                    r["vs_select"] = verdict(r["cc_minus_select"], r["se_select_cl"])
            raw = arm.runs.get(key, [])
            if raw:
                v = [x["relative_error"] for x in raw]
                r.update({"Always release (mean)": mean(v), "Always release (median)": float(np.median(v))})
            # Naive (LLM): no usable answer -> 0
            nv = naive.get(key, [])
            if nv:
                ok = [x for x in nv if x["relative_error"] is not None]
                r.update({"Naive (Qwen3-8B)": mean(x["relative_error"] if x["relative_error"] is not None else zero
                                                   for x in nv),
                          "Naive (answered only)": mean(x["relative_error"] for x in ok),
                          "answered": f"{len(ok)}/{len(nv)}", "answer_rate": len(ok) / len(nv),
                          "GT-Naive (Naive runs)": mean(x["gt_naive_relative_error"] for x in nv),
                          "Naive - GT-Naive": mean(x["relative_error"] - x["gt_naive_relative_error"] for x in ok)})
            rows.append(r)
    idx = {(r["dataset"], r["task"]): r for r in rows}

    md = ["# CS11: diamond and tailed-triangle (per-node architecture, ε = 2, Qwen3-8B)", "",
          "Mean relative error `|f̂ − f| / max(f, 0.001 n)`, lower is better. The answer 0 scores exactly 1. "
          "Every method answers every query: CertiCount and GT-Select return 0 when the release rule (CS9: "
          "design-time simulated score < 1) admits no certified program; Naive is scored 0 when its reply has no "
          "usable number.", ""]
    if missing:
        md += ["Missing result directories (not run yet or not finished): " + ", ".join(f"`{t}`" for t in missing), ""]

    md += ["## 0. Saturation screen: how far do answers without counting get?", "",
           f"`Guess-n`: answer n; `Guess-m'`: answer the edge count of the RR noisy graph (ε = {a.eps:g}, the Naive "
           f"model's input; mean over runs 0..{a.screen_runs - 1}). `saturated_on`: datasets where one of the two "
           "guesses is within 0.5.", "",
           markdown_table([screen_verdict(screen, t) for t in SCREEN_TASKS],
                          ["task", "datasets", "guess_within_0.5", "saturated_on", "min_guess_RE", "median_truth_per_n"]),
           "", "<details><summary>per dataset</summary>", "",
           markdown_table(screen, ["task", "dataset", "n", "m", "truth", "truth_per_n", "truth_per_m", "Guess-n",
                                   "Guess-m'"]),
           "", "</details>", ""]

    md += ["## 1. Main table (end-to-end)", "",
           "`Naive (Qwen3-8B)`: PM not run (its noisy edge list exceeds the 32k context). `GT-*`: code references, "
           "1000 runs; `CertiCount`: 20 designs x 100 runs (runs 0..99 share the noise of GT runs 0..99). "
           "`release rate`: share of the 20 designs that release a program (the rest answer 0).", "",
           wide(idx, [("Naive (Qwen3-8B)", "Naive (Qwen3-8B)"), ("GT-Naive", "GT-Naive"), ("GT-Select", "GT-Select"),
                      ("CertiCount", "CertiCount")], TASKS), "",
           wide(idx, [("CertiCount release rate", "release_rate"), ("GT-Select choice", "gt_choice")], TASKS,
                fmt="{:.2f}"), ""]

    md += ["## 2. CertiCount paired with the code references (same run indices)", "",
           "`cc_minus_*` = mean over (design, run) of RE(CertiCount) − RE(reference); `se_*_cl` two-way clustered by "
           "design and run index; `vs_*`: `better` / `worse` outside ±1.96·se_cl, else `n.s.`.", "",
           markdown_table(rows, ["dataset", "task", "n", "truth", "truth_per_n", "designs", "certified_rate",
                                 "release_rate", "CertiCount", "GT-Naive", "cc_minus_naive", "se_naive_cl", "vs_naive",
                                 "GT-Select", "cc_minus_select", "se_select_cl", "vs_select"]), ""]
    tally = []
    for ref in ("naive", "select"):
        cells = [r for r in rows if f"vs_{ref}" in r]
        tally.append({"reference": "GT-Naive" if ref == "naive" else "GT-Select", "cells": len(cells),
                      **{k: sum(r[f"vs_{ref}"] == k for r in cells) for k in ("better", "n.s.", "worse")}})
    md += [markdown_table(tally, ["reference", "cells", "better", "n.s.", "worse"]), ""]

    md += ["## 3. Conditional readings", "",
           "`CertiCount (released only)`: runs of the designs that release a program (CS9's reading, with the "
           "release rate of section 1). `Always release`: every certified design releases its best candidate "
           "(`--sim-useless 0`, the raw design run); its mean is dominated by single designs with a loose bound "
           "(e.g. a clip to [0, 10^6] in CU tailed-triangle, GS 1.5e8), hence the median. `Naive (answered only)`: "
           "runs with a usable number; `Naive - GT-Naive`: execution error of the model on the same noisy graph.", "",
           wide(idx, [("CertiCount (released only)", "CertiCount (released only)"),
                      ("Always release (mean)", "Always release (mean)"),
                      ("Always release (median)", "Always release (median)"),
                      ("GT-Rows", "GT-Rows"), ("GT-DSL-node", "GT-DSL-node"),
                      ("Naive (answered only)", "Naive (answered only)"), ("Naive - GT-Naive", "Naive - GT-Naive"),
                      ("Naive answer rate", "answer_rate"), ("Guess-n", "Guess-n"), ("Guess-m'", "Guess-m'")], TASKS),
           ""]

    fab = []
    for task in TASKS:
        for ds in DATASETS:
            ans = [x["estimate"] for x in naive.get((ds, task), []) if x["relative_error"] is not None]
            if not ans:
                continue
            vals, counts = np.unique(np.round(ans, 6), return_counts=True)
            order = np.argsort(-counts)
            fab.append({"task": task, "dataset": ds, "truth": idx[(ds, task)]["truth"], "answered": len(ans),
                        "modal_answer": float(vals[order[0]]), "modal_share": float(counts[order[0]] / len(ans)),
                        "distinct_answers": len(vals), "median_answer": float(np.median(ans)),
                        "top_answers": ", ".join(f"{vals[i]:g} x{counts[i]}" for i in order[:4])})
    if fab:
        md += ["### 3b. What the Naive model answers", "",
               "The same few numbers on every dataset, whatever the truth (n from 49 to 143, truth from 52 to 34384): "
               "the replies describe the counting procedure and then state a number without carrying it out. Its "
               "error near 1 comes from answers far below the truth, not from counting.", "",
               markdown_table(fab, ["task", "dataset", "truth", "answered", "modal_answer", "modal_share",
                                    "distinct_answers", "median_answer", "top_answers"]), ""]

    if arm.tags:
        md += ["## 4. Certification and model errors", "",
               "`certificate_unsound` must be 0 (run_cs11.sh stops otherwise).", "",
               markdown_table(arm.cert(), ["tag", "core", "drafts", "accepted", "certificate_unsound",
                                           "uncertified_violations", "api_errors", "ablation"]), ""]

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
