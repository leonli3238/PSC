"""Extension tasks of the paper: Naive (Qwen3-8B), GT-Naive, GT-Select and CertiCount on one table.

Default tasks: open-wedge and degree-ge3 (CS9), the extension results reported in the paper. The triangle
indicators (triangle-node / triangle-edge, saturated) and the boundary cases diamond, tailed-triangle (CS11) and
4-cycle (CS9), whose release is decided by a design-time simulation that knows n only, are left out; ``--tasks``
still reproduces them from the same sources. Reads result directories only.

Models: CertiCount's curator is Qwen3-8B in thinking mode (configs/vllm_qwen3-8b-think_design.toml, temperature
0.6); the Naive answer is Qwen3-8B in non-thinking mode (../psc/config.vllm.toml, enable_thinking = false,
temperature 0, as the paper's Exp7).

One convention for every method (end-to-end, every query is answered):

* ``Naive (Qwen3-8B)``: run_naive_llm.py, 20 runs per cell; a reply without a usable number is scored as the
  answer 0 (relative error 1). PM is not run (its noisy edge list exceeds the 32k context).
* ``GT-Naive``: the exact count on the RR noisy graph, 1000 runs.
* ``GT-Select``: CertiCount's release choice with the reference programs, 1000 runs; when the release rule
  (design-time simulated score < 1) admits no program the answer is 0.
* ``CertiCount``: 20 LLM designs x 100 runs; a design that is not accepted or not released answers 0 in all its
  runs (CS9 tasks: designs.jsonl of the run; CS11: apply_release_threshold.py --useless 1).

Relative error ``|f_hat - f| / max(f, 0.001 n)``; ``Avg. (CU-EE)`` over the datasets every method has.

    ../.venv/bin/python scripts/summarize_ext_methods.py --out results/reports/ext_four_methods.md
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
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402
from summarize_cs9 import cluster_se, load_jsonl, verdict  # noqa: E402

RES = ROOT / "results"
DATASETS = ("PM", "CU", "Do", "ML", "CS", "EE")
COMMON = ("CU", "Do", "ML", "CS", "EE")
TASKS: tuple[str, ...] = ("open-wedge", "degree-ge3")
ALL_TASKS = ("open-wedge", "degree-ge3", "diamond", "tailed-triangle", "4-cycle")
# (tag, datasets taken from it, tasks taken from it); later entries override earlier ones
# (the sources of results/reports/cs9_naive_llm.md, plus CS11)
NAIVE_SOURCES = (
    ("naive_qwen3-8b_all5_r20_eps2_v5", ("CU", "Do", "ML", "CS"), ("open-wedge", "degree-ge3")),
    ("naive_qwen3-8b_ee_r20_v5", ("EE",), ("open-wedge", "degree-ge3")),
    ("naive_qwen3-8b_fill_deg_r20", COMMON, ("degree-ge3",)),
    ("naive_qwen3-8b_cs11_r20", COMMON, ("diamond", "tailed-triangle")),
)
GT_SOURCES = {"open-wedge": "cs9_gt_select_r1000", "degree-ge3": "cs9_gt_select_r1000", "4-cycle": "cs9_gt_select_r1000",
              "diamond": "cs11_gt_select_r1000_u1", "tailed-triangle": "cs11_gt_select_r1000_u1"}
CC_DESIGN_SOURCES = {"open-wedge": "cs9_node_generic_sim_tri_ow", "degree-ge3": "cs9_node_generic_sim_ext",
                     "4-cycle": "cs9_node_generic_sim_4cycle"}
CC_RELEASE_SOURCES = {"diamond": "cs11_release_u1", "tailed-triangle": "cs11_release_u1"}
CC_RUNS = 100


def truths() -> dict[tuple, tuple[float, int]]:
    out = {}
    for ds in DATASETS:
        recs = load_dataset(str(DATA_DIR), ds)
        for task in ALL_TASKS:
            rec = task_record(recs, ds, task)
            out[(ds, task)] = (float(rec.answer), rec.vertex_num)
    return out


def naive_runs() -> dict[tuple, list[dict]]:
    out: dict[tuple, dict[int, dict]] = defaultdict(dict)
    for tag, dss, tasks in NAIVE_SOURCES:
        fresh: dict[tuple, dict[int, dict]] = defaultdict(dict)
        for r in load_jsonl(RES / "execution" / tag / "runs.jsonl"):
            if r["dataset"] in dss and r["task"] in tasks:
                fresh[(r["dataset"], r["task"])][r["run"]] = r
        out.update(fresh)  # a source replaces whole cells
    return {k: list(v.values()) for k, v in out.items()}


def gt_runs() -> dict[tuple, list[dict]]:
    out: dict[tuple, list[dict]] = defaultdict(list)
    for tag in sorted(set(GT_SOURCES.values())):
        for r in load_jsonl(RES / "execution" / tag / "runs.jsonl"):
            if GT_SOURCES.get(r["task"]) == tag:
                out[(r["dataset"], r["task"])].append(r)
    return out


def cc_runs(truth: dict) -> tuple[dict[tuple, list[dict]], dict[tuple, dict]]:
    """(dataset, task) -> runs with ``design``, ``run``, ``estimate``, ``released``; and per-cell design counts."""
    runs: dict[tuple, list[dict]] = defaultdict(list)
    info: dict[tuple, dict] = {}
    for task, tag in CC_DESIGN_SOURCES.items():
        d = RES / "dsl_eval" / tag
        recorded: dict[tuple, list[dict]] = defaultdict(list)
        for r in load_jsonl(d / "runs.jsonl"):
            if r["task"] == task:
                recorded[(r["dataset"], r["design"])].append(r)
        for x in load_jsonl(d / "designs.jsonl"):
            if x["task"] != task:
                continue
            key = (x["dataset"], task)
            rr = recorded.get((x["dataset"], x["design"]))
            if x.get("accepted") and rr:
                runs[key] += [{"design": x["design"], "run": r["run"], "estimate": r["estimate"], "released": True}
                              for r in rr]
            else:
                runs[key] += [{"design": x["design"], "run": i, "estimate": 0.0, "released": False}
                              for i in range(CC_RUNS)]
            c = info.setdefault(key, {"designs": 0, "released": 0})
            c["designs"] += 1
            c["released"] += bool(x.get("accepted") and rr)
    for task, tag in CC_RELEASE_SOURCES.items():
        for r in load_jsonl(RES / "execution" / tag / "runs.jsonl"):
            if r["task"] == task:
                runs[(r["dataset"], task)].append({k: r[k] for k in ("design", "run", "estimate", "released")})
        for x in load_jsonl(RES / "execution" / tag / "designs.jsonl"):
            if x["task"] == task:
                c = info.setdefault((x["dataset"], task), {"designs": 0, "released": 0})
                c["designs"] += 1
                c["released"] += bool(x["released"])
    for key, v in runs.items():
        f, n = truth[key]
        for r in v:
            r["relative_error"] = relative_error(max(0.0, r["estimate"]), f, n)
    return runs, info


def mean(v) -> float | None:
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None


def wide(cells: dict, rows: list[tuple[str, str]], fmt: str = "{:.4f}") -> str:
    head = "| Task | Method | " + " | ".join(DATASETS) + " | Avg. (CU-EE) |"
    lines = [head, "|" + "---|" * (len(DATASETS) + 3)]
    for task in TASKS:
        for label, col in rows:
            vals = [cells.get((ds, task), {}).get(col) for ds in DATASETS]
            if all(v is None for v in vals):
                continue
            common = [cells.get((ds, task), {}).get(col) for ds in COMMON]
            avg = fmt.format(np.mean(common)) if all(v is not None for v in common) else "-"
            lines.append(f"| {task} | {label} | " + " | ".join("-" if v is None else fmt.format(v) for v in vals)
                         + f" | {avg} |")
    return "\n".join(lines)


def main() -> None:
    global TASKS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", default=",".join(TASKS), help=f"comma separated, from {', '.join(ALL_TASKS)}")
    ap.add_argument("--out", default=str(RES / "reports" / "ext_four_methods.md"))
    a = ap.parse_args()
    TASKS = tuple(t.strip() for t in a.tasks.split(",") if t.strip())
    if not TASKS or set(TASKS) - set(ALL_TASKS):
        ap.error(f"--tasks from {ALL_TASKS}")

    truth = truths()
    nv, gt = naive_runs(), gt_runs()
    cc, cc_info = cc_runs(truth)
    cells, paired = {}, []
    for task in TASKS:
        for ds in DATASETS:
            key = (ds, task)
            f, n = truth[key]
            zero = relative_error(0.0, f, n)
            c = {"truth": f, "n": n, "Guess-n": relative_error(float(n), f, n)}
            if nv.get(key):
                v = nv[key]
                c["Naive"] = mean(r["relative_error"] if r["relative_error"] is not None else zero for r in v)
                c["Naive (answered)"] = mean(r["relative_error"] for r in v)
                c["Naive answer rate"] = float(np.mean([r["relative_error"] is not None for r in v]))
            if gt.get(key):
                g = gt[key]
                gn = {r["run"]: r["GT-Naive"]["relative_error"] for r in g}
                gs = {r["run"]: (r["GT-Select"]["relative_error"] if r["GT-Select"] else zero) for r in g}
                c["GT-Naive"], c["GT-Select"] = mean(gn.values()), mean(gs.values())
                c["GT-Select release rate"] = float(np.mean([r["GT-Select"] is not None for r in g]))
            if cc.get(key):
                v = cc[key]
                c["CertiCount"] = mean(r["relative_error"] for r in v)
                c["CertiCount (released)"] = mean(r["relative_error"] for r in v if r["released"])
                info = cc_info[key]
                c["CertiCount release rate"] = info["released"] / info["designs"]
                if gt.get(key):
                    row = {"dataset": ds, "task": task, "designs": info["designs"], "pairs": len(v)}
                    for ref, table in (("naive", gn), ("select", gs)):
                        pairs = [(r, table[r["run"]]) for r in v if r["run"] in table]
                        d = np.array([x["relative_error"] - y for x, y in pairs])
                        se = cluster_se(d, [x["design"] for x, _ in pairs], [x["run"] for x, _ in pairs])
                        if se is None and len(d) > 1 and np.allclose(d, d[0]):
                            se = 0.0
                        row[f"cc_minus_{ref}"], row[f"se_{ref}_cl"] = float(d.mean()), se
                        row[f"vs_{ref}"] = verdict(float(d.mean()), se) if se else ("tie" if d.mean() == 0 else "-")
                    paired.append(row)
            cells[key] = c

    md = ["# Extension tasks: Naive (Qwen3-8B), GT-Naive, GT-Select, CertiCount (ε = 2)", "",
          "Mean relative error `|f̂ − f| / max(f, 0.001 n)`, lower is better; the answer 0 scores exactly 1. Every "
          "method answers every query: Naive is scored 0 without a usable number, GT-Select / CertiCount answer 0 "
          "when they release no program. `Answer n` is a reference that does not count (not a method). Naive: PM "
          "not run (32k context)" + ("; 4-cycle not run" if "4-cycle" in TASKS else "") + ".", "",
          "Models: CertiCount's curator is Qwen3-8B in thinking mode (temperature 0.6, configs/"
          "vllm_qwen3-8b-think_design.toml); Naive (Qwen3-8B) is non-thinking (enable_thinking = false, temperature "
          "0, ../psc/config.vllm.toml, as the paper's Exp7). GT-Naive / GT-Select call no model.", "",
          wide(cells, [("Naive (Qwen3-8B)", "Naive"), ("GT-Naive", "GT-Naive"), ("GT-Select", "GT-Select"),
                       ("CertiCount", "CertiCount"), ("Answer n (reference)", "Guess-n")]), "",
          "## Coverage", "",
          "`Naive answer rate`: runs with a usable number; `release rate`: GT-Select runs / CertiCount designs that "
          "release a program.", "",
          wide(cells, [("Naive answer rate", "Naive answer rate"), ("GT-Select release rate", "GT-Select release rate"),
                       ("CertiCount release rate", "CertiCount release rate")], fmt="{:.2f}"), "",
          "## Conditional errors (answered / released runs only)", "",
          wide(cells, [("Naive (answered)", "Naive (answered)"), ("CertiCount (released)", "CertiCount (released)")]),
          "", "## CertiCount paired with the code references (same run indices, clustered se)", "",
          markdown_table(paired, ["dataset", "task", "designs", "pairs", "cc_minus_naive", "se_naive_cl", "vs_naive",
                                  "cc_minus_select", "se_select_cl", "vs_select"]), ""]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
