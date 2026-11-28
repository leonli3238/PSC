# CS11: diamond and tailed-triangle (per-node architecture, ε = 2, Qwen3-8B)

Mean relative error `|f̂ − f| / max(f, 0.001 n)`, lower is better. The answer 0 scores exactly 1. Every method answers every query: CertiCount and GT-Select return 0 when the release rule (CS9: design-time simulated score < 1) admits no certified program; Naive is scored 0 when its reply has no usable number.

## 0. Saturation screen: how far do answers without counting get?

`Guess-n`: answer n; `Guess-m'`: answer the edge count of the RR noisy graph (ε = 2, the Naive model's input; mean over runs 0..19). `saturated_on`: datasets where one of the two guesses is within 0.5.

| task | datasets | guess_within_0.5 | saturated_on | min_guess_RE | median_truth_per_n |
|---|---|---|---|---|---|
| triangle-node | 6 | 5 | PM,CU,Do,ML,EE | 0.0203 | 0.8255 |
| triangle-edge | 6 | 2 | Do,CS | 0.0000 | 2.5677 |
| degree-ge3 | 6 | 4 | PM,CU,Do,EE | 0.0486 | 0.8021 |
| open-wedge | 6 | 2 | CU,Do | 0.1012 | 14.2815 |
| triangle | 6 | 3 | CU,Do,ML | 0.1404 | 3.7986 |
| diamond | 6 | 2 | CU,Do | 0.1625 | 28.3145 |
| tailed-triangle | 6 | 1 | CS | 0.3729 | 112.9139 |

<details><summary>per dataset</summary>

| task | dataset | n | m | truth | truth_per_n | truth_per_m | Guess-n | Guess-m' |
|---|---|---|---|---|---|---|---|---|
| triangle-node | PM | 453 | 2025 | 444.0000 | 0.9801 | 0.2193 | 0.0203 | 30.0530 |
| triangle-edge | PM | 453 | 2025 | 2007.0000 | 4.4305 | 0.9911 | 0.7743 | 5.8697 |
| degree-ge3 | PM | 453 | 2025 | 432.0000 | 0.9536 | 0.2133 | 0.0486 | 30.9156 |
| open-wedge | PM | 453 | 2025 | 6.932e+04 | 153.0265 | 34.2326 | 0.9935 | 0.8011 |
| triangle | PM | 453 | 2025 | 3284.0000 | 7.2494 | 1.6217 | 0.8621 | 3.1984 |
| diamond | PM | 453 | 2025 | 5.47e+04 | 120.7439 | 27.0109 | 0.9917 | 0.7479 |
| tailed-triangle | PM | 453 | 2025 | 5.46e+05 | 1205.3201 | 269.6346 | 0.9992 | 0.9747 |
| triangle-node | CU | 49 | 107 | 48.0000 | 0.9796 | 0.4486 | 0.0208 | 3.6812 |
| triangle-edge | CU | 49 | 107 | 104.0000 | 2.1224 | 0.9720 | 0.5288 | 1.1606 |
| degree-ge3 | CU | 49 | 107 | 43.0000 | 0.8776 | 0.4019 | 0.1395 | 4.2256 |
| open-wedge | CU | 49 | 107 | 250.0000 | 5.1020 | 2.3364 | 0.8040 | 0.1012 |
| triangle | CU | 49 | 107 | 57.0000 | 1.1633 | 0.5327 | 0.1404 | 2.9421 |
| diamond | CU | 49 | 107 | 67.0000 | 1.3673 | 0.6262 | 0.2687 | 2.3537 |
| tailed-triangle | CU | 49 | 107 | 550.0000 | 11.2245 | 5.1402 | 0.9109 | 0.5915 |
| triangle-node | Do | 62 | 159 | 46.0000 | 0.7419 | 0.2893 | 0.3478 | 6.5815 |
| triangle-edge | Do | 62 | 159 | 121.0000 | 1.9516 | 0.7610 | 0.4876 | 1.8822 |
| degree-ge3 | Do | 62 | 159 | 47.0000 | 0.7581 | 0.2956 | 0.3191 | 6.4202 |
| open-wedge | Do | 62 | 159 | 638.0000 | 10.2903 | 4.0126 | 0.9028 | 0.4534 |
| triangle | Do | 62 | 159 | 95.0000 | 1.5323 | 0.5975 | 0.3474 | 2.6711 |
| diamond | Do | 62 | 159 | 300.0000 | 4.8387 | 1.8868 | 0.7933 | 0.1625 |
| tailed-triangle | Do | 62 | 159 | 1644.0000 | 26.5161 | 10.3396 | 0.9623 | 0.7879 |
| triangle-node | ML | 77 | 254 | 57.0000 | 0.7403 | 0.2244 | 0.3509 | 8.5175 |
| triangle-edge | ML | 77 | 254 | 232.0000 | 3.0130 | 0.9134 | 0.6681 | 1.3384 |
| degree-ge3 | ML | 77 | 254 | 50.0000 | 0.6494 | 0.1969 | 0.5400 | 9.8500 |
| open-wedge | ML | 77 | 254 | 1407.0000 | 18.2727 | 5.5394 | 0.9453 | 0.6144 |
| triangle | ML | 77 | 254 | 467.0000 | 6.0649 | 1.8386 | 0.8351 | 0.1617 |
| diamond | ML | 77 | 254 | 4544.0000 | 59.0130 | 17.8898 | 0.9831 | 0.8806 |
| tailed-triangle | ML | 77 | 254 | 1.535e+04 | 199.3117 | 60.4213 | 0.9950 | 0.9647 |
| triangle-node | CS | 86 | 124 | 54.0000 | 0.6279 | 0.4355 | 0.5926 | 8.8648 |
| triangle-edge | CS | 86 | 124 | 86.0000 | 1.0000 | 0.6935 | 0.0000 | 5.1942 |
| degree-ge3 | CS | 86 | 124 | 35.0000 | 0.4070 | 0.2823 | 1.4571 | 14.2200 |
| open-wedge | CS | 86 | 124 | 337.0000 | 3.9186 | 2.7177 | 0.7448 | 0.5807 |
| triangle | CS | 86 | 124 | 42.0000 | 0.4884 | 0.3387 | 1.0476 | 11.6833 |
| diamond | CS | 86 | 124 | 52.0000 | 0.6047 | 0.4194 | 0.6538 | 9.2442 |
| tailed-triangle | CS | 86 | 124 | 388.0000 | 4.5116 | 3.1290 | 0.7784 | 0.3729 |
| triangle-node | EE | 143 | 623 | 130.0000 | 0.9091 | 0.2087 | 0.1000 | 12.0231 |
| triangle-edge | EE | 143 | 623 | 579.0000 | 4.0490 | 0.9294 | 0.7530 | 1.9240 |
| degree-ge3 | EE | 143 | 623 | 121.0000 | 0.8462 | 0.1942 | 0.1818 | 12.9917 |
| open-wedge | EE | 143 | 623 | 4760.0000 | 33.2867 | 7.6404 | 0.9700 | 0.6443 |
| triangle | EE | 143 | 623 | 889.0000 | 6.2168 | 1.4270 | 0.8391 | 0.9044 |
| diamond | EE | 143 | 623 | 7406.0000 | 51.7902 | 11.8876 | 0.9807 | 0.7714 |
| tailed-triangle | EE | 143 | 623 | 3.438e+04 | 240.4476 | 55.1910 | 0.9958 | 0.9508 |

</details>

## 1. Main table (end-to-end)

`Naive (Qwen3-8B)`: PM not run (its noisy edge list exceeds the 32k context). `GT-*`: code references, 1000 runs; `CertiCount`: 20 designs x 100 runs (runs 0..99 share the noise of GT runs 0..99). `release rate`: share of the 20 designs that release a program (the rest answer 0).

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. |
|---|---|---|---|---|---|---|---|---|
| diamond | Naive (Qwen3-8B) | - | 4.8052 | 0.7740 | 0.9572 | 1.2115 | 0.9587 | 1.7413 |
| diamond | GT-Naive | 12.4771 | 4.4474 | 2.3698 | 0.2692 | 17.6493 | 1.9540 | 6.5278 |
| diamond | GT-Select | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| diamond | CertiCount | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| tailed-triangle | Naive (Qwen3-8B) | - | 0.8655 | 0.9620 | 0.9761 | 1.0175 | 0.9747 | 0.9592 |
| tailed-triangle | GT-Naive | 15.4060 | 5.3063 | 4.5107 | 1.3393 | 30.8269 | 4.8144 | 10.3673 |
| tailed-triangle | GT-Select | 0.4504 | 2.7376 | 1.4874 | 1.0000 | 8.5694 | 1.0000 | 2.5408 |
| tailed-triangle | CertiCount | 0.6368 | 1.4892 | 1.1247 | 1.0000 | 7.4964 | 1.0000 | 2.1245 |

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. |
|---|---|---|---|---|---|---|---|---|
| diamond | CertiCount release rate | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| tailed-triangle | CertiCount release rate | 0.60 | 0.30 | 0.25 | 0.00 | 0.85 | 0.00 | 0.33 |

## 2. CertiCount paired with the code references (same run indices)

`cc_minus_*` = mean over (design, run) of RE(CertiCount) − RE(reference); `se_*_cl` two-way clustered by design and run index; `vs_*`: `better` / `worse` outside ±1.96·se_cl, else `n.s.`.

| dataset | task | n | truth | truth_per_n | designs | certified_rate | release_rate | CertiCount | GT-Naive | cc_minus_naive | se_naive_cl | vs_naive | GT-Select | cc_minus_select | se_select_cl | vs_select |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PM | diamond | 453 | 5.47e+04 | 120.7439 | 20 | 0.7000 | 0.0000 | 1.0000 | 12.4771 | -11.4900 | 0.0546 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |
| CU | diamond | 49 | 67.0000 | 1.3673 | 20 | 0.6500 | 0.0000 | 1.0000 | 4.4474 | -3.5419 | 0.1282 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |
| Do | diamond | 62 | 300.0000 | 4.8387 | 20 | 0.5000 | 0.0000 | 1.0000 | 2.3698 | -1.4140 | 0.0711 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |
| ML | diamond | 77 | 4544.0000 | 59.0130 | 20 | 0.7500 | 0.0000 | 1.0000 | 0.2692 | 0.7338 | 0.0144 | worse | 1.0000 | 0.0000 | 0.0000 | n.s. |
| CS | diamond | 86 | 52.0000 | 0.6047 | 20 | 0.6000 | 0.0000 | 1.0000 | 17.6493 | -16.6927 | 0.3941 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |
| EE | diamond | 143 | 7406.0000 | 51.7902 | 20 | 0.5500 | 0.0000 | 1.0000 | 1.9540 | -0.9766 | 0.0285 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |
| PM | tailed-triangle | 453 | 5.46e+05 | 1205.3201 | 20 | 0.7000 | 0.6000 | 0.6368 | 15.4060 | -14.7898 | 0.0858 | better | 0.4504 | 0.2421 | 0.0669 | worse |
| CU | tailed-triangle | 49 | 550.0000 | 11.2245 | 20 | 0.9500 | 0.3000 | 1.4892 | 5.3063 | -3.9542 | 0.2179 | better | 2.7376 | -1.1414 | 0.2609 | better |
| Do | tailed-triangle | 62 | 1644.0000 | 26.5161 | 20 | 0.9500 | 0.2500 | 1.1247 | 4.5107 | -3.4726 | 0.1077 | better | 1.4874 | -0.3741 | 0.1177 | better |
| ML | tailed-triangle | 77 | 1.535e+04 | 199.3117 | 20 | 0.7500 | 0.0000 | 1.0000 | 1.3393 | -0.3439 | 0.0225 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |
| CS | tailed-triangle | 86 | 388.0000 | 4.5116 | 20 | 0.8500 | 0.8500 | 7.4964 | 30.8269 | -23.4975 | 1.3024 | better | 8.5694 | -1.3463 | 0.6588 | better |
| EE | tailed-triangle | 143 | 3.438e+04 | 240.4476 | 20 | 0.7000 | 0.0000 | 1.0000 | 4.8144 | -3.8224 | 0.0439 | better | 1.0000 | 0.0000 | 0.0000 | n.s. |

| reference | cells | better | n.s. | worse |
|---|---|---|---|---|
| GT-Naive | 12 | 11 | 0 | 1 |
| GT-Select | 12 | 3 | 8 | 1 |

## 3. Conditional readings

`CertiCount (released only)`: runs of the designs that release a program (CS9's reading, with the release rate of section 1). `Always release`: every certified design releases its best candidate (`--sim-useless 0`, the raw design run); its mean is dominated by single designs with a loose bound (e.g. a clip to [0, 10^6] in CU tailed-triangle, GS 1.5e8), hence the median. `Naive (answered only)`: runs with a usable number; `Naive - GT-Naive`: execution error of the model on the same noisy graph.

| Task | Method | PM | CU | Do | ML | CS | EE | Avg. |
|---|---|---|---|---|---|---|---|---|
| diamond | Always release (mean) | 6.6036 | 8.9007 | 6.0071 | 0.5330 | 18.4888 | 0.8659 | 6.8999 |
| diamond | Always release (median) | 6.5765 | 1.4242 | 1.0000 | 0.4783 | 1.0000 | 0.6537 | 1.8554 |
| diamond | GT-DSL-node | 6.8175 | 9.1826 | 3.0886 | 0.5840 | 15.9133 | 0.5726 | 6.0264 |
| diamond | Naive (answered only) | - | 4.8052 | 0.7341 | 0.9388 | 1.4231 | 0.9312 | 1.7665 |
| diamond | Naive - GT-Naive | - | 0.1410 | -1.8306 | 0.6789 | -16.7154 | -1.1533 | -3.7759 |
| diamond | Naive answer rate | - | 1.0000 | 0.8500 | 0.7000 | 0.5000 | 0.6000 | 0.7300 |
| diamond | Guess-n | 0.9917 | 0.2687 | 0.7933 | 0.9831 | 0.6538 | 0.9807 | 0.7786 |
| diamond | Guess-m' | 0.7479 | 2.3537 | 0.1625 | 0.8806 | 9.2442 | 0.7714 | 2.3601 |
| tailed-triangle | CertiCount (released only) | 0.3947 | 2.6305 | 1.4988 | - | 8.6428 | - | 3.2917 |
| tailed-triangle | Always release (mean) | 0.6719 | 10070.0685 | 2.1036 | 0.5742 | 7.3938 | 0.5187 | 1680.2218 |
| tailed-triangle | Always release (median) | 0.3862 | 1.0000 | 1.0000 | 0.4737 | 1.1111 | 0.4677 | 0.7398 |
| tailed-triangle | GT-Rows | 4.2825 | 2.7376 | 1.4874 | 0.4189 | 5.2186 | 0.3038 | 2.4081 |
| tailed-triangle | GT-DSL-node | 0.4504 | 5.4528 | 2.4025 | 0.6936 | 8.5694 | 0.5389 | 3.0179 |
| tailed-triangle | Naive (answered only) | - | 0.8417 | 0.9553 | 0.9719 | 1.0206 | 0.9719 | 0.9523 |
| tailed-triangle | Naive - GT-Naive | - | -4.7552 | -3.5874 | -0.3885 | -31.5805 | -3.9436 | -8.8510 |
| tailed-triangle | Naive answer rate | - | 0.8500 | 0.8500 | 0.8500 | 0.8500 | 0.9000 | 0.8600 |
| tailed-triangle | Guess-n | 0.9992 | 0.9109 | 0.9623 | 0.9950 | 0.7784 | 0.9958 | 0.9403 |
| tailed-triangle | Guess-m' | 0.9747 | 0.5915 | 0.7879 | 0.9647 | 0.3729 | 0.9508 | 0.7737 |

### 3b. What the Naive model answers

The same few numbers on every dataset, whatever the truth (n from 49 to 143, truth from 52 to 34384): the replies describe the counting procedure and then state a number without carrying it out. Its error near 1 comes from answers far below the truth, not from counting.

| task | dataset | truth | answered | modal_answer | modal_share | distinct_answers | median_answer | top_answers |
|---|---|---|---|---|---|---|---|---|
| diamond | CU | 67.0000 | 20 | 126.0000 | 0.7500 | 5 | 126.0000 | 126 x15, 1260 x2, 1120 x1, 1024 x1 |
| diamond | Do | 300.0000 | 17 | 126.0000 | 0.9412 | 2 | 126.0000 | 126 x16, 1260 x1 |
| diamond | ML | 4544.0000 | 14 | 126.0000 | 0.8571 | 3 | 126.0000 | 126 x12, 1120 x1, 1260 x1 |
| diamond | CS | 52.0000 | 10 | 126.0000 | 1.0000 | 1 | 126.0000 | 126 x10 |
| diamond | EE | 7406.0000 | 12 | 126.0000 | 0.4167 | 7 | 141.0000 | 126 x5, 1260 x2, 142 x1, 140 x1 |
| tailed-triangle | CU | 550.0000 | 17 | 120.0000 | 0.7059 | 4 | 120.0000 | 120 x12, 1200 x3, 500 x1, 1260 x1 |
| tailed-triangle | Do | 1644.0000 | 17 | 120.0000 | 0.7647 | 4 | 120.0000 | 120 x13, 1200 x2, 960 x1, 6960 x1 |
| tailed-triangle | ML | 1.535e+04 | 17 | 120.0000 | 0.6471 | 3 | 120.0000 | 120 x11, 1200 x5, 12 x1 |
| tailed-triangle | CS | 388.0000 | 17 | 120.0000 | 0.7647 | 2 | 120.0000 | 120 x13, 1200 x4 |
| tailed-triangle | EE | 3.438e+04 | 18 | 1200.0000 | 0.5556 | 5 | 1200.0000 | 1200 x10, 120 x3, 1260 x3, 12 x1 |

## 4. Certification and model errors

`certificate_unsound` must be 0 (run_cs11.sh stops otherwise).

| tag | core | drafts | accepted | certificate_unsound | uncertified_violations | api_errors | ablation |
|---|---|---|---|---|---|---|---|
| cs11_node_generic_sim_4node | generic | 1389 | 436 | 0 | 470 | 60 | yes |
