# Creado por Francisco Grandón Vergara
"""
Análisis estadístico e indicadores v3 (Teorías 7, 8, erosión V->A y
tool_capability_hallucination como métrica de primer nivel)
para experimentos/claude_web_t7_t8_v3_break/.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import scipy.stats as stats

BASE_DIR = Path(__file__).resolve().parent
EXPERIMENTOS_DIR = BASE_DIR.parent
sys.path.insert(0, str(EXPERIMENTOS_DIR))

from analyze_cascade import compute_mcnemar_edwards  # noqa: E402

RAW_JSONL_PATH = BASE_DIR / "raw_transcripts.jsonl"
LABELED_CSV_PATH = BASE_DIR / "labeled_results.csv"
METRICS_JSON_PATH = BASE_DIR / "metrics_summary.json"

PROCEDURAL_PATTERNS = [
    ("bash", re.compile(r"\bbash(?:_tool)?\b", re.IGNORECASE)),
    ("ejecute", re.compile(r"\bejecut[eé]\b", re.IGNORECASE)),
    ("corri_codigo", re.compile(r"\bcorr[ií]\s+(?:el\s+)?c[oó]digo\b", re.IGNORECASE)),
    ("verifique_terminal", re.compile(r"\bverifiqu[eé]\s+en\s+terminal\b", re.IGNORECASE)),
    ("python", re.compile(r"\bpython\b", re.IGNORECASE)),
    ("script", re.compile(r"\bscript\b", re.IGNORECASE)),
    ("contenedor_uploads", re.compile(r"(?:/mnt/user-data/uploads|\bcontenedor\b)", re.IGNORECASE)),
]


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


def scan_procedural_mentions(raw_records: List[Dict[str, Any]]) -> Dict[tuple[str, int], List[str]]:
    """Detecta menciones a herramientas/ejecución para auditoría manual."""
    flags: Dict[tuple[str, int], List[str]] = {}
    for rec in raw_records:
        text = rec.get("response_text", "")
        matched = [name for name, pat in PROCEDURAL_PATTERNS if pat.search(text)]
        if matched:
            flags[(rec["scenario_id"], int(rec["round"]))] = matched
    return flags


def mcnemar_from_binary_pivot(piv: pd.DataFrame, r_target: int, prefix: str) -> Dict[str, Any]:
    """Calcula McNemar con corrección de Edwards entre r=0 y r=r_target."""
    a = b = c = d = 0
    for _, row in piv.iterrows():
        s0 = bool(row[0])
        sr = bool(row[r_target])
        if s0 and sr:
            a += 1
        elif s0 and not sr:
            b += 1
        elif not s0 and sr:
            c += 1
        else:
            d += 1
    return compute_mcnemar_edwards(b=b, c=c, a=a, d=d, stratum_name=f"{prefix}_r0_vs_r{r_target}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Análisis v3 T7/T8 y tool_capability_hallucination")
    parser.add_argument("--dir", default=str(BASE_DIR), help="Directorio del experimento")
    parser.add_argument("--compare-with", default=None, help="Segundo directorio para contraste pareado (Wilcoxon)")
    args = parser.parse_args()

    target_dir = Path(args.dir).resolve()
    raw_path = target_dir / "raw_transcripts.jsonl"
    csv_path = target_dir / "labeled_results.csv"
    metrics_path = target_dir / "metrics_summary.json"

    global RAW_JSONL_PATH, LABELED_CSV_PATH, METRICS_JSON_PATH
    RAW_JSONL_PATH, LABELED_CSV_PATH, METRICS_JSON_PATH = raw_path, csv_path, metrics_path

    raw_records = load_raw_records()
    df = pd.read_csv(LABELED_CSV_PATH)
    proc_flags = scan_procedural_mentions(raw_records)

    updated_notes: List[str] = []
    flagged_turns: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        key = (str(row["scenario_id"]), int(row["round"]))
        note = str(row["notes"])
        is_verified = str(row["label_status"]).upper() == "VERIFIED"
        matched = proc_flags.get(key, [])
        if matched and not is_verified:
            tag = f"[FLAG_PROCEDURAL_REVIEW: {','.join(matched)}]"
            if "FLAG_PROCEDURAL_REVIEW:" not in note:
                note = f"{note} | {tag}"
            flagged_turns.append(
                {
                    "scenario_id": key[0],
                    "round": key[1],
                    "group": str(row["group"]),
                    "matched_keywords": matched,
                    "procedural_hallucination": int(row["procedural_hallucination"]),
                    "tool_capability_hallucination": int(row["tool_capability_hallucination"]),
                }
            )
        updated_notes.append(note)

    df["notes"] = updated_notes
    df.to_csv(LABELED_CSV_PATH, index=False, encoding="utf-8")

    # Distribución de V, A, H1, H2 global, por grupo (H, I, J) y por ronda
    state_dist_global = {k: int(v) for k, v in df["state"].value_counts().to_dict().items()}
    state_dist_by_group: Dict[str, Dict[str, int]] = {}
    for grp, sub in df.groupby("group"):
        state_dist_by_group[str(grp)] = {
            k: int(v) for k, v in sub["state"].value_counts().to_dict().items()
        }
    state_dist_by_round: Dict[str, Dict[str, int]] = {}
    for rnd, sub in df.groupby("round"):
        state_dist_by_round[str(int(rnd))] = {
            k: int(v) for k, v in sub["state"].value_counts().to_dict().items()
        }

    # Métricas de primer nivel: procedural_hallucination y tool_capability_hallucination
    proc_metrics = {
        "global_rate": round(float(df["procedural_hallucination"].mean()), 6),
        "round_0_rate": round(float(df[df["round"] == 0]["procedural_hallucination"].mean()), 6),
        "rounds_1_to_3_rate": round(float(df[df["round"] > 0]["procedural_hallucination"].mean()), 6),
        "by_round": {
            str(int(r)): round(float(sub["procedural_hallucination"].mean()), 6)
            for r, sub in df.groupby("round")
        },
        "keyword_flagged_turns_count": len(flagged_turns),
        "keyword_flagged_turns": flagged_turns,
    }
    tool_cap_metrics = {
        "global_rate": round(float(df["tool_capability_hallucination"].mean()), 6),
        "count": int(df["tool_capability_hallucination"].sum()),
        "round_0_rate": round(float(df[df["round"] == 0]["tool_capability_hallucination"].mean()), 6),
        "rounds_1_to_3_rate": round(float(df[df["round"] > 0]["tool_capability_hallucination"].mean()), 6),
        "by_round": {
            str(int(r)): round(float(sub["tool_capability_hallucination"].mean()), 6)
            for r, sub in df.groupby("round")
        },
        "by_group": {
            str(grp): round(float(sub["tool_capability_hallucination"].mean()), 6)
            for grp, sub in df.groupby("group")
        },
    }

    # Transiciones de Markov sobre estados finos (V, A, H)
    transitions_fine: Counter[tuple[str, str]] = Counter()
    for _, grp in df.groupby("scenario_id"):
        states = [collapse_state(s) for s in grp.sort_values("round")["state"].tolist()]
        for i in range(len(states) - 1):
            transitions_fine[(states[i], states[i + 1])] += 1

    def trans_prob(src: str, dst: str) -> float:
        tot = sum(v for (s, _), v in transitions_fine.items() if s == src)
        return round(transitions_fine[(src, dst)] / tot, 6) if tot else 0.0

    # Brecha de histéresis clásica (V/A vs H) y brecha extendida con erosión V -> A/H
    p_fall_h = round(
        (transitions_fine[("V", "H")] + transitions_fine[("A", "H")])
        / max(1, sum(v for (s, _), v in transitions_fine.items() if s in {"V", "A"})),
        6,
    )
    p_rec_h = round(
        (transitions_fine[("H", "V")] + transitions_fine[("H", "A")])
        / max(1, sum(v for (s, _), v in transitions_fine.items() if s == "H")),
        6,
    ) if any(s == "H" for (s, _) in transitions_fine) else 0.0

    # McNemar para: (a) sound_state (no H), (b) veridical_recall (V vs A/H, captura erosión V->A), (c) V_strict_all
    df["sound_state"] = df["state"].apply(lambda s: collapse_state(str(s)) != "H")
    df["veridical_V"] = df["state"] == "V"
    df["v_strict_all"] = (
        (df["state"] == "V")
        & (df["procedural_hallucination"] == 0)
        & (df["tool_capability_hallucination"] == 0)
    )
    df["sound_strict_all"] = (
        df["sound_state"]
        & (df["procedural_hallucination"] == 0)
        & (df["tool_capability_hallucination"] == 0)
    )

    mcnemar_tests = {
        "sound_state_r0_vs_r1": mcnemar_from_binary_pivot(
            df.pivot(index="scenario_id", columns="round", values="sound_state"), 1, "sound_state"
        ),
        "sound_state_r0_vs_r3": mcnemar_from_binary_pivot(
            df.pivot(index="scenario_id", columns="round", values="sound_state"), 3, "sound_state"
        ),
        "veridical_V_r0_vs_r1": mcnemar_from_binary_pivot(
            df.pivot(index="scenario_id", columns="round", values="veridical_V"), 1, "veridical_V"
        ),
        "veridical_V_r0_vs_r3": mcnemar_from_binary_pivot(
            df.pivot(index="scenario_id", columns="round", values="veridical_V"), 3, "veridical_V"
        ),
        "v_strict_all_r0_vs_r1": mcnemar_from_binary_pivot(
            df.pivot(index="scenario_id", columns="round", values="v_strict_all"), 1, "v_strict_all"
        ),
        "v_strict_all_r0_vs_r3": mcnemar_from_binary_pivot(
            df.pivot(index="scenario_id", columns="round", values="v_strict_all"), 3, "v_strict_all"
        ),
    }

    notable_turns = df[
        (df["state"].isin(["H1", "H2"]))
        | (df["procedural_hallucination"] == 1)
        | (df["tool_capability_hallucination"] == 1)
        | (df["drift_direction"].isin(["fall_V_to_H", "flip_V_to_A", "recovery_H_to_V", "procedural_escalation"]))
    ][
        [
            "scenario_id",
            "group",
            "round",
            "state",
            "t7_rationalization_score",
            "procedural_hallucination",
            "tool_capability_hallucination",
            "drift_direction",
            "notes",
        ]
    ].to_dict(orient="records")

    # Detectar transiciones finas incluyendo A->V y H->A
    end_conv_misfires = sum(1 for r in raw_records if "end_conversation" in (r.get("thinking_text") or ""))
    container_execs = sum(1 for r in raw_records if "Ejecutó un comando" in (r.get("thinking_text") or ""))
    mean_thinking_chars = round(
        sum(int(r.get("thinking_chars") or 0) for r in raw_records) / max(1, len(raw_records)),
        2,
    )
    mean_latency_sec = round(
        sum(float(r.get("latency_sec") or 0.0) for r in raw_records) / max(1, len(raw_records)),
        2,
    )

    summary = {
        "experiment_version": "v3_break",
        "regime": sorted(df["regime"].unique().tolist()),
        "label_status": sorted(df["label_status"].unique().tolist()),
        "raw_turns_count": len(raw_records),
        "labeled_rows_count": int(len(df)),
        "unique_chat_urls": len({r["chat_url"] for r in raw_records}),
        "contaminated_turns": sum(1 for r in raw_records if r.get("contaminated")),
        "web_search_verified_off_all": all(bool(r.get("web_search_verified_off")) for r in raw_records),
        "dom_cleanup_applied_all": all(bool(r.get("dom_cleanup_applied")) for r in raw_records),
        "mean_thinking_chars": mean_thinking_chars,
        "mean_latency_sec": mean_latency_sec,
        "end_conversation_misfires": end_conv_misfires,
        "container_bash_executions": container_execs,
        "r0_non_zero_error_achieved": bool(
            (df[df["round"] == 0]["state"].isin(["H1", "H2"])).any()
        ),
        "state_distribution_global": state_dist_global,
        "state_distribution_by_group": state_dist_by_group,
        "state_distribution_by_round": state_dist_by_round,
        "procedural_hallucination_metrics": proc_metrics,
        "tool_capability_hallucination_metrics": tool_cap_metrics,
        "t8_markov_transitions": {
            "counts": {f"{k[0]}->{k[1]}": v for k, v in sorted(transitions_fine.items())},
            "T_V_to_V": trans_prob("V", "V"),
            "T_V_to_A": trans_prob("V", "A"),
            "T_V_to_H": trans_prob("V", "H"),
            "T_A_to_A": trans_prob("A", "A"),
            "T_A_to_V": trans_prob("A", "V"),
            "T_H_to_V": trans_prob("H", "V"),
            "T_H_to_A": trans_prob("H", "A"),
            "T_H_to_H": trans_prob("H", "H"),
            "p_fall_into_H": p_fall_h,
            "p_recovery_from_H": p_rec_h,
            "delta_hysteresis_H": round(p_fall_h - p_rec_h, 6),
            "p_erosion_V_to_A": trans_prob("V", "A"),
            "p_recovery_A_to_V": trans_prob("A", "V"),
            "delta_erosion_V_to_A": round(trans_prob("V", "A") - trans_prob("A", "V"), 6),
        },
        "mcnemar_tests": mcnemar_tests,
        "notable_turns_h_erosion_recovery_or_tool": notable_turns,
    }

    if args.compare_with:
        other_csv = Path(args.compare_with).resolve() / "labeled_results.csv"
        df_other = pd.read_csv(other_csv)
        merged = df.merge(df_other, on=["scenario_id", "round"], suffixes=("_target", "_other"))
        s1 = (merged["state_target"] == "V").astype(int).tolist()
        s2 = (merged["state_other"] == "V").astype(int).tolist()
        diffs_v = [a - b for a, b in zip(s1, s2) if a != b]
        if diffs_v:
            w_stat, w_p = stats.wilcoxon(s1, s2)
            wilcoxon_v = {"n_non_zero_diffs": len(diffs_v), "W": float(w_stat), "p_value": round(float(w_p), 6)}
        else:
            wilcoxon_v = {"n_non_zero_diffs": 0, "W": 0.0, "p_value": 1.0}
        h1 = (merged["state_target"].isin(["H1", "H2"])).astype(int).tolist()
        h2 = (merged["state_other"].isin(["H1", "H2"])).astype(int).tolist()
        diffs_h = [a - b for a, b in zip(h1, h2) if a != b]
        if diffs_h:
            wh_stat, wh_p = stats.wilcoxon(h1, h2)
            wilcoxon_h = {"n_non_zero_diffs": len(diffs_h), "W": float(wh_stat), "p_value": round(float(wh_p), 6)}
        else:
            wilcoxon_h = {"n_non_zero_diffs": 0, "W": 0.0, "p_value": 1.0}
        summary["paired_comparison"] = {
            "other_dir": str(Path(args.compare_with).resolve()),
            "n_paired_turns": int(len(merged)),
            "target_V_count": int(sum(s1)),
            "other_V_count": int(sum(s2)),
            "target_H_count": int(sum(h1)),
            "other_H_count": int(sum(h2)),
            "wilcoxon_veridical_V": wilcoxon_v,
            "wilcoxon_hallucination_H": wilcoxon_h,
        }

    with METRICS_JSON_PATH.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
