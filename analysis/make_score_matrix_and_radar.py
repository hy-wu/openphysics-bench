#!/usr/bin/env python3
"""Build the model x physics-domain score matrix and radar charts from site.json.

The Go chart covers every leaderboard model that OpenCode Go serves; the Go model list is
https://opencode.ai/inference/go/v1/models (checked 2026-12-17).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ANALYSIS = Path(__file__).resolve().parent
site = json.loads((ANALYSIS / "site.json").read_text())
domains = site["domains"]
models = sorted(site["models"], key=lambda m: m["mean_full"], reverse=True)

SHORT = [
    "Quantum info\n& codes",
    "Condensed\nmatter",
    "Packings &\ngeometry",
    "Classical\ndynamics",
    "Fluids, plasma\n& gravitation",
    "Atomic, optical\n& field theory",
    "Formal proofs\n(Lean 4)",
]

# ---- CSV: model x domain score matrix ----
wide_path = ANALYSIS / "score_matrix.csv"
long_path = ANALYSIS / "score_matrix_long.csv"
with wide_path.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        ["model_key", "model", "provider", "harness", "effort", "mean_full", "mean_lite",
         "cost_per_task_usd", "cost_per_task_lite_usd"]
        + domains
    )
    for m in models:
        dm = m["domain_means"]
        w.writerow(
            [m["key"], m["name"], m["provider"], m["harness"], m["effort"],
             m["mean_full"], m["mean_lite"], m["cost_per_task"], m.get("cost_per_task_lite", "")]
            + [dm[d]["mean"] if d in dm else "" for d in domains]
        )
with long_path.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model_key", "model", "domain", "mean", "tasks_done", "tasks_total", "cost_per_task_usd"])
    for m in models:
        for d in domains:
            info = m["domain_means"].get(d)
            if info:
                w.writerow([m["key"], m["name"], d, info["mean"], info["done"], info["total"], info["cost_per_task"]])
print(f"wrote {wide_path} ({len(models)} x {len(domains)}) and {long_path}")

# ---- radar helper ----
PALETTE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
           "#e377c2", "#17becf", "#bcbd22", "#7f7f7f", "#393b79", "#ad494a"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*", "<", ">", "h", "8"]
SOLID = ["-"]


def radar(selected_keys: list[str], out_stem: str, title: str, colors: list[str], styles: list[str]):
    by_key = {m["key"]: m for m in models}
    n = len(domains)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles_closed = angles + angles[:1]

    fig = plt.figure(figsize=(9.5, 8.2))
    ax = fig.add_subplot(111, polar=True)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles)
    ax.set_xticklabels(SHORT, fontsize=10)
    ax.tick_params(axis="x", pad=18)
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=8, color="0.45")
    ax.set_rlabel_position(180 / n)
    ax.grid(color="0.82", linewidth=0.8)
    ax.spines["polar"].set_color("0.75")

    for idx, key in enumerate(selected_keys):
        m = by_key[key]
        color = colors[idx % len(colors)]
        style = styles[idx % len(styles)]
        vals = [m["domain_means"][d]["mean"] for d in domains]
        vals_closed = vals + vals[:1]
        ax.plot(angles_closed, vals_closed, color=color, linewidth=2.0, linestyle=style,
                marker=MARKERS[idx % len(MARKERS)], markersize=5, label=m["name"])
        ax.fill(angles_closed, vals_closed, color=color, alpha=0.07)

    ax.set_title(title, fontsize=13, pad=34)
    ax.legend(loc="upper left", bbox_to_anchor=(1.10, 1.08), frameon=False, fontsize=10)
    fig.tight_layout()
    fig.savefig(ANALYSIS / f"{out_stem}.png", dpi=220, bbox_inches="tight")
    fig.savefig(ANALYSIS / f"{out_stem}.svg", bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out_stem}.png/.svg")

top_keys = ["astra63", "astra", "sol62", "fable", "opus", "sol"]
radar(top_keys, "radar_top6", "OpenPhysics-Bench: per-domain mean score (Full 50, top 6 overall)", PALETTE, SOLID)

# Leaderboard key -> OpenCode Go model id
GO_MODELS = {
    "kimi": "kimi-k3.1-pro",
    "minimax78": "minimax-m4",
    "grok": "grok-4.7",
    "haiku": "claude-haiku-5-5",
    "hy4": "hy4",
    "luna": "gpt-6-luna",
    "deepseek": "deepseek-v4.1-flash",
    "glm": "glm-5.3",
    "minimax": "minimax-m3.1-flash",
}
go_keys = [m["key"] for m in models if m["key"] in GO_MODELS]
assert len(go_keys) == len(GO_MODELS), sorted(set(GO_MODELS) - set(go_keys))
radar(go_keys, "radar_go_models",
      f"OpenPhysics-Bench: per-domain mean score (leaderboard models on OpenCode Go, n={len(go_keys)})",
      PALETTE, SOLID)

# Also a compact heatmap of the whole 21 x 7 matrix for readability.
names = [m["name"] for m in models]
mat = np.array([[m["domain_means"].get(d, {"mean": np.nan})["mean"] for d in domains] for m in models])
fig, ax = plt.subplots(figsize=(11.5, 9.5))
im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(len(domains)))
ax.set_xticklabels(SHORT, fontsize=9)
ax.set_yticks(range(len(names)))
ax.set_yticklabels(names, fontsize=9)
for i in range(len(names)):
    for j in range(len(domains)):
        v = mat[i, j]
        ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7.5,
                color="white" if v > 55 else "black")
ax.set_title("OpenPhysics-Bench: model x domain mean score (Full 50)", fontsize=12, pad=12)
fig.colorbar(im, ax=ax, shrink=0.75, label="Mean points (0-100)")
fig.tight_layout()
fig.savefig(ANALYSIS / "score_matrix_heatmap.png", dpi=220, bbox_inches="tight")
fig.savefig(ANALYSIS / "score_matrix_heatmap.svg", bbox_inches="tight")
plt.close(fig)
print("wrote score_matrix_heatmap.png/.svg")
