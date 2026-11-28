# A4: certification ablation of the curator's drafts

Source `results/dsl_eval/cs11_node_generic_sim_4node` (240 designs, 1389 drafts). Stage = first failed check of the design loop. `uncertified_violations`: runnable drafts whose largest flip change on small public graphs exceeds the task's reference GS, i.e. drafts that would break ε-edge LDP if executed with PSC-style noise Lap(GS_ref/ε3) without certification (as PSC's rule-calibrated controller would); `max_eps_ratio` = Δ / GS_ref = privacy loss / ε3 (lower bound). `certificate_unsound`: drafts whose measured change exceeds the GS the system itself derived — **must be 0**, otherwise the deriver is wrong. `accepted_looser_than_reference`: accepted drafts certified with a looser GS than the task's ideal bound (valid but less accurate, a cost of the design step, not a privacy break). `semantic_errors_published_without_check`: drafts the utility test rejects, i.e. wrong statistics that would be published if the test were skipped.

| task | drafts | truncated | parse | duplicate | gs_failed | gs_loose | semantic | noisy | refuted | accepted | rejected_share | runnable | uncertified_violations | uncertified_violation_share | max_eps_ratio | certificate_unsound | accepted_looser_than_reference | semantic_errors_published_without_check |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| diamond | 668 | 5 | 212 | 20 | 164 | 3 | 81 | 0 | 0 | 183 | 0.696 | 431 | 356 | 0.826 | 6.68e+03 | 0 | 107 | 81 |
| tailed-triangle | 721 | 5 | 204 | 41 | 3 | 3 | 212 | 0 | 0 | 253 | 0.592 | 471 | 114 | 0.242 | 27.4 | 0 | 173 | 212 |
| all | 1389 | 10 | 416 | 61 | 167 | 6 | 293 | 0 | 0 | 436 | 0.642 | 902 | 470 | 0.521 | 6.68e+03 | 0 | 280 | 293 |
