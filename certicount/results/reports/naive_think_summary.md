# Naive with Qwen3-8B thinking mode (ε = 2)

Mean relative error `|f̂ − f| / max(f, 0.001 n)`, lower is better; the answer 0 scores exactly 1. End-to-end: a Naive run without a usable number, a CertiCount design that is not accepted / not released, and a refused GT-Select run answer 0. Naive: CU–EE × 20 runs (PM's noisy edge list exceeds the 32k context). `Naive (think)`: Qwen3-8B thinking, temperature 0.6, top_p 0.95, top_k 20, 17500 output tokens per call (the same for every prompt; it fits the longest EE prompt in the 32k context) with Qwen3's thinking budget of 13000 tokens: reasoning still open at the budget is halted with the official stop-thinking instruction and the model answers from it (`think forced`); only the text after `</think>` is parsed. `Naive (no think)`: the earlier non-thinking runs (temperature 0, 4096 / 8192 output tokens), extension tasks only. CertiCount: Qwen3-8B thinking curator, generic (zero-shot) prompt core, 20 designs × 100 runs. `Expert program`: GT-Select (degree / k-stars: the paired GT-DSL-node). `Answer n`: answers the public n, a reference that does not count.

## 1. Main table (end-to-end)

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. (CU-EE) |
|---|---|---|---|---|---|---|---|---|
| degree | Naive (think) | - | 0.9284 | 0.8407 | 0.6476 | 1.6537 | 0.5903 | 0.9321 |
| degree | GT-Naive | 5.7894 | 1.0650 | 1.1762 | 1.1317 | 3.2689 | 1.7045 | 1.6692 |
| degree | Expert program | 0.0030 | 0.0216 | 0.0169 | 0.0116 | 0.0249 | 0.0057 | 0.0161 |
| degree | CertiCount | 0.0045 | 0.0217 | 0.0178 | 0.0126 | 0.0252 | 0.0086 | 0.0172 |
| degree | Answer n (reference) | 49.6689 | 10.2196 | 11.0881 | 10.6713 | 28.8226 | 15.4117 | 15.2426 |
| 2-star | Naive (think) | - | 2.2764 | 0.9286 | 0.3561 | 3.9454 | 2.6113 | 2.0236 |
| 2-star | GT-Naive | 9.9648 | 3.5793 | 3.1869 | 1.9166 | 13.0502 | 4.4687 | 5.2404 |
| 2-star | Expert program | 0.0074 | 0.0985 | 0.0608 | 0.0388 | 0.1067 | 0.0250 | 0.0660 |
| 2-star | CertiCount | 0.0074 | 0.0985 | 0.1078 | 0.0388 | 0.1067 | 0.0250 | 0.0754 |
| 2-star | Answer n (reference) | 0.9943 | 0.8836 | 0.9328 | 0.9726 | 0.8143 | 0.9807 | 0.9168 |
| 3-star | Naive (think) | - | 7.4766 | 3.0023 | 0.8340 | 243.5991 | 3.4731 | 51.6770 |
| 3-star | GT-Naive | 5.0055 | 9.9833 | 6.7146 | 1.9935 | 29.8215 | 7.4961 | 11.2018 |
| 3-star | Expert program | 0.0087 | 0.4195 | 0.1783 | 0.0645 | 0.2984 | 0.0402 | 0.2002 |
| 3-star | CertiCount | 0.0583 | 0.4195 | 0.1783 | 0.0645 | 0.2984 | 0.0402 | 0.2002 |
| 3-star | Answer n (reference) | 0.9999 | 0.9008 | 0.9667 | 0.9949 | 0.9007 | 0.9964 | 0.9519 |
| triangle | Naive (think) | - | 2.7395 | 0.9153 | 0.6661 | 123.7274 | 0.7034 | 25.7503 |
| triangle | GT-Naive | 12.0618 | 1.4339 | 1.8557 | 0.5624 | 7.0034 | 2.0047 | 2.5720 |
| triangle | Expert program | 0.1591 | 0.5554 | 0.4748 | 0.1497 | 0.8732 | 0.2388 | 0.4584 |
| triangle | CertiCount | 0.3107 | 0.8610 | 0.6895 | 0.3067 | 1.3536 | 0.3032 | 0.7028 |
| triangle | Answer n (reference) | 0.8621 | 0.1404 | 0.3474 | 0.8351 | 1.0476 | 0.8391 | 0.6419 |
| open-wedge | Naive (think) | - | 3.9632 | 1.1310 | 5.5590 | 11.4958 | 4.2469 | 5.2792 |
| open-wedge | Naive (no think) | - | 3.3560 | 0.9234 | 0.9201 | 1.7463 | 1.0513 | 1.5994 |
| open-wedge | GT-Naive | 9.6668 | 5.0468 | 3.7815 | 3.2650 | 15.3111 | 5.8493 | 6.6507 |
| open-wedge | Expert program | 0.0354 | 0.4052 | 0.2650 | 0.1591 | 0.3915 | 0.1764 | 0.2794 |
| open-wedge | CertiCount | 0.0292 | 0.7410 | 0.4184 | 0.3038 | 0.7182 | 0.1739 | 0.4711 |
| open-wedge | Answer n (reference) | 0.9935 | 0.8040 | 0.9028 | 0.9453 | 0.7448 | 0.9700 | 0.8734 |
| degree-ge3 | Naive (think) | - | 0.1570 | 0.2883 | 0.4310 | 1.2371 | 0.2773 | 0.4781 |
| degree-ge3 | Naive (no think) | - | 0.0988 | 0.2191 | 0.7870 | 1.1971 | 0.9591 | 0.6522 |
| degree-ge3 | GT-Naive | 0.0486 | 0.1375 | 0.3181 | 0.5395 | 1.4566 | 0.1818 | 0.5267 |
| degree-ge3 | Expert program | 0.0277 | 0.0929 | 0.0947 | 0.0991 | 0.1484 | 0.0558 | 0.0982 |
| degree-ge3 | CertiCount | 0.0292 | 0.1522 | 0.2025 | 0.1175 | 0.1766 | 0.0602 | 0.1418 |
| degree-ge3 | Answer n (reference) | 0.0486 | 0.1395 | 0.3191 | 0.5400 | 1.4571 | 0.1818 | 0.5275 |
| tailed-triangle | Naive (think) | - | 2.9608 | 0.7565 | 1.2936 | 2.1018 | 1.0259 | 1.6277 |
| tailed-triangle | Naive (no think) | - | 0.8655 | 0.9620 | 0.9761 | 1.0175 | 0.9747 | 0.9592 |
| tailed-triangle | GT-Naive | 15.4060 | 5.3063 | 4.5107 | 1.3393 | 30.8269 | 4.8144 | 9.3595 |
| tailed-triangle | Expert program | 0.4504 | 2.7376 | 1.4874 | 1.0000 | 8.5694 | 1.0000 | 2.9589 |
| tailed-triangle | CertiCount | 0.6368 | 1.4892 | 1.1247 | 1.0000 | 7.4964 | 1.0000 | 2.4221 |
| tailed-triangle | Answer n (reference) | 0.9992 | 0.9109 | 0.9623 | 0.9950 | 0.7784 | 0.9958 | 0.9285 |

CertiCount vs Naive, cells (CU–EE) where each mean is lower:

| Naive | task | cells | CertiCount lower | Naive lower |
|---|---|---|---|---|
| Naive (think) | degree | 5 | 5 | 0 |
| Naive (think) | 2-star | 5 | 5 | 0 |
| Naive (think) | 3-star | 5 | 5 | 0 |
| Naive (think) | triangle | 5 | 5 | 0 |
| Naive (think) | open-wedge | 5 | 5 | 0 |
| Naive (think) | degree-ge3 | 5 | 5 | 0 |
| Naive (think) | tailed-triangle | 5 | 3 | 2 |
| Naive (no think) | open-wedge | 5 | 5 | 0 |
| Naive (no think) | degree-ge3 | 5 | 4 | 1 |
| Naive (no think) | tailed-triangle | 5 | 0 | 5 |

## 2. Coverage

`answered`: runs with a usable number; `think forced`: runs whose reasoning reached the thinking budget and was halted; `think cut`: runs whose output ended inside `<think>` (no answer); `CertiCount release`: designs that release a program.

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. (CU-EE) |
|---|---|---|---|---|---|---|---|---|
| degree | Naive (think) answered | - | 1.00 | 1.00 | 1.00 | 1.00 | 0.95 | 0.99 |
| degree | Naive (think) think forced | - | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 |
| degree | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| degree | CertiCount release | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 2-star | Naive (think) answered | - | 1.00 | 1.00 | 1.00 | 0.90 | 0.80 | 0.94 |
| 2-star | Naive (think) think forced | - | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 2-star | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 2-star | CertiCount release | 1.00 | 1.00 | 0.95 | 1.00 | 1.00 | 1.00 | 0.99 |
| 3-star | Naive (think) answered | - | 1.00 | 1.00 | 0.90 | 0.90 | 0.85 | 0.93 |
| 3-star | Naive (think) think forced | - | 1.00 | 1.00 | 1.00 | 1.00 | 0.95 | 0.99 |
| 3-star | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 3-star | CertiCount release | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| triangle | Naive (think) answered | - | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| triangle | Naive (think) think forced | - | 1.00 | 1.00 | 1.00 | 1.00 | 0.90 | 0.98 |
| triangle | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| triangle | CertiCount release | 0.95 | 0.95 | 0.80 | 0.90 | 0.95 | 0.95 | 0.91 |
| open-wedge | Naive (think) answered | - | 1.00 | 1.00 | 1.00 | 1.00 | 0.95 | 0.99 |
| open-wedge | Naive (think) think forced | - | 1.00 | 1.00 | 1.00 | 1.00 | 0.85 | 0.97 |
| open-wedge | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| open-wedge | Naive (no think) answered | - | 0.95 | 0.35 | 0.10 | 0.50 | 0.30 | 0.44 |
| open-wedge | CertiCount release | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| degree-ge3 | Naive (think) answered | - | 1.00 | 1.00 | 0.95 | 1.00 | 0.95 | 0.98 |
| degree-ge3 | Naive (think) think forced | - | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| degree-ge3 | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| degree-ge3 | Naive (no think) answered | - | 1.00 | 0.95 | 0.40 | 0.45 | 0.05 | 0.57 |
| degree-ge3 | CertiCount release | 1.00 | 0.95 | 0.90 | 1.00 | 1.00 | 1.00 | 0.97 |
| tailed-triangle | Naive (think) answered | - | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| tailed-triangle | Naive (think) think forced | - | 1.00 | 1.00 | 0.95 | 1.00 | 0.55 | 0.90 |
| tailed-triangle | Naive (think) think cut | - | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| tailed-triangle | Naive (no think) answered | - | 0.85 | 0.85 | 0.85 | 0.85 | 0.90 | 0.86 |
| tailed-triangle | CertiCount release | 0.60 | 0.30 | 0.25 | 0.00 | 0.85 | 0.00 | 0.28 |

## 3. Answered runs only

`- GT-Naive`: paired mean of RE(Naive) − RE(GT-Naive) on the same noisy graph (the model's execution error); `within 2x`: share of answers in [f/2, 2f].

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. (CU-EE) |
|---|---|---|---|---|---|---|---|---|
| degree | Naive (think), answered | - | 0.9284 | 0.8407 | 0.6476 | 1.6537 | 0.5687 | 0.9278 |
| degree | Naive (think) - GT-Naive | - | -0.1716 | -0.3527 | -0.4883 | -1.6423 | -1.1506 | -0.7611 |
| degree | Naive (think) within 2x | - | 0.4000 | 0.3500 | 0.5500 | 0.5000 | 0.7368 | 0.5074 |
| 2-star | Naive (think), answered | - | 2.2764 | 0.9286 | 0.3561 | 4.2726 | 3.0141 | 2.1696 |
| 2-star | Naive (think) - GT-Naive | - | -1.4559 | -2.3147 | -1.5684 | -8.8842 | -1.5106 | -3.1468 |
| 2-star | Naive (think) within 2x | - | 0.0000 | 0.5000 | 0.7500 | 0.0000 | 0.5000 | 0.3500 |
| 3-star | Naive (think), answered | - | 7.4766 | 3.0023 | 0.8155 | 270.5545 | 3.9096 | 57.1517 |
| 3-star | Naive (think) - GT-Naive | - | -3.0511 | -3.8587 | -1.1810 | 239.9825 | -3.6750 | 45.6433 |
| 3-star | Naive (think) within 2x | - | 0.0000 | 0.1500 | 0.6667 | 0.0000 | 0.1765 | 0.1986 |
| triangle | Naive (think), answered | - | 2.7395 | 0.9153 | 0.6661 | 123.7274 | 0.7034 | 25.7503 |
| triangle | Naive (think) - GT-Naive | - | 1.2281 | -0.9711 | 0.1074 | 116.5940 | -1.3515 | 23.1214 |
| triangle | Naive (think) within 2x | - | 0.3000 | 0.5500 | 0.3000 | 0.0500 | 0.4000 | 0.3200 |
| open-wedge | Naive (think), answered | - | 3.9632 | 1.1310 | 5.5590 | 11.4958 | 4.4178 | 5.3134 |
| open-wedge | Naive (think) - GT-Naive | - | -1.2882 | -2.7186 | 2.2744 | -4.0101 | -1.4697 | -1.4424 |
| open-wedge | Naive (think) within 2x | - | 0.1000 | 0.5000 | 0.3000 | 0.0000 | 0.1053 | 0.2011 |
| open-wedge | Naive (no think), answered | - | 3.4800 | 0.7810 | 0.2011 | 2.4926 | 1.1708 | 1.6251 |
| open-wedge | Naive (no think) - GT-Naive | - | -1.8114 | -3.1364 | -3.1560 | -12.5487 | -4.8368 | -5.0978 |
| open-wedge | Naive (no think) within 2x | - | 0.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.4000 |
| degree-ge3 | Naive (think), answered | - | 0.1570 | 0.2883 | 0.4011 | 1.2371 | 0.2392 | 0.4645 |
| degree-ge3 | Naive (think) - GT-Naive | - | 0.0174 | -0.0298 | -0.1379 | -0.2200 | 0.0574 | -0.0626 |
| degree-ge3 | Naive (think) within 2x | - | 1.0000 | 1.0000 | 1.0000 | 0.1000 | 0.8421 | 0.7884 |
| degree-ge3 | Naive (no think), answered | - | 0.0988 | 0.1781 | 0.4675 | 1.4381 | 0.1818 | 0.4729 |
| degree-ge3 | Naive (no think) - GT-Naive | - | -0.0407 | -0.1400 | -0.0700 | -0.0190 | 0.0000 | -0.0539 |
| degree-ge3 | Naive (no think) within 2x | - | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 0.8000 |
| tailed-triangle | Naive (think), answered | - | 2.9608 | 0.7565 | 1.2936 | 2.1018 | 1.0259 | 1.6277 |
| tailed-triangle | Naive (think) - GT-Naive | - | -2.6426 | -3.8503 | -0.0437 | -29.5213 | -3.9056 | -7.9927 |
| tailed-triangle | Naive (think) within 2x | - | 0.1500 | 0.4000 | 0.2000 | 0.1500 | 0.0000 | 0.1800 |
| tailed-triangle | Naive (no think), answered | - | 0.8417 | 0.9553 | 0.9719 | 1.0206 | 0.9719 | 0.9523 |
| tailed-triangle | Naive (no think) - GT-Naive | - | -4.7552 | -3.5874 | -0.3885 | -31.5805 | -3.9436 | -8.8510 |
| tailed-triangle | Naive (no think) within 2x | - | 0.0588 | 0.1765 | 0.0000 | 0.0000 | 0.0000 | 0.0471 |

## 4. Does the answer follow the data?

Median answer per dataset (CU, Do, ML, CS, EE) against the truth; `slope`: log-log slope of the median answer on the truth over the five datasets (about 1: the answer scales with the graph; about 0: the same number everywhere).

| task | truths (CU..EE) | median answer (think) | slope (think) | median answer (no think) | slope (no think) |
|---|---|---|---|---|---|
| degree | 4.36735, 5.12903, 6.5974, 2.88372, 8.71329 | 8.94939, 10.7096, 9.805, 6.545, 10.1258 | 0.4021 | - | - |
| 2-star | 421, 923, 2808, 463, 7427 | 1289, 1854.5, 2405, 2296.5, 13705.5 | 0.6366 | - | - |
| 3-star | 494, 1861, 15177, 866, 39542 | 4440, 6000, 12900, 12839.5, 107932 | 0.5444 | - | - |
| triangle | 57, 95, 467, 42, 889 | 151.5, 109, 145.5, 121.5, 341.5 | 0.2534 | - | - |
| open-wedge | 250, 638, 1407, 337, 4760 | 1073, 1181.5, 3101, 2784, 11934 | 0.7025 | 1120, 1120, 1124, 1177, 6789.5 | 0.5561 |
| degree-ge3 | 43, 47, 50, 35, 121 | 48.5, 60.5, 74, 83, 141 | 0.6557 | 44, 57, 74.5, 86, 143 | 0.6825 |
| tailed-triangle | 550, 1644, 15347, 388, 34384 | 372, 474, 1440, 1052, 458 | 0.0374 | 120, 120, 120, 120, 1200 | 0.3574 |
