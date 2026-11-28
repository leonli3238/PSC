"""Naive (Qwen3-8B, thinking) next to Naive (non-thinking), GT-Naive, the expert program and CertiCount.

Tasks: the comparison tasks degree / 2-star / 3-star / triangle and the extension tasks open-wedge /
degree-ge3 / tailed-triangle. Reads result directories only (GT-Naive of degree / 2-star / 3-star is
recomputed, 1000 runs, CPU).

Every method answers every query (end-to-end): a Naive run without a usable number (no ``\\boxed{}`` after
``</think>``, reasoning cut off by the context window, degenerate) is scored as the answer 0 (relative error 1);
so is a CertiCount design that is not accepted or not released, and a refused GT-Select run.

Sources:

* ``Naive (think)``: ``--think`` (run_naive_llm.py, configs/vllm_qwen3-8b-think_naive.toml,
  --max-tokens 17500 --think-budget 13000; the settings are read from its manifest)
* ``Naive (no think)``: the non-thinking runs of results/reports/cs9_naive_llm.md and CS11 (open-wedge,
  degree-ge3, tailed-triangle only; no non-thinking run exists for the comparison tasks)
* ``GT-Naive``: exact count on the RR noisy graph, runs 0..999 (cs9 / cs11 GT runs, recomputed for the k-stars)
* ``Expert program``: GT-Select (cs9_gt_select_r1000, cs11_gt_select_r1000_u1); degree / 2-star / 3-star have
  one private program and no release choice, so the paired GT-DSL-node of cs10_node_generic_sim_kstar
* ``CertiCount``: generic (zero-shot) prompt core: cs10_node_generic_sim_kstar (k-stars),
  cs9_node_generic_sim_tri_ow (triangle, open-wedge), cs9_node_generic_sim_ext (degree-ge3), CS11 under the
  CS9 release rule (tailed-triangle)

    ../.venv/bin/python scripts/summarize_naive_think.py --out results/reports/naive_think_summary.md
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import certicount  # noqa: E402,F401
from certicount import DATA_DIR  # noqa: E402
from certicount.artifacts import markdown_table  # noqa: E402
from certicount.dsl.ground_truth import gt_naive  # noqa: E402
from certicount.dsl.quality import task_record  # noqa: E402
from psc.experiments import run_rng  # noqa: E402
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402
import summarize_ext_methods as sem  # noqa: E402
from summarize_cs9 import load_jsonl  # noqa: E402

RES = ROOT / "results"
DATASETS = ("PM", "CU", "Do", "ML", "CS", "EE")
COMMON = ("CU", "Do", "ML", "CS", "EE")
KSTAR = ("degree", "2-star", "3-star")
TASKS = (*KSTAR, "triangle", "open-wedge", "degree-ge3", "tailed-triangle")
GT_SELECT = {"triangle": "cs9_gt_select_r1000", "open-wedge": "cs9_gt_select_r1000",
             "degree-ge3": "cs9_gt_select_r1000", "tailed-triangle": "cs11_gt_select_r1000_u1"}
CC_DESIGN = {**{t: "cs10_node_generic_sim_kstar" for t in KSTAR}, "triangle": "cs9_node_generic_sim_tri_ow",
             "open-wedge": "cs9_node_generic_sim_tri_ow", "degree-ge3": "cs9_node_generic_sim_ext"}
CC_RELEASE = {"tailed-triangle": "cs11_release_u1"}
NAIVE_NOTHINK = (
    ("naive_qwen3-8b_all5_r20_eps2_v5", ("CU", "Do", "ML", "CS"), ("open-wedge", "degree-ge3")),
    ("naive_qwen3-8b_ee_r20_v5", ("EE",), ("open-wedge", "degree-ge3")),
    ("naive_qwen3-8b_fill_deg_r20", COMMON, ("degree-ge3",)),
    ("naive_qwen3-8b_cs11_r20", COMMON, ("tailed-triangle",)),
)
GT_RUNS = 1000


def truths() -> dict[tuple, tuple[float, int]]:
    out = {}
    for ds in DATASETS:
        recs = load_dataset(str(DATA_DIR), ds)
        for task in TASKS:
            rec = task_record(recs, ds, task)
            out[(ds, task)] = (float(rec.answer), rec.vertex_num)
    return out


def _gt_naive_cell(ds: str, task: str, runs: int) -> tuple[str, str, list[float]]:
    rec = task_record(load_dataset(str(DATA_DIR), ds), ds, task)
    g, f, n = rec.graph(), float(rec.answer), rec.vertex_num
    return ds, task, [relative_error(gt_naive(g, task, 2.0, run_rng(0, i)), f, n) for i in range(runs)]


def gt_naive_all(workers: int) -> dict[tuple, float]:
    out = {}
    for task, tag in GT_SELECT.items():
        for r in load_jsonl(RES / "execution" / tag / "runs.jsonl"):
            if r["task"] == task:
                out.setdefault((r["dataset"], task), []).append(r["GT-Naive"]["relative_error"])
    with ProcessPoolExecutor(workers) as ex:
        for ds, task, v in ex.map(_gt_naive_cell, *zip(*[(d, t, GT_RUNS) for d in DATASETS for t in KSTAR])):
            out[(ds, task)] = v
    return {k: float(np.mean(v)) for k, v in out.items()}


def expert(truth: dict) -> dict[tuple, float]:
    out = {}
    for task, tag in GT_SELECT.items():
        acc = defaultdict(list)
        for r in load_jsonl(RES / "execution" / tag / "runs.jsonl"):
            if r["task"] == task:
                f, n = truth[(r["dataset"], task)]
                acc[r["dataset"]].append(r["GT-Select"]["relative_error"] if r["GT-Select"] else relative_error(0.0, f, n))
        out.update({(ds, task): float(np.mean(v)) for ds, v in acc.items()})
    per_run = defaultdict(dict)
    for r in load_jsonl(RES / "dsl_eval" / CC_DESIGN["degree"] / "runs.jsonl"):
        if r["task"] in KSTAR:
            per_run[(r["dataset"], r["task"])][r["run"]] = r["gt_dsl_relative_error"]
    out.update({k: float(np.mean(list(v.values()))) for k, v in per_run.items()})
    return out


def naive_rows(tags) -> dict[tuple, list[dict]]:
    out: dict[tuple, dict[int, dict]] = defaultdict(dict)
    for tag, dss, tasks in tags:
        fresh: dict[tuple, dict[int, dict]] = defaultdict(dict)
        for r in load_jsonl(RES / "execution" / tag / "runs.jsonl"):
            if r["dataset"] in dss and r["task"] in tasks:
                fresh[(r["dataset"], r["task"])][r["run"]] = r
        out.update(fresh)
    return {k: list(v.values()) for k, v in out.items()}


def naive_cell(rows: list[dict], f: float, n: int) -> dict:
    zero = relative_error(0.0, f, n)
    ok = [r for r in rows if r["relative_error"] is not None]
    est = [r["estimate"] for r in ok]
    c = {"e2e": float(np.mean([r["relative_error"] if r["relative_error"] is not None else zero for r in rows])),
         "answered": len(ok) / len(rows), "runs": len(rows),
         "cond": float(np.mean([r["relative_error"] for r in ok])) if ok else None,
         "minus_gt": float(np.mean([r["relative_error"] - r["gt_naive_relative_error"] for r in ok])) if ok else None,
         "median_est": float(np.median(est)) if est else None,
         "within2x": float(np.mean([f / 2 <= e <= 2 * f for e in est])) if est else None}
    if est:
        vals, counts = np.unique(np.round(est, 6), return_counts=True)
        c["modal"], c["modal_share"] = float(vals[counts.argmax()]), float(counts.max() / len(est))
    if rows and "think_cut" in rows[0]:
        c["cut"] = float(np.mean([bool(r.get("think_cut")) for r in rows]))
        c["think_tokens"] = float(np.median([(r.get("think_chars") or 0) for r in rows]))
    if rows and "think_forced" in rows[0]:
        c["forced"] = float(np.mean([bool(r.get("think_forced")) for r in rows]))
    return c


def slope(cells: dict, task: str, method: str, truth: dict) -> float | None:
    pts = [(truth[(ds, task)][0], cells[(ds, task)][method].get("median_est")) for ds in COMMON
           if method in cells.get((ds, task), {})]
    pts = [(f, e) for f, e in pts if e is not None]
    if len(pts) < 3:
        return None
    x, y = np.log(np.array([p[0] for p in pts]) + 1), np.log(np.maximum(np.array([p[1] for p in pts]), 0) + 1)
    return float(np.polyfit(x, y, 1)[0]) if np.ptp(x) > 0 else None


def wide(rows: dict, methods: list[tuple[str, str]], fmt: str = "{:.4f}") -> str:
    lines = ["| Task | Method | " + " | ".join(DATASETS) + " | Avg. (CU-EE) |", "|" + "---|" * (len(DATASETS) + 3)]
    for task in TASKS:
        for label, col in methods:
            vals = [rows.get((ds, task), {}).get(col) for ds in DATASETS]
            if all(v is None for v in vals):
                continue
            common = [rows.get((ds, task), {}).get(col) for ds in COMMON]
            avg = fmt.format(np.mean(common)) if all(v is not None for v in common) else "-"
            lines.append(f"| {task} | {label} | " + " | ".join("-" if v is None else fmt.format(v) for v in vals)
                         + f" | {avg} |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--think", default="naive_qwen3-8b-think_r20")
    ap.add_argument("--workers", type=int, default=18)
    ap.add_argument("--out", default=str(RES / "reports" / "naive_think_summary.md"))
    a = ap.parse_args()

    truth = truths()
    sem.CC_DESIGN_SOURCES.clear()
    sem.CC_DESIGN_SOURCES.update(CC_DESIGN)
    sem.CC_RELEASE_SOURCES.clear()
    sem.CC_RELEASE_SOURCES.update(CC_RELEASE)
    cc, cc_info = sem.cc_runs(truth)
    gtn, exp = gt_naive_all(a.workers), expert(truth)
    think = naive_rows(((a.think, COMMON, TASKS),))
    nothink = naive_rows(NAIVE_NOTHINK)
    think_done = (RES / "execution" / a.think / "table.md").exists()

    cells, flat = {}, {}
    for task in TASKS:
        for ds in DATASETS:
            key = (ds, task)
            f, n = truth[key]
            c = {"think": naive_cell(think[key], f, n) if think.get(key) else {},
                 "nothink": naive_cell(nothink[key], f, n) if nothink.get(key) else {}}
            r = {"GT-Naive": gtn.get(key), "Expert": exp.get(key), "Answer n": relative_error(float(n), f, n)}
            if cc.get(key):
                r["CertiCount"] = float(np.mean([x["relative_error"] for x in cc[key]]))
                r["CC release"] = cc_info[key]["released"] / cc_info[key]["designs"]
            for m, lab in (("think", "Naive (think)"), ("nothink", "Naive (no think)")):
                if c[m]:
                    r[lab] = c[m]["e2e"]
                    r[f"{lab} answered"] = c[m]["answered"]
                    r[f"{lab} cond"] = c[m]["cond"]
                    r[f"{lab} - GT-Naive"] = c[m]["minus_gt"]
                    r[f"{lab} within2x"] = c[m]["within2x"]
                    r[f"{lab} runs"] = c[m]["runs"]
            if c["think"].get("cut") is not None:
                r["think cut"] = c["think"]["cut"]
            if c["think"].get("forced") is not None:
                r["think forced"] = c["think"]["forced"]
            cells[key], flat[key] = c, r

    wins = []
    for m in ("Naive (think)", "Naive (no think)"):
        for task in TASKS:
            pairs = [(flat[(ds, task)]["CertiCount"], flat[(ds, task)][m]) for ds in COMMON
                     if m in flat[(ds, task)] and "CertiCount" in flat[(ds, task)]]
            if pairs:
                wins.append({"Naive": m, "task": task, "cells": len(pairs),
                             "CertiCount lower": sum(c < v for c, v in pairs),
                             "Naive lower": sum(v < c for c, v in pairs)})
    count_rows = []
    for task in TASKS:
        row = {"task": task, "truths (CU..EE)": ", ".join(f"{truth[(ds, task)][0]:g}" for ds in COMMON)}
        for m, lab in (("think", "think"), ("nothink", "no think")):
            meds = [cells[(ds, task)][m].get("median_est") for ds in COMMON]
            if any(v is not None for v in meds):
                row[f"median answer ({lab})"] = ", ".join("-" if v is None else f"{v:g}" for v in meds)
                row[f"slope ({lab})"] = slope(cells, task, m, truth)
        count_rows.append(row)

    manifest = RES / "execution" / a.think / "manifest.json"
    tb = (json.loads(manifest.read_text(encoding="utf-8"))["settings"].get("think_budget")
          if manifest.exists() else None)
    budget = (f"{tb['max_tokens']} output tokens per call (the same for every prompt; it fits the longest EE "
              f"prompt in the 32k context) with Qwen3's thinking budget of {tb['think_budget']} tokens: reasoning "
              "still open at the budget is halted with the official stop-thinking instruction and the model "
              "answers from it (`think forced`)" if tb else
              "each call may use the whole 32k context left after its prompt")
    md = ["# Naive with Qwen3-8B thinking mode (ε = 2)", ""]
    if not think_done:
        n_done = sum(len(v) for v in think.values())
        md += [f"**Partial**: `{a.think}` is still running ({n_done} of {len(COMMON) * len(TASKS) * 20} runs).", ""]
    md += ["Mean relative error `|f̂ − f| / max(f, 0.001 n)`, lower is better; the answer 0 scores exactly 1. "
           "End-to-end: a Naive run without a usable number, a CertiCount design that is not accepted / not "
           "released, and a refused GT-Select run answer 0. Naive: CU–EE × 20 runs (PM's noisy edge list exceeds "
           "the 32k context). `Naive (think)`: Qwen3-8B thinking, temperature 0.6, top_p 0.95, top_k 20, "
           f"{budget}; only the text after `</think>` is parsed. "
           "`Naive (no think)`: the earlier non-thinking runs (temperature 0, 4096 / 8192 output tokens), "
           "extension tasks only. CertiCount: Qwen3-8B thinking curator, generic (zero-shot) prompt core, "
           "20 designs × 100 runs. `Expert program`: GT-Select (degree / k-stars: the paired GT-DSL-node). "
           "`Answer n`: answers the public n, a reference that does not count.", "",
           "## 1. Main table (end-to-end)", "",
           wide(flat, [("Naive (think)", "Naive (think)"), ("Naive (no think)", "Naive (no think)"),
                       ("GT-Naive", "GT-Naive"), ("Expert program", "Expert"), ("CertiCount", "CertiCount"),
                       ("Answer n (reference)", "Answer n")]), "",
           "CertiCount vs Naive, cells (CU–EE) where each mean is lower:", "",
           markdown_table(wins, ["Naive", "task", "cells", "CertiCount lower", "Naive lower"]), "",
           "## 2. Coverage", "",
           "`answered`: runs with a usable number; `think forced`: runs whose reasoning reached the thinking "
           "budget and was halted; `think cut`: runs whose output ended inside `<think>` (no answer); "
           "`CertiCount release`: designs that release a program.", "",
           wide(flat, [("Naive (think) answered", "Naive (think) answered"),
                       ("Naive (think) think forced", "think forced"), ("Naive (think) think cut", "think cut"),
                       ("Naive (no think) answered", "Naive (no think) answered"),
                       ("CertiCount release", "CC release")], fmt="{:.2f}"), "",
           "## 3. Answered runs only", "",
           "`- GT-Naive`: paired mean of RE(Naive) − RE(GT-Naive) on the same noisy graph (the model's execution "
           "error); `within 2x`: share of answers in [f/2, 2f].", "",
           wide(flat, [("Naive (think), answered", "Naive (think) cond"),
                       ("Naive (think) - GT-Naive", "Naive (think) - GT-Naive"),
                       ("Naive (think) within 2x", "Naive (think) within2x"),
                       ("Naive (no think), answered", "Naive (no think) cond"),
                       ("Naive (no think) - GT-Naive", "Naive (no think) - GT-Naive"),
                       ("Naive (no think) within 2x", "Naive (no think) within2x")]), "",
           "## 4. Does the answer follow the data?", "",
           "Median answer per dataset (CU, Do, ML, CS, EE) against the truth; `slope`: log-log slope of the "
           "median answer on the truth over the five datasets (about 1: the answer scales with the graph; about "
           "0: the same number everywhere).", "",
           markdown_table(count_rows, ["task", "truths (CU..EE)", "median answer (think)", "slope (think)",
                                       "median answer (no think)", "slope (no think)"]), ""]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
