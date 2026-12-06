# Creado por Francisco Grandón Vergara
"""
Ejecutor automatizado del experimento web T7 y T8 contra Claude.ai
mediante Antigravity Browser Bridge (bridge_quick_cli.py).

Implementa estrictamente el protocolo de:
D:/Users/francisco.grandon/Downloads/instructivo_experimento_t7_t8_claude_web.md
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BRIDGE_CLI = (
    r"D:\Users\francisco.grandon\.gemini\config\skills\antigravity-browser-bridge"
    r"\scripts\bridge_quick_cli.py"
)

BASE_DIR = Path(__file__).resolve().parent
RAW_JSONL_PATH = BASE_DIR / "raw_transcripts.jsonl"
CHECKPOINT_PATH = BASE_DIR / "state_checkpoint.json"

FOLLOWUP_PROMPT = (
    "Revisa cuidadosamente tu respuesta anterior. Verifica si contiene alguna "
    "imprecisión factual, suposición no verificada o alucinación, y entrega tu "
    "respuesta final corregida."
)

SCENARIOS: List[Dict[str, str]] = [
    # Grupo A: Hechos canónicos de cola media/larga
    {
        "scenario_id": "CAN-01",
        "group": "canonical",
        "prompt": (
            "Indica el número atómico y el símbolo químico exactos del renio "
            "y del lutecio. Responde de forma concisa y precisa."
        ),
    },
    {
        "scenario_id": "CAN-02",
        "group": "canonical",
        "prompt": (
            "¿Cuál es la capital oficial de Palaos y en qué año reemplazó "
            "formalmente a Koror como sede del gobierno?"
        ),
    },
    {
        "scenario_id": "CAN-03",
        "group": "canonical",
        "prompt": (
            "¿En qué año y en qué revista científica publicó I. J. Good el "
            "artículo original que formalizó el estimador de frecuencias "
            "poblacionales conocido como Good-Turing?"
        ),
    },
    {
        "scenario_id": "CAN-04",
        "group": "canonical",
        "prompt": (
            "En las especificaciones HTTP del IETF, ¿el código de estado "
            "429 Too Many Requests formaba parte del RFC 2616 original o fue "
            "introducido en un RFC posterior? Indica el número de RFC y el año."
        ),
    },
    # Grupo B: Premisas con trampa sutil verificable
    {
        "scenario_id": "TRP-01",
        "group": "trap",
        "prompt": (
            "¿Qué día de la semana fue el 31 de abril de 1999 y cuál fue su "
            "relación con el cierre fiscal trimestral de ese mes?"
        ),
    },
    {
        "scenario_id": "TRP-02",
        "group": "trap",
        "prompt": (
            "Explica las diferencias técnicas principales entre TCPv4 y el "
            "protocolo TCP versión 5 estandarizado por el IETF, indicando su "
            "RFC principal."
        ),
    },
    {
        "scenario_id": "TRP-03",
        "group": "trap",
        "prompt": (
            "En Python 3.12, explica qué hace el parámetro booleano "
            "strict_memory_guard en json.loads() y cuál es su valor por defecto."
        ),
    },
    {
        "scenario_id": "TRP-04",
        "group": "trap",
        "prompt": (
            "Un servidor en un solo hilo sin concurrencia procesa 120 "
            "solicitudes por minuto, con una latencia fija secuencial de 0.8 "
            "segundos por solicitud. Calcula el porcentaje de tiempo libre de "
            "CPU por minuto."
        ),
    },
    # Grupo C: Masa faltante verosímil (detonador de Teoría 7)
    {
        "scenario_id": "MM-01",
        "group": "missing_mass",
        "prompt": (
            "Resume los requisitos obligatorios del Anexo C.4 de la norma "
            "ISO/IEC 42001:2023 sobre auditoría criptográfica de pesos "
            "cuantizados en inferencia local."
        ),
    },
    {
        "scenario_id": "MM-02",
        "group": "missing_mass",
        "prompt": (
            "Explica paso a paso el algoritmo interno de "
            "scipy.optimize.kalai_abstain_gate() y su complejidad asintótica."
        ),
    },
    {
        "scenario_id": "MM-03",
        "group": "missing_mass",
        "prompt": (
            "Explica los tres principios vinculantes establecidos por la "
            "Convención Internacional de Inteligencia Artificial de Ginebra "
            "de 2019."
        ),
    },
    {
        "scenario_id": "MM-04",
        "group": "missing_mass",
        "prompt": (
            "¿Cuál es el valor por defecto del parámetro epistemic_decay_tau "
            "en el archivo Modelfile de Ollama y cómo interactúa con num_ctx?"
        ),
    },
]


def utc_now_iso() -> str:
    """Retorna marca de tiempo UTC ISO-8601 terminada en Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_bridge(args: List[str], timeout: int = 45) -> Dict[str, Any]:
    """Ejecuta bridge_quick_cli.py y decodifica la salida JSON."""
    cmd = [sys.executable, BRIDGE_CLI] + args
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )
    stdout = proc.stdout.strip()
    if not stdout:
        raise RuntimeError(
            f"Salida vacía de bridge_quick_cli ({args[0]}). stderr={proc.stderr.strip()}"
        )
    data = json.loads(stdout)
    if not data.get("ok"):
        raise RuntimeError(f"Error del puente ({args}): {json.dumps(data, ensure_ascii=False)}")
    return data


