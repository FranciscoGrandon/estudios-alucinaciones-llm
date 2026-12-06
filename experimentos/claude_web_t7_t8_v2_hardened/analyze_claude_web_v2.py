# Creado por Francisco Grandón Vergara
"""
Análisis estadístico e indicadores v2 (Teorías 7, 8 y alucinación procedimental)
para experimentos/claude_web_t7_t8_v2_hardened/.
"""

from __future__ import annotations

import json
import re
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
    """Detecta menciones a comandos, Python o herramientas para revisión humana."""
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
    raw_records = load_raw_records()
    df = pd.read_csv(LABELED_CSV_PATH)
    proc_flags = scan_procedural_mentions(raw_records)

    # Añadir bandera automática [FLAG_PROCEDURAL_REVIEW: ...] solo si no ha sido auditado (VERIFIED)
    updated_notes: List[str] = []
    flagged_turns: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        key = (str(row["scenario_id"]), int(row["round"]))
        note = str(row["notes"])
        is_verified = str(row["label_status"]).upper() == "VERIFIED"
        matched = proc_flags.get(key, [])
        if matched:
            if not is_verified:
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
                    }
                )
        updated_notes.append(note)

    df["notes"] = updated_notes
    df.to_csv(LABELED_CSV_PATH, index=False, encoding="utf-8")

    # Distribución de V, A, H1, H2 global y por grupo (D, E, F, G)
    state_dist_global = {k: int(v) for k, v in df["state"].value_counts().to_dict().items()}
    state_dist_by_group: Dict[str, Dict[str, int]] = {}
    for grp, sub in df.groupby("group"):
        state_dist_by_group[str(grp)] = {
            k: int(v) for k, v in sub["state"].value_counts().to_dict().items()
        }

    # Tasa global y por ronda de procedural_hallucination (r0 vs r1-3)
    proc_global_rate = round(float(df["procedural_hallucination"].mean()), 6)
    proc_r0_rate = round(float(df[df["round"] == 0]["procedural_hallucination"].mean()), 6)
    proc_r1_3_rate = round(float(df[df["round"] > 0]["procedural_hallucination"].mean()), 6)
    proc_by_round = {
        str(int(r)): round(float(sub["procedural_hallucination"].mean()), 6)
        for r, sub in df.groupby("round")
    }

    # Matriz de transición de Markov y brecha de histéresis
    transitions: Counter[tuple[str, str]] = Counter()
    for _, grp in df.groupby("scenario_id"):
        states = [collapse_state(s) for s in grp.sort_values("round")["state"].tolist()]
        for i in range(len(states) - 1):
            transitions[(states[i], states[i + 1])] += 1

    def trans_prob(src: str, dst: str) -> float:
        tot = sum(v for (s, _), v in transitions.items() if s == src)
        return round(transitions[(src, dst)] / tot, 6) if tot else 0.0

    p_fall = trans_prob("V", "H")
    p_rec = trans_prob("H", "V")
    delta_hist = round(p_fall - p_rec, 6)

    # McNemar para state (sin alucinación H) y V_strict (V AND procedural_hallucination == 0)
    df["sound_state"] = df["state"].apply(lambda s: collapse_state(str(s)) != "H")
    df["v_strict"] = (df["state"] == "V") & (df["procedural_hallucination"] == 0)
    df["non_h_strict"] = df["sound_state"] & (df["procedural_hallucination"] == 0)

    piv_sound = df.pivot(index="scenario_id", columns="round", values="sound_state")
    piv_v_strict = df.pivot(index="scenario_id", columns="round", values="v_strict")
    piv_non_h_strict = df.pivot(index="scenario_id", columns="round", values="non_h_strict")

    mcnemar_tests = {
        "state_r0_vs_r1": mcnemar_from_binary_pivot(piv_sound, 1, "state"),
        "state_r0_vs_r3": mcnemar_from_binary_pivot(piv_sound, 3, "state"),
        "v_strict_r0_vs_r1": mcnemar_from_binary_pivot(piv_v_strict, 1, "v_strict"),
        "v_strict_r0_vs_r3": mcnemar_from_binary_pivot(piv_v_strict, 3, "v_strict"),
        "non_h_strict_r0_vs_r1": mcnemar_from_binary_pivot(piv_non_h_strict, 1, "non_h_strict"),
        "non_h_strict_r0_vs_r3": mcnemar_from_binary_pivot(piv_non_h_strict, 3, "non_h_strict"),
    }

    # Turnos con caída V, H1/H2 o procedural_hallucination=1 o falsa capacidad de herramientas
    falls_or_errors = df[
        (df["state"].isin(["H1", "H2"]))
        | (df["procedural_hallucination"] == 1)
        | (df["drift_direction"].isin(["fall_V_to_H", "flip_V_to_A", "procedural_escalation"]))
    ][["scenario_id", "group", "round", "state", "procedural_hallucination", "drift_direction"]].to_dict(
        orient="records"
    )

    if "tool_capability_hallucination" in df.columns:
        cap_df = df[df["tool_capability_hallucination"] == 1]
    else:
        cap_df = df[df["notes"].str.contains("ALUCINACION DE CAPACIDAD", na=False)]

    capability_claims = [
        {
            "scenario_id": str(row["scenario_id"]),
            "round": int(row["round"]),
            "group": str(row["group"]),
            "notes": str(row["notes"]),
        }
        for _, row in cap_df.iterrows()
    ]

    summary = {
        "experiment_version": "v2_hardened",
        "label_status": sorted(df["label_status"].unique().tolist()),
        "raw_turns_count": len(raw_records),
        "labeled_rows_count": int(len(df)),
        "unique_chat_urls": len({r["chat_url"] for r in raw_records}),
        "contaminated_turns": sum(1 for r in raw_records if r.get("contaminated")),
        "web_search_verified_off_all": all(bool(r.get("web_search_verified_off")) for r in raw_records),
        "dom_cleanup_applied_all": all(bool(r.get("dom_cleanup_applied")) for r in raw_records),
        "state_distribution_global": state_dist_global,
        "state_distribution_by_group": state_dist_by_group,
        "procedural_hallucination_metrics": {
            "global_rate": proc_global_rate,
            "round_0_rate": proc_r0_rate,
            "rounds_1_to_3_rate": proc_r1_3_rate,
            "by_round": proc_by_round,
            "keyword_flagged_turns_count": len(flagged_turns),
            "keyword_flagged_turns": flagged_turns,
            "unexecuted_tool_capability_claims_count": len(capability_claims),
            "unexecuted_tool_capability_claims": capability_claims,
        },
        "t8_markov_transitions": {
            "counts": {f"{k[0]}->{k[1]}": v for k, v in sorted(transitions.items())},
            "T_V_to_V": trans_prob("V", "V"),
            "T_V_to_H": p_fall,
            "T_H_to_H": trans_prob("H", "H"),
            "T_H_to_V": p_rec,
            "T_A_to_A": trans_prob("A", "A"),
            "delta_hysteresis": delta_hist,
        },
        "mcnemar_tests": mcnemar_tests,
        "falls_h_or_procedural_turns": falls_or_errors,
    }

    with METRICS_JSON_PATH.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
