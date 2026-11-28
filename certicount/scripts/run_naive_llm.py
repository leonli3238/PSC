"""Naive (single LLM on the RR noisy graph) on the CertiCount tasks.

The table of :mod:`scripts.run_gt_select` holds only code methods (GT-Naive /
GT-Select / GT-DSL) plus the LLM-designed CertiCount. This runner fills the
missing ``Naive`` row: the paper's Section 2.4 baseline executed by a real
model.

Per run:

1. the whole budget goes to Algorithm 1 (randomized response), exactly as
   :func:`certicount.dsl.ground_truth.gt_naive`;
2. the curator model receives only ``(V(G), Q)`` with the noisy edge list
   pasted in (``psc.prompts.insert_edges_into_prompt``) and answers once;
3. the answer is parsed with :func:`psc.prompts.extract_number` and scored with
   ``|f_hat - f| / max(f, 0.001 n)``; the exact count on the same noisy graph
   (GT-Naive) is recorded as the paired code reference.

Tasks: the paper's comparison tasks ``degree`` (average degree), ``2-star``, ``3-star`` and
``triangle`` (dataset prompts), and the CertiCount ones (counts, not yes/no): ``open-wedge``,
``degree-ge3`` (nodes with degree >= 3), ``triangle-node`` (nodes on a
triangle), ``triangle-edge`` (edges on a triangle), and the CS11 4-node counts
``diamond`` / ``tailed-triangle``, whose answers are not tied to n or m. Task prompts and truths come
from :func:`certicount.dsl.quality.task_record`, so they match the tables.

Thinking mode (e.g. ``--config configs/vllm_qwen3-8b-think_naive.toml``): the server runs without a
reasoning parser, so the reply holds ``<think>...</think>`` followed by the answer. Only the text after
the last ``</think>`` is parsed (a number inside the reasoning is not an answer); a reply whose
``<think>`` block never closed (output token limit) has no answer. With ``--max-tokens N --think-budget B``
every call has the same output budget N; reasoning still open after B tokens is halted with Qwen3's
stop-thinking instruction and the model answers from it (Qwen3 Technical Report, "thinking budget"),
so a run is no longer lost to a reasoning that fills the context window.

Examples::

    # local vLLM Qwen3-8B, CU/Do/ML/CS/EE, 20 runs per cell
    VLLM_CURATOR_BASE_URL=http://127.0.0.1:8000/v1 ../.venv/bin/python scripts/run_naive_llm.py \
        --provider vllm --config ../psc/config.vllm.toml \
        --node-model Qwen3-8B --curator-model Qwen3-8B --runs 20 --tag naive_qwen3-8b_r20

    # preview without calling a model
    ../.venv/bin/python scripts/run_naive_llm.py --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import certicount  # noqa: E402,F401  (puts ../psc on sys.path)
from psc.dp import build_noisy_graph, naive_budget  # noqa: E402
from psc.events import collect_errors, count_errors, record_error, set_error_sink  # noqa: E402
from psc.experiments import run_rng  # noqa: E402
from psc.graph import load_dataset  # noqa: E402
from psc.ground_truth import relative_error  # noqa: E402
from psc.models import PROVIDERS, ModelConfig, chat, create_formatter, create_model  # noqa: E402
from psc.prompts import extract_number, insert_edges_into_prompt  # noqa: E402
from certicount import DATA_DIR  # noqa: E402
from certicount.artifacts import append_jsonl, markdown_table, out_dir, write_json, write_manifest  # noqa: E402
from certicount.dsl.ground_truth import gt_naive  # noqa: E402
from certicount.dsl.quality import task_record  # noqa: E402

TASKS = ("degree", "2-star", "3-star", "triangle",
         "open-wedge", "degree-ge3", "triangle-node", "triangle-edge", "diamond", "tailed-triangle")
DATASETS = ("CU", "Do", "ML", "CS", "EE", "PM")
RETRY_KINDS = ("api_error", "empty_reply")
ANSWER_ONLY = (
    "Answer with the final number only. Do not explain, do not show intermediate "
    "calculations, and do not list nodes or edges."
)
# Small models degenerate into counting sequences ("1234567891011...") when asked
# for the bare number; free reasoning plus an explicit final answer keeps the
# single-turn Naive setting while making the answer parseable.
BOXED = "Put the final number inside \\boxed{}."


def naive_prompt(record, noisy_edges, style: str) -> str:
    """RAW-style Naive prompt: ``(V(G), Q)`` with the noisy edge list pasted in."""
    prompt = insert_edges_into_prompt(record.input_prompt, noisy_edges)
    if style == "direct":
        prompt = f"{prompt}\n\n{ANSWER_ONLY}"
    elif style == "boxed":
        prompt = f"{prompt}\n\n{BOXED}"
    return prompt


#: Any graph statistic of these datasets is far below this; larger numbers are
#: degenerate replies (counting sequences, hallucinated combinatorics).
ABSURD_ANSWER = 1e11


def is_sane(estimate: float | None) -> bool:
    return estimate is not None and 0.0 <= estimate < ABSURD_ANSWER


def split_thinking(reply: str) -> tuple[str, int, bool]:
    """``(answer text, reasoning chars, reasoning cut off)``: the text after the last ``</think>``;
    ``""`` when a ``<think>`` block never closed; the whole reply without thinking tags."""
    if "</think>" in reply:
        think, answer = reply.rsplit("</think>", 1)
        return answer, len(think), False
    if "<think>" in reply:
        return "", len(reply), True
    return reply, 0, False


class ContextBudget:
    """``--max-tokens context``: each call may use the whole context window of the vLLM server left after
    its prompt (counted by the server's ``/tokenize`` with the same chat template)."""

    def __init__(self, base_url: str, model: str, thinking: bool, margin: int = 64):
        self.root = base_url.rstrip("/").removesuffix("/v1")
        self.model, self.thinking, self.margin = model, thinking, margin
        with urllib.request.urlopen(f"{self.root}/v1/models", timeout=30) as f:
            data = json.load(f)["data"]
        self.max_model_len = int(next(m for m in data if m["id"] == model)["max_model_len"])

    def count(self, prompt: str) -> int:
        body = json.dumps({"model": self.model, "messages": [{"role": "user", "content": prompt}],
                           "chat_template_kwargs": {"enable_thinking": self.thinking}}).encode()
        req = urllib.request.Request(f"{self.root}/tokenize", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as f:
            return int(json.load(f)["count"])

    def count_raw(self, text: str) -> int:
        body = json.dumps({"model": self.model, "prompt": text, "add_special_tokens": False}).encode()
        req = urllib.request.Request(f"{self.root}/tokenize", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as f:
            return int(json.load(f)["count"])


#: Qwen3 technical report (2025), "thinking budget": when the reasoning reaches the budget, the thinking
#: is halted with this instruction and the model answers from the reasoning so far.
STOP_THINKING = ("Considering the limited time by the user, I have to give the solution based on the thinking "
                 "directly now.\n</think>.\n\n")


def qwen3_user_prompt(prompt: str) -> str:
    """Qwen3 chat template for one user message and the assistant turn (thinking mode, no system message);
    :meth:`ThinkingBudget.check_template` verifies it against the server's template."""
    return f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"


class ThinkingBudget:
    """``--think-budget``: one Naive answer with a uniform output budget and Qwen3's thinking budget.

    1. generate up to ``think_budget`` tokens; a reply that ends (``stop``) is the answer;
    2. if the budget is reached while still thinking (no ``</think>``), append :data:`STOP_THINKING` and let the
       model answer with the rest of ``max_tokens`` (``forced``); if it is reached after ``</think>``, the
       answer just continues with the rest of ``max_tokens``.

    Both steps go through ``/v1/completions`` on the rendered chat prompt (the same prompt the chat endpoint
    builds), so the reasoning is continued, not regenerated."""

    def __init__(self, cfg: ModelConfig, budget: "ContextBudget", generate_kwargs: dict, max_tokens: int,
                 think_budget: int, timeout: float):
        import openai

        self.openai = openai
        self.client = openai.AsyncClient(base_url=cfg.endpoint("curator"), api_key=cfg.api_key or "EMPTY",
                                         timeout=timeout, max_retries=0)
        self.model, self.budget = cfg.curator_model, budget
        self.max_tokens, self.think_budget = max_tokens, think_budget
        self.retries, self.backoff = max(0, int(cfg.max_retries)), float(cfg.retry_backoff)
        extra = dict(generate_kwargs.get("extra_body") or {})
        extra.pop("chat_template_kwargs", None)  # the raw prompt already is the thinking-mode template
        self.sampling = {"temperature": generate_kwargs.get("temperature", cfg.temperature),
                         "top_p": generate_kwargs.get("top_p", 1.0), "extra_body": extra}

    def check_template(self, prompt: str) -> None:
        a, b = self.budget.count(prompt), self.budget.count_raw(qwen3_user_prompt(prompt))
        if a != b:
            raise SystemExit(f"Qwen3 raw template differs from the server's chat template ({b} vs {a} tokens)")

    async def _complete(self, text: str, max_tokens: int) -> tuple[str, str, int]:
        for attempt in range(1, self.retries + 2):
            t0 = time.perf_counter()
            try:
                res = await self.client.completions.create(model=self.model, prompt=text, max_tokens=max_tokens,
                                                           **self.sampling)
                ch = res.choices[0]
                return ch.text or "", ch.finish_reason or "", int(res.usage.completion_tokens if res.usage else 0)
            except self.openai.BadRequestError as exc:  # e.g. context overflow: retrying cannot help
                record_error("call_failed", f"{type(exc).__name__}: {exc}", model=self.model, attempt=attempt)
                return "", "error", 0
            except (self.openai.APIConnectionError, self.openai.APITimeoutError, self.openai.InternalServerError,
                    self.openai.RateLimitError) as exc:
                record_error("api_error", f"{type(exc).__name__}: {exc}", model=self.model, attempt=attempt,
                             elapsed=round(time.perf_counter() - t0, 2))
                if attempt <= self.retries:
                    await asyncio.sleep(self.backoff * 2 ** (attempt - 1))
        record_error("call_failed", f"no usable reply after {self.retries + 1} attempts", model=self.model)
        return "", "error", 0

    async def answer(self, prompt: str, prompt_tokens: int) -> tuple[str, dict]:
        """``(reply, generation info)``; ``prompt_tokens`` (server count) checks that the uniform
        ``max_tokens`` (plus the stop-thinking instruction) fits the context window."""
        room = self.budget.max_model_len - self.budget.margin - prompt_tokens
        if self.max_tokens > room:
            record_error("call_failed", f"prompt of {prompt_tokens} tokens leaves {room} < max_tokens "
                         f"{self.max_tokens} in the {self.budget.max_model_len}-token context", model=self.model)
            return "", {"finish_reason": "context_overflow", "think_forced": False, "stage1_tokens": 0,
                        "completion_tokens": 0}
        base = qwen3_user_prompt(prompt)
        first, reason, used = await self._complete(base, self.think_budget)
        info = {"finish_reason": reason, "think_forced": False, "stage1_tokens": used, "completion_tokens": used}
        if reason != "length" or used >= self.max_tokens:
            return first, info
        rest = self.max_tokens - used
        if "</think>" in first:
            second, reason2, used2 = await self._complete(base + first, rest)
            reply = first + second
        else:
            forced = ("" if first.endswith("\n") else "\n\n") + STOP_THINKING
            second, reason2, used2 = await self._complete(base + first + forced, rest)
            reply = first + forced + second
            info["think_forced"] = True
        info.update(finish_reason=reason2, completion_tokens=used + used2)
        return reply, info


def prepare_cell(args, cfg: ModelConfig, dataset: str, task: str, out: Path, model, formatter,
                 limiter: asyncio.Semaphore, done: dict | None = None) -> tuple[list[dict], dict]:
    """The cell's rows (filled as its runs finish) and ``run index -> job`` for the runs still to do.
    ``done``: run number -> row kept from an interrupted run of the same tag (``--resume``)."""
    record = task_record(load_dataset(args.data, dataset), dataset, task)
    truth, n = float(record.answer), record.vertex_num
    rows: list[dict] = list((done or {}).values())

    async def job(i: int) -> None:
        async with limiter:
            rng = run_rng(args.seed, i)  # same noise stream as every other runner
            with collect_errors(dataset=dataset, task=task, method="Naive", run=i + 1) as errors:
                t0 = time.perf_counter()
                noisy = build_noisy_graph(record.graph(), naive_budget(args.eps).eps1, rng)
                prompt = naive_prompt(record, noisy.edges, args.naive_prompt)
                call_model, prompt_tokens, max_tokens, gen = model, None, None, {}
                if args.thinking_budget is not None:
                    prompt_tokens = await asyncio.to_thread(args.context_budget.count, prompt)
                    max_tokens = args.thinking_budget.max_tokens
                    reply, gen = await args.thinking_budget.answer(prompt, prompt_tokens)
                else:
                    if args.max_tokens == "context":
                        # the whole context window left after this prompt (thinking replies are long)
                        prompt_tokens = await asyncio.to_thread(args.context_budget.count, prompt)
                        max_tokens = args.context_budget.max_model_len - prompt_tokens - args.context_budget.margin
                        call_model = copy.copy(model)
                        call_model.generate_kwargs = {**model.generate_kwargs, "max_tokens": max_tokens}
                    reply = await chat(call_model, formatter, None, prompt, agent="Naive")
                elapsed = time.perf_counter() - t0
                answer, think_chars, think_cut = split_thinking(reply or "")
                estimate = extract_number(answer) if answer else None
                # with the boxed instruction a reply without \boxed{} was cut off
                # (max_tokens) or never answered: its last number is a node id, not an answer
                missing_box = args.naive_prompt == "boxed" and "\\boxed" not in answer
                if missing_box or not is_sane(estimate):
                    record_error(
                        "parse_failure",
                        "Naive: no usable numeric answer (empty, truncated without \\boxed{}, or degenerate)",
                        reply=reply, agent="Naive", phase="answer", raw_estimate=estimate,
                    )
                    estimate = None
            rule = gt_naive(record.graph(), task, args.eps, run_rng(args.seed, i))
            row = {
                "dataset": dataset,
                "task": task,
                "n": n,
                "truth": truth,
                "run": i + 1,
                "seed": args.seed,
                "estimate": estimate,
                "relative_error": relative_error(estimate, truth, n) if estimate is not None else None,
                "gt_naive": rule,
                "gt_naive_relative_error": relative_error(rule, truth, n),
                "noisy_edges": noisy.m,
                "prompt_chars": len(prompt),
                "elapsed": round(elapsed, 2),
                "api_retries": count_errors(errors, *RETRY_KINDS),
                "failed_calls": count_errors(errors, "call_failed"),
                "errors": errors,
                "reply": reply,
                "thinking": "<think>" in (reply or ""),
                "think_chars": think_chars,
                "think_cut": think_cut,
                "answer_chars": len(answer),
                "prompt_tokens": prompt_tokens,
                "max_tokens": max_tokens,
                "think_forced": bool(gen.get("think_forced")),
                "finish_reason": gen.get("finish_reason"),
                "completion_tokens": gen.get("completion_tokens"),
                "stage1_tokens": gen.get("stage1_tokens"),
                "provider": cfg.provider,
                "node_model": cfg.node_model,
                "curator_model": cfg.curator_model,
                "naive_prompt": args.naive_prompt,
            }
            append_jsonl(row, out / "runs.jsonl")
            rows.append(row)
            if args.verbose:
                re_ = "-" if row["relative_error"] is None else f"{row['relative_error']:.3f}"
                print(f"  {dataset:>3} {task:<14} run {i + 1:>3}/{args.runs} est={estimate} truth={truth:.1f} "
                      f"RE={re_} gt={rule:.1f} edges={noisy.m} {row['elapsed']}s", flush=True)

    return rows, {i: job for i in range(args.runs) if i + 1 not in (done or {})}


def summarize(rows: list[dict]) -> list[dict]:
    out = []
    for key in dict.fromkeys((r["dataset"], r["task"]) for r in rows):
        cell = [r for r in rows if (r["dataset"], r["task"]) == key]
        ok = [r for r in cell if r["relative_error"] is not None]
        re_naive = [r["relative_error"] for r in ok]
        re_gt = [r["gt_naive_relative_error"] for r in ok]
        paired = [a - b for a, b in zip(re_naive, re_gt)]
        zero = relative_error(0.0, cell[0]["truth"], cell[0]["n"])
        out.append({
            "dataset": key[0],
            "task": key[1],
            "n": cell[0]["n"],
            "truth": cell[0]["truth"],
            "runs": len(cell),
            "answered": len(ok),
            "Naive": float(np.mean(re_naive)) if re_naive else None,
            "se_naive": float(np.std(re_naive, ddof=1) / math.sqrt(len(re_naive))) if len(re_naive) > 1 else None,
            # every run answers: a run without a usable number is scored as the answer 0
            "Naive (end-to-end)": float(np.mean([r["relative_error"] if r["relative_error"] is not None else zero
                                                 for r in cell])),
            "GT-Naive": float(np.mean(re_gt)) if re_gt else None,
            "GT-Naive (all runs)": float(np.mean([r["gt_naive_relative_error"] for r in cell])),
            "naive_minus_gt": float(np.mean(paired)) if paired else None,
            "parse_failures": sum(1 for r in cell if r["relative_error"] is None),
            "think_cut": sum(1 for r in cell if r.get("think_cut")),
            "think_forced": sum(1 for r in cell if r.get("think_forced")),
            "median_think_chars": float(np.median([r.get("think_chars") or 0 for r in cell])),
            "failed_calls": int(sum(r["failed_calls"] for r in cell)),
            "api_retries": int(sum(r["api_retries"] for r in cell)),
            "median_estimate": float(np.median([r["estimate"] for r in ok])) if ok else None,
            "noisy_edges": cell[0]["noisy_edges"],
            "provider": cell[0]["provider"],
            "curator_model": cell[0]["curator_model"],
            "naive_prompt": cell[0]["naive_prompt"],
        })
    return out


def build_table(summary: list[dict], datasets: list[str], tasks: list[str], methods: dict[str, str]) -> str:
    """``methods`` maps a display name to the summary column."""
    lines = ["| Task | Method | " + " | ".join(datasets) + " | Avg. |", "|" + "---|" * (len(datasets) + 3)]
    idx = {(r["task"], r["dataset"]): r for r in summary}
    for task in tasks:
        for label, column in methods.items():
            cells, vals = [], []
            for ds in datasets:
                row = idx.get((task, ds))
                value = None if row is None else row.get(column)
                if value is None:
                    cells.append("-")
                else:
                    cells.append(f"{value:.4f}")
                    if math.isfinite(value):
                        vals.append(value)
            if not vals:
                continue
            avg = f"{float(np.mean(vals)):.4f}"
            lines.append(f"| {task} | {label} | " + " | ".join(cells) + f" | {avg} |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", default="CU,Do,ML,CS,EE", help=f"comma separated, from {DATASETS} (PM needs >32k context)")
    ap.add_argument("--tasks", default=",".join(TASKS), help=f"comma separated, from {TASKS}")
    ap.add_argument("--data", default=str(DATA_DIR))
    ap.add_argument("--runs", type=int, default=20, help="runs per (dataset, task); run i uses noise [seed, i]")
    ap.add_argument("--eps", type=float, default=2.0)
    ap.add_argument("--naive-prompt", choices=("boxed", "paper", "direct"), default="boxed",
                    help="'boxed' (default): paper prompt + 'put the final number in \\\\boxed{}'; "
                         "'paper': (V(G), Q) + noisy edge list only; 'direct': + 'answer with the number only'")
    ap.add_argument("--provider", default="vllm", choices=PROVIDERS)
    ap.add_argument("--node-model", default="Qwen3-8B")
    ap.add_argument("--curator-model", default="Qwen3-8B", help="Naive answers with this model")
    ap.add_argument("--config", default=str(ROOT.parent / "psc" / "config.vllm.toml"))
    ap.add_argument("--profile", default=None)
    ap.add_argument("--parallel-runs", type=int, default=8)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=3600.0,
                    help="seconds per model call (the client default of 600 s cuts long thinking replies)")
    ap.add_argument("--max-tokens", default="config",
                    help="'config': max_tokens of the config file; 'context': per call, the server's context window "
                         "left after the prompt (vLLM only); an integer: the same output budget for every call "
                         "(with --think-budget)")
    ap.add_argument("--think-budget", type=int, default=None,
                    help="Qwen3 thinking budget (vLLM, thinking mode, integer --max-tokens): reasoning still open "
                         "after this many tokens is halted with the official stop-thinking instruction and the "
                         "model answers with the rest of --max-tokens")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--resume", action="store_true",
                    help="continue results/execution/<tag>: keep its runs with a model reply, redo the rest")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    args.datasets = [d.strip() for d in args.datasets.split(",") if d.strip()]
    args.tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    if set(args.datasets) - set(DATASETS) or set(args.tasks) - set(TASKS):
        ap.error(f"datasets from {DATASETS}, tasks from {TASKS}")
    if args.runs < 1:
        ap.error("--runs must be positive")
    fixed_max_tokens = None
    if args.max_tokens not in ("config", "context"):
        try:
            fixed_max_tokens = int(args.max_tokens)
        except ValueError:
            ap.error("--max-tokens must be 'config', 'context' or an integer")
        if fixed_max_tokens < 1:
            ap.error("--max-tokens must be positive")
    if args.think_budget is not None:
        if fixed_max_tokens is None:
            ap.error("--think-budget needs an integer --max-tokens")
        if not 0 < args.think_budget < fixed_max_tokens:
            ap.error("--think-budget must lie in (0, --max-tokens): the rest is left for the answer")

    cfg = ModelConfig.from_env(
        args.provider, config_path=args.config, profile=args.profile,
        node_model=args.node_model, curator_model=args.curator_model,
        max_concurrency=args.concurrency, parallel_runs=args.parallel_runs,
    )
    cells = [(ds, task) for ds in args.datasets for task in args.tasks]
    print(f"provider={cfg.provider} curator_model={cfg.curator_model} temperature={cfg.temperature} "
          f"eps={args.eps:g} runs/cell={args.runs} cells={len(cells)} "
          f"total={len(cells) * args.runs} LLM calls (1 per run)")
    if args.dry_run:
        for ds, task in cells:
            record = task_record(load_dataset(args.data, ds), ds, task)
            noisy = build_noisy_graph(record.graph(), naive_budget(args.eps).eps1, run_rng(args.seed, 0))
            print(f"  {ds:>3} {task:<14} n={record.vertex_num:>4} truth={float(record.answer):>9.1f} "
                  f"noisy_edges={noisy.m:>5} prompt_chars~{len(naive_prompt(record, noisy.edges, args.naive_prompt))}")
        return

    out = ROOT / "results" / "execution" / (args.tag or "")
    done: dict[tuple, dict] = {}
    if args.resume:
        if not args.tag or not (out / "manifest.json").exists():
            ap.error("--resume needs the --tag of an existing run")
        rows_path = out / "runs.jsonl"
        kept = []
        if rows_path.exists():
            for line in rows_path.open(encoding="utf-8"):
                if line.strip():
                    r = json.loads(line)
                    if r.get("reply") and not r.get("failed_calls"):
                        kept.append(r)
            rows_path.rename(out / f"runs.before-resume-{time.strftime('%Y%m%dT%H%M%S')}.jsonl")
        for r in kept:
            append_jsonl(r, rows_path)
            done.setdefault((r["dataset"], r["task"]), {})[r["run"]] = r
        print(f"resume {out}: {len(kept)} runs kept", flush=True)
    else:
        out = out_dir("execution", args.tag, f"naive_{cfg.curator_model}_{args.eps:g}")
    probe = create_model(cfg, "curator")
    generate_kwargs = dict(getattr(probe, "generate_kwargs", {}) or {})
    thinking = bool(((generate_kwargs.get("extra_body") or {}).get("chat_template_kwargs") or {}).get("enable_thinking"))
    args.context_budget = args.thinking_budget = None
    if args.max_tokens == "context" or args.think_budget is not None:
        if cfg.provider != "vllm" or not cfg.endpoint("curator"):
            ap.error("--max-tokens context / --think-budget need a vLLM curator endpoint")
        args.context_budget = ContextBudget(cfg.endpoint("curator"), cfg.curator_model, thinking)
    if args.max_tokens == "context":
        generate_kwargs["max_tokens"] = (f"context: {args.context_budget.max_model_len} - prompt tokens - "
                                         f"{args.context_budget.margin}")
    elif fixed_max_tokens is not None:
        generate_kwargs["max_tokens"] = fixed_max_tokens
    think_budget_info = None
    if args.think_budget is not None:
        if not thinking:
            ap.error("--think-budget needs a thinking-mode config (chat_template_kwargs.enable_thinking = true)")
        args.thinking_budget = ThinkingBudget(cfg, args.context_budget, generate_kwargs, fixed_max_tokens,
                                              args.think_budget, args.timeout)
        args.thinking_budget.check_template("How many triangles does the graph 0-1, 1-2, 2-0 have?")
        think_budget_info = {
            "think_budget": args.think_budget, "max_tokens": fixed_max_tokens,
            "endpoint": "/v1/completions on the Qwen3 chat template (checked against the server's /tokenize)",
            "rule": "generate up to think_budget tokens; if still inside <think> (finish_reason=length), append "
                    "stop_thinking and continue with max_tokens - used tokens; otherwise continue the answer",
            "stop_thinking": STOP_THINKING,
            "source": "Qwen3 Technical Report (2025), thinking budget",
        }
    if args.resume:
        old = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["settings"]
        for key, now in (("config", args.config), ("generate_kwargs", generate_kwargs),
                         ("think_budget", think_budget_info), ("naive_prompt", args.naive_prompt)):
            if json.loads(json.dumps(old.get(key))) != json.loads(json.dumps(now)):
                ap.error(f"--resume: {key} differs from {out}/manifest.json ({old.get(key)!r} vs {now!r})")
    else:
        write_manifest(out, {
            "script": "run_naive_llm.py", "datasets": args.datasets, "tasks": args.tasks, "runs": args.runs,
            "eps": args.eps, "seed": args.seed, "provider": cfg.provider, "curator_model": cfg.curator_model,
            "temperature": generate_kwargs.get("temperature", cfg.temperature), "naive_prompt": args.naive_prompt,
            "config": args.config, "generate_kwargs": generate_kwargs, "thinking": thinking, "timeout": args.timeout,
            "think_budget": think_budget_info,
            "answer_parsing": "text after the last </think> (thinking mode); no answer if <think> never closed",
            "routing": "naive_budget(eps): the whole budget on the RR noisy graph",
            "rng": "run_rng(seed, i) for both the LLM's noisy graph and the paired GT-Naive",
        })
    set_error_sink(out / "errors.jsonl")

    async def run_all() -> list[dict]:
        model = create_model(cfg, "curator")
        if hasattr(model, "client") and hasattr(model.client, "with_options"):
            model.client = model.client.with_options(timeout=args.timeout)
        if fixed_max_tokens is not None and args.thinking_budget is None:
            model.generate_kwargs = {**model.generate_kwargs, "max_tokens": fixed_max_tokens}
        formatter = create_formatter(cfg)
        limiter = asyncio.Semaphore(max(1, cfg.parallel_runs))

        prepared = {(ds, task): prepare_cell(args, cfg, ds, task, out, model, formatter, limiter, done.get((ds, task)))
                    for ds, task in cells}

        async def cell(ds: str, task: str, tasks: list) -> None:
            await asyncio.gather(*tasks)
            rows = prepared[(ds, task)][0]
            ok = [r["relative_error"] for r in rows if r["relative_error"] is not None]
            print(f"[{ds:>3} {task:<14}] answered {len(ok)}/{len(rows)} "
                  f"Naive={np.mean(ok) if ok else float('nan'):.4f} "
                  f"GT-Naive={np.mean([r['gt_naive_relative_error'] for r in rows]):.4f}", flush=True)

        # run-major order: run 1 of every cell, then run 2, ... (the limiter is FIFO), so an interrupted
        # run has the same number of runs in every cell
        per_cell: dict[tuple, list] = {key: [] for key in cells}
        for i in range(args.runs):
            for key in cells:
                job = prepared[key][1].get(i)
                if job is not None:
                    per_cell[key].append(asyncio.ensure_future(job(i)))
        await asyncio.gather(*(cell(ds, task, per_cell[(ds, task)]) for ds, task in cells))
        return [r for rows, _ in prepared.values() for r in rows]

    rows = asyncio.run(run_all())
    summary = summarize(rows)
    write_json(summary, out / "summary.json")
    table = build_table(summary, args.datasets, args.tasks,
                        {"Naive (LLM)": "Naive", "GT-Naive (same runs)": "GT-Naive",
                         "Naive - GT-Naive": "naive_minus_gt", "Naive (end-to-end)": "Naive (end-to-end)",
                         "GT-Naive (all runs)": "GT-Naive (all runs)"})
    (out / "table.md").write_text(
        f"Naive (LLM) on the CertiCount tasks: eps = {args.eps:g}, {args.runs} runs per cell, "
        f"model = {cfg.curator_model} ({'thinking' if thinking else 'non-thinking'}"
        + (f", output budget {fixed_max_tokens}, thinking budget {args.think_budget}" if args.think_budget else "")
        + f"), prompt = {args.naive_prompt}. "
        "Mean relative error, lower is better.\n\n"
        f"{table}\n\n"
        "Naive = the model answers from the RR noisy edge list only; GT-Naive = the exact count on the same "
        "noisy graph; Naive - GT-Naive > 0 means the model's execution is worse than perfect execution of the "
        "same mechanism.\n",
        encoding="utf-8",
    )
    print("\n" + table)
    print(f"\nsaved in {out}/")


if __name__ == "__main__":
    main()