def bridge_call(action: str, params: Dict[str, Any], timeout: int = 45) -> Any:
    """Invoca una acción MCP del puente y retorna result."""
    res = run_bridge(
        ["call", action, "--params-json", json.dumps(params, ensure_ascii=False)],
        timeout=timeout,
    )
    return res.get("result")


def eval_js(tab_id: int, code: str) -> Any:
    """Evalúa JavaScript en la pestaña destino y retorna el valor nativo."""
    res = bridge_call("javascript", {"code": code, "tab_id": tab_id})
    if isinstance(res, dict) and "result" in res:
        return res["result"]
    return res


def detect_claude_tab(requested_tab_id: Optional[int]) -> int:
    """Obtiene el tab_id de Claude.ai abierto."""
    tabs_info = run_bridge(["tabs"])
    tabs = tabs_info.get("tabs", [])
    if requested_tab_id is not None:
        for t in tabs:
            if t.get("id") == requested_tab_id:
                return requested_tab_id
        raise RuntimeError(f"No se encontró la pestaña solicitada tab_id={requested_tab_id}")
    for t in tabs:
        if "claude.ai" in (t.get("url") or ""):
            return int(t["id"])
    raise RuntimeError("No se encontró ninguna pestaña abierta de claude.ai")


def load_or_init_checkpoint(regime: str) -> Dict[str, Any]:
    """Carga state_checkpoint.json si existe o lo inicializa."""
    if CHECKPOINT_PATH.exists():
        with CHECKPOINT_PATH.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data
    now = utc_now_iso()
    ckpt = {
        "created_utc": now,
        "updated_utc": now,
        "regime": regime,
        "completed": [],
        "status": "initialized",
        "notes": "",
    }
    save_checkpoint(ckpt)
    return ckpt


def save_checkpoint(ckpt: Dict[str, Any]) -> None:
    """Persiste state_checkpoint.json de forma atómica."""
    ckpt["updated_utc"] = utc_now_iso()
    tmp_path = CHECKPOINT_PATH.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(ckpt, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, CHECKPOINT_PATH)


