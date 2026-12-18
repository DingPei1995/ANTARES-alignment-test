"""Generate step-by-step clicking sequence and 3D solid/dashed line legend diagram (anonymized for both private & public guides)."""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
import numpy as np

OUT_DIR = Path(__file__).resolve().parent

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans"],
    "figure.facecolor": "white",
})


def make_click_and_legend():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), gridspec_kw={"width_ratios": [1.18, 1.05]})

    # =========================================================================
    # Panel (a): Step-by-step clicking sequence (Left Photo <-> Right Model)
    # =========================================================================
    ax1.set_xlim(0, 12.2)
    ax1.set_ylim(0, 8.2)
    ax1.axis("off")
    ax1.set_title("(a) Exact Clicking Order: Left Photo <-> Right Plate Model",
                  fontsize=10.4, fontweight="bold", color="#1a3a5c", pad=8)

    # Left panel frame: Photo
    ax1.add_patch(FancyBboxPatch((0.2, 0.4), 5.3, 7.2, boxstyle="round,pad=0.1,rounding_size=0.2",
                                 facecolor="#f7f9fb", edgecolor="#607d8b", lw=1.2))
    ax1.text(2.85, 7.35, "LEFT: Uploaded Photo", fontsize=9.2, fontweight="bold", color="#1a3a5c", ha="center")

    # Slightly tilted plate on left
    bp_l = np.array([[0.8, 6.2], [4.6, 6.5], [4.9, 1.7], [1.1, 1.4]])
    rs_l = np.array([[1.6, 6.25], [3.8, 6.42], [4.05, 1.62], [1.85, 1.45]])
    ax1.add_patch(Polygon(bp_l, facecolor="#d9dce0", edgecolor="#0070c0", lw=1.8))
    ax1.add_patch(Polygon(bp_l + [0.18, -0.18], facecolor="none", edgecolor="#00a0e0", lw=1.1, ls="--"))
    ax1.add_patch(Polygon(rs_l, facecolor="#eef1f4", edgecolor="#0070c0", lw=1.8))

    # 1-4 riser corners on left
    for idx, (x, y) in enumerate(rs_l, 1):
        ax1.scatter([x], [y], color="#009688", s=95, zorder=7, edgecolors="white", lw=1.0)
        dx = -0.32 if idx in (1, 4) else 0.30
        dy = 0.25 if idx in (1, 2) else -0.28
        ax1.text(x + dx, y + dy, str(idx), fontsize=9.5, fontweight="bold", color="#00695c", ha="center", va="center")
    # Clockwise arrow 1->2->3->4
    ax1.annotate("", xy=(3.55, 6.40), xytext=(1.85, 6.27),
                 arrowprops=dict(arrowstyle="-|>", color="#009688", lw=1.4, ls=":"))
    ax1.text(2.75, 6.72, "Clicks 1->2->3->4 (riser)", fontsize=7.8, color="#00695c", fontweight="bold", ha="center")

    # 3D pairs 5a, 6a on left (back-plate TOP face)
    p5l, p6l = bp_l[0], bp_l[1]
    ax1.scatter([p5l[0], p6l[0]], [p5l[1], p6l[1]], color="#d81b60", s=90, zorder=8, edgecolors="white", lw=1.0)
    ax1.text(p5l[0] - 0.15, p5l[1] + 0.32, "5a", fontsize=9, fontweight="bold", color="#ad1457", ha="center")
    ax1.text(p6l[0] + 0.12, p6l[1] + 0.32, "6a", fontsize=9, fontweight="bold", color="#ad1457", ha="center")

    # Sample 3D prism on left
    s_base = np.array([[2.3, 4.7], [3.3, 4.75], [3.35, 3.6], [2.35, 3.55]])
    s_top = s_base + np.array([-0.22, 0.24])
    ax1.add_patch(Polygon(s_base, facecolor="none", edgecolor="#2e7d32", lw=1.3, ls="--", zorder=6))
    ax1.add_patch(Polygon(s_top, facecolor="#a5d6a7", alpha=0.55, edgecolor="#1b5e20", lw=1.9, zorder=7))
    for b, t in zip(s_base, s_top):
        ax1.plot([b[0], t[0]], [b[1], t[1]], color="#2e7d32", lw=1.1, zorder=6)
    ax1.text(2.85, 2.95, "3D prism:\nsolid=top, dashed=base", fontsize=7.3, color="#1b5e20", ha="center", fontweight="bold")

    # Right panel frame: Plate model
    ax1.add_patch(FancyBboxPatch((6.6, 0.4), 5.3, 7.2, boxstyle="round,pad=0.1,rounding_size=0.2",
                                 facecolor="#f7f9fb", edgecolor="#607d8b", lw=1.2))
    ax1.text(9.25, 7.35, "RIGHT: Rectified Plate Model", fontsize=9.2, fontweight="bold", color="#1a3a5c", ha="center")

    bp_r = np.array([[7.3, 6.3], [11.2, 6.3], [11.2, 1.5], [7.3, 1.5]])
    rs_r = np.array([[8.15, 6.3], [10.35, 6.3], [10.35, 1.5], [8.15, 1.5]])
    ax1.add_patch(Polygon(bp_r, facecolor="#e3e7ec", edgecolor="#0070c0", lw=1.6))
    ax1.add_patch(Polygon(rs_r, facecolor="#f4f6f8", edgecolor="#0070c0", lw=1.6))

    # Grey reference circles on right model (5b, 6b)
    p5r, p6r = bp_r[0], bp_r[1]
    ax1.scatter([p5r[0], p6r[0]], [p5r[1], p6r[1]], color="#d81b60", s=90, zorder=8, edgecolors="white", lw=1.0)
    ax1.text(p5r[0] - 0.15, p5r[1] + 0.32, "5b", fontsize=9, fontweight="bold", color="#ad1457", ha="center")
    ax1.text(p6r[0] + 0.12, p6r[1] + 0.32, "6b", fontsize=9, fontweight="bold", color="#ad1457", ha="center")

    # Dashed arrow 5a -> 5b across panels
    ax1.annotate("", xy=(p5r[0] - 0.15, p5r[1] + 0.05), xytext=(p5l[0] + 0.15, p5l[1] + 0.10),
                 arrowprops=dict(arrowstyle="-|>", color="#d81b60", lw=1.5, ls="--", connectionstyle="arc3,rad=-0.22"))
    ax1.text(6.05, 7.62, "3D pair: 5a -> 5b", fontsize=7.4, color="#ad1457", fontweight="bold", ha="center",
             bbox=dict(boxstyle="round,pad=0.2", facecolor="#fce4ec", edgecolor="#d81b60", lw=0.8))

    # Drawn box vs parallax-corrected box on right model
    ax1.add_patch(Rectangle((8.55, 3.85), 1.05, 1.05, facecolor="none", edgecolor="#666666", lw=1.4, ls="--", zorder=6))
    ax1.add_patch(Rectangle((8.88, 3.52), 1.05, 1.05, facecolor="#c8e6c9", alpha=0.65, edgecolor="#1b5e20", lw=2.0, zorder=7))
    ax1.annotate("", xy=(9.40, 4.04), xytext=(9.08, 4.37),
                 arrowprops=dict(arrowstyle="-|>", color="#1b5e20", lw=1.8))
    ax1.text(9.25, 2.55, "Step 3: Drag box on right\n-> green box jumps to\ntrue (x, y) at height H!",
             fontsize=7.5, color="#1b5e20", ha="center", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#e8f5e9", edgecolor="#2e7d32", lw=0.9))

    # =========================================================================
    # Panel (b): Visual Legend for the 2 Biggest User Confusions
    # =========================================================================
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 8.2)
    ax2.axis("off")
    ax2.set_title("(b) Visual Legend: Solid vs. Dashed Lines Explained",
                  fontsize=10.4, fontweight="bold", color="#1a3a5c", pad=8)

    # Box 1: Blue back-plate lines & draggable dots
    ax2.add_patch(FancyBboxPatch((0.15, 4.35), 9.7, 3.45, boxstyle="round,pad=0.12,rounding_size=0.2",
                                 facecolor="#f0f7fc", edgecolor="#0070c0", lw=1.2))
    ax2.text(0.45, 7.45, "1. Back-Plate Blue Lines & Draggable Magenta Dots (5, 6...)",
             fontsize=8.8, fontweight="bold", color="#005090")

    # Mini zoomed corner
    ax2.plot([0.65, 2.75, 2.75], [6.7, 6.7, 4.8], color="#0070c0", lw=2.4)
    ax2.plot([1.0, 3.1, 3.1], [6.35, 6.35, 4.55], color="#00a0e0", lw=1.5, ls="--")
    ax2.plot([2.75, 3.1], [6.7, 6.35], color="#00a0e0", lw=1.0, ls=":")
    ax2.scatter([2.57], [6.88], color="#d81b60", s=85, zorder=8, edgecolors="white", lw=1.0)
    ax2.text(2.30, 7.02, "5", fontsize=9, fontweight="bold", color="#ad1457")
    ax2.annotate("", xy=(2.73, 6.72), xytext=(2.59, 6.86),
                 arrowprops=dict(arrowstyle="<->", color="#555555", lw=1.1))
    ax2.text(1.45, 5.15, "fit residual\n(normal if <15 px)", fontsize=6.9, color="#444444", ha="center")

    ax2.text(3.45, 6.85, "• Dark blue SOLID = back-plate TOP face (1.1 mm)", fontsize=7.5, color="#005090", fontweight="bold")
    ax2.text(3.45, 6.35, "• Light blue DASHED = back-plate BOTTOM (0 mm)", fontsize=7.5, color="#0088cc", fontweight="bold")
    ax2.text(3.45, 5.80, "• Always click points 5, 6... on the TOP face (solid)!", fontsize=7.5, color="#222222")
    ax2.text(3.45, 5.05, "• Why dot 5 may not sit on the blue corner:\n"
                         "  dot = your click; blue line = 7-DOF camera fit.\n"
                         "  Clicking the bottom edge pulls the fit off.",
             fontsize=7.3, color="#333333", va="center")

    # Box 2: Green sample box jump & dashed box
    ax2.add_patch(FancyBboxPatch((0.15, 0.4), 9.7, 3.55, boxstyle="round,pad=0.12,rounding_size=0.2",
                                 facecolor="#f1f8f2", edgecolor="#2e7d32", lw=1.2))
    ax2.text(0.45, 3.60, "2. Why Your Green Sample Box Jumps & Adds a Dashed Box",
             fontsize=8.8, fontweight="bold", color="#1b5e20")

    # Mini right-view jump diagram
    ax2.add_patch(Rectangle((0.6, 1.50), 1.45, 1.45, facecolor="none", edgecolor="#666666", lw=1.5, ls="--"))
    ax2.add_patch(Rectangle((1.3, 0.92), 1.45, 1.45, facecolor="#c8e6c9", alpha=0.7, edgecolor="#1b5e20", lw=2.2))
    ax2.annotate("", xy=(2.02, 1.64), xytext=(1.33, 2.22),
                 arrowprops=dict(arrowstyle="-|>", color="#1b5e20", lw=2.0))
    ax2.text(1.35, 3.08, "where you dragged\n(H=0 apparent)", fontsize=6.8, color="#555555", ha="center")
    ax2.text(2.02, 0.62, "true (x, y) at H", fontsize=7.2, color="#1b5e20", ha="center", fontweight="bold")

    ax2.text(3.45, 3.05, "• Right view is rectified at riser top (H = 0).", fontsize=7.5, color="#222222")
    ax2.text(3.45, 2.48, "• Green SOLID = TRUE plate (x, y) after removing\n  3D viewing parallax at your entered height H.",
             fontsize=7.5, color="#1b5e20", fontweight="bold", va="center")
    ax2.text(3.45, 1.72, "• Grey / light DASHED = where you drew the box\n  (apparent H = 0 projection; left for reference).",
             fontsize=7.4, color="#555555", va="center")
    ax2.text(3.45, 0.95, "• Left photo 3D prism: SOLID = sample top (H),\n  DASHED = base footprint on riser (H = 0).",
             fontsize=7.4, color="#2e7d32", va="center")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ui_clicking_and_legend.png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", OUT_DIR / "fig_ui_clicking_and_legend.png")


if __name__ == "__main__":
    make_click_and_legend()
