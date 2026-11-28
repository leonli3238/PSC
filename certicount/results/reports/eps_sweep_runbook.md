# ε 扫描实验执行手册（另一台 GPU 机器，19:00 开始）

目标：补一张 **"Effect of the privacy budget"** 图 —— CU、Do × {triangle, degree, 2-star, 3-star} 共 8 个
panel，x 轴 ε ∈ {1.0, 1.5, 2.0, 2.5, 3.0}，y 轴 average relative error，四条曲线 **PSC、GT-PSC、GT-DSL、
CertiCount**。

**预计总耗时约 4 小时**（GPU 部分 3.1 h 净 / 含重试约 3.9 h 是关键路径，CPU 部分 2~2.5 h 可全程并行）。
19:00 开始，约 22:30~23:00 出图。

## 0. 方案与口径（为什么 5 档全跑而不是只补 4 档）

ε = 2 的数据虽然已有（CS8/CS9、psc exp1），但：

- PSC 的 `exp1` 写死 `[2.0]`、`exp2` 写死 `[1.0,1.5,2.0,2.5,3.0]`，**没有 `--eps` 参数**（`psc/scripts/run_experiments.py:122-144`）。
  直接用 `exp2` 跑 5 档，**不需要改任何代码**；ε = 2 那一份还能用来和 exp1 交叉校验。
- CertiCount 复用程序重跑与原始 `--select simulated` 的运行时选择口径不同（见步骤 2），5 档统一用同一
  脚本产出，曲线内部口径一致。

因此三个来源都跑完整 5 档，多余的成本只是 CPU 几十分钟、GPU 约 37 分钟。

## 1. 前置条件检查

| 项 | 路径 |
|---|---|
| CertiCount 仓库 | `/jizhicfs/leonlanli/work/PSC/certicount` |
| PSC 仓库（数据也在这里） | `/jizhicfs/leonlanli/work/PSC/psc` |
| 共用虚拟环境 | `/jizhicfs/leonlanli/work/PSC/.venv`（Python 3.11，已含 numpy、matplotlib 3.11） |
| CU / Do 数据 | `/jizhicfs/leonlanli/work/PSC/psc/data/CU.json`、`Do.json`（仓库内，无需下载） |
| Qwen3-8B | `/jizhicfs/leonlanli/models/Qwen3-8B` |
| Qwen3-1.7B | `/jizhicfs/leonlanli/models/Qwen3-1.7B` |
| vLLM | `/jizhicfs/leonlanli/envs/vllm/bin/vllm` |

本次新增的两个脚本已在本仓库提交前的工作区里，**换机器时必须一并同步**：

- `scripts/replay_certicount_eps.py`（CertiCount 复用程序重跑，已冒烟测试）
- `scripts/plot_eps_sweep.py`（四方法 ε 曲线绘图，已用 ε=2 数据冒烟测试）

CertiCount 复用程序还需要**旧的已认证 designs**，这两个目录必须存在：

- `results/dsl_eval/cs8_node_v1alt_sim_cudo_3tasks`（CU/Do 的 degree、2-star、3-star）
- `results/dsl_eval/cs9_node_generic_sim_tri_ow`（CU/Do 的 triangle）

检查命令：

```bash
cd /jizhicfs/leonlanli/work/PSC/certicount
ls scripts/replay_certicount_eps.py scripts/plot_eps_sweep.py
ls results/dsl_eval/cs8_node_v1alt_sim_cudo_3tasks/designs.jsonl \
   results/dsl_eval/cs9_node_generic_sim_tri_ow/designs.jsonl
ls ../psc/data/CU.json ../psc/data/Do.json
../.venv/bin/python -c "import numpy, matplotlib; print('env ok')"
```

## 2. 启动模型服务（一个 tmux pane，先 8B 后 1.7B）

PSC 需要两个服务：8B curator（端口 8003，16k 上下文）+ 1.7B node（端口 8001，**32k 上下文**，triangle 的
prompt 需要）。纯代码步骤不需要任何服务。

