#!/usr/bin/env python3
"""Generate publication-ready 2x4 log-scale epsilon-sweep figures (EN via matplotlib Type-42, ZH via LuaLaTeX/TikZ)."""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

HERE = Path(__file__).resolve().parent
PAPER_DIR = HERE.parent
DATA_JSON = PAPER_DIR.parent / "certicount" / "results" / "figures" / "eps_sweep" / "data.json"

EPS_LIST = [1.0, 1.5, 2.0, 2.5, 3.0]
DATASETS = ["CU", "Do"]
TASKS_EN = [
    ("triangle", "Triangle", (0.30, 13.5), [1e0, 1e1]),
    ("degree", "Degree", (0.0065, 135.0), [1e-2, 1e0, 1e2]),
    ("2-star", "2-star", (0.028, 1.35), [1e-1, 1e0]),
    ("3-star", "3-star", (0.075, 11.5), [1e-1, 1e0, 1e1]),
]
TASKS_ZH = [
    ("triangle", "三角形"),
    ("degree", "度数"),
    ("2-star", "2-星"),
    ("3-star", "3-星"),
]
# Concentric markers for GT-PSC (open diamond) + GT-DSL (inner dot) keep exact overlaps legible.
SERIES_EN = [
    ("PSC", "PSC (Qwen3)", "#d95f02", "s", "-", 4.0, "#d95f02", 0.95, 1.35, 3, 0.0),
    ("GT-PSC", "GT-PSC", "#b07000", "D", "--", 5.3, "white", 1.20, 1.30, 4, 0.0),
    ("GT-DSL", "GT-DSL", "#1d91c0", "o", ":", 2.6, "#1d91c0", 0.65, 1.35, 5, 0.0),
    ("CertiCount", "CertiCount (Ours)", "#08306b", "^", "-", 4.9, "#08306b", 0.95, 1.65, 6, 0.0),
]
LEGEND_ORDER = ["GT-PSC", "PSC (Qwen3)", "GT-DSL", "CertiCount (Ours)"]


def render_en(payload: dict) -> None:
    plt.rcParams.update({
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "serif",
        "font.serif": ["STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "axes.linewidth": 0.70,
    })

    fig, axes = plt.subplots(2, 4, figsize=(7.14, 2.52), sharex=True)
    panel_letters = "abcdefgh"
    idx = 0
    for r, ds in enumerate(DATASETS):
        for c, (tkey, tname, ylim, yticks) in enumerate(TASKS_EN):
            ax = axes[r, c]
            for mkey, lbl, color, marker, ls, ms, mfc, mew, lw, zo, band_alpha in SERIES_EN:
                recs = [payload[f"{ds}/{tkey}/{mkey}/{e}"] for e in EPS_LIST]
                ys = [rec["mean"] for rec in recs]
                ses = [rec["ci95"] / 1.96 for rec in recs]
                if band_alpha > 0:
                    lo = [max(y * 0.52, y - se) for y, se in zip(ys, ses)]
                    hi = [y + se for y, se in zip(ys, ses)]
                    ax.fill_between(EPS_LIST, lo, hi, color=color, alpha=band_alpha, linewidth=0, zorder=zo - 1)
                ax.plot(
                    EPS_LIST,
                    ys,
                    label=lbl,
                    color=color,
                    marker=marker,
                    linestyle=ls,
                    markersize=ms,
                    markerfacecolor=mfc,
                    markeredgewidth=mew,
                    linewidth=lw,
                    zorder=zo,
                )
            ax.set_yscale("log")
            ax.set_ylim(*ylim)
            ax.set_yticks(yticks)
            ax.yaxis.set_major_formatter(mticker.LogFormatterMathtext())
            ax.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=(0.2, 0.5), numticks=12))
            ax.yaxis.set_minor_formatter(mticker.NullFormatter())
            ax.set_xlim(0.88, 3.12)
            ax.set_xticks(EPS_LIST)
            ax.tick_params(axis="both", which="major", labelsize=8.4, length=2.7, pad=1.8)
            ax.tick_params(axis="y", which="minor", length=1.5)
            ax.grid(True, which="major", linestyle="--", linewidth=0.48, alpha=0.45)
            ax.set_title(f"({panel_letters[idx]}) {ds}-{tname}", fontsize=8.9, fontweight="bold", pad=2.6)
            if c == 0:
                ax.set_ylabel("Avg. RE", fontsize=8.8, labelpad=2.0)
            idx += 1

    raw_h, raw_l = axes[0, 0].get_legend_handles_labels()
    by_lbl = dict(zip(raw_l, raw_h))
    handles = [by_lbl[k] for k in LEGEND_ORDER]
    fig.legend(
        handles,
        LEGEND_ORDER,
        loc="upper center",
        bbox_to_anchor=(0.515, 1.006),
        ncol=4,
        frameon=False,
        fontsize=8.8,
        handlelength=2.6,
        columnspacing=1.6,
        handletextpad=0.55,
    )
    fig.text(0.525, 0.010, r"Privacy Budget $\varepsilon$", ha="center", va="bottom", fontsize=8.8)
    fig.subplots_adjust(left=0.062, right=0.996, bottom=0.140, top=0.855, wspace=0.21, hspace=0.26)

    out_pdf = PAPER_DIR / "figures" / "fig_eps_sweep.pdf"
    out_png = PAPER_DIR / "figures" / "fig_eps_sweep.png"
    fig.savefig(out_pdf, format="pdf")
    fig.savefig(out_png, format="png", dpi=300)
    plt.close(fig)
    print(f"Wrote {out_pdf} and {out_png}")


