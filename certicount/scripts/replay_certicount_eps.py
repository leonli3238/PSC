"""Replay the accepted CertiCount designs of CS8/CS9 at new privacy budgets (pure code, no LLM, no GPU).

The LLM design stage is reused: every ``accepted`` design of the original run contributes its saved ``program``
text, which is parsed once and executed with ``dp_execute`` at each requested ε. Runs use the same noise streams
as the original experiments (``run_rng(seed, i)``), so the ε = 2 replay is directly comparable with CS8/CS9.

Scope note: the original runs used ``--select simulated`` (a runtime choice between the rows/matrix candidates).
This replay fixes the program saved in ``designs.jsonl`` instead. Run the full ε list including 2.0 so that every
point of the curve shares this one convention; the ε = 2 point then also serves as a consistency check against
CS8/CS9.

    ../.venv/bin/python scripts/replay_certicount_eps.py \
        --datasets CU,Do --tasks degree,2-star,3-star,triangle \
        --eps 1.0,1.5,2.0,2.5,3.0 --runs 100 --tag cc_replay_cudo_eps5_r100

Output: results/execution/<tag>/{manifest.json,runs.jsonl} with one row per (dataset, task, design, eps, run).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "psc"))

from certicount import DATA_DIR  # noqa: E402
from certicount.dsl.ground_truth import dp_execute  # noqa: E402
from certicount.dsl.lang import parse_program_text  # noqa: E402
from psc.experiments import run_rng  # noqa: E402
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402

RES = ROOT / "results"
CC_DIRS = {
    **{(d, t): "cs8_node_v1alt_sim_cudo_3tasks" for d in ("CU", "Do")
       for t in ("degree", "2-star", "3-star")},
    **{(d, "triangle"): "cs9_node_generic_sim_tri_ow" for d in ("CU", "Do")},
}
MECHANISM = "floor_tight"


def jsonl(path: Path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", default="CU,Do")
    ap.add_argument("--tasks", default="degree,2-star,3-star,triangle")
    ap.add_argument("--eps", default="1.0,1.5,2.0,2.5,3.0")
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--clip-alpha", type=float, default=5.0)
    ap.add_argument("--tag", default="cc_replay_cudo_eps5_r100")
    ap.add_argument("--limit-designs", type=int, default=None, help="smoke test: first N accepted designs per cell")
    args = ap.parse_args()

    datasets = args.datasets.split(",")
    tasks = args.tasks.split(",")
    eps_list = [float(x) for x in args.eps.split(",")]
    out = RES / "execution" / args.tag
    out.mkdir(parents=True, exist_ok=False)

    (out / "manifest.json").write_text(json.dumps({
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "settings": {"script": "replay_certicount_eps.py", "datasets": datasets, "tasks": tasks,
                     "eps": eps_list, "runs": args.runs, "seed": args.seed, "mechanism": MECHANISM,
                     "node_bounds": True, "clip_alpha": args.clip_alpha,
                     "source_dirs": {f"{d}/{t}": tag for (d, t), tag in CC_DIRS.items()},
                     "note": "fixed saved program per accepted design; no runtime simulated selection"},
    }, indent=2) + "\n", encoding="utf-8")

    n_rows = 0
    t0 = time.time()
    with (out / "runs.jsonl").open("w", encoding="utf-8") as fout:
        for ds in datasets:
            recs = load_dataset(DATA_DIR, ds)
            for task in tasks:
                tag = CC_DIRS[(ds, task)]
                rec = recs[task]
                graph, truth, n = rec.graph(), rec.answer, rec.vertex_num
                designs = [r for r in jsonl(RES / "dsl_eval" / tag / "designs.jsonl")
                           if r["dataset"] == ds and r["task"] == task
                           and r.get("accepted") and r.get("program")]
                if args.limit_designs:
                    designs = designs[:args.limit_designs]
                if not designs:
                    print(f"[warn] no accepted designs: {ds}/{task} in {tag}", flush=True)
                    continue
                print(f"{ds}/{task}: {len(designs)} accepted designs from {tag}, "
                      f"{len(eps_list)} eps x {args.runs} runs", flush=True)
                for row in designs:
                    program = parse_program_text(row["program"])
                    for eps in eps_list:
                        for i in range(args.runs):
                            tr = dp_execute(graph, program, eps, run_rng(args.seed, i), task,
                                            mechanism=MECHANISM, node_bounds=True, alpha=args.clip_alpha)
                            fout.write(json.dumps({
                                "dataset": ds, "task": task, "design": row["design"], "run": i, "eps": eps,
                                "truth": truth, "estimate": tr.estimate,
                                "relative_error": relative_error(tr.estimate, truth, n),
                                "gs": tr.gs, "split": tr.split, "d_hat_max": tr.d_hat_max,
                                "final_noise_scale": tr.final_noise_scale,
                            }) + "\n")
                            n_rows += 1
                fout.flush()
                print(f"  done {ds}/{task}: cumulative {n_rows} rows, {time.time() - t0:.0f}s", flush=True)
    print(f"-> {out} ({n_rows} rows in {(time.time() - t0) / 60:.1f} min)", flush=True)


if __name__ == "__main__":
    main()