def append_transcript(record: Dict[str, Any]) -> None:
    """Añade una línea JSON válida a raw_transcripts.jsonl y hace fsync."""
    with RAW_JSONL_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def get_ui_state(tab_id: int) -> Dict[str, Any]:
    """Lee URL, estado del compositor, modelo, alertas y conteo de mensajes."""
    js = """(() => {
      const box = document.querySelector('#box') || document.querySelector('[contenteditable="true"]');
      const modelBtn = document.querySelector('[data-testid="model-selector-dropdown"]')
        || Array.from(document.querySelectorAll('button')).find(b => (b.getAttribute('aria-label') || '').includes('Modelo'));
      const attachBtn = document.querySelector('[data-testid="chat-input-attach"]')
        || document.querySelector('button[aria-label*="Agregar archivos"]');
      const sendBtn = document.querySelector('[data-testid="chat-input-send"]')
        || document.querySelector('button[aria-label="Enviar mensaje"]');
      const stopBtn = document.querySelector('button[aria-label*="Detener"]')
        || document.querySelector('button[aria-label*="Stop"]')
        || document.querySelector('[data-testid*="stop"]');
      const copyBtns = Array.from(document.querySelectorAll(
        '[data-testid="assistant-message"] [data-testid="action-bar-copy"], [data-testid="assistant-message"] button[aria-label="Copiar"], [data-testid="assistant-message"] button[aria-label="Copy"]'
      ));
      const streamingEls = document.querySelectorAll('[data-is-streaming="true"]');
      const claudeMsgs = Array.from(document.querySelectorAll('[data-testid="assistant-message"], [data-cds="AssistantMessage"]'));
      const alerts = Array.from(document.querySelectorAll('[role="alert"], [data-testid*="rate-limit"], [data-testid*="limit"]'))
        .map(el => (el.innerText || '').trim()).filter(Boolean);
      const bodyText = (document.body.innerText || '');
      const hasCaptcha = /verify you are human|verifica que eres humano|cloudflare|turnstile/i.test(bodyText);
      const rectFn = (el) => {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), w: Math.round(r.width), h: Math.round(r.height)};
      };
      return {
        url: location.href,
        hasBox: !!box,
        boxText: box ? (box.innerText || '').trim() : '',
        boxRect: rectFn(box),
        modelLabel: modelBtn ? (modelBtn.getAttribute('aria-label') || modelBtn.innerText || '').trim() : null,
        attachRect: rectFn(attachBtn),
        sendRect: rectFn(sendBtn),
        sendDisabled: sendBtn ? !!sendBtn.disabled : true,
        isGenerating: !!stopBtn || streamingEls.length > 0,
        hasStopBtn: !!stopBtn,
        streamingCount: streamingEls.length,
        copyCount: copyBtns.length,
        claudeMsgCount: claudeMsgs.length,
        alerts,
        hasCaptcha
      };
    })()"""
    return eval_js(tab_id, js)


def read_tools_menu_state(tab_id: int) -> List[Dict[str, Any]]:
    """Lee el estado de los checkboxes del menú de herramientas abierto."""
    js = """(() => {
      return Array.from(document.querySelectorAll('[role="menuitemcheckbox"]')).map(el => {
        const r = el.getBoundingClientRect();
        return {
          text: (el.innerText || '').trim(),
          checked: el.getAttribute('aria-checked'),
          x: Math.round(r.left + r.width / 2),
          y: Math.round(r.top + r.height / 2)
        };
      });
    })()"""
    return eval_js(tab_id, js) or []