def render_zh_tikz(payload: dict) -> None:
    """Emit figures/src/fig_eps_sweep_zh.tex and compile with scripts/lualatex-zh (native CJK + math)."""
    pw, ph = 3.20, 1.85  # cm per panel
    xstep_cm, ygap_cm = 4.25, 2.72
    panel_letters = "abcdefgh"

    lines = [
        r"\documentclass{article}",
        r"\pagestyle{empty}",
        r"\IfFileExists{zhfont.tex}{\input{zhfont.tex}}{\input{../../zhfont.tex}}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{xcolor}",
        r"\usepackage{tikz}",
        r"\definecolor{gtpsc}{HTML}{B07000}",
        r"\definecolor{pscq}{HTML}{D95F02}",
        r"\definecolor{gtdsl}{HTML}{1D91C0}",
        r"\definecolor{certi}{HTML}{08306B}",
        r"\newsavebox{\figbox}",
        r"\newcommand{\diammark}[3]{\filldraw[draw=#1,fill=white,line width=0.65pt] ([shift={(0pt,2.1pt)}]#2,#3) -- ([shift={(-2.1pt,0pt)}]#2,#3) -- ([shift={(0pt,-2.1pt)}]#2,#3) -- ([shift={(2.1pt,0pt)}]#2,#3) -- cycle;}",
        r"\newcommand{\sqmark}[3]{\fill[#1] ([shift={(-1.3pt,-1.3pt)}]#2,#3) rectangle ([shift={(1.3pt,1.3pt)}]#2,#3);}",
        r"\newcommand{\trimark}[3]{\fill[#1] ([shift={(0pt,1.9pt)}]#2,#3) -- ([shift={(-1.7pt,-1.2pt)}]#2,#3) -- ([shift={(1.7pt,-1.2pt)}]#2,#3) -- cycle;}",
        r"\begin{document}",
        r"\savebox{\figbox}{%",
        r"\begin{tikzpicture}[font=\sffamily\scriptsize]",
        r"\path (-1.20, -3.55) rectangle (16.25, 2.95);",
    ]

    # Top legend
    lines += [
        r"\begin{scope}[yshift=2.62cm]",
        r"\draw[gtpsc, line width=0.85pt, densely dashed] (2.10,0) -- (2.75,0); \diammark{gtpsc}{2.425}{0}; \node[right, font=\sffamily\scriptsize] at (2.82,0) {GT-PSC};",
        r"\draw[pscq, line width=0.9pt] (5.10,0) -- (5.75,0); \sqmark{pscq}{5.425}{0}; \node[right, font=\sffamily\scriptsize] at (5.82,0) {PSC (Qwen3)};",
        r"\draw[gtdsl, line width=0.9pt, densely dotted] (8.60,0) -- (9.25,0); \fill[gtdsl] (8.925,0) circle (1.05pt); \node[right, font=\sffamily\scriptsize] at (9.32,0) {GT-DSL};",
        r"\draw[certi, line width=1.05pt] (11.60,0) -- (12.25,0); \trimark{certi}{11.925}{0}; \node[right, font=\sffamily\scriptsize] at (12.32,0) {CertiCount（本文）};",
        r"\end{scope}",
    ]

    col_bounds = {
        "triangle": (0.30, 13.5, [0, 1]),
        "degree": (0.0065, 135.0, [-2, 0, 2]),
        "2-star": (0.028, 1.35, [-1, 0]),
        "3-star": (0.075, 11.5, [-1, 0, 1]),
    }

    idx = 0
    for r, ds in enumerate(DATASETS):
        y0 = 0.0 if r == 0 else -ygap_cm
        for c, (tkey, tzh) in enumerate(TASKS_ZH):
            x0 = c * xstep_cm
            ylo, yhi, exps = col_bounds[tkey]
            lo_exp, hi_exp = math.log10(ylo), math.log10(yhi)

            def tx(e: float) -> float:
                return 0.14 + (e - 1.0) / 2.0 * (pw - 0.28)

            def ty(v: float) -> float:
                lv = math.log10(v)
                return (lv - lo_exp) / (hi_exp - lo_exp) * ph

            lines.append(f"\\begin{{scope}}[xshift={x0:.2f}cm, yshift={y0:.2f}cm]")
            lines.append(f"\\draw[black!70, thin] (0,0) rectangle ({pw:.2f},{ph:.2f});")
            lines.append(f"\\node[font=\\sffamily\\scriptsize\\bfseries] at ({pw/2:.2f}, {ph+0.22:.2f}) {{（{panel_letters[idx]}）{ds}-{tzh}}};")

            for e in EPS_LIST:
                xp = tx(e)
                lines.append(f"\\draw[gray!35, very thin, densely dashed] ({xp:.3f},0) -- ({xp:.3f},{ph:.2f});")
                lines.append(f"\\draw[black!75, thin] ({xp:.3f},0) -- ({xp:.3f},-0.05);")
                if r == 1:
                    lines.append(f"\\node[below, font=\\sffamily\\tiny] at ({xp:.3f},-0.04) {{{e:.1f}}};")
            for k in exps:
                yp = ty(10.0 ** k)
                if -0.01 <= yp <= ph + 0.01:
                    lines.append(f"\\draw[gray!35, very thin, densely dashed] (0,{yp:.3f}) -- ({pw:.2f},{yp:.3f});")
                    lines.append(f"\\draw[black!75, thin] (0,{yp:.3f}) -- (-0.05,{yp:.3f}) node[left, font=\\sffamily\\tiny, inner sep=1.2pt] {{$10^{{{k}}}$}};")

            if c == 0:
                lines.append(f"\\node[rotate=90, font=\\sffamily\\tiny] at (-0.82, {ph/2:.2f}) {{平均 RE}};")

            series_specs = [
                ("PSC", "pscq, line width=0.85pt", "sq"),
                ("GT-PSC", "gtpsc, line width=0.8pt, densely dashed", "diam"),
                ("GT-DSL", "gtdsl, line width=0.85pt, densely dotted", "circ"),
                ("CertiCount", "certi, line width=1.0pt", "tri"),
            ]
            for mkey, style, mk in series_specs:
                pts = [(tx(e), ty(payload[f"{ds}/{tkey}/{mkey}/{e}"]["mean"])) for e in EPS_LIST]
                coord_str = " -- ".join(f"({x:.3f},{y:.3f})" for x, y in pts)
                lines.append(f"\\draw[{style}] {coord_str};")
                for x, y in pts:
                    if mk == "diam":
                        lines.append(f"\\diammark{{gtpsc}}{{{x:.3f}}}{{{y:.3f}}};")
                    elif mk == "sq":
                        lines.append(f"\\sqmark{{pscq}}{{{x:.3f}}}{{{y:.3f}}};")
                    elif mk == "circ":
                        lines.append(f"\\fill[gtdsl] ({x:.3f},{y:.3f}) circle (1.0pt);")
                    else:
                        lines.append(f"\\trimark{{certi}}{{{x:.3f}}}{{{y:.3f}}};")

            lines.append(r"\end{scope}")
            idx += 1

    lines.append(r"\node[font=\sffamily\scriptsize] at (7.97, -3.28) {隐私预算 $\varepsilon$};")
    lines += [
        r"\end{tikzpicture}%",
        r"}%",
        r"\pagewidth=\wd\figbox",
        r"\pageheight=\dimexpr\ht\figbox+\dp\figbox\relax",
        r"\hoffset=-1in \voffset=-1in",
        r"\topmargin=0pt \headheight=0pt \headsep=0pt \oddsidemargin=0pt \evensidemargin=0pt \parindent=0pt",
        r"\vbox to \pageheight{\hbox to \pagewidth{\usebox{\figbox}}\vss}",
        r"\end{document}",
    ]

    src_tex = PAPER_DIR / "figures" / "src" / "fig_eps_sweep_zh.tex"
    out_dir = PAPER_DIR / "build" / "fig_zh_tmp"
    out_dir.mkdir(parents=True, exist_ok=True)
    src_tex.write_text("\n".join(lines) + "\n", encoding="utf-8")

    subprocess.run(
        ["bash", str(PAPER_DIR / "scripts" / "lualatex-zh"), f"--output-directory={out_dir}", "--interaction=nonstopmode", str(src_tex)],
        cwd=str(PAPER_DIR),
        check=True,
        stdout=subprocess.DEVNULL,
    )
    out_pdf = PAPER_DIR / "figures" / "fig_eps_sweep_zh.pdf"
    out_png = PAPER_DIR / "figures" / "fig_eps_sweep_zh.png"
    out_pdf.write_bytes((out_dir / "fig_eps_sweep_zh.pdf").read_bytes())
    subprocess.run(
        ["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=png16m", "-r300", f"-sOutputFile={out_png}", str(out_pdf)],
        check=True,
    )
    print(f"Wrote {out_pdf} and {out_png}")


def main() -> None:
    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    render_en(payload)
    render_zh_tikz(payload)


if __name__ == "__main__":
    main()
