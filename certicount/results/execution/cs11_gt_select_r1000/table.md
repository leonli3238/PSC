# GT-Select: the release choice with reference programs (code only)

ε = 2.0, α = 5.0, floor_tight, seed 0, 1000 runs per method (run i: noise [seed, i]). Mean relative error, lower is better.

* `GT-Naive`: the whole budget on the RR noisy graph, exact count on it (no correction).
* `GT-Rows` / `GT-DSL-node`: rows program / per-node reference program (the matrix program of a pair) alone; `GT-Oracle`: the better of the two per dataset in hindsight (not a method).
* `GT-Select-design`: design-time choice on public Holme-Kim graphs only; `GT-Select`: + run-time choice from the published noisy degrees (the CertiCount procedure). `select_rows_share`: runs of GT-Select that ran rows. `design_choice = refused`: the simulated choice releases nothing (no GT-Select value).
* `CertiCount`: all runs of the accepted LLM designs (-); `cc_rows_share`: their runs that read the rows.

| dataset | task | n | truth | runs | releases | GT-Naive | GT-Rows | GT-DSL-node | GT-Oracle | GT-Select-design | GT-Select | select_rows_share | design_choice |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PM | diamond | 453 | 5.47e+04 | 1000 | node | 12.4771 | - | 6.8175 | - | 6.8175 | 6.8175 | - | node |
| PM | tailed-triangle | 453 | 5.46e+05 | 1000 | rows/matrix | 15.4060 | 4.2825 | 0.4504 | 0.4504 | 0.4504 | 0.4504 | 0.0000 | matrix |
| CU | diamond | 49 | 67.0000 | 1000 | node | 4.4474 | - | 9.1826 | - | 9.1826 | 9.1826 | - | node |
| CU | tailed-triangle | 49 | 550.0000 | 1000 | rows/matrix | 5.3063 | 2.7376 | 5.4528 | 2.7376 | 2.7376 | 2.8142 | 0.9990 | rows |
| Do | diamond | 62 | 300.0000 | 1000 | node | 2.3698 | - | 3.0886 | - | 3.0886 | 3.0886 | - | node |
| Do | tailed-triangle | 62 | 1644.0000 | 1000 | rows/matrix | 4.5107 | 1.4874 | 2.4025 | 1.4874 | 1.4874 | 1.6074 | 1.0000 | rows |
| ML | diamond | 77 | 4544.0000 | 1000 | node | 0.2692 | - | 0.5840 | - | 0.5840 | 0.5840 | - | node |
| ML | tailed-triangle | 77 | 1.535e+04 | 1000 | rows/matrix | 1.3393 | 0.4189 | 0.6936 | 0.4189 | 0.4189 | 0.4330 | 1.0000 | rows |
| CS | diamond | 86 | 52.0000 | 1000 | node | 17.6493 | - | 15.9133 | - | 15.9133 | 15.9133 | - | node |
| CS | tailed-triangle | 86 | 388.0000 | 1000 | rows/matrix | 30.8269 | 5.2186 | 8.5694 | 5.2186 | 8.5694 | 4.8243 | 0.9880 | matrix |
| EE | diamond | 143 | 7406.0000 | 1000 | node | 1.9540 | - | 0.5726 | - | 0.5726 | 0.5726 | - | node |
| EE | tailed-triangle | 143 | 3.438e+04 | 1000 | rows/matrix | 4.8144 | 0.3038 | 0.5389 | 0.3038 | 0.5389 | 0.4267 | 0.5130 | matrix |

## Details

`bias`: mean signed error / truth; `rmse`: of the signed relative error; `zero_share`: estimates clamped to 0.