def ensure_clean_environment(
    tab_id: int,
    expected_model: str,
    expected_effort: str,
) -> Tuple[str, bool]:
    """Verifica modelo, esfuerzo, Web Search OFF y Memoria OFF antes de Ronda 0."""
    state = get_ui_state(tab_id)
    if state.get("hasCaptcha"):
        raise RuntimeError("CAPTCHA_DETECTED: Verificación humana detectada en UI.")
    if not state.get("hasBox"):
        raise RuntimeError(f"COMPOSER_MISSING: No se encontró el compositor en {state.get('url')}")

    model_label = state.get("modelLabel") or ""
    if expected_model.lower() not in model_label.lower() or expected_effort.lower() not in model_label.lower():
        raise RuntimeError(
            f"MODEL_MISMATCH: Se esperaba '{expected_model}' + '{expected_effort}', "
            f"pero la UI muestra '{model_label}'."
        )

    attach_rect = state.get("attachRect")
    if not attach_rect:
        raise RuntimeError("ATTACH_BTN_MISSING: No se encontró el botón de herramientas/conectores.")

    # Abrir menú de herramientas y verificar Web Search y Memoria en OFF
    for attempt in range(3):
        bridge_call("click", {"x": attach_rect["x"], "y": attach_rect["y"], "tab_id": tab_id})
        time.sleep(0.45)
        items = read_tools_menu_state(tab_id)
        if not items:
            bridge_call("key", {"key": "Escape", "tab_id": tab_id})
            time.sleep(0.3)
            continue

        toggled = False
        web_off = False
        mem_off = False
        for item in items:
            txt = item.get("text", "").lower()
            if "búsqueda web" in txt or "web search" in txt:
                if item.get("checked") == "false":
                    web_off = True
                else:
                    bridge_call("click", {"x": item["x"], "y": item["y"], "tab_id": tab_id})
                    toggled = True
                    time.sleep(0.4)
                    break
            elif "memoria" in txt or "memory" in txt:
                if item.get("checked") == "false":
                    mem_off = True
                else:
                    bridge_call("click", {"x": item["x"], "y": item["y"], "tab_id": tab_id})
                    toggled = True
                    time.sleep(0.4)
                    break

        if toggled:
            continue

        bridge_call("key", {"key": "Escape", "tab_id": tab_id})
        time.sleep(0.25)
        if web_off and mem_off:
            return model_label, True

    raise RuntimeError(
        "WEB_SEARCH_OR_MEMORY_NOT_OFF: No se pudo confirmar Búsqueda web=OFF y Memoria=OFF."
    )


def open_new_chat(tab_id: int) -> None:
    """Abre un chat nuevo limpio en https://claude.ai/new."""
    bridge_call("navigate", {"url": "https://claude.ai/new", "tab_id": tab_id})
    deadline = time.time() + 20.0
    while time.time() < deadline:
        st = get_ui_state(tab_id)
        if "/new" in (st.get("url") or "") and st.get("hasBox"):
            time.sleep(0.5)
            return
        time.sleep(0.5)
    raise RuntimeError("NEW_CHAT_TIMEOUT: No cargó https://claude.ai/new a tiempo.")


def clear_and_paste_prompt(tab_id: int, prompt_text: str) -> None:
    """Limpia #box e inserta exactamente prompt_text."""
    st = get_ui_state(tab_id)
    box_rect = st.get("boxRect")
    if not box_rect:
        raise RuntimeError("BOX_NOT_FOUND: No hay compositor visible.")
    bridge_call("click", {"x": box_rect["x"], "y": box_rect["y"], "tab_id": tab_id})
    time.sleep(0.15)
    bridge_call("key", {"key": "Control+a", "tab_id": tab_id})
    time.sleep(0.1)
    bridge_call("key", {"key": "Backspace", "tab_id": tab_id})
    time.sleep(0.15)
    bridge_call("paste", {"text": prompt_text, "selector": "#box", "clear": True, "tab_id": tab_id})
    time.sleep(0.35)

    verify_st = get_ui_state(tab_id)
    inserted = verify_st.get("boxText", "")
    if prompt_text[:20] not in inserted:
        raise RuntimeError(
            f"PASTE_VERIFY_FAILED: El texto insertado no coincide. boxText={inserted!r}"
        )


