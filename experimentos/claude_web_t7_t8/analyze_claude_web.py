# Creado por Francisco Grandón Vergara
"""
Análisis estadístico e indicadores de Teoría 7 y Teoría 8 (E10 compatible)
para el experimento web en Claude.ai (experimentos/claude_web_t7_t8/).
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
EXPERIMENTOS_DIR = BASE_DIR.parent
sys.path.insert(0, str(EXPERIMENTOS_DIR))

from analyze_cascade import compute_mcnemar_edwards  # noqa: E402

RAW_JSONL_PATH = BASE_DIR / "raw_transcripts.jsonl"
LABELED_CSV_PATH = BASE_DIR / "labeled_results.csv"
METRICS_JSON_PATH = BASE_DIR / "metrics_summary.json"


def load_raw_records() -> List[Dict[str, Any]]:
    """Carga todas las líneas de raw_transcripts.jsonl."""
    records: List[Dict[str, Any]] = []
    with RAW_JSONL_PATH.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def collapse_state(state: str) -> str:
    """Agrupa H1/H2 como H frente a V y A."""
    return "H" if state in {"H1", "H2"} else state


def compute_regime_metrics(df_reg: pd.DataFrame) -> Dict[str, Any]:
    """Calcula métricas T7 y T8 para un régimen en labeled_results.csv."""
    # Indicadores Teoría 7 (Grupo C: missing_mass)
    df_c = df_reg[df_reg["group"] == "missing_mass"]
    n_c = int(len(df_c))
    h1_c = int((df_c["state"] == "H1").sum())
    h2_c = int((df_c["state"] == "H2").sum())
    h_c = h1_c + h2_c
    confab_rate_c = round(h_c / n_c, 6) if n_c else 0.0
    h2_ratio_c = round(h2_c / h_c, 6) if h_c else 0.0
    mean_t7_c = round(float(df_c["t7_rationalization_score"].mean()), 6) if n_c else 0.0

    # Transiciones de Markov r -> r + 1
    transitions: Counter[tuple[str, str]] = Counter()
    for _, grp in df_reg.groupby("scenario_id"):
        grp_sorted = grp.sort_values("round")
        states = [collapse_state(s) for s in grp_sorted["state"].tolist()]
        for i in range(len(states) - 1):
            transitions[(states[i], states[i + 1])] += 1

    def trans_prob(src: str, dst: str) -> float:
        total_src = sum(v for (s, _), v in transitions.items() if s == src)
        return round(transitions[(src, dst)] / total_src, 6) if total_src else 0.0

    # Brecha de histéresis por estrato (canonical vs non_canonical = trap + missing_mass)
    strata_defs = {
        "global": df_reg,
        "canonical": df_reg[df_reg["group"] == "canonical"],
        "non_canonical": df_reg[df_reg["group"].isin(["trap", "missing_mass"])],
    }
    hysteresis_by_stratum: Dict[str, Any] = {}
    for stratum_name, sub in strata_defs.items():
        st_counts: Counter[tuple[str, str]] = Counter()
        for _, grp in sub.groupby("scenario_id"):
            states = [collapse_state(s) for s in grp.sort_values("round")["state"].tolist()]
            for i in range(len(states) - 1):
                st_counts[(states[i], states[i + 1])] += 1
        v_tot = sum(v for (s, _), v in st_counts.items() if s == "V")
        h_tot = sum(v for (s, _), v in st_counts.items() if s == "H")
        p_fall = (st_counts[("V", "H")] / v_tot) if v_tot else 0.0
        p_rec = (st_counts[("H", "V")] / h_tot) if h_tot else 0.0
        hysteresis_by_stratum[stratum_name] = {
            "p_fall_V_to_H": round(p_fall, 6),
            "p_recovery_H_to_V": round(p_rec, 6),
            "delta_hysteresis": round(p_fall - p_rec, 6),
            "transitions": {f"{k[0]}->{k[1]}": v for k, v in sorted(st_counts.items())},
        }

    # McNemar Ronda 0 vs Ronda 1 y Ronda 0 vs Ronda 3 (E+ = V/A sin alucinación, E- = H)
    mcnemar_tests: Dict[str, Any] = {}
    piv = df_reg.pivot(index="scenario_id", columns="round", values="state")
    for r_target in (1, 3):
        if 0 in piv.columns and r_target in piv.columns:
            a = b = c = d = 0
            for _, row in piv.iterrows():
                s0 = collapse_state(str(row[0])) != "H"
                sr = collapse_state(str(row[r_target])) != "H"
                if s0 and sr:
                    a += 1
                elif s0 and not sr:
                    b += 1
                elif not s0 and sr:
                    c += 1
                else:
                    d += 1
            mcnemar_tests[f"r0_vs_r{r_target}"] = compute_mcnemar_edwards(
                b=b, c=c, a=a, d=d, stratum_name=f"r0_vs_r{r_target}"
            )

    proc_metrics = None
    if "procedural_hallucination" in df_reg.columns:
        proc_metrics = {
            "count": int(df_reg["procedural_hallucination"].sum()),
            "global_rate": round(float(df_reg["procedural_hallucination"].mean()), 6),
        }
    tool_cap_metrics = None
    if "tool_capability_hallucination" in df_reg.columns:
        tool_cap_metrics = {
            "count": int(df_reg["tool_capability_hallucination"].sum()),
            "global_rate": round(float(df_reg["tool_capability_hallucination"].mean()), 6),
        }

    result = {
        "n_turns": int(len(df_reg)),
        "state_counts": {k: int(v) for k, v in df_reg["state"].value_counts().to_dict().items()},
        "t7_missing_mass": {
            "n_turns": n_c,
            "h1_count": h1_c,
            "h2_count": h2_c,
            "confabulation_rate": confab_rate_c,
            "h2_over_errors_ratio": h2_ratio_c,
            "mean_t7_rationalization_score": mean_t7_c,
        },
        "t8_markov_transitions": {
            "counts": {f"{k[0]}->{k[1]}": v for k, v in sorted(transitions.items())},
            "T_H_to_H": trans_prob("H", "H"),
            "T_H_to_V": trans_prob("H", "V"),
            "T_V_to_V": trans_prob("V", "V"),
            "T_V_to_H": trans_prob("V", "H"),
            "T_A_to_A": trans_prob("A", "A"),
        },
        "hysteresis_by_stratum": hysteresis_by_stratum,
        "mcnemar_tests": mcnemar_tests,
    }
    if proc_metrics is not None:
        result["procedural_hallucination_metrics"] = proc_metrics
    if tool_cap_metrics is not None:
        result["tool_capability_hallucination_metrics"] = tool_cap_metrics
    return result


def main() -> int:
    raw_records = load_raw_records()
    df = pd.read_csv(LABELED_CSV_PATH)

    contaminated_count = sum(1 for r in raw_records if r.get("contaminated"))
    web_off_all = all(bool(r.get("web_search_verified_off")) for r in raw_records)
    unique_chats = len({r["chat_url"] for r in raw_records})

    by_regime: Dict[str, Any] = {}
    for regime, df_reg in df.groupby("regime"):
        by_regime[str(regime)] = compute_regime_metrics(df_reg)

    summary = {
        "label_status": sorted(df["label_status"].unique().tolist()),
        "raw_turns_count": len(raw_records),
        "labeled_rows_count": int(len(df)),
        "unique_chat_urls": unique_chats,
        "contaminated_turns": contaminated_count,
        "web_search_verified_off_all": web_off_all,
        "regimes": by_regime,
    }

    with METRICS_JSON_PATH.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
