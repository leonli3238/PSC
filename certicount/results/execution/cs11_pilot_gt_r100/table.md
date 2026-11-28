# GT-Select: the release choice with reference programs (code only)

ε = 2.0, α = 5.0, floor_tight, seed 0, 100 runs per method (run i: noise [seed, i]). Mean relative error, lower is better.

* `GT-Naive`: the whole budget on the RR noisy graph, exact count on it (no correction).
* `GT-Rows` / `GT-DSL-node`: rows program / per-node reference program (the matrix program of a pair) alone; `GT-Oracle`: the better of the two per dataset in hindsight (not a method).
* `GT-Select-design`: design-time choice on public Holme-Kim graphs only; `GT-Select`: + run-time choice from the published noisy degrees (the CertiCount procedure). `select_rows_share`: runs of GT-Select that ran rows. `design_choice = refused`: the simulated choice releases nothing (no GT-Select value).
* `CertiCount`: all runs of the accepted LLM designs (-); `cc_rows_share`: their runs that read the rows.

| dataset | task | n | truth | runs | releases | GT-Naive | GT-Rows | GT-DSL-node | GT-Oracle | GT-Select-design | GT-Select | select_rows_share | design_choice |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PM | diamond | 453 | 5.47e+04 | 100 | node | 12.4900 | - | 6.7809 | - | - | - | - | refused |
| PM | tailed-triangle | 453 | 5.46e+05 | 100 | rows/matrix | 15.4266 | 4.2722 | 0.3947 | 0.3947 | 0.3947 | 0.3947 | 0.0000 | matrix |
| CU | diamond | 49 | 67.0000 | 100 | node | 4.5419 | - | 8.9007 | - | - | - | - | refused |
| CU | tailed-triangle | 49 | 550.0000 | 100 | rows/matrix | 5.4434 | 2.6305 | 5.5186 | 2.6305 | 2.6305 | 2.6305 | 1.0000 | rows |
| Do | diamond | 62 | 300.0000 | 100 | node | 2.4140 | - | 3.0454 | - | - | - | - | refused |
| Do | tailed-triangle | 62 | 1644.0000 | 100 | rows/matrix | 4.5973 | 1.4988 | 2.3147 | 1.4988 | 1.4988 | 1.4988 | 1.0000 | rows |
| ML | diamond | 77 | 4544.0000 | 100 | node | 0.2662 | - | 0.5313 | - | - | - | - | refused |
| ML | tailed-triangle | 77 | 1.535e+04 | 100 | rows/matrix | 1.3439 | 0.3905 | 0.6917 | 0.3905 | - | - | - | refused |
| CS | diamond | 86 | 52.0000 | 100 | node | 17.6927 | - | 15.0676 | - | - | - | - | refused |
| CS | tailed-triangle | 86 | 388.0000 | 100 | rows/matrix | 30.9939 | 4.9895 | 8.8427 | 4.9895 | 8.8427 | 8.8427 | 0.0000 | matrix |
| EE | diamond | 143 | 7406.0000 | 100 | node | 1.9766 | - | 0.5617 | - | - | - | - | refused |
| EE | tailed-triangle | 143 | 3.438e+04 | 100 | rows/matrix | 4.8224 | 0.2801 | 0.5437 | 0.2801 | - | - | - | refused |

## Details

`bias`: mean signed error / truth; `rmse`: of the signed relative error; `zero_share`: estimates clamped to 0.