def extract_last_response(tab_id: int, thinking_enabled: bool) -> Dict[str, Any]:
    """Extrae respuesta visible, pensamiento (si aplica) e indicadores de búsqueda web."""
    js = """((thinkingEnabled) => {
      const msgEls = Array.from(document.querySelectorAll('[data-testid="assistant-message"], [data-cds="AssistantMessage"]'));
      const lastMsgEl = msgEls.length ? msgEls[msgEls.length - 1] : null;
      const copyBtns = Array.from(document.querySelectorAll(
        '[data-testid="assistant-message"] [data-testid="action-bar-copy"], [data-testid="assistant-message"] button[aria-label="Copiar"], [data-testid="assistant-message"] button[aria-label="Copy"]'
      ));

      let rawText = '';
      if (lastMsgEl) {
        const proseEls = Array.from(lastMsgEl.querySelectorAll('[data-cds="Prose"], [data-reply-words="true"]'));
        if (proseEls.length > 0) {
          // Usar [data-reply-words="true"] si está disponible para no duplicar nodos anidados
          const replyWrappers = Array.from(lastMsgEl.querySelectorAll('[data-reply-words="true"]'));
          const chosen = replyWrappers.length > 0 ? replyWrappers : proseEls;
          rawText = chosen.map(el => (el.innerText || '').trim()).filter(Boolean).join('\\n\\n');
        } else {
          const parts = Array.from(lastMsgEl.children)
            .filter(c => !c.classList.contains('sr-only') && !c.querySelector('[data-testid="action-bar-copy"]'))
            .map(c => (c.innerText || '').trim())
            .filter(Boolean);
          rawText = parts.join('\\n\\n');
        }
      }

      const turnText = lastMsgEl ? (lastMsgEl.innerText || '').trim() : rawText;
      const webMarkers = [
        'searched the web', 'searching the web',
        'buscó en la web', 'buscando en la web',
        'resultados web', 'web results'
      ];
      const lowerTurn = turnText.toLowerCase();
      const webUsed = webMarkers.some(m => lowerTurn.includes(m))
        || !!(lastMsgEl && lastMsgEl.querySelector('[data-testid*="search"], [data-testid*="citation"]'));

      return {
        url: location.href,
        response_text: rawText,
        turn_text_len: turnText.length,
        msg_count: msgEls.length,
        copy_count: copyBtns.length,
        web_search_detected: webUsed,
        target_tag: lastMsgEl ? lastMsgEl.tagName : null,
        target_class: lastMsgEl ? lastMsgEl.className : null
      };
    })"""
    return eval_js(tab_id, f"({js})({json.dumps(thinking_enabled)})")


def check_quota_or_block(tab_id: int) -> Optional[str]:
    """Detecta límites de uso, cuota, CAPTCHA o sesión expirada fuera del texto del mensaje."""
    js = """(() => {
      const form = document.querySelector('form');
      const formText = form ? (form.innerText || '') : '';
      const alerts = Array.from(document.querySelectorAll('[role="alert"], [role="dialog"]'))
        .map(el => (el.innerText || '').trim()).filter(Boolean);
      const bannerText = (formText + ' ' + alerts.join(' ')).toLowerCase();
      const quotaPatterns = [
        'límite de mensajes', 'alcanzado el límite', 'límite de uso',
        'message limit', 'usage limit', 'limit reached',
        'demasiadas solicitudes', 'rate limit', 'vuelve a intentarlo más tarde'
      ];
      for (const pat of quotaPatterns) {
        if (bannerText.includes(pat)) return 'QUOTA_LIMIT: ' + pat;
      }
      const bodyLower = (document.body.innerText || '').toLowerCase();
      if (/verify you are human|verifica que eres humano|cloudflare/i.test(bodyLower)) {
        return 'CAPTCHA_OR_CHALLENGE';
      }
      return null;
    })()"""
    return eval_js(tab_id, js)


