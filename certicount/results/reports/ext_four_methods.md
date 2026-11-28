# Extension tasks: Naive (Qwen3-8B), GT-Naive, GT-Select, CertiCount (ε = 2)

Mean relative error `|f̂ − f| / max(f, 0.001 n)`, lower is better; the answer 0 scores exactly 1. Every method answers every query: Naive is scored 0 without a usable number, GT-Select / CertiCount answer 0 when they release no program. `Answer n` is a reference that does not count (not a method). Naive: PM not run (32k context).

Models: CertiCount's curator is Qwen3-8B in thinking mode (temperature 0.6, configs/vllm_qwen3-8b-think_design.toml); Naive (Qwen3-8B) is non-thinking (enable_thinking = false, temperature 0, ../psc/config.vllm.toml, as the paper's Exp7). GT-Naive / GT-Select call no model.

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. (CU-EE) |
|---|---|---|---|---|---|---|---|---|
| open-wedge | Naive (Qwen3-8B) | - | 3.3560 | 0.9234 | 0.9201 | 1.7463 | 1.0513 | 1.5994 |
| open-wedge | GT-Naive | 9.6668 | 5.0468 | 3.7815 | 3.2650 | 15.3111 | 5.8493 | 6.6507 |
| open-wedge | GT-Select | 0.0354 | 0.4052 | 0.2650 | 0.1591 | 0.3915 | 0.1764 | 0.2794 |
| open-wedge | CertiCount | 0.0292 | 0.7410 | 0.4184 | 0.3038 | 0.7182 | 0.1739 | 0.4711 |
| open-wedge | Answer n (reference) | 0.9935 | 0.8040 | 0.9028 | 0.9453 | 0.7448 | 0.9700 | 0.8734 |
| degree-ge3 | Naive (Qwen3-8B) | - | 0.0988 | 0.2191 | 0.7870 | 1.1971 | 0.9591 | 0.6522 |
| degree-ge3 | GT-Naive | 0.0486 | 0.1375 | 0.3181 | 0.5395 | 1.4566 | 0.1818 | 0.5267 |
| degree-ge3 | GT-Select | 0.0277 | 0.0929 | 0.0947 | 0.0991 | 0.1484 | 0.0558 | 0.0982 |
| degree-ge3 | CertiCount | 0.0292 | 0.1522 | 0.2025 | 0.1175 | 0.1766 | 0.0602 | 0.1418 |
| degree-ge3 | Answer n (reference) | 0.0486 | 0.1395 | 0.3191 | 0.5400 | 1.4571 | 0.1818 | 0.5275 |

## Coverage

`Naive answer rate`: runs with a usable number; `release rate`: GT-Select runs / CertiCount designs that release a program.

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. (CU-EE) |
|---|---|---|---|---|---|---|---|---|
| open-wedge | Naive answer rate | - | 0.95 | 0.35 | 0.10 | 0.50 | 0.30 | 0.44 |
| open-wedge | GT-Select release rate | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| open-wedge | CertiCount release rate | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| degree-ge3 | Naive answer rate | - | 1.00 | 0.95 | 0.40 | 0.45 | 0.05 | 0.57 |
| degree-ge3 | GT-Select release rate | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| degree-ge3 | CertiCount release rate | 1.00 | 0.95 | 0.90 | 1.00 | 1.00 | 1.00 | 0.97 |

## Conditional errors (answered / released runs only)

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. (CU-EE) |
|---|---|---|---|---|---|---|---|---|
| open-wedge | Naive (answered) | - | 3.4800 | 0.7810 | 0.2011 | 2.4926 | 1.1708 | 1.6251 |
| open-wedge | CertiCount (released) | 0.0292 | 0.7410 | 0.4184 | 0.3038 | 0.7182 | 0.1739 | 0.4711 |
| degree-ge3 | Naive (answered) | - | 0.0988 | 0.1781 | 0.4675 | 1.4381 | 0.1818 | 0.4729 |
| degree-ge3 | CertiCount (released) | 0.0292 | 0.1075 | 0.1139 | 0.1175 | 0.1766 | 0.0602 | 0.1152 |

## CertiCount paired with the code references (same run indices, clustered se)

| dataset | task | designs | pairs | cc_minus_naive | se_naive_cl | vs_naive | cc_minus_select | se_select_cl | vs_select |
|---|---|---|---|---|---|---|---|---|---|
| PM | open-wedge | 20 | 2000 | -9.6478 | 0.0158 | better | -0.0004663 | 0.0003164 | n.s. |
| CU | open-wedge | 20 | 2000 | -4.3881 | 0.0813 | better | 0.3655 | 0.0460 | worse |
| Do | open-wedge | 20 | 2000 | -3.4013 | 0.0468 | better | 0.1838 | 0.0230 | worse |
| ML | open-wedge | 20 | 2000 | -2.9708 | 0.0289 | better | 0.1448 | 0.0155 | worse |
| CS | open-wedge | 20 | 2000 | -14.6141 | 0.1068 | better | 0.3390 | 0.0482 | worse |
| EE | open-wedge | 20 | 2000 | -5.6573 | 0.0260 | better | -0.0073 | 0.0037 | better |
| PM | degree-ge3 | 20 | 2000 | -0.0194 | 0.0017 | better | 0.0011 | 0.0009274 | n.s. |
| CU | degree-ge3 | 20 | 2000 | 0.0152 | 0.0438 | n.s. | 0.0445 | 0.0433 | n.s. |
| Do | degree-ge3 | 20 | 2000 | -0.1162 | 0.0595 | n.s. | 0.0882 | 0.0592 | n.s. |
| ML | degree-ge3 | 20 | 2000 | -0.4217 | 0.0080 | better | -0.0004278 | 0.0009257 | n.s. |
| CS | degree-ge3 | 20 | 2000 | -1.2800 | 0.0099 | better | 0.0003065 | 0.0033 | n.s. |
| EE | degree-ge3 | 20 | 2000 | -0.1216 | 0.0035 | better | 0.0017 | 0.0015 | n.s. |
