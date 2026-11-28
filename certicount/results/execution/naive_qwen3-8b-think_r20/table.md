Naive (LLM) on the CertiCount tasks: eps = 2, 20 runs per cell, model = Qwen3-8B (thinking, output budget 17500, thinking budget 13000), prompt = boxed. Mean relative error, lower is better.

| Task | Method | CU | Do | ML | CS | EE | Avg. |
|---|---|---|---|---|---|---|---|
| degree | Naive (LLM) | 0.9284 | 0.8407 | 0.6476 | 1.6537 | 0.5687 | 0.9278 |
| degree | GT-Naive (same runs) | 1.1000 | 1.1934 | 1.1358 | 3.2960 | 1.7194 | 1.6889 |
| degree | Naive - GT-Naive | -0.1716 | -0.3527 | -0.4883 | -1.6423 | -1.1506 | -0.7611 |
| degree | Naive (end-to-end) | 0.9284 | 0.8407 | 0.6476 | 1.6537 | 0.5903 | 0.9321 |
| degree | GT-Naive (all runs) | 1.1000 | 1.1934 | 1.1358 | 3.2960 | 1.7175 | 1.6885 |
| 2-star | Naive (LLM) | 2.2764 | 0.9286 | 0.3561 | 4.2726 | 3.0141 | 2.1696 |
| 2-star | GT-Naive (same runs) | 3.7323 | 3.2433 | 1.9245 | 13.1568 | 4.5247 | 5.3163 |
| 2-star | Naive - GT-Naive | -1.4559 | -2.3147 | -1.5684 | -8.8842 | -1.5106 | -3.1468 |
| 2-star | Naive (end-to-end) | 2.2764 | 0.9286 | 0.3561 | 3.9454 | 2.6113 | 2.0236 |
| 2-star | GT-Naive (all runs) | 3.7323 | 3.2433 | 1.9245 | 13.2274 | 4.5165 | 5.3288 |
| 3-star | Naive (LLM) | 7.4766 | 3.0023 | 0.8155 | 270.5545 | 3.9096 | 57.1517 |
| 3-star | GT-Naive (same runs) | 10.5277 | 6.8610 | 1.9965 | 30.5720 | 7.5845 | 11.5084 |
| 3-star | Naive - GT-Naive | -3.0511 | -3.8587 | -1.1810 | 239.9825 | -3.6750 | 45.6433 |
| 3-star | Naive (end-to-end) | 7.4766 | 3.0023 | 0.8340 | 243.5991 | 3.4731 | 51.6770 |
| 3-star | GT-Naive (all runs) | 10.5277 | 6.8610 | 2.0071 | 30.4347 | 7.5900 | 11.4841 |
| triangle | Naive (LLM) | 2.7395 | 0.9153 | 0.6661 | 123.7274 | 0.7034 | 25.7503 |
| triangle | GT-Naive (same runs) | 1.5114 | 1.8863 | 0.5587 | 7.1333 | 2.0548 | 2.6289 |
| triangle | Naive - GT-Naive | 1.2281 | -0.9711 | 0.1074 | 116.5940 | -1.3515 | 23.1214 |
| triangle | Naive (end-to-end) | 2.7395 | 0.9153 | 0.6661 | 123.7274 | 0.7034 | 25.7503 |
| triangle | GT-Naive (all runs) | 1.5114 | 1.8863 | 0.5587 | 7.1333 | 2.0548 | 2.6289 |
| open-wedge | Naive (LLM) | 3.9632 | 1.1310 | 5.5590 | 11.4958 | 4.4178 | 5.3134 |
| open-wedge | GT-Naive (same runs) | 5.2514 | 3.8495 | 3.2846 | 15.5059 | 5.8875 | 6.7558 |
| open-wedge | Naive - GT-Naive | -1.2882 | -2.7186 | 2.2744 | -4.0101 | -1.4697 | -1.4424 |
| open-wedge | Naive (end-to-end) | 3.9632 | 1.1310 | 5.5590 | 11.4958 | 4.2469 | 5.2792 |
| open-wedge | GT-Naive (all runs) | 5.2514 | 3.8495 | 3.2846 | 15.5059 | 5.8957 | 6.7574 |
| degree-ge3 | Naive (LLM) | 0.1570 | 0.2883 | 0.4011 | 1.2371 | 0.2392 | 0.4645 |
| degree-ge3 | GT-Naive (same runs) | 0.1395 | 0.3181 | 0.5389 | 1.4571 | 0.1818 | 0.5271 |
| degree-ge3 | Naive - GT-Naive | 0.0174 | -0.0298 | -0.1379 | -0.2200 | 0.0574 | -0.0626 |
| degree-ge3 | Naive (end-to-end) | 0.1570 | 0.2883 | 0.4310 | 1.2371 | 0.2773 | 0.4781 |
| degree-ge3 | GT-Naive (all runs) | 0.1395 | 0.3181 | 0.5390 | 1.4571 | 0.1818 | 0.5271 |
| tailed-triangle | Naive (LLM) | 2.9608 | 0.7565 | 1.2936 | 2.1018 | 1.0259 | 1.6277 |
| tailed-triangle | GT-Naive (same runs) | 5.6035 | 4.6068 | 1.3373 | 31.6231 | 4.9315 | 9.6204 |
| tailed-triangle | Naive - GT-Naive | -2.6426 | -3.8503 | -0.0437 | -29.5213 | -3.9056 | -7.9927 |
| tailed-triangle | Naive (end-to-end) | 2.9608 | 0.7565 | 1.2936 | 2.1018 | 1.0259 | 1.6277 |
| tailed-triangle | GT-Naive (all runs) | 5.6035 | 4.6068 | 1.3373 | 31.6231 | 4.9315 | 9.6204 |

Naive = the model answers from the RR noisy edge list only; GT-Naive = the exact count on the same noisy graph; Naive - GT-Naive > 0 means the model's execution is worse than perfect execution of the same mechanism.