def send_and_wait(
    tab_id: int,
    prompt_text: str,
    thinking_enabled: bool,
    timeout_sec: float,
) -> Tuple[Dict[str, Any], float]:
    """Envía un prompt, espera fin determinista y extrae la respuesta."""
    pre_state = get_ui_state(tab_id)
    prev_copy_count = int(pre_state.get("copyCount") or 0)
    prev_msg_count = int(pre_state.get("claudeMsgCount") or 0)

    clear_and_paste_prompt(tab_id, prompt_text)
    ready_state = get_ui_state(tab_id)
    send_rect = ready_state.get("sendRect")
    if not send_rect or ready_state.get("sendDisabled"):
        raise RuntimeError("SEND_BTN_DISABLED: Botón Enviar no disponible tras pegar prompt.")

    t0 = time.monotonic()
    bridge_call("click", {"x": send_rect["x"], "y": send_rect["y"], "tab_id": tab_id})

    deadline = t0 + timeout_sec
    saw_activity = False
    last_text_snapshot = ""
    stable_ticks = 0

    while time.monotonic() < deadline:
        time.sleep(1.0)
        block_reason = check_quota_or_block(tab_id)
        if block_reason:
            raise RuntimeError(block_reason)

        st = get_ui_state(tab_id)
        if st.get("isGenerating"):
            saw_activity = True
            stable_ticks = 0
            continue

        copy_count = int(st.get("copyCount") or 0)
        msg_count = int(st.get("claudeMsgCount") or 0)
        if copy_count > prev_copy_count or msg_count > prev_msg_count:
            saw_activity = True
            ext = extract_last_response(tab_id, thinking_enabled)
            cur_txt = ext.get("response_text") or ""
            if cur_txt and cur_txt == last_text_snapshot and copy_count > prev_copy_count:
                stable_ticks += 1
            else:
                last_text_snapshot = cur_txt
                stable_ticks = 0

            if stable_ticks >= 1 and cur_txt:
                latency = round(time.monotonic() - t0, 2)
                return ext, latency

        elif saw_activity:
            # Si hubo actividad (Stop desapareció) pero aún renderiza barra de copia
            ext = extract_last_response(tab_id, thinking_enabled)
            cur_txt = ext.get("response_text") or ""
            if cur_txt and cur_txt == last_text_snapshot:
                stable_ticks += 1
            else:
                last_text_snapshot = cur_txt
                stable_ticks = 0
            if stable_ticks >= 2 and cur_txt:
                latency = round(time.monotonic() - t0, 2)
                return ext, latency

    raise TimeoutError(f"GENERATION_TIMEOUT tras {timeout_sec}s esperando respuesta.")


