"""Re-apply the release threshold of the simulated choice to a finished design run (no model call).

``run_dsl_design_eval.py --select simulated`` records, for every design, all certified candidates with their
design-time simulated score (``designs.jsonl``, ``selection.candidates``). The choice
(:func:`certicount.dsl.selection.select_program`) is a deterministic function of these scores and budget splits:
the smallest score below ``useless`` is chosen, and the usable candidates of the same split with a degree
release are left to the run-time choice. A run made with ``--sim-useless 0`` (every certified candidate usable)
therefore contains every run that any threshold would give: this script rebuilds the selection at ``--useless``
and

* reuses the recorded runs of a design whose selection does not change,
* re-executes runs 0..R-1 (``execute_selected``, noise ``run_rng(seed, i)``, as the design runner) when it does,
* records ``estimate = 0`` (``released = false``) when no candidate is usable: the system then returns the
  data-independent answer 0, which needs no privacy budget (relative error exactly 1).

Designs whose loops produced no certified candidate get ``released = false`` as well (``accepted = false``).
``--check`` re-executes a few unchanged designs and asserts that the recorded estimates are reproduced.

    ../.venv/bin/python scripts/apply_release_threshold.py results/dsl_eval/cs11_node_generic_sim_4node \\
        --useless 1.0 --tag cs11_release_u1
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import certicount  # noqa: E402,F401
from certicount import DATA_DIR  # noqa: E402
from certicount.artifacts import append_jsonl, out_dir, write_json, write_manifest  # noqa: E402
from certicount.dsl.lang import parse_program_text  # noqa: E402
from certicount.dsl.quality import task_record  # noqa: E402
from certicount.dsl.selection import Selection, SimOptions, execute_selected  # noqa: E402
from psc.experiments import run_rng  # noqa: E402
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402


def reselect(candidates: list[dict], useless: float | None) -> Selection:
    """:func:`select_program` on the recorded scores (same rule, no simulation)."""
    rows = [{"index": i, "score": c["score"], "split": c["split"],
             "usable": c["score"] is not None and math.isfinite(c["score"]) and (useless is None or c["score"] < useless)}
            for i, c in enumerate(candidates)]
    usable = [r for r in rows if r["usable"]]
    if not usable:
        return Selection(None, [], rows)
    best = min(usable, key=lambda r: (r["score"], r["index"]))
    same = [r["index"] for r in usable if r["split"] == best["split"]]
    runtime = same if best["split"][1] > 0 and len(same) > 1 else [best["index"]]
    return Selection(best["index"], runtime, rows)


def sim_options(d: dict, useless: float | None) -> SimOptions:
    return SimOptions(d["n"], d["eps"], d["node_bounds"], d["alpha"], d["mechanism"], d["r1"], d["r2"],
                      tuple(d["avg_degrees"]), tuple(d["triads"]), d["reps"], d["seed"], useless)


_G: dict = {}


def _graph(data: str, ds: str, task: str):
    if (ds, task) not in _G:
        rec = task_record(load_dataset(data, ds), ds, task)
        _G[(ds, task)] = (rec.graph(), rec.vertex_num, float(rec.answer))
    return _G[(ds, task)]


def execute(data: str, design: dict, useless: float | None, seed: int, runs: int) -> list[dict]:
    ds, task, sel_d = design["dataset"], design["task"], design["selection"]
    g, n, truth = _graph(data, ds, task)
    progs = [parse_program_text(c["program"]) for c in sel_d["candidates"]]
    sel = reselect(sel_d["candidates"], useless)
    opts = sim_options(sel_d["sim"], useless)
    out = []
    for i in range(runs):
        tr, idx, _ = execute_selected(g, progs, sel, task, opts, run_rng(seed, i))
        read = "matrix" if progs[idx].uses_matrix else "rows" if progs[idx].uses_rows else "private"
        out.append({"run": i, "estimate": tr.estimate, "relative_error": relative_error(tr.estimate, truth, n),
                    "gs": tr.gs, "program_read": read, "candidate": idx})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="results/dsl_eval/<tag> of a --select simulated run")
    ap.add_argument("--useless", type=float, default=1.0, help="release threshold on the simulated score (0: none)")
    ap.add_argument("--data", default=str(DATA_DIR))
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--check", type=int, default=3, help="unchanged designs re-executed to verify the replay")
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    src = Path(args.source)
    useless = args.useless if args.useless > 0 else None
    man = json.loads((src / "manifest.json").read_text(encoding="utf-8"))["settings"]
    seed, runs = int(man["seed"]), int(man["runs"])
    designs = [json.loads(line) for line in (src / "designs.jsonl").open(encoding="utf-8") if line.strip()]
    recorded: dict[tuple, list[dict]] = defaultdict(list)
    for line in (src / "runs.jsonl").open(encoding="utf-8"):
        r = json.loads(line)
        recorded[(r["dataset"], r["task"], r["design"])].append(r)

    out = out_dir("execution", args.tag, "release_threshold")
    write_manifest(out, {"source": str(src), "useless": useless, "seed": seed, "runs": runs,
                         "rule": "certicount.dsl.selection.select_program on the recorded scores; "
                                 "no usable candidate -> estimate 0 (released = false)"})

    jobs, rows_d, checks = {}, [], []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for d in designs:
            key = (d["dataset"], d["task"], d["design"])
            sel_d = d.get("selection") or {}
            cands = sel_d.get("candidates") or []
            info = {"dataset": d["dataset"], "task": d["task"], "design": d["design"], "candidates": len(cands),
                    "loop_accepted": bool(d.get("accepted")), "old_chosen": sel_d.get("chosen"),
                    "old_runtime": sel_d.get("runtime")}
            if not cands:
                info.update(chosen=None, runtime=[], released=False, status="no certified candidate")
            else:
                sel = reselect(cands, useless)
                info.update(chosen=sel.chosen, runtime=sel.runtime, released=sel.chosen is not None,
                            chosen_score=None if sel.chosen is None else cands[sel.chosen]["score"])
                if sel.chosen is None:
                    info["status"] = "refused"
                elif (sel.chosen, sel.runtime) == (sel_d.get("chosen"), sel_d.get("runtime")) and recorded.get(key):
                    info["status"] = "unchanged"
                    if len(checks) < args.check:
                        checks.append((key, pool.submit(execute, args.data, d, useless, seed, runs)))
                else:
                    info["status"] = "re-executed"
                    jobs[key] = pool.submit(execute, args.data, d, useless, seed, runs)
            rows_d.append(info)
        for key, fut in checks:
            rec = sorted(recorded[key], key=lambda r: r["run"])
            new = fut.result()
            bad = [i for i, (a, b) in enumerate(zip(rec, new)) if abs(a["estimate"] - b["estimate"]) > 1e-9 * max(1.0, abs(a["estimate"]))]
            if bad or len(rec) != len(new):
                sys.exit(f"replay check failed for {key}: runs {bad[:5]} differ from the recorded estimates")
            print(f"replay check {key}: {len(new)} runs reproduced", flush=True)
        executed = {k: f.result() for k, f in jobs.items()}

    truth_of = {}
    for info in rows_d:
        key = (info["dataset"], info["task"], info["design"])
        g, n, truth = _graph(args.data, info["dataset"], info["task"])
        truth_of[key[:2]] = (truth, n)
        if info["status"] == "unchanged":
            base = [{"run": r["run"], "estimate": r["estimate"], "relative_error": r["relative_error"], "gs": r["gs"],
                     "program_read": r.get("program_read"), "candidate": info["chosen"]} for r in recorded[key]]
        elif info["status"] == "re-executed":
            base = executed[key]
        else:
            base = [{"run": i, "estimate": 0.0, "relative_error": relative_error(0.0, truth, n), "gs": None,
                     "program_read": None, "candidate": None} for i in range(runs)]
        for r in sorted(base, key=lambda r: r["run"]):
            append_jsonl({"dataset": info["dataset"], "task": info["task"], "design": info["design"],
                          "truth": truth, "n": n, "released": info["released"], **r}, out / "runs.jsonl")
        append_jsonl(info, out / "designs.jsonl")
    counts = defaultdict(lambda: defaultdict(int))
    for info in rows_d:
        counts[(info["dataset"], info["task"])][info["status"]] += 1
    write_json({"useless": useless, "cells": [{"dataset": k[0], "task": k[1], **v} for k, v in counts.items()]},
               out / "summary.json")
    for k, v in counts.items():
        print(k, dict(v))
    print(f"wrote {out}", flush=True)


if __name__ == "__main__":
    main()
