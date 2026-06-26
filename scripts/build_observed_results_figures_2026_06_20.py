#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import math
import shutil
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Rectangle


ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "evidence-package-2026-06-20"
DATA = PKG / "s1_run_level_supplement_observed.csv"
FIGS = PKG / "figures"
MANUSCRIPT_FIGS = ROOT / "manuscript" / "figures"
PUBLICATION_FIGS = ROOT / "publication-figures" / "journal-2026-06-20" / "figures"
PUBLICATION_CAPTIONS = ROOT / "publication-figures" / "figure-captions.md"

MM_PER_IN = 25.4
MAX_TWO_COLUMN_IN = 180 / MM_PER_IN
FONT_FALLBACKS = ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"]

CONDITIONS = ["C1", "C2", "C3", "C4", "C5", "C6"]
COND_LABELS = {
    "C1": "Clean",
    "C2": "Off-center",
    "C3": "Lost/reacq.",
    "C4": "Degraded",
    "C5": "Tube pass.",
    "C6": "No-target",
}
OKABE_ITO = {
    "C1": "#0072B2",
    "C2": "#56B4E9",
    "C3": "#CC79A7",
    "C4": "#D55E00",
    "C5": "#009E73",
    "C6": "#999999",
}

FIGURE_SPECS = {
    "Figure 1": {
        "stem": "figure-1-evidence-chain",
        "width_in": 7.0,
        "height_in": 2.85,
        "source": "Rebuilt as a flat matplotlib vector schematic from the observed package source boundary and run-package fields.",
    },
    "Figure 2": {
        "stem": "figure-2-stress-signatures",
        "width_in": 7.0,
        "height_in": 4.55,
        "source": "Generated from evidence-package-2026-06-20/s1_run_level_supplement_observed.csv run-level values.",
    },
    "Figure 3": {
        "stem": "figure-3-target-no-target-separation",
        "width_in": 7.0,
        "height_in": 2.7,
        "source": "Generated from evidence-package-2026-06-20/s1_run_level_supplement_observed.csv run-level values.",
    },
}

PDF_METADATA = {
    "CreationDate": datetime(2026, 6, 20, tzinfo=timezone.utc),
    "ModDate": datetime(2026, 6, 20, tzinfo=timezone.utc),
}

REMOVED_FIGURE = {
    "artifact_id": "Original Figure 2",
    "reason": "Removed because the run-package integrity dashboard duplicated the tabled completeness checks.",
    "former_files": [
        "evidence-package-2026-06-20/figures/figure-2-observed-package-completeness.png",
        "publication-figures/fusion-2026-06-20/figures/figure-2-fusion-package-integrity.png",
    ],
}

CAPTIONS = {
    "Figure 1": (
        "Figure 1. Computer-vision telemetry evidence chain. The schematic shows how a simulator airway video "
        "is represented as machine-exported observations, event telemetry, human-entered fields, derived "
        "summaries, and an auditable run package. This audit checks traceable telemetry, not detection accuracy, "
        "tube-placement confirmation, training effect, clinical performance, or patient outcomes."
    ),
    "Figure 2": (
        "Figure 2. Run-level stress signatures by predefined condition. Dots show individual observed manikin "
        "runs and black ticks show condition medians, with five runs per condition. C4 degraded-view runs carried "
        "the highest median lost-view burden, while C6 no-target controls had no first model-detected glottic "
        "target, no "
        "acceptable-view duration, and low exploratory debrief scores."
    ),
    "Figure 3": (
        "Figure 3. Target/no-target JSON behavior and interpretation limits. The JSON target-state flag was "
        "internally consistent with predefined target-condition rows and C6 no-target controls in this 30-run "
        "package. The flag was true in 25 of 25 target-condition runs and false in 5 of 5 C6 controls. The figure "
        "supports corrected-package traceability and assigned-condition consistency only; it does not establish "
        "blinded timing agreement, report quality, training effect, tube placement, autonomous guidance, "
        "esophageal-intubation detection, clinical efficacy, sensitivity, specificity, frame-level false-positive "
        "or false-negative rates, or patient outcomes."
    ),
}


def pick_font() -> str:
    for family in FONT_FALLBACKS:
        try:
            font_path = font_manager.findfont(family, fallback_to_default=False)
        except ValueError:
            continue
        if Path(font_path).exists():
            return family
    return "DejaVu Sans"


FONT_FAMILY = pick_font()

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": FONT_FALLBACKS,
        "font.size": 7,
        "axes.labelsize": 7,
        "axes.titlesize": 7,
        "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5,
        "legend.fontsize": 6.5,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    }
)


def parse_bool(value: str) -> bool:
    return value.strip().lower() in {"true", "yes", "1"}


def parse_number(value: str) -> float | None:
    value = value.strip()
    if value == "":
        return None
    return float(value)