```bash
tmux new-session -d -s eps -n serve
tmux send-keys -t eps:serve 'cd /jizhicfs/leonlanli/work/PSC/certicount && VLLM_BIN=/jizhicfs/leonlanli/envs/vllm/bin/vllm MODELS=/jizhicfs/leonlanli/models bash scripts/cs8_llm.sh psc 2>&1 | tee results/logs/eps_serve.log' Enter
```

等价的手动方式（两个终端，与 CS8 当年的显存分配一致）：

```bash
# 终端 1：8B，端口 8003
cd /jizhicfs/leonlanli/work/PSC/certicount
VLLM_BIN=/jizhicfs/leonlanli/envs/vllm/bin/vllm MODELS=/jizhicfs/leonlanli/models \
MEM=0.55 MAXLEN=16384 bash scripts/run_cscwd.sh serve 8b

# 终端 2：1.7B，端口 8001（MEM=0.90 是同一张卡上的累计显存比例）
cd /jizhicfs/leonlanli/work/PSC/certicount
VLLM_BIN=/jizhicfs/leonlanli/envs/vllm/bin/vllm MODELS=/jizhicfs/leonlanli/models \
MEM=0.90 MAXLEN=32768 bash scripts/run_cscwd.sh serve 1.7b
```

就绪检查（两个端口都要返回模型名）：

```bash
curl -s http://127.0.0.1:8003/v1/models | head -c 200
curl -s http://127.0.0.1:8001/v1/models | head -c 200
```

## 3. CPU 部分（不需要 GPU，可立刻与 PSC 并行跑）

```bash
tmux new-window -t eps -n cpu
tmux send-keys -t eps:cpu 'cd /jizhicfs/leonlanli/work/PSC/certicount && bash -c "
../.venv/bin/python scripts/run_execution_compare.py \
  --datasets CU,Do --tasks degree,2-star,3-star,triangle \
  --modes gt-psc,gt-dsl --runs 1000 --eps 1.0,1.5,2.0,2.5,3.0 \
  --seed 0 --clip-alpha 5.0 --tag cudo_code_eps5_r1000
../.venv/bin/python scripts/replay_certicount_eps.py \
  --datasets CU,Do --tasks degree,2-star,3-star,triangle \
  --eps 1.0,1.5,2.0,2.5,3.0 --runs 100 --seed 0 --tag cc_replay_cudo_eps5_r100
" 2>&1 | tee results/logs/eps_cpu.log' Enter
```

| 步骤 | 产出 | 工作量 | 预计耗时 |
|---|---|---|---|
| GT-PSC + GT-DSL | `results/execution/cudo_code_eps5_r1000` | 8 cells × 5 ε × 1000 runs × 2 模式 = 80,000 runs | 约 0.7~1.5 h |
| CertiCount 重跑 | `results/execution/cc_replay_cudo_eps5_r100` | 154 个已认证 design × 5 ε × 100 runs = 77,000 次执行 | 约 1~1.5 h |

说明：

- 纯代码模式不需要 GPU/模型服务，`run_execution_compare.py` 默认 `--provider mock`，不会发起模型调用。
- CertiCount 重跑**不做 LLM 设计**，直接解析旧 `designs.jsonl` 中 `accepted=true` 的 `program`，用
  `dp_execute` 在新 ε 下执行，噪声流与原实验一致（`run_rng(0, i)`）。口径差异：固定使用保存的程序，
  不做原来的 rows/matrix 运行时 simulated 选择，因此 ε=2 的点与 CS8/CS9 接近但不会逐位相同。
- 两个输出目录若已存在会报错拒绝覆盖，重跑前换 `--tag` 或先移走旧目录。

## 4. GPU 部分：PSC 五档 ε（关键路径，约 3.1 h 净）

```bash
tmux new-window -t eps -n psc
tmux send-keys -t eps:psc 'cd /jizhicfs/leonlanli/work/PSC/psc && VLLM_CURATOR_BASE_URL=http://127.0.0.1:8003/v1 VLLM_NODE_BASE_URL=http://127.0.0.1:8001/v1 ../.venv/bin/python scripts/run_experiments.py --exp exp2 --methods PSC --datasets CU,Do --tasks degree,2-star,3-star,triangle --runs 10 --seed 0 --provider vllm --config ../certicount/configs/vllm_psc_qwen3-8b-think_curator_1.7b_node.toml --tag cudo_psc_qwen3_eps_sweep_r10 2>&1 | tee ../certicount/results/logs/eps_psc.log' Enter
```