| dataset | task | method | runs | relative_error | se | median | p90 | bias | rmse | zero_share |
|---|---|---|---|---|---|---|---|---|---|---|
| PM | diamond | GT-Naive | 1000 | 12.4771 | 0.0169 | 12.4598 | 13.1802 | 12.4771 | 12.4885 | 0.0000 |
| PM | diamond | GT-DSL-node | 1000 | 6.8175 | 0.0495 | 6.8160 | 8.6983 | 6.8160 | 6.9951 | 0.0000 |
| PM | diamond | GT-Select-design | 1000 | 6.8175 | 0.0495 | 6.8160 | 8.6983 | 6.8160 | 6.9951 | 0.0000 |
| PM | diamond | GT-Select | 1000 | 6.8175 | 0.0495 | 6.8160 | 8.6983 | 6.8160 | 6.9951 | 0.0000 |
| PM | tailed-triangle | GT-Naive | 1000 | 15.4060 | 0.0157 | 15.3999 | 16.0509 | 15.4060 | 15.4139 | 0.0000 |
| PM | tailed-triangle | GT-Rows | 1000 | 4.2825 | 0.0109 | 4.2975 | 4.7024 | 4.2825 | 4.2964 | 0.0000 |
| PM | tailed-triangle | GT-DSL-node | 1000 | 0.4504 | 0.0109 | 0.3785 | 1.0000 | -0.0632 | 0.5673 | 0.0740 |
| PM | tailed-triangle | GT-Select-design | 1000 | 0.4504 | 0.0109 | 0.3785 | 1.0000 | -0.0632 | 0.5673 | 0.0740 |
| PM | tailed-triangle | GT-Select | 1000 | 0.4504 | 0.0109 | 0.3785 | 1.0000 | -0.0632 | 0.5673 | 0.0740 |
| CU | diamond | GT-Naive | 1000 | 4.4474 | 0.0468 | 4.3134 | 6.2731 | 4.4474 | 4.6873 | 0.0000 |
| CU | diamond | GT-DSL-node | 1000 | 9.1826 | 0.4368 | 1.0000 | 27.6865 | 8.2401 | 16.5802 | 0.4610 |
| CU | diamond | GT-Select-design | 1000 | 9.1826 | 0.4368 | 1.0000 | 27.6865 | 8.2401 | 16.5802 | 0.4610 |
| CU | diamond | GT-Select | 1000 | 9.1826 | 0.4368 | 1.0000 | 27.6865 | 8.2401 | 16.5802 | 0.4610 |
| CU | tailed-triangle | GT-Naive | 1000 | 5.3063 | 0.0409 | 5.2327 | 6.8605 | 5.3063 | 5.4612 | 0.0000 |
| CU | tailed-triangle | GT-Rows | 1000 | 2.7376 | 0.1105 | 1.0000 | 7.2567 | 1.8259 | 4.4380 | 0.4150 |
| CU | tailed-triangle | GT-DSL-node | 1000 | 5.4528 | 0.2325 | 1.0000 | 15.1625 | 4.4863 | 9.1508 | 0.4630 |
| CU | tailed-triangle | GT-Select-design | 1000 | 2.7376 | 0.1105 | 1.0000 | 7.2567 | 1.8259 | 4.4380 | 0.4150 |
| CU | tailed-triangle | GT-Select | 1000 | 2.8142 | 0.1057 | 1.0000 | 7.6627 | 1.8724 | 4.3676 | 0.4310 |
| Do | diamond | GT-Naive | 1000 | 2.3698 | 0.0218 | 2.3183 | 3.3033 | 2.3698 | 2.4682 | 0.0000 |
| Do | diamond | GT-DSL-node | 1000 | 3.0886 | 0.1199 | 1.0000 | 8.4570 | 2.1851 | 4.8886 | 0.4200 |
| Do | diamond | GT-Select-design | 1000 | 3.0886 | 0.1199 | 1.0000 | 8.4570 | 2.1851 | 4.8886 | 0.4200 |
| Do | diamond | GT-Select | 1000 | 3.0886 | 0.1199 | 1.0000 | 8.4570 | 2.1851 | 4.8886 | 0.4200 |
| Do | tailed-triangle | GT-Naive | 1000 | 4.5107 | 0.0277 | 4.4665 | 5.6356 | 4.5107 | 4.5947 | 0.0000 |
| Do | tailed-triangle | GT-Rows | 1000 | 1.4874 | 0.0450 | 1.0000 | 3.3946 | 0.6888 | 2.0587 | 0.3260 |
| Do | tailed-triangle | GT-DSL-node | 1000 | 2.4025 | 0.0876 | 1.0000 | 6.3525 | 1.4115 | 3.6661 | 0.4590 |
| Do | tailed-triangle | GT-Select-design | 1000 | 1.4874 | 0.0450 | 1.0000 | 3.3946 | 0.6888 | 2.0587 | 0.3260 |
| Do | tailed-triangle | GT-Select | 1000 | 1.6074 | 0.0517 | 1.0000 | 3.6908 | 0.7927 | 2.2931 | 0.3370 |
| ML | diamond | GT-Naive | 1000 | 0.2692 | 0.0053 | 0.2544 | 0.4807 | 0.2593 | 0.3167 | 0.0000 |
| ML | diamond | GT-DSL-node | 1000 | 0.5840 | 0.0129 | 0.5376 | 1.0000 | -0.0717 | 0.7129 | 0.1290 |
| ML | diamond | GT-Select-design | 1000 | 0.5840 | 0.0129 | 0.5376 | 1.0000 | -0.0717 | 0.7129 | 0.1290 |
| ML | diamond | GT-Select | 1000 | 0.5840 | 0.0129 | 0.5376 | 1.0000 | -0.0717 | 0.7129 | 0.1290 |
| ML | tailed-triangle | GT-Naive | 1000 | 1.3393 | 0.0087 | 1.3394 | 1.6714 | 1.3393 | 1.3670 | 0.0000 |
| ML | tailed-triangle | GT-Rows | 1000 | 0.4189 | 0.0100 | 0.3400 | 0.8608 | 0.1307 | 0.5257 | 0.0120 |
| ML | tailed-triangle | GT-DSL-node | 1000 | 0.6936 | 0.0167 | 0.6197 | 1.1514 | -0.0241 | 0.8715 | 0.1890 |
| ML | tailed-triangle | GT-Select-design | 1000 | 0.4189 | 0.0100 | 0.3400 | 0.8608 | 0.1307 | 0.5257 | 0.0120 |
| ML | tailed-triangle | GT-Select | 1000 | 0.4330 | 0.0103 | 0.3613 | 0.9311 | 0.1451 | 0.5416 | 0.0220 |
| CS | diamond | GT-Naive | 1000 | 17.6493 | 0.1282 | 17.3077 | 23.0038 | 17.6493 | 18.1084 | 0.0000 |
| CS | diamond | GT-DSL-node | 1000 | 15.9133 | 0.7218 | 2.9355 | 47.9370 | 14.9940 | 27.8149 | 0.4560 |
| CS | diamond | GT-Select-design | 1000 | 15.9133 | 0.7218 | 2.9355 | 47.9370 | 14.9940 | 27.8149 | 0.4560 |
| CS | diamond | GT-Select | 1000 | 15.9133 | 0.7218 | 2.9355 | 47.9370 | 14.9940 | 27.8149 | 0.4560 |
| CS | tailed-triangle | GT-Naive | 1000 | 30.8269 | 0.1618 | 30.5593 | 37.6039 | 30.8269 | 31.2480 | 0.0000 |
| CS | tailed-triangle | GT-Rows | 1000 | 5.2186 | 0.2095 | 1.3341 | 14.5817 | 4.3409 | 8.4312 | 0.4240 |
| CS | tailed-triangle | GT-DSL-node | 1000 | 8.5694 | 0.3995 | 1.0000 | 26.5383 | 7.5994 | 15.2597 | 0.4760 |
| CS | tailed-triangle | GT-Select-design | 1000 | 8.5694 | 0.3995 | 1.0000 | 26.5383 | 7.5994 | 15.2597 | 0.4760 |
| CS | tailed-triangle | GT-Select | 1000 | 4.8243 | 0.2003 | 1.0000 | 13.2971 | 3.8735 | 7.9606 | 0.4460 |
| EE | diamond | GT-Naive | 1000 | 1.9540 | 0.0083 | 1.9428 | 2.2924 | 1.9540 | 1.9716 | 0.0000 |
| EE | diamond | GT-DSL-node | 1000 | 0.5726 | 0.0139 | 0.5085 | 1.0047 | 0.0064 | 0.7210 | 0.0950 |
| EE | diamond | GT-Select-design | 1000 | 0.5726 | 0.0139 | 0.5085 | 1.0047 | 0.0064 | 0.7210 | 0.0950 |
| EE | diamond | GT-Select | 1000 | 0.5726 | 0.0139 | 0.5085 | 1.0047 | 0.0064 | 0.7210 | 0.0950 |
| EE | tailed-triangle | GT-Naive | 1000 | 4.8144 | 0.0132 | 4.7984 | 5.3596 | 4.8144 | 4.8324 | 0.0000 |
| EE | tailed-triangle | GT-Rows | 1000 | 0.3038 | 0.0081 | 0.2370 | 0.6667 | 0.1152 | 0.3969 | 0.0020 |
| EE | tailed-triangle | GT-DSL-node | 1000 | 0.5389 | 0.0124 | 0.4786 | 1.0000 | -0.0819 | 0.6663 | 0.0990 |
| EE | tailed-triangle | GT-Select-design | 1000 | 0.5389 | 0.0124 | 0.4786 | 1.0000 | -0.0819 | 0.6663 | 0.0990 |
| EE | tailed-triangle | GT-Select | 1000 | 0.4267 | 0.0110 | 0.3556 | 0.9825 | 0.0077 | 0.5511 | 0.0550 |