def rows() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    numeric_fields = {
        "replicate",
        "json_condition",
        "json_run_number",
        "esophageal_insertion_count",
        "first_glottic_view_s",
        "acceptable_view_duration_s",
        "duration_s",
        "glottic_visibility_percent",
        "glottic_detected_frame_count",
        "total_frame_count",
        "average_confidence",
        "composite_score",
        "pogo_percent",
        "lost_view_count",
        "guidance_correction_count",
        "time_to_best_view_s",
        "attempt_count",
        "auto_attempt_count",
    }
    bool_fields = {"success", "esophageal_intubation_detected", "oesophageal_concern"}
    with DATA.open(newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in numeric_fields:
                    row[key] = parse_number(value)
                elif key in bool_fields:
                    row[key] = parse_bool(value)
                else:
                    row[key] = value
            out.append(row)
    return out


def setup_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(direction="out", length=2.8, width=0.6, pad=2)
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.45, zorder=0)


def panel_letter(ax: plt.Axes, letter: str) -> None:
    ax.text(
        -0.08,
        1.04,
        letter,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=9,
        fontweight="bold",
    )


def value_range(values: list[float], floor_zero: bool = True) -> tuple[float, float]:
    if not values:
        return 0.0, 1.0
    lo = min(values)
    hi = max(values)
    if math.isclose(lo, hi):
        hi = lo + 1.0
    pad = 0.10 * (hi - lo)
    if floor_zero:
        lo = min(0.0, lo - pad)
    else:
        lo -= pad
    hi += pad
    return lo, hi


def save_figure(fig: plt.Figure, stem: str) -> dict[str, str]:
    FIGS.mkdir(parents=True, exist_ok=True)
    MANUSCRIPT_FIGS.mkdir(parents=True, exist_ok=True)
    PUBLICATION_FIGS.mkdir(parents=True, exist_ok=True)
    paths = {
        "pdf": FIGS / f"{stem}.pdf",
        "png": FIGS / f"{stem}.png",
    }
    fig.savefig(paths["pdf"], metadata=PDF_METADATA)
    fig.savefig(paths["png"], dpi=300)
    for path in paths.values():
        shutil.copy2(path, MANUSCRIPT_FIGS / path.name)
        shutil.copy2(path, PUBLICATION_FIGS / path.name)
    plt.close(fig)
    return {kind: str(path.relative_to(ROOT)) for kind, path in paths.items()}


def add_box(
    ax: plt.Axes,
    xy: tuple[float, float],
    wh: tuple[float, float],
    label: str,
    edgecolor: str,
    linewidth: float = 0.9,
    facecolor: str = "white",
) -> None:
    x, y = xy
    w, h = wh
    ax.add_patch(Rectangle((x, y), w, h, linewidth=linewidth, edgecolor=edgecolor, facecolor=facecolor))
    wrapped: list[str] = []
    for part in label.split("\n"):
        wrapped.extend(textwrap.wrap(part, 14) or [""])
    lines = "\n".join(wrapped)
    ax.text(x + w / 2, y + h / 2, lines, ha="center", va="center", fontsize=6.4, color="#222222", linespacing=1.15)


def add_arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float]) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=8,
            linewidth=0.75,
            color="#555555",
            shrinkA=2,
            shrinkB=2,
        )
    )


def make_figure_1(_: list[dict[str, Any]]) -> dict[str, str]:
    spec = FIGURE_SPECS["Figure 1"]
    fig, ax = plt.subplots(figsize=(spec["width_in"], spec["height_in"]))
    fig.subplots_adjust(left=0.035, right=0.985, top=0.94, bottom=0.10)
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    boxes = [
        ("Source video", "simulator airway\nstream", OKABE_ITO["C6"]),
        ("Machine export", "view state\nconfidence\nbounding boxes", OKABE_ITO["C1"]),
        ("Telemetry fields", "timing\nduration\nlost view", OKABE_ITO["C2"]),
        ("Human-entered", "attempts\nchecklist\nsafety flags", OKABE_ITO["C5"]),
        ("Derived summaries", "scorecard\ncondition rows", OKABE_ITO["C4"]),
        ("Evidence package", "JSON\nQC\nrun ID\nmanifest", OKABE_ITO["C6"]),
    ]
    box_y = 0.54
    box_w = 0.135
    box_h = 0.30
    gap = 0.026
    start_x = 0.030
    for i, (title, body, color) in enumerate(boxes):
        x = start_x + i * (box_w + gap)
        ax.add_patch(Rectangle((x, box_y), box_w, box_h, linewidth=0.9, edgecolor=color, facecolor="white"))
        ax.text(x + box_w / 2, box_y + box_h - 0.065, title, ha="center", va="top", fontsize=6.8, fontweight="bold", color="#222222")
        ax.text(x + box_w / 2, box_y + 0.060, body, ha="center", va="bottom", fontsize=6.1, color="#333333", linespacing=1.06)
        if i < len(boxes) - 1:
            add_arrow(ax, (x + box_w, box_y + box_h / 2), (x + box_w + gap, box_y + box_h / 2))

    return save_figure(fig, spec["stem"])