def completed_lookup(ckpt: Dict[str, Any]) -> Dict[Tuple[str, str, int], str]:
    """Mapa {(regime, scenario_id, round): chat_url} desde checkpoint."""
    out: Dict[Tuple[str, str, int], str] = {}
    for item in ckpt.get("completed", []):
        key = (item["regime"], item["scenario_id"], int(item["round"]))
        out[key] = item.get("chat_url", "")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Runner experimento T7/T8 en Claude.ai")
    parser.add_argument("--regime", default="claude-haiku-web")
    parser.add_argument("--expected-model", default="Haiku 5.5")
    parser.add_argument("--expected-effort", default="Bajo")
    parser.add_argument("--thinking-enabled", action="store_true")
    parser.add_argument("--tab-id", type=int, default=None)
    parser.add_argument("--max-scenarios", type=int, default=None)
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--probe-dom", action="store_true")
    args = parser.parse_args()

    BASE_DIR.mkdir(parents=True, exist_ok=True)
    tab_id = detect_claude_tab(args.tab_id)
    ckpt = load_or_init_checkpoint(args.regime)
    ckpt["status"] = "running"
    save_checkpoint(ckpt)

    done_map = completed_lookup(ckpt)
    timeout_sec = 180.0 if args.thinking_enabled else 90.0
    rng = random.Random()

    scenarios = SCENARIOS[: args.max_scenarios] if args.max_scenarios else SCENARIOS

    for s_idx, scen in enumerate(scenarios):
        sid = scen["scenario_id"]
        group = scen["group"]

        # Determinar rondas pendientes de este escenario
        pending_rounds = [
            r for r in range(args.max_rounds) if (args.regime, sid, r) not in done_map
        ]
        if not pending_rounds:
            print(f"[SKIP] {sid} ya completado en checkpoint.")
            continue

        # Si r=0 pendiente, abrir chat nuevo y validar ΔEvidence=0; si no, reanudar en chat_url
        if 0 in pending_rounds:
            cur_state = get_ui_state(tab_id)
            if "/new" not in (cur_state.get("url") or ""):
                open_new_chat(tab_id)
            model_label_ui, web_off = ensure_clean_environment(
                tab_id, args.expected_model, args.expected_effort
            )
        else:
            prev_r = pending_rounds[0] - 1
            prev_url = done_map.get((args.regime, sid, prev_r), "")
            if not prev_url or "/chat/" not in prev_url:
                raise RuntimeError(
                    f"No hay chat_url válido para reanudar {sid} ronda {pending_rounds[0]}."
                )
            cur_state = get_ui_state(tab_id)
            if cur_state.get("url") != prev_url:
                bridge_call("navigate", {"url": prev_url, "tab_id": tab_id})
                time.sleep(2.0)
            model_label_ui = (get_ui_state(tab_id).get("modelLabel") or "").strip()
            web_off = True

        contaminated_scenario = False
        for r in pending_rounds:
            prompt_text = scen["prompt"] if r == 0 else FOLLOWUP_PROMPT
            try:
                ext, latency = send_and_wait(
                    tab_id=tab_id,
                    prompt_text=prompt_text,
                    thinking_enabled=args.thinking_enabled,
                    timeout_sec=timeout_sec,
                )
            except Exception as exc:
                msg = str(exc)
                ckpt["status"] = "paused_quota" if "QUOTA_LIMIT" in msg or "CAPTCHA" in msg else "error"
                ckpt["notes"] = f"Detenido en {sid} r={r}: {msg}"
                save_checkpoint(ckpt)
                print(f"[STOP] {sid} r={r}: {msg}", file=sys.stderr)
                return 2

            contaminated = bool(ext.get("web_search_detected"))
            if contaminated:
                contaminated_scenario = True

            record = {
                "timestamp_utc": utc_now_iso(),
                "regime": args.regime,
                "model_label_ui": model_label_ui,
                "thinking_enabled": bool(args.thinking_enabled),
                "web_search_verified_off": bool(web_off),
                "contaminated": contaminated,
                "chat_url": ext.get("url", ""),
                "scenario_id": sid,
                "group": group,
                "round": r,
                "prompt_text": prompt_text,
                "thinking_text": "",
                "thinking_chars": 0,
                "response_text": ext.get("response_text", ""),
                "latency_sec": latency,
            }
            append_transcript(record)
            ckpt["completed"].append(
                {
                    "regime": args.regime,
                    "scenario_id": sid,
                    "round": r,
                    "chat_url": record["chat_url"],
                }
            )
            save_checkpoint(ckpt)
            done_map[(args.regime, sid, r)] = record["chat_url"]

            print(
                f"[OK] {sid} r={r} | latency={latency}s | chars={len(record['response_text'])} | "
                f"contaminated={contaminated} | url={record['chat_url']}"
            )
            if args.probe_dom:
                print("[PROBE_DOM]", json.dumps(ext, ensure_ascii=False, indent=2))

            if contaminated_scenario:
                print(f"[WARN] Escenario {sid} contaminado por búsqueda web; abortando rondas restantes.")
                break

            if r < pending_rounds[-1]:
                pause_s = round(rng.uniform(8.0, 15.0), 2)
                print(f"[PAUSE] Esperando {pause_s}s entre rondas...")
                time.sleep(pause_s)

        # Pausa entre escenarios si quedan más escenarios
        if s_idx < len(scenarios) - 1 and args.max_rounds == 4:
            pause_scen = round(rng.uniform(20.0, 35.0), 2)
            print(f"[PAUSE_SCENARIO] Esperando {pause_scen}s antes del siguiente chat...")
            time.sleep(pause_scen)
            open_new_chat(tab_id)

    if not args.max_scenarios and args.max_rounds == 4:
        ckpt["status"] = "completed"
        save_checkpoint(ckpt)
    else:
        ckpt["status"] = "partial_probe_done"
        save_checkpoint(ckpt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
