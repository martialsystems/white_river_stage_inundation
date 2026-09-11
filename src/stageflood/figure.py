# Copyright (c) 2026 Martial Systems LLC
"""Three-panel interview figure: SFHA, calibrated P, stage wet."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from stageflood.claims import require_clean
from stageflood.config import (
    FT_TO_M,
    GAGE_ID,
    P_DEFINITION,
    P_HEADLINE_T,
    PRIMARY_STAGE_FT,
    PRIMARY_STAGE_LABEL,
    SFHA_CODES,
    WET_WET,
)
from stageflood.errors import GateError


def stage_txt(stage_ft: float) -> str:
    h = float(stage_ft)
    if abs(h - round(h)) < 1e-9:
        return f"{h:.0f}"
    return f"{h:.2f}"


def depth_note(
    *,
    delta_m: float,
    dem_minus_datum_m: float,
    stage_ft: float = PRIMARY_STAGE_FT,
    dem_source: str,
) -> str:
    """Caption Δ as water above the DEM, not stage-as-depth."""
    above_ft = float(delta_m) / FT_TO_M
    unresolved_ft = float(stage_ft) - above_ft
    st = stage_txt(stage_ft)
    return (
        f"Δ = {float(delta_m):.2f} m ({above_ft:.1f} ft of water above the DEM). "
        f"{dem_source} is {float(dem_minus_datum_m):.2f} m above gage zero. "
        f"{unresolved_ft:.1f} ft of the {st} ft stage is inside the unresolved channel."
    )


def reach_title(
    *,
    wse_ft: float,
    stage_ft: float = PRIMARY_STAGE_FT,
    stage_label: str = PRIMARY_STAGE_LABEL,
) -> str:
    return (
        f"{GAGE_ID} {stage_label} {stage_txt(stage_ft)} ft: "
        f"cells below {float(wse_ft):.2f} ft WSE on the reach"
    )


def reach_footer(*, iou_sfha_wet: float, stage_ft: float = PRIMARY_STAGE_FT) -> str:
    return (
        f"{P_DEFINITION} ≥ {P_HEADLINE_T} is sibling map-completion, "
        f"not water at {stage_txt(stage_ft)} ft. "
        f"IoU SFHA vs stage wet = {float(iou_sfha_wet):.2f} on drain-to-reach cells only."
    )


def wet_n_suffix(n: int) -> str:
    return f" (n={int(n)})"


def write_three_panel(
    dest: Path,
    *,
    wet: np.ndarray,
    zone: np.ndarray,
    p_cal: np.ndarray,
    drain_to_reach: np.ndarray,
    title: str,
    delta_line: str,
    footer: str,
    huc_cell_count: int | None = None,
    stage_ft: float = PRIMARY_STAGE_FT,
    wet_caption: str = "Stage wet: HAND inundation\nat NWS flood stage",
) -> Path:
    require_clean(title, source="figure_title")
    require_clean(delta_line, source="figure_delta")
    require_clean(footer, source="figure_footer")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    drain = np.asarray(drain_to_reach, dtype=bool)
    if huc_cell_count is not None:
        if drain.size >= int(huc_cell_count):
            raise GateError("figure refuses a HUC-wide reach mask")
    elif drain.all():
        raise GateError("figure refuses a HUC-wide reach mask")
    sfha = np.isin(zone, list(SFHA_CODES)).astype(float)
    p = np.asarray(p_cal, dtype=np.float64)
    p_show = np.where(np.isfinite(p), p, np.nan)
    wet_b = (np.asarray(wet) == WET_WET).astype(float)
    n_wet = int((np.asarray(wet) == WET_WET).sum())
    wet_lab = wet_caption + wet_n_suffix(n_wet)
    require_clean(wet_lab, source="figure_wet_n")
    for arr in (sfha, p_show, wet_b):
        arr[~drain] = np.nan
    fig, axes = plt.subplots(1, 3, figsize=(11.8, 5.4))
    panels = (
        (axes[0], sfha, "SFHA: floodway ∪ SFHA on the window", "viridis", 0.0, 1.0),
        (
            axes[1],
            p_show,
            f"{P_DEFINITION} ≥ {P_HEADLINE_T}: map-completion,\nnot water at {stage_txt(stage_ft)} ft",
            "plasma",
            0.0,
            1.0,
        ),
        (axes[2], wet_b, wet_lab, "cividis", 0.0, 1.0),
    )
    legend_by_cmap = {
        "viridis": (("not SFHA", 0.0), ("SFHA", 1.0)),
        "plasma": (("low P", 0.0), ("high P", 1.0)),
        "cividis": (("dry", 0.0), ("wet", 1.0)),
    }
    for ax, data, lab, cmap, vmin, vmax in panels:
        require_clean(lab, source="figure_panel")
        ax.imshow(data, origin="upper", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_title(lab, fontsize=8)
        ax.set_xticks([])
        ax.set_yticks([])
        cmap_obj = plt.get_cmap(cmap)
        handles = []
        for name, t in legend_by_cmap[cmap]:
            require_clean(name, source="figure_legend")
            handles.append(Patch(facecolor=cmap_obj(t), edgecolor="#333333", label=name))
        ax.legend(
            handles=handles,
            loc="lower left",
            fontsize=6,
            framealpha=0.92,
            handlelength=0.9,
            borderpad=0.25,
        )
    fig.suptitle(title, fontsize=11)
    fig.text(0.5, 0.88, delta_line, ha="center", fontsize=8, wrap=True)
    fig.subplots_adjust(bottom=0.16, top=0.80, wspace=0.12)
    fig.text(0.5, 0.035, footer, ha="center", fontsize=7.5)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=120)
    plt.close(fig)
    return dest


def restamp_nora_figures(out_dir: Path) -> list[Path]:
    """Rewrite live PNGs from rasters already on disk. No 3DEP fetch."""
    import json

    import rasterio

    from stageflood.config import CREST_DATE, CREST_LABEL, CREST_STAGE_FT
    from stageflood.reach import drain_to_reach

    out_dir = Path(out_dir)
    rasters = out_dir / "rasters"
    needed = (
        "wet.tif",
        "wet_crest_" + CREST_DATE + ".tif",
        "zone_class.tif",
        "p_calibrated.tif",
        "flowdir.tif",
        "reach_stream.tif",
        "hand.tif",
    )
    missing = [n for n in needed if not (rasters / n).is_file()]
    if missing:
        raise GateError(f"restamp needs on-disk rasters, missing {missing}")
    c = json.loads((out_dir / "stage_c_report.json").read_text(encoding="utf-8"))
    b = json.loads((out_dir / "stage_b_report.json").read_text(encoding="utf-8"))
    crest = json.loads(
        (out_dir / f"crest_{CREST_DATE}_report.json").read_text(encoding="utf-8")
    )
    huc_cells = int(b["n_huc_cells"])
    with rasterio.open(rasters / "zone_class.tif") as src:
        zone = src.read(1)
    with rasterio.open(rasters / "p_calibrated.tif") as src:
        p_cal = src.read(1)
    with rasterio.open(rasters / "flowdir.tif") as src:
        flowdir = src.read(1)
    with rasterio.open(rasters / "reach_stream.tif") as src:
        reach = src.read(1) == 1
    with rasterio.open(rasters / "hand.tif") as src:
        hand = src.read(1).astype(np.float64)
        if src.nodata is not None:
            hand[hand == src.nodata] = np.nan
    drain = drain_to_reach(flowdir, reach, np.isfinite(hand))
    with rasterio.open(rasters / "wet.tif") as src:
        wet_v1 = src.read(1)
    with rasterio.open(rasters / f"wet_crest_{CREST_DATE}.tif") as src:
        wet_crest = src.read(1)
    v1 = write_three_panel(
        out_dir / "three_wet.png",
        wet=wet_v1,
        zone=zone,
        p_cal=p_cal,
        drain_to_reach=drain,
        title=str(c["figure_title"]),
        delta_line=str(c["figure_delta_line"]),
        footer=str(c["figure_footer"]),
        huc_cell_count=huc_cells,
    )
    crest_png = write_three_panel(
        out_dir / f"three_wet_crest_{CREST_DATE}.png",
        wet=wet_crest,
        zone=zone,
        p_cal=p_cal,
        drain_to_reach=drain,
        title=str(crest["figure_title"]),
        delta_line=str(crest["figure_delta_line"]),
        footer=str(crest["figure_footer"]),
        huc_cell_count=huc_cells,
        stage_ft=float(crest.get("stage_ft") or CREST_STAGE_FT),
        wet_caption=f"Stage wet: HAND inundation\nat {CREST_LABEL}",
    )
    return [v1, crest_png]
