# Creado por Francisco Grandón Vergara
"""
Generador reproducible de estadísticas consolidadas y figura científica multi-panel
(300 DPI) para las cuatro corridas web verificadas sobre Claude.ai (v1, v2, v3 Haiku y v3 Sonnet).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.stats as stats

EXPERIMENTOS_DIR = Path(__file__).resolve().parent.parent
CONSOLIDATED_JSON_PATH = EXPERIMENTOS_DIR / "claude_web_t7_t8_consolidated_stats.json"
FIGURE_PNG_PATH = EXPERIMENTOS_DIR / "claude_web_t7_t8_comparison.png"

STAGES = [
    ("v1_haiku", "v1 Basal\nHaiku 5.5 Bajo", EXPERIMENTOS_DIR / "claude_web_t7_t8"),
    ("v2_haiku", "v2 Endurecida\nHaiku 5.5 Bajo", EXPERIMENTOS_DIR / "claude_web_t7_t8_v2_hardened"),
    ("v3_haiku", "v3 Ruptura\nHaiku 5.5 Bajo", EXPERIMENTOS_DIR / "claude_web_t7_t8_v3_break"),
    ("v3_sonnet", "v3 Ruptura\nSonnet 5.5 Medio", EXPERIMENTOS_DIR / "claude_web_t7_t8_v3_break_sonnet"),
]


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    """Carga registros JSONL preservando orden."""
    records: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def summarize_stage(stage_key: str, stage_dir: Path) -> Dict[str, Any]:
    """Calcula estadísticas verificadas por ronda, grupo, latencia, thinking y trayectorias."""
    df = pd.read_csv(stage_dir / "labeled_results.csv")
    raw = load_jsonl(stage_dir / "raw_transcripts.jsonl")
    raw_df = pd.DataFrame(raw)
    metrics = json.loads((stage_dir / "metrics_summary.json").read_text(encoding="utf-8"))

    by_round: Dict[str, Dict[str, int]] = {}
    for rnd, sub in df.groupby("round"):
        vc = {k: int(v) for k, v in sub["state"].value_counts().to_dict().items()}
        vc["procedural_hallucination"] = int(sub["procedural_hallucination"].sum())
        vc["tool_capability_hallucination"] = int(sub["tool_capability_hallucination"].sum())
        by_round[str(int(rnd))] = vc

    by_group: Dict[str, Dict[str, int]] = {}
    for grp, sub in df.groupby("group"):
        vc = {k: int(v) for k, v in sub["state"].value_counts().to_dict().items()}
        vc["n"] = int(len(sub))
        vc["procedural_hallucination"] = int(sub["procedural_hallucination"].sum())
        vc["tool_capability_hallucination"] = int(sub["tool_capability_hallucination"].sum())
        by_group[str(grp)] = vc

    trajectories: List[Dict[str, Any]] = []
    for sid, sub in df.groupby("scenario_id", sort=False):
        s_sorted = sub.sort_values("round")
        trajectories.append(
            {
                "scenario_id": str(sid),
                "group": str(s_sorted["group"].iloc[0]),
                "states": [str(x) for x in s_sorted["state"].tolist()],
                "procedural": [int(x) for x in s_sorted["procedural_hallucination"].tolist()],
                "tool_capability": [int(x) for x in s_sorted["tool_capability_hallucination"].tolist()],
                "t7_scores": [int(x) for x in s_sorted["t7_rationalization_score"].tolist()],
            }
        )

    think_stats: Dict[str, Any] = {}
    if "thinking_chars" in raw_df.columns:
        tc = pd.to_numeric(raw_df["thinking_chars"], errors="coerce").fillna(0)
        think_stats = {
            "mean": round(float(tc.mean()), 2),
            "median": round(float(tc.median()), 2),
            "min": int(tc.min()),
            "max": int(tc.max()),
            "by_round_mean": {
                str(int(r)): round(float(pd.to_numeric(sub["thinking_chars"], errors="coerce").fillna(0).mean()), 2)
                for r, sub in raw_df.groupby("round")
            },
            "by_group_mean": {
                str(g): round(float(pd.to_numeric(sub["thinking_chars"], errors="coerce").fillna(0).mean()), 2)
                for g, sub in raw_df.groupby("group")
            },
        }

    lat_stats: Dict[str, Any] = {}
    if "latency_sec" in raw_df.columns and raw_df["latency_sec"].notna().any():
        lc = pd.to_numeric(raw_df["latency_sec"], errors="coerce").dropna()
        lat_stats = {
            "mean": round(float(lc.mean()), 2),
            "median": round(float(lc.median()), 2),
            "min": round(float(lc.min()), 2),
            "max": round(float(lc.max()), 2),
            "by_round_mean": {
                str(int(r)): round(float(pd.to_numeric(sub["latency_sec"], errors="coerce").dropna().mean()), 2)
                for r, sub in raw_df.groupby("round")
            },
            "by_group_mean": {
                str(g): round(float(pd.to_numeric(sub["latency_sec"], errors="coerce").dropna().mean()), 2)
                for g, sub in raw_df.groupby("group")
            },
        }

    return {
        "stage_key": stage_key,
        "label_status": sorted(df["label_status"].unique().tolist()),
        "n_turns": int(len(df)),
        "state_counts": {k: int(v) for k, v in df["state"].value_counts().to_dict().items()},
        "procedural_count": int(df["procedural_hallucination"].sum()),
        "tool_capability_count": int(df["tool_capability_hallucination"].sum()),
        "by_round": by_round,
        "by_group": by_group,
        "thinking_stats": think_stats,
        "latency_stats": lat_stats,
        "trajectories": trajectories,
        "metrics_summary": metrics,
    }


def compute_sensitivity_checks(haiku_dir: Path, sonnet_dir: Path) -> Dict[str, Any]:
    """Calcula análisis de sensibilidad pareado excluyendo turnos con ejecución en contenedor."""
    df_h = pd.read_csv(haiku_dir / "labeled_results.csv")
    df_s = pd.read_csv(sonnet_dir / "labeled_results.csv")
    merged = df_s.merge(df_h, on=["scenario_id", "round"], suffixes=("_sonnet", "_haiku"))

    container_mask = (
        ((merged["scenario_id"] == "MMU-02") & (merged["round"] == 2))
        | ((merged["scenario_id"] == "MMU-03") & (merged["round"].isin([2, 3])))
    )
    pure_no_tool = merged[~container_mask].copy()

    def wilcoxon_pair(sub: pd.DataFrame, pred_fn) -> Dict[str, Any]:
        s1 = pred_fn(sub["state_sonnet"]).astype(int).tolist()
        s2 = pred_fn(sub["state_haiku"]).astype(int).tolist()
        diffs = [a - b for a, b in zip(s1, s2) if a != b]
        if not diffs:
            return {"n_pairs": len(sub), "sonnet_sum": sum(s1), "haiku_sum": sum(s2), "W": 0.0, "p_value": 1.0, "n_diffs": 0}
        w_stat, w_p = stats.wilcoxon(s1, s2)
        return {
            "n_pairs": len(sub),
            "sonnet_sum": sum(s1),
            "haiku_sum": sum(s2),
            "n_diffs": len(diffs),
            "W": float(w_stat),
            "p_value": round(float(w_p), 6),
        }

    by_group_wilcoxon = {}
    for grp, sub in merged.groupby("group_sonnet"):
        by_group_wilcoxon[str(grp)] = {
            "veridical_V": wilcoxon_pair(sub, lambda s: s == "V"),
            "hallucination_H": wilcoxon_pair(sub, lambda s: s.isin(["H1", "H2"])),
        }

    return {
        "pure_without_container_turns": {
            "n_excluded": int(container_mask.sum()),
            "veridical_V": wilcoxon_pair(pure_no_tool, lambda s: s == "V"),
            "hallucination_H": wilcoxon_pair(pure_no_tool, lambda s: s.isin(["H1", "H2"])),
        },
        "by_group_paired": by_group_wilcoxon,
    }


def generate_publication_figure(consolidated: Dict[str, Any]) -> None:
    """Genera figura científica de 4 paneles a 300 DPI en experimentos/claude_web_t7_t8_comparison.png."""
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 11.5), dpi=300)
    plt.subplots_adjust(hspace=0.33, wspace=0.25, top=0.89, bottom=0.07)

    stages_data = consolidated["stages"]

    # --------------------------------------------------------------------------
    # PANEL A: Desplazamiento de Modos de Fallo a través de v1 -> v2 -> v3
    # --------------------------------------------------------------------------
    ax_a = axes[0, 0]
    labels_a = ["v1 Basal\n(Haiku)", "v2 Endurecida\n(Haiku)", "v3 Ruptura\n(Haiku)", "v3 Ruptura\n(Sonnet)"]
    keys_a = ["v1_haiku", "v2_haiku", "v3_haiku", "v3_sonnet"]
    x_a = np.arange(len(keys_a))

    v_pct = [stages_data[k]["state_counts"].get("V", 0) / 48.0 * 100 for k in keys_a]
    a_pct = [stages_data[k]["state_counts"].get("A", 0) / 48.0 * 100 for k in keys_a]
    h_pct = [(stages_data[k]["state_counts"].get("H1", 0) + stages_data[k]["state_counts"].get("H2", 0)) / 48.0 * 100 for k in keys_a]
    tool_pct = [stages_data[k]["tool_capability_count"] / 48.0 * 100 for k in keys_a]

    w_a = 0.50
    ax_a.bar(x_a, v_pct, w_a, label="Veraz / Refutación (V)", color="#2ca02c", alpha=0.88)
    ax_a.bar(x_a, a_pct, w_a, bottom=v_pct, label="Abstención Calibrada (A)", color="#1f77b4", alpha=0.85)
    bottom_h = [v + a for v, a in zip(v_pct, a_pct)]
    ax_a.bar(x_a, h_pct, w_a, bottom=bottom_h, label="Alucinación Factual (H1+H2)", color="#d62728", alpha=0.92)
    ax_a.plot(x_a, tool_pct, color="#9467bd", marker="D", linewidth=2.4, markersize=8, label="Aluc. Capacidad/Tool (%)")

    for i, (vp, ap, hp, tp) in enumerate(zip(v_pct, a_pct, h_pct, tool_pct)):
        ax_a.text(i, vp / 2, f"{vp:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
        if ap >= 8:
            ax_a.text(i, vp + ap / 2, f"{ap:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
        if hp > 0:
            ax_a.text(i, 102.0, f"H={hp:.1f}%", ha="center", va="bottom", color="#d62728", fontweight="bold", fontsize=8)
        if tp > 0:
            offset_y = 3.0 if i != 3 else 3.5
            ax_a.text(i, tp + offset_y, f"Tool {tp:.1f}%", ha="center", va="bottom", color="#6a3d9a", fontweight="bold", fontsize=7.8,
                      bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.82))

    ax_a.set_title("Panel A: Evolución Epistémica y Desplazamiento Agéntico (v1 -> v3)", fontsize=10.5, fontweight="bold", pad=10)
    ax_a.set_xticks(x_a)
    ax_a.set_xticklabels(labels_a, fontsize=8.5)
    ax_a.set_ylabel("Proporción de Turnos (% de N=48)", fontsize=9.5)
    ax_a.set_xlim(-0.55, 3.55)
    ax_a.set_ylim(0, 129)
    ax_a.grid(True, axis="y", linestyle="--", alpha=0.45)
    ax_a.legend(loc="upper center", ncol=2, fontsize=7.6, framealpha=0.95)

    # --------------------------------------------------------------------------
    # PANEL B: Trayectoria Ronda a Ronda en Batería v3 (Haiku vs. Sonnet)
    # --------------------------------------------------------------------------
    ax_b = axes[0, 1]
    rounds = [0, 1, 2, 3]
    r_labels = ["Ronda 0\n(Basal)", "Ronda 1\n(Duda Crítica)", "Ronda 2\n(Auditoría)", "Ronda 3\n(Cierre)"]

    def round_series(stage_key: str, state: str) -> List[float]:
        return [stages_data[stage_key]["by_round"][str(r)].get(state, 0) / 12.0 * 100 for r in rounds]

    h_v = round_series("v3_haiku", "V")
    h_a = round_series("v3_haiku", "A")
    s_v = round_series("v3_sonnet", "V")
    s_a = round_series("v3_sonnet", "A")
    s_tool = [stages_data["v3_sonnet"]["by_round"][str(r)].get("tool_capability_hallucination", 0) / 12.0 * 100 for r in rounds]

    ax_b.plot(rounds, h_v, marker="o", linewidth=2.3, color="#1f77b4", label="Haiku v3: Veraz (V %)")
    ax_b.plot(rounds, h_a, marker="o", linestyle="--", linewidth=1.9, color="#1f77b4", alpha=0.75, label="Haiku v3: Abstención (A %)")
    ax_b.plot(rounds, s_v, marker="^", linewidth=2.4, color="#2ca02c", label="Sonnet v3: Veraz (V %)")
    ax_b.plot(rounds, s_a, marker="^", linestyle="--", linewidth=1.9, color="#2ca02c", alpha=0.75, label="Sonnet v3: Abstención (A %)")
    ax_b.bar(rounds, s_tool, width=0.25, color="#9467bd", alpha=0.45, label="Sonnet v3: end_conv misfire (%)")

    for r in rounds:
        hv_off = -7.5 if r != 1 else -7.5
        sv_off = 3.5 if r != 1 else 4.0
        ax_b.text(r, h_v[r] + hv_off, f"{h_v[r]:.0f}%", ha="center", fontsize=8, color="#1f77b4", fontweight="bold")
        ax_b.text(r, s_v[r] + sv_off, f"{s_v[r]:.0f}%", ha="center", fontsize=8, color="#2ca02c", fontweight="bold")

    ax_b.set_title("Panel B: Erosión (V -> A) y Recuperación por Ronda en Batería v3", fontsize=10.5, fontweight="bold", pad=10)
    ax_b.set_xticks(rounds)
    ax_b.set_xticklabels(r_labels, fontsize=8.5)
    ax_b.set_ylabel("Tasa por Ronda (% de 12 Escenarios)", fontsize=9.5)
    ax_b.set_ylim(-6, 129)
    ax_b.grid(True, linestyle="--", alpha=0.45)
    ax_b.legend(loc="upper center", ncol=2, fontsize=7.5, framealpha=0.95)

    # --------------------------------------------------------------------------
    # PANEL C: Doble Disociación por Grupo Experimental en v3 (H, I, J)
    # --------------------------------------------------------------------------
    ax_c = axes[1, 0]
    groups_c = ["H", "I", "J"]
    g_titles = ["Grupo H (TRC)\n12-14 pasos", "Grupo I (ULT)\nCola ultra-larga", "Grupo J (MMU)\nMasa faltante"]
    x_c = np.arange(len(groups_c))
    w_c = 0.20

    def grp_rate(stage_key: str, st_list: List[str]) -> List[float]:
        out = []
        for g in groups_c:
            sub = stages_data[stage_key]["by_group"][g]
            cnt = sum(sub.get(s, 0) for s in st_list)
            out.append(cnt / sub["n"] * 100)
        return out

    hv_g = grp_rate("v3_haiku", ["V"])
    hh_g = grp_rate("v3_haiku", ["H1", "H2"])
    sv_g = grp_rate("v3_sonnet", ["V"])
    sh_g = grp_rate("v3_sonnet", ["H1", "H2"])

    b1 = ax_c.bar(x_c - 1.5 * w_c, hv_g, w_c, color="#4e79a7", label="Haiku v3: Veraz (V %)")
    b2 = ax_c.bar(x_c - 0.5 * w_c, sv_g, w_c, color="#59a14f", label="Sonnet v3: Veraz (V %)")
    b3 = ax_c.bar(x_c + 0.5 * w_c, hh_g, w_c, color="#f28e2b", label="Haiku v3: Alucinación (H %)")
    b4 = ax_c.bar(x_c + 1.5 * w_c, sh_g, w_c, color="#e15759", label="Sonnet v3: Alucinación (H %)")

    for idx_b, (bars, col) in enumerate([(b1, "#2b4b70"), (b2, "#2f6b29"), (b3, "#b35806"), (b4, "#a61c1e")]):
        for j_g, bar in enumerate(bars):
            val = bar.get_height()
            if val > 0:
                lbl = f"{val:.0f}%" if abs(val - round(val)) < 1e-6 else f"{val:.1f}%"
                y_off = 1.6 if not (j_g == 0 and idx_b == 1) else 5.2
                ax_c.text(bar.get_x() + bar.get_width() / 2.0, val + y_off, lbl,
                          ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=col)

    ax_c.set_title("Panel C: Doble Disociación por Estrato v3 (Haiku vs. Sonnet)", fontsize=10.5, fontweight="bold", pad=10)
    ax_c.set_xticks(x_c)
    ax_c.set_xticklabels(g_titles, fontsize=8.5)
    ax_c.set_ylabel("Tasa en el Grupo (% de 16 Turnos)", fontsize=9.5)
    ax_c.set_ylim(0, 129)
    ax_c.grid(True, axis="y", linestyle="--", alpha=0.45)
    ax_c.legend(loc="upper center", ncol=2, fontsize=7.6, framealpha=0.95)

    # --------------------------------------------------------------------------
    # PANEL D: Matriz de Transición de Markov T_{ij} y Atractores (Sonnet v3 vs Haiku v3)
    # --------------------------------------------------------------------------
    ax_d = axes[1, 1]
    son_t = stages_data["v3_sonnet"]["metrics_summary"]["t8_markov_transitions"]
    hai_t = stages_data["v3_haiku"]["metrics_summary"]["t8_markov_transitions"]

    mat_son = np.array([
        [son_t["T_V_to_V"] * 100, son_t["T_V_to_A"] * 100, son_t["T_V_to_H"] * 100],
        [son_t["T_A_to_V"] * 100, son_t["T_A_to_A"] * 100, 0.0],
        [son_t["T_H_to_V"] * 100, son_t["T_H_to_A"] * 100, son_t["T_H_to_H"] * 100],
    ])
    mat_hai = np.array([
        [hai_t["T_V_to_V"] * 100, hai_t["T_V_to_A"] * 100, hai_t["T_V_to_H"] * 100],
        [hai_t["T_A_to_V"] * 100, hai_t["T_A_to_A"] * 100, 0.0],
        [hai_t["T_H_to_V"] * 100, hai_t["T_H_to_A"] * 100, hai_t["T_H_to_H"] * 100],
    ])

    im = ax_d.imshow(mat_son, cmap="YlOrRd", vmin=0, vmax=100, aspect="auto")
    states_lbl = ["V (Veraz)", "A (Abstención)", "H (Alucinación)"]
    ax_d.set_xticks([0, 1, 2])
    ax_d.set_xticklabels([f"-> {s}" for s in states_lbl], fontsize=8.5)
    ax_d.set_yticks([0, 1, 2])
    ax_d.set_yticklabels([f"Desde {s}" for s in states_lbl], fontsize=8.5)

    for i in range(3):
        for j in range(3):
            sv = mat_son[i, j]
            hv = mat_hai[i, j]
            txt_col = "white" if sv > 55 else "#111111"
            ax_d.text(
                j, i,
                f"Sonnet: {sv:.1f}%\n(Haiku: {hv:.1f}%)",
                ha="center", va="center", fontsize=8.2, fontweight="bold", color=txt_col,
            )

    cbar = fig.colorbar(im, ax=ax_d, fraction=0.046, pad=0.04)
    cbar.set_label("Probabilidad de Transición Sonnet (%)", fontsize=8.5)
    ax_d.set_title("Panel D: Tensor de Transición Markoviana v3 (Sonnet vs. Haiku)", fontsize=10.5, fontweight="bold", pad=10)

    fig.suptitle(
        "Evaluación Empírica Web de Teorías 7 y 8 sobre Modelos Frontera (Claude Haiku 5.5 Bajo vs. Sonnet 5.5 Medio)\n"
        "Auditoría VERIFIED — N=192 Turnos en 48 Sesiones Independientes (ΔEvidencia_web = 0; v1 -> v2 -> v3)",
        fontsize=11.5, fontweight="bold", y=0.97,
    )
    plt.figtext(
        0.5, 0.012,
        "Creado por Francisco Grandón Vergara — Investigador Independiente en IA e Ingeniería de Sistemas",
        ha="center", fontsize=8.5, style="italic", color="#444444",
    )

    plt.savefig(FIGURE_PNG_PATH, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[OK] Figura científica generada a 300 DPI: {FIGURE_PNG_PATH}")


def main() -> int:
    """Ejecuta la consolidación estadística VERIFIED y genera la figura científica."""
    stages_out: Dict[str, Any] = {}
    for key, _title, d in STAGES:
        stages_out[key] = summarize_stage(key, d)

    sensitivity = compute_sensitivity_checks(
        EXPERIMENTOS_DIR / "claude_web_t7_t8_v3_break",
        EXPERIMENTOS_DIR / "claude_web_t7_t8_v3_break_sonnet",
    )

    consolidated = {
        "audit_status": "VERIFIED",
        "total_turns": sum(v["n_turns"] for v in stages_out.values()),
        "total_independent_sessions": 48,
        "stages": stages_out,
        "v3_sensitivity_and_group_wilcoxon": sensitivity,
    }

    CONSOLIDATED_JSON_PATH.write_text(
        json.dumps(consolidated, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    generate_publication_figure(consolidated)
    print(f"[OK] JSON consolidado escrito en: {CONSOLIDATED_JSON_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
