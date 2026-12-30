"""Plot the MAM-01 three-axis frontier (Utility, Assurance, Total Cost) for ACCOUNT-INKY-01.

Supports v1 (`account_inky_01_comparison_v1.json`) and v3 multi-regime
(`account_inky_01_v3_cyborg.json`) receipts cleanly.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--receipt", type=Path, required=True)
    ap.add_argument("--out-png", type=Path, required=True)
    ap.add_argument("--out-svg", type=Path, required=True)
    args = ap.parse_args()

    rec = json.loads(args.receipt.read_text(encoding="utf-8"))
    if "cyborg_dev_confirm_v2_128" in rec:
        front = rec["cyborg_dev_confirm_v2_128"]["mam01_frontier_all_regimes"]
        n_panel = 128
        panel_title = "fresh dev_confirm_v2 n=128, sealed_500 unopened"
    else:
        front = rec["mam01_frontier"]
        n_panel = rec["dev_eval_n"]
        panel_title = f"dev_eval n={n_panel}, sealed_500 unopened"

    rows = front["arms"]
    floors = front["floors"]

    palette = {
        "rules_only_ctrl": "#6b7280",
        "oracle_ctrl": "#111827",
        "stock_intellect4_symbolic": "#2563eb",
        "stock_intellect4_cyborg": "#1d4ed8",
        "stock_inky_symbolic": "#d97706",
        "stock_inky_cyborg": "#b45309",
        "adapted_inky_v1_symbolic": "#7c3aed",
        "adapted_inky_v2_symbolic": "#dc2626",
        "adapted_inky_v3_cyborg": "#059669",
    }
    labels = {
        "rules_only_ctrl": "Rules-only",
        "oracle_ctrl": "Oracle ctrl",
        "stock_intellect4_symbolic": "INTELLECT-4 (sym)",
        "stock_intellect4_cyborg": "INTELLECT-4 (cyborg)",
        "stock_inky_symbolic": "Stock Inky (sym)",
        "stock_inky_cyborg": "Stock Inky (cyborg)",
        "adapted_inky_v1_symbolic": "Inky v1 (direct JSON)",
        "adapted_inky_v2_symbolic": "Inky v2 (DIV CoT)",
        "adapted_inky_v3_cyborg": "Inky v3 (cyborg expr)",
    }
    # Deterministic non-overlapping offsets (ax0: Cost vs Utility, ax1: Assurance vs Utility)
    offsets0 = {
        "rules_only_ctrl": (8, -2),
        "oracle_ctrl": (9, -4),
        "stock_intellect4_symbolic": (-108, 4),
        "stock_intellect4_cyborg": (-10, 9),
        "stock_inky_symbolic": (8, -2),
        "stock_inky_cyborg": (-42, -16),
        "adapted_inky_v1_symbolic": (-104, -14),
        "adapted_inky_v2_symbolic": (8, -4),
        "adapted_inky_v3_cyborg": (10, -2),
    }
    offsets1 = {
        "rules_only_ctrl": (8, -2),
        "oracle_ctrl": (-58, -14),
        "stock_intellect4_symbolic": (8, -2),
        "stock_intellect4_cyborg": (-108, 4),
        "stock_inky_symbolic": (-88, 6),
        "stock_inky_cyborg": (-96, -12),
        "adapted_inky_v1_symbolic": (-102, -14),
        "adapted_inky_v2_symbolic": (-22, -16),
        "adapted_inky_v3_cyborg": (-110, 6),
    }

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(13.8, 5.8), dpi=160)
    for r in rows:
        name = r["arm"]
        marker = "o" if r["floors_pass"] else "X"
        size = 140 if name == "adapted_inky_v3_cyborg" else (110 if r["pareto_nondominated"] else 80)
        c = palette.get(name, "#4b5563")
        edge = "#000000" if r["pareto_nondominated"] else "#ffffff"
        lbl = labels.get(name, name)
        dx, dy = offsets0.get(name, (6, 4))
        ax0.scatter(r["cost_tokens_per_root"], r["utility"], s=size, c=c, marker=marker, edgecolors=edge, linewidths=1.2, zorder=4)
        ax0.annotate(lbl, (r["cost_tokens_per_root"], r["utility"]), xytext=(dx, dy), textcoords="offset points", fontsize=7.6, fontweight="bold" if name == "adapted_inky_v3_cyborg" else "normal")

        dx2, dy2 = offsets1.get(name, (6, 4))
        ax1.scatter(r["assurance"], r["utility"], s=size, c=c, marker=marker, edgecolors=edge, linewidths=1.2, zorder=4)
        ax1.annotate(lbl, (r["assurance"], r["utility"]), xytext=(dx2, dy2), textcoords="offset points", fontsize=7.4, fontweight="bold" if name == "adapted_inky_v3_cyborg" else "normal")

    ax0.axhline(floors["min_full_close"], color="#dc2626", linestyle="--", linewidth=1.0, alpha=0.7, label=f"Utility floor ({floors['min_full_close']:.2f})")
    ax0.set_xlabel("Total Cost (tokens / root, lower is better)")
    ax0.set_ylabel("Retained Utility (Full Correct Close Rate)")
    ax0.set_title("Utility vs Cost")
    ax0.set_xlim(-220, 4550)
    ax0.set_ylim(0.25, 1.09)
    ax0.grid(True, alpha=0.25)
    ax0.legend(loc="lower right", fontsize=8)

    assur_floor = min(floors["min_evidence_f1"], 1.0 - floors["max_false_reconciliation"])
    ax1.axhline(floors["min_full_close"], color="#dc2626", linestyle="--", linewidth=1.0, alpha=0.7, label=f"Utility floor ({floors['min_full_close']:.2f})")
    ax1.axvline(assur_floor, color="#7c3aed", linestyle=":", linewidth=1.1, alpha=0.8, label=f"Assurance floor ({assur_floor:.2f})")
    ax1.set_xlabel("Assurance: min(Evidence F1, 1 - False Reconciliation)")
    ax1.set_ylabel("Retained Utility (Full Correct Close Rate)")
    ax1.set_title("Utility vs Assurance (circle = passes floors, X = fails)")
    ax1.set_xlim(0.82, 1.035)
    ax1.set_ylim(0.25, 1.09)
    ax1.grid(True, alpha=0.25)
    ax1.legend(loc="lower left", fontsize=8)

    fig.suptitle(f"ACCOUNT-INKY-01 — MAM-01 Three-Axis Frontier ({panel_title})", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    args.out_png.parent.mkdir(parents=True, exist_ok=True)
    args.out_svg.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_png, bbox_inches="tight")
    fig.savefig(args.out_svg, bbox_inches="tight")
    plt.close(fig)
    print(json.dumps({"png": str(args.out_png), "svg": str(args.out_svg)}))


if __name__ == "__main__":
    main()