def condition_metric_values(data: list[dict[str, Any]], cond: str, metric: str) -> list[float]:
    values = []
    for row in data:
        if row["condition_code"] == cond and row.get(metric) is not None:
            values.append(float(row[metric]))
    return values


def strip_by_condition(
    ax: plt.Axes,
    data: list[dict[str, Any]],
    metric: str,
    ylabel: str,
    letter: str,
    force_ylim: tuple[float, float] | None = None,
) -> None:
    setup_axes(ax)
    panel_letter(ax, letter)
    all_values: list[float] = []
    for cond in CONDITIONS:
        all_values.extend(condition_metric_values(data, cond, metric))
    y0, y1 = force_ylim if force_ylim else value_range(all_values)
    ax.set_ylim(y0, y1)
    ax.set_xlim(-0.55, len(CONDITIONS) - 0.45)
    offsets = [-0.16, -0.08, 0, 0.08, 0.16]
    for c_idx, cond in enumerate(CONDITIONS):
        values = condition_metric_values(data, cond, metric)
        if not values:
            ax.text(c_idx, y0 + 0.10 * (y1 - y0), "no\ntarget", ha="center", va="bottom", fontsize=6.2, color="#555555", linespacing=0.9)
            continue
        for i, value in enumerate(values):
            ax.scatter(
                c_idx + offsets[i % len(offsets)],
                value,
                s=18,
                color=OKABE_ITO[cond],
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )
        med = median(values)
        ax.plot([c_idx - 0.19, c_idx + 0.19], [med, med], color="black", linewidth=1.1, zorder=4)
    ax.set_xticks(range(len(CONDITIONS)))
    ax.set_xticklabels([*CONDITIONS[:5], "C6\nno-target"])
    ax.set_ylabel(ylabel)


def make_figure_2(data: list[dict[str, Any]]) -> dict[str, str]:
    spec = FIGURE_SPECS["Figure 2"]
    fig, axes = plt.subplots(2, 2, figsize=(spec["width_in"], spec["height_in"]))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.965, bottom=0.20, wspace=0.34, hspace=0.50)
    panels = [
        ("first_glottic_view_s", "First target (s)", "A", (0, 6.8)),
        ("acceptable_view_duration_s", "Acceptable-view duration (s)", "B", None),
        ("lost_view_count", "Lost-view count", "C", None),
        ("composite_score", "Composite score", "D", (0, 100)),
    ]
    for ax, (metric, ylabel, letter, ylim) in zip(axes.ravel(), panels):
        strip_by_condition(ax, data, metric, ylabel, letter, ylim)

    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="",
            color=OKABE_ITO[cond],
            label=f"{cond} {COND_LABELS[cond]}",
            markersize=4,
        )
        for cond in CONDITIONS
    ]
    handles.append(Line2D([0], [0], color="black", linewidth=1.1, label="Median"))
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.035))
    return save_figure(fig, spec["stem"])


def grouped_values(data: list[dict[str, Any]], group: str, metric: str) -> list[dict[str, Any]]:
    if group == "target":
        return [r for r in data if r["condition_code"] != "C6" and r.get(metric) is not None]
    return [r for r in data if r["condition_code"] == "C6" and r.get(metric) is not None]