产出：`/jizhicfs/leonlanli/work/PSC/psc/results/exp2/cudo_psc_qwen3_eps_sweep_r10/`

成本依据（本机 CS1/CS8 实测摊销，10 runs/cell）：CU/Do k-star 4.82 min/cell、triangle 4.06 min/cell。

| 部分 | 计算 | 耗时 |
|---|---|---|
| k-star（6 cells × 5 ε） | 6 × 4.82 × 5 | 145 min |
| triangle（2 cells × 5 ε） | 2 × 4.06 × 5 | 41 min |
| 合计 | 400 次 PSC 运行 | **约 186 min = 3.1 h** |
| 含历史重试余量 25% | | **约 3.9 h** |

**注意：PSC 没有 `--resume`，也没有逐 cell 断点续跑**，输出目录已存在会直接拒绝。中途失败时换新
`--tag` 补跑缺失部分，再用 `psc/scripts/merge_runs.py` 合并。因此务必在 tmux 中运行。

## 5. 出图

三个来源都完成后：

```bash
cd /jizhicfs/leonlanli/work/PSC/certicount
../.venv/bin/python scripts/plot_eps_sweep.py \
  --psc-dir ../psc/results/exp2/cudo_psc_qwen3_eps_sweep_r10 \
  --code-dir results/execution/cudo_code_eps5_r1000 \
  --cc-dir results/execution/cc_replay_cudo_eps5_r100
```

产出 `results/figures/eps_sweep/`：`fig_eps_sweep.pdf/.png`（2 行 4 列，行 = CU/Do，列 = triangle/degree/
2-star/3-star）、`table.md`、`data.json`。缺数据的组合只警告并跳过，可先 `--no-plot` 检查表格。

误差棒口径与现有 `plot_psc_comparison.py` 一致：PSC/GT-PSC/GT-DSL 按 run 的 95% CI；CertiCount 先把一个
design 的 100 次运行平均，再跨 design 取均值与 95% CI。

## 6. 验收清单

| 检查 | 期望值 |
|---|---|
| PSC `runs.jsonl` 行数 | 8 cells × 5 ε × 10 = **400** |
| 代码 `runs.jsonl` 行数 | 8 × 5 × 1000 × 2 = **80,000** |
| CertiCount 重跑行数 | 154 designs × 5 × 100 = **77,000** |
| 每个 (dataset, task, method) 的 ε 覆盖 | {1.0, 1.5, 2.0, 2.5, 3.0} 五点齐全 |
| GT-PSC/GT-DSL 的 ε=2 点 | 与 `results/execution/cs8_code_all6_r1000` 同 cell 数值一致（同 seed 同噪声流） |
| PSC 的 ε=2 点 | 与 `psc/results/exp1/cs8_psc_5ds_kstar_*`、`cs1_cudo_triangle_*` 统计一致 |
| CertiCount 的 ε=2 点 | 与 CS8/CS9 接近（允许口径差异），量级不应出现异常跳变 |

## 7. 时间表（19:00 开始）

| 时间 | 事件 |
|---|---|
| 19:00 | 起服务（约 5~10 min 加载），同时开跑 CPU 两步 |
| 19:10 | PSC exp2 开跑 |
| 20:30~21:30 | CPU 两步陆续完成 |
| 22:20 | PSC 净耗时跑完；若触发重试，最晚约 23:00 |
| 22:30~23:00 | 出图、核对验收清单 |

若时间紧张，可把 PSC 的 `--tasks` 先缩成 `degree,2-star,3-star`（省 41 min），或先只跑 ε=1.0/3.0 两个
端点（需把 `psc/scripts/run_experiments.py` 中 exp2 的 eps 列表改为 `[1.0,3.0]`），其余点之后补。