| dataset | task | method | runs | relative_error | se | median | p90 | bias | rmse | zero_share |
|---|---|---|---|---|---|---|---|---|---|---|
| PM | diamond | GT-Naive | 100 | 12.4900 | 0.0562 | 12.4662 | 13.3196 | 12.4900 | 12.5025 | 0.0000 |
| PM | diamond | GT-DSL-node | 100 | 6.7809 | 0.1403 | 6.8223 | 8.4795 | 6.7809 | 6.9231 | 0.0000 |
| PM | tailed-triangle | GT-Naive | 100 | 15.4266 | 0.0531 | 15.4306 | 16.1825 | 15.4266 | 15.4357 | 0.0000 |
| PM | tailed-triangle | GT-Rows | 100 | 4.2722 | 0.0319 | 4.2917 | 4.6616 | 4.2722 | 4.2840 | 0.0000 |
| PM | tailed-triangle | GT-DSL-node | 100 | 0.3947 | 0.0305 | 0.3588 | 0.8253 | 0.0762 | 0.4977 | 0.0000 |
| PM | tailed-triangle | GT-Select-design | 100 | 0.3947 | 0.0305 | 0.3588 | 0.8253 | 0.0762 | 0.4977 | 0.0000 |
| PM | tailed-triangle | GT-Select | 100 | 0.3947 | 0.0305 | 0.3588 | 0.8253 | 0.0762 | 0.4977 | 0.0000 |
| CU | diamond | GT-Naive | 100 | 4.5419 | 0.1322 | 4.4701 | 6.0015 | 4.5419 | 4.7286 | 0.0000 |
| CU | diamond | GT-DSL-node | 100 | 8.9007 | 1.1850 | 1.4242 | 27.0434 | 8.0274 | 14.7728 | 0.4200 |
| CU | tailed-triangle | GT-Naive | 100 | 5.4434 | 0.1219 | 5.4409 | 6.7155 | 5.4434 | 5.5769 | 0.0000 |
| CU | tailed-triangle | GT-Rows | 100 | 2.6305 | 0.2996 | 1.0000 | 7.2757 | 1.8194 | 3.9754 | 0.3500 |
| CU | tailed-triangle | GT-DSL-node | 100 | 5.5186 | 0.7529 | 1.0000 | 16.2482 | 4.4992 | 9.3043 | 0.4800 |
| CU | tailed-triangle | GT-Select-design | 100 | 2.6305 | 0.2996 | 1.0000 | 7.2757 | 1.8194 | 3.9754 | 0.3500 |
| CU | tailed-triangle | GT-Select | 100 | 2.6305 | 0.2996 | 1.0000 | 7.2757 | 1.8194 | 3.9754 | 0.3500 |
| Do | diamond | GT-Naive | 100 | 2.4140 | 0.0733 | 2.3200 | 3.5060 | 2.4140 | 2.5217 | 0.0000 |
| Do | diamond | GT-DSL-node | 100 | 3.0454 | 0.3975 | 1.0000 | 9.2309 | 2.0472 | 4.9918 | 0.4600 |
| Do | tailed-triangle | GT-Naive | 100 | 4.5973 | 0.0933 | 4.5109 | 5.9063 | 4.5973 | 4.6901 | 0.0000 |
| Do | tailed-triangle | GT-Rows | 100 | 1.4988 | 0.1491 | 1.0000 | 3.7783 | 0.6040 | 2.1086 | 0.3800 |
| Do | tailed-triangle | GT-DSL-node | 100 | 2.3147 | 0.2747 | 1.0000 | 5.9805 | 1.3045 | 3.5820 | 0.4600 |
| Do | tailed-triangle | GT-Select-design | 100 | 1.4988 | 0.1491 | 1.0000 | 3.7783 | 0.6040 | 2.1086 | 0.3800 |
| Do | tailed-triangle | GT-Select | 100 | 1.4988 | 0.1491 | 1.0000 | 3.7783 | 0.6040 | 2.1086 | 0.3800 |
| ML | diamond | GT-Naive | 100 | 0.2662 | 0.0148 | 0.2581 | 0.4604 | 0.2627 | 0.3044 | 0.0000 |
| ML | diamond | GT-DSL-node | 100 | 0.5313 | 0.0361 | 0.4770 | 1.0000 | -0.0557 | 0.6412 | 0.1200 |
| ML | tailed-triangle | GT-Naive | 100 | 1.3439 | 0.0232 | 1.3484 | 1.6014 | 1.3439 | 1.3636 | 0.0000 |
| ML | tailed-triangle | GT-Rows | 100 | 0.3905 | 0.0288 | 0.3651 | 0.8153 | 0.1362 | 0.4843 | 0.0000 |
| ML | tailed-triangle | GT-DSL-node | 100 | 0.6917 | 0.0487 | 0.6388 | 1.0140 | -0.1065 | 0.8445 | 0.2200 |
| CS | diamond | GT-Naive | 100 | 17.6927 | 0.4064 | 17.3654 | 21.6865 | 17.6927 | 18.1488 | 0.0000 |
| CS | diamond | GT-DSL-node | 100 | 15.0676 | 2.5545 | 1.0000 | 44.2290 | 14.0476 | 29.5473 | 0.5100 |
| CS | tailed-triangle | GT-Naive | 100 | 30.9939 | 0.5086 | 30.5090 | 36.5459 | 30.9939 | 31.4043 | 0.0000 |
| CS | tailed-triangle | GT-Rows | 100 | 4.9895 | 0.7495 | 1.0000 | 13.7696 | 4.0078 | 8.9729 | 0.4700 |
| CS | tailed-triangle | GT-DSL-node | 100 | 8.8427 | 1.3305 | 1.2116 | 25.3525 | 7.9748 | 15.9200 | 0.4300 |
| CS | tailed-triangle | GT-Select-design | 100 | 8.8427 | 1.3305 | 1.2116 | 25.3525 | 7.9748 | 15.9200 | 0.4300 |
| CS | tailed-triangle | GT-Select | 100 | 8.8427 | 1.3305 | 1.2116 | 25.3525 | 7.9748 | 15.9200 | 0.4300 |
| EE | diamond | GT-Naive | 100 | 1.9766 | 0.0294 | 1.9527 | 2.3694 | 1.9766 | 1.9981 | 0.0000 |
| EE | diamond | GT-DSL-node | 100 | 0.5617 | 0.0455 | 0.4796 | 1.0109 | -0.0424 | 0.7213 | 0.0700 |
| EE | tailed-triangle | GT-Naive | 100 | 4.8224 | 0.0452 | 4.7526 | 5.4117 | 4.8224 | 4.8434 | 0.0000 |
| EE | tailed-triangle | GT-Rows | 100 | 0.2801 | 0.0261 | 0.1936 | 0.6525 | 0.1008 | 0.3821 | 0.0000 |
| EE | tailed-triangle | GT-DSL-node | 100 | 0.5437 | 0.0390 | 0.4758 | 1.0000 | -0.2111 | 0.6678 | 0.1200 |