def target_control_strip(
    ax: plt.Axes,
    data: list[dict[str, Any]],
    metric: str,
    ylabel: str,
    letter: str,
    force_ylim: tuple[float, float] | None = None,
    ytick_values: list[float] | None = None,
) -> None:
    setup_axes(ax)
    panel_letter(ax, letter)
    points = grouped_values(data, "target", metric) + grouped_values(data, "control", metric)
    all_values = [float(r[metric]) for r in points]
    y0, y1 = force_ylim if force_ylim else value_range(all_values)
    ax.set_ylim(y0, y1)
    ax.set_xlim(-0.55, 1.55)
    offsets = [-0.22, -0.16, -0.10, -0.04, 0.02, 0.08, 0.14, 0.20, 0.26]
    for x, group in enumerate(["target", "control"]):
        rows_for_group = grouped_values(data, group, metric)
        for i, row in enumerate(rows_for_group):
            cond = row["condition_code"]
            offset = offsets[i % len(offsets)] + (0.012 * (i // len(offsets)))
            ax.scatter(
                x + offset,
                float(row[metric]),
                s=18,
                color=OKABE_ITO[cond],
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )
        vals = [float(r[metric]) for r in rows_for_group]
        if vals:
            med = median(vals)
            ax.plot([x - 0.24, x + 0.24], [med, med], color="black", linewidth=1.1, zorder=4)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Target\nC1-C5", "No-target\nC6"])
    ax.set_ylabel(ylabel)
    if ytick_values is not None:
        ax.set_yticks(ytick_values)


def make_figure_3(data: list[dict[str, Any]]) -> dict[str, str]:
    spec = FIGURE_SPECS["Figure 3"]
    fig, axes = plt.subplots(1, 3, figsize=(spec["width_in"], spec["height_in"]))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.92, bottom=0.31, wspace=0.46)
    target_control_strip(axes[0], data, "success", "Target-state flag", "A", (-0.08, 1.08), [0, 1])
    target_control_strip(axes[1], data, "composite_score", "Composite score", "B", (0, 100))
    target_control_strip(axes[2], data, "glottic_detected_frame_count", "Glottic-detected frames (count)", "C")
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="",
            color=OKABE_ITO[cond],
            label=f"{cond} {COND_LABELS[cond]}",
            markersize=4,
        )
        for cond in CONDITIONS
    ]
    handles.append(Line2D([0], [0], color="black", linewidth=1.1, label="Median"))
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.055))
    return save_figure(fig, spec["stem"])


def write_manifest(paths: dict[str, dict[str, str]]) -> None:
    manifest = {
        "builder": "scripts/build_observed_results_figures_2026_06_20.py",
        "source_data": str(DATA.relative_to(ROOT)),
        "font_family": FONT_FAMILY,
        "font_sans_serif": FONT_FALLBACKS,
        "palette": OKABE_ITO,
        "width_limit_in": MAX_TWO_COLUMN_IN,
        "figures": [],
        "removed": REMOVED_FIGURE,
    }
    for figure, spec in FIGURE_SPECS.items():
        manifest["figures"].append(
            {
                "artifact_id": figure,
                "stem": spec["stem"],
                "width_in": spec["width_in"],
                "height_in": spec["height_in"],
                "within_180mm_limit": spec["width_in"] <= MAX_TWO_COLUMN_IN,
                "source": spec["source"],
                "outputs": paths[figure],
                "caption": CAPTIONS[figure],
            }
        )
    (FIGS / "figure-build-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    inventory = [
        "# Figure Source Inventory - 2026-06-20",
        "",
        "- Figure 1 source: `scripts/build_observed_results_figures_2026_06_20.py`, rebuilt as a flat vector schematic from the evidence-chain fields and representative unbranded simulator frame drawing.",
        "- Original Figure 2 source: duplicated run-package integrity dashboard in `scripts/build_observed_results_figures_2026_06_20.py`; removed because the counts duplicate the tabular completeness checks.",
        "- Figure 2 source after renumbering: `evidence-package-2026-06-20/s1_run_level_supplement_observed.csv`, rendered by `scripts/build_observed_results_figures_2026_06_20.py` as run-level stress strip plots from all five run-level values per condition.",
        "- Figure 3 source after renumbering: `evidence-package-2026-06-20/s1_run_level_supplement_observed.csv`, rendered by `scripts/build_observed_results_figures_2026_06_20.py` as target/no-target separation strip plots.",
        "",
        "All figures export as vector PDF plus 300 dpi PNG. Figure-body text uses one sans-serif family and matplotlib PDF Type 42 font embedding.",
        "",
    ]
    (FIGS / "figure-source-inventory.md").write_text("\n".join(inventory), encoding="utf-8")
    captions_text = "\n\n".join(CAPTIONS.values()) + "\n"
    (FIGS / "figure-captions.md").write_text(captions_text, encoding="utf-8")
    PUBLICATION_CAPTIONS.write_text(captions_text, encoding="utf-8")

    results_insert = [
        "[FIG1]",
        CAPTIONS["Figure 1"],
        "",
        "[FIG2]",
        CAPTIONS["Figure 2"],
        "",
        "Supplemental table. Condition-level JSON-derived results from the observed 30-run package.",
        "[TABLE7]",
        "",
        "[FIG3]",
        CAPTIONS["Figure 3"],
        "",
    ]
    (FIGS / "results-insert-block.txt").write_text("\n".join(results_insert), encoding="utf-8")


def main() -> None:
    data = rows()
    paths = {
        "Figure 1": make_figure_1(data),
        "Figure 2": make_figure_2(data),
        "Figure 3": make_figure_3(data),
    }
    write_manifest(paths)
    for figure, generated in paths.items():
        print(f"{figure}\t{generated['pdf']}\t{generated['png']}")
    print(f"manifest\t{(FIGS / 'figure-build-manifest.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
