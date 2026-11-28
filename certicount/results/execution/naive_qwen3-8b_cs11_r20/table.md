Naive (LLM) on the CertiCount tasks: eps = 2, 20 runs per cell, model = Qwen3-8B, prompt = boxed. Mean relative error, lower is better.

| Task | Method | CU | Do | ML | CS | EE | Avg. |
|---|---|---|---|---|---|---|---|
| diamond | Naive (LLM) | 4.8052 | 0.7341 | 0.9388 | 1.4231 | 0.9312 | 1.7665 |
| diamond | GT-Naive (same runs) | 4.6642 | 2.5647 | 0.2599 | 18.1385 | 2.0845 | 5.5423 |
| diamond | Naive - GT-Naive | 0.1410 | -1.8306 | 0.6789 | -16.7154 | -1.1533 | -3.7759 |
| tailed-triangle | Naive (LLM) | 0.8417 | 0.9553 | 0.9719 | 1.0206 | 0.9719 | 0.9523 |
| tailed-triangle | GT-Naive (same runs) | 5.5969 | 4.5427 | 1.3604 | 32.6011 | 4.9155 | 9.8033 |
| tailed-triangle | Naive - GT-Naive | -4.7552 | -3.5874 | -0.3885 | -31.5805 | -3.9436 | -8.8510 |

Naive = the model answers from the RR noisy edge list only; GT-Naive = the exact count on the same noisy graph; Naive - GT-Naive > 0 means the model's execution is worse than perfect execution of the same mechanism.
