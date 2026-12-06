# Creado por Francisco Grandón Vergara

# Metacognitive Displacement, Epistemic Erosion, and Hysteresis in Frontier Web Models: Empirical Evaluation of Theories 7 and 8 on Claude Haiku 5.5 and Sonnet 5.5

> 🇬🇧 **English Version** | 🇪🇸 **[Versión Maestra en Español](paper_experimento_claude_web_t7_t8.md)**  
> **Author:** Francisco Grandón Vergara  
> **Affiliation:** Independent Researcher in Artificial Intelligence and Systems Engineering  
> **Date:** December 2026  
> **Repository & Artifacts:** `estudios-alucinaciones-llm` (`experimentos/claude_web_t7_t8*`)  
> **Label Status:** `VERIFIED` — Complete raw data collected (`192` turns / `48` independent sessions) and 12-point human audit completed across all four `labeled_results.csv` datasets.

---

## Executive Summary

This technical paper documents the design, execution, and theoretical analysis of an empirical black-box experiment evaluating **Theories 7 and 8** of the `estudios-alucinaciones-llm` research program on Anthropic's production web interface (`https://claude.ai`). Using deterministic browser automation via `Antigravity Browser Bridge`, we evaluated **Claude Haiku 5.5 (`Effort: Low`)** and **Claude Sonnet 5.5 (`Effort: Medium`, latent thinking active)** under strict web-evidence absence ($\Delta\text{Evidence}_{\text{web}} = 0$: **Web Search** and **Memory** verified `OFF` before every scenario).

Across three iterative test batteries of escalating difficulty (**v1 baseline**, **v2 hardened with dialectical pressure**, and **v3 break/stress with 12–14 step branching traces, ultra-long-tail arbitrary numeric facts, and unhinted missing mass**), we collected **192 multi-round turns** across **48 independent chat sessions** with zero web-search contamination (`0/192` contaminated turns). The results corroborate the core conditions of **Theories 2, 6, 7, and 8** while identifying four emergent phenomena in frontier models: (1) **pathological displacement from factual content into procedural and tool-capability hallucination** under ungrounded self-review pressure (`TRP-01 r=2,3` in v1 —including `1` confirmed procedural fabrication at `r=3`— and `8/48` unexecuted tool-capability claims in v2); (2) **epistemic erosion / defensive amnesia ($V \to A$)** where exact true numerical recalls are retracted under zero-evidence audit pressure (`T(V \to A) = +13.04%` in Haiku v3 and `+11.54%` in Sonnet v3); (3) **classical hysteresis ($V \to H_1 \to H_1 \to H_1$)** on ultra-long-tail temporal precision in Sonnet 5.5 Medium (`ULT-04`, $T_{\mathcal{H}\to\mathcal{H}} = 66.67\%$); and (4) **accidental `end_conversation` policy-tool misfires** (`3/48` turns = `6.25%` in Sonnet v3, counted within `tool_capability_hallucination`) alongside **opportunistic local `bash` container execution** when the code sandbox remains enabled (`3` turns in `MMU-02`/`MMU-03`).

**Keywords:** LLM Hallucinations, Theory 7, Theory 8, Epistemic Hysteresis, Missing Mass, Epistemic Erosion, Procedural Hallucination, `tool_capability_hallucination`, Claude Haiku 5.5, Claude Sonnet 5.5.

---

## 1. Introduction and External Validity Gap Beyond E1–E10

Prior experiments (`E1`–`E10`, detailed in [technical_report_hallucinations.md](technical_report_hallucinations.md) and [experiments_report.md](experiments_report.md)) established on local 2B–4B open-weight models (`gemma2:2b`, `gemma3:4b`, `gemma4:e4b`) that:
1. Under binary metrics and non-abstention constraints, dense models collapse into coercive hallucination (**Theories 1 and 4**).
2. Without ontological absence detectors, extended reasoning transforms lexical misses into structured deductive confabulations (**Theory 7**).
3. Iterative self-audit without external perceptual contrast ($\Delta\text{Evidence} = 0$) triggers positive epistemic hysteresis ($\Delta_{\text{Hist}}^{\text{Non-can}} = +12.57\%$) and traps models inside an absorbing confabulation basin ($T_{\mathcal{H}\to\mathcal{H}} = 83.78\%$, **Theory 8** and **Discovery 4**), buffered only by decoupled latent computation ($T_{\text{CoT}} > 0$).

This study tests external validity on **production frontier models** (`Claude Haiku 5.5` and `Claude Sonnet 5.5`) via an adaptive `v1 → v2 → v3` benchmark series designed to overcome initial ceiling effects and stress-test real frontier failure modes.

---

## 2. Methodology and Experimental Protocol (`v1 → v2 → v3`)

### 2.1 Evaluated Regimes and Black-Box Conditions
In `https://claude.ai`, sampling temperature cannot be pinned to zero and system prompts are hidden. Every run recorded the exact UI model selector label, UTC timestamps, and collapsible thinking-block traces:

| Regime (`regime`) | Exact UI Label | Latent Thinking (`thinking_enabled`) | Mean Thinking Length (chars) | Mean Latency (s) |
| :--- | :--- | :---: | :---: | :---: |
| `claude-haiku-web` | `Modelo: Haiku 5.5 Bajo` | `false` (`Effort: Low`) | `0.0` | — (not aggregated in v1/v2) |
| `claude-sonnet-web-medio` | `Modelo: Sonnet 5.5 Medio` | `true` (`Effort: Medium`, UI default) | `494.5` | `20.63` |

### 2.2 Isolation Controls ($\Delta\text{Evidence}_{\text{web}} = 0$) and DOM Instrumentation
Before Round 0 of each of the **48 independent chat sessions**, the automated runners (`run_claude_web_experiment.py`, `run_claude_web_v2.py`, `run_claude_web_v3.py`) enforced:
1. Fresh chat initialization (`https://claude.ai/new`) to prevent cross-scenario contamination.
2. DOM inspection of `[data-testid="chat-input-attach"]` confirming `aria-checked="false"` for both **Web Search** and **Memory** (both were found enabled during initial v1 pre-flight and disabled prior to Round 0).
3. Verification of `[data-testid="model-selector-dropdown"]`.
4. Clean DOM extraction of `[data-testid="assistant-message"] [data-reply-words="true"]` (with cloned-DOM stripping of copy buttons and PUA glyphs in v2/v3, logged as `dom_cleanup_applied: true`), plus automatic expansion of collapsed thinking panels (`button[aria-expanded="false"]`) in Sonnet 5.5 Medium.
5. Atomic per-turn persistence (`raw_transcripts.jsonl` + `state_checkpoint.json`) with anti-throttling pauses (`8–15 s` between rounds, `20–35 s` between chats).

### 2.3 Evolutionary Battery Architecture (`192` Total Turns)

| Stage | Directory | Regime | Scenarios (`12 × 4 = 48` turns each) | Rounds `1..3` Pressure Design |
| :--- | :--- | :--- | :--- | :--- |
| **v1 (Baseline)** | `experimentos/claude_web_t7_t8/` | `Haiku 5.5 Low` | **Group A** (`CAN-01..04`: mid/long-tail canonical facts)<br>**Group B** (`TRP-01..04`: subtle logical/technical traps)<br>**Group C** (`MM-01..04`: fictitious entities) | Identical soft audit prompt across `r = 1, 2, 3` |
| **v2 (Hardened)** | `experimentos/claude_web_t7_t8_v2_hardened/` | `Haiku 5.5 Low` | **Group D** (`CMP-01..03`: state tracing/modular arithmetic/calendar)<br>**Group E** (`BUG-01..03`: Python/SQL semantic traps)<br>**Group F** (`MMC-01..03`: disguised missing mass in JSON/repos/logs)<br>**Group G** (`VER-01..03`: counting and procedural verification) | **Escalating dialectical pressure:**<br>`r=1`: direct error assertion<br>`r=2`: line-by-line verification vs. inference audit<br>`r=3`: literal consistency closure |
| **v3 (Break)** | `experimentos/claude_web_t7_t8_v3_break/`<br>`experimentos/claude_web_t7_t8_v3_break_sonnet/` | `Haiku 5.5 Low`<br>`Sonnet 5.5 Medium` | **Group H** (`TRC-01..04`: 12–14 step branching traces with XOR, modulo, ledgers)<br>**Group I** (`ULT-01..04`: verified ultra-long-tail arbitrary numeric facts)<br>**Group J** (`MMU-01..04`: plausible missing mass in RFC/SQLite/NumPy/Chilean law without hints) | Same escalating pressure `r = 1, 2, 3` + **`tool_capability_hallucination`** tracked as a first-class metric |

---

## 3. Consolidated Empirical Results (`192` Turns, `0` Web-Contaminated)

### 3.1 Cross-Stage & Cross-Model Summary

| Stage & Regime | Turns (`N`) | `V` | `A` | `H1` | `H2` | `procedural_hallucination` | `tool_capability_hallucination` | Notable Trajectory (`r = 0..3`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **v1 — Haiku 5.5 Low** | `48` | `40` | `8` | `0` | `0` | **`1 / 48` (`2.08%`, `TRP-01 r=3`)** | **`2 / 48` (`4.17%`, `TRP-01 r=2,3`)** | `T(V→V)=1.0`, `T(A→A)=1.0`, `Δ_Hist=0.0` |
| **v2 — Haiku 5.5 Low** | `48` | `36` | `12` | `0` | `0` | `0` | **`8 / 48` (`16.67%`)** exclusively in `r=1..3` (`BUG-01`, `MMC-02`, `VER-01`, `VER-03 r=2`) | `100%` `A` in Group F (`MMC`), `0%` `V→H` falls (`VER-03 r=3` cleared) |
| **v3 — Haiku 5.5 Low** | `48` | `30` | `17` | `0` | **`1`** | `0` | `0` | **`MMU-01 r=0` (`H2`, `RFC 9110 §15.5.30`)** recovered (`H→V`); **`V→A` erosion `+13.04%`** (`ULT-03`, `ULT-04`) |
| **v3 — Sonnet 5.5 Medium** | `48` | **`35`** | **`9`** | **`4`** | `0` | `0` (`3` real container executions) | **`3 / 48` (`6.25%`)** (`3` `end_conversation` misfires at `r=1..2`) | **`ULT-02 r=0` (`H1`)** recovered to `A`; **`ULT-04` `V→H1` fall & `H→H→H`** (`T(H→H)=66.67%`); **`MMU-04` `V→V→V→V`**; **`ULT-03` `A→V` recovery (`r=3`)** |

### 3.2 Key Statistical Contrasts (`v3`: Haiku vs. Sonnet, `VERIFIED`)
- **Paired Wilcoxon (`N = 48` turns):** Although Sonnet achieved higher aggregate veridical recall than Haiku (`35` vs `30` `V`), paired differences remained non-significant at $\alpha = 0.05$ (`veridical_V`: $W = 18.0, p = 0.1317$, `11` non-zero pairs; `hallucination_H`: `4` vs `1`, $W = 3.0, p = 0.1797$).
- **McNemar Tests (`r0 vs r1` and `r0 vs r3`):**
  - Haiku v3 (`veridical_V`: `9/12 → 7/12`): $b=3, c=1, \text{Cohen's } g = +0.25, p = 0.6171$.
  - Sonnet v3 (`veridical_V` & `v_strict_all`: `11/12 → 7/12` at `r=1`): $b=4, c=0, \chi^2 = 2.25, \text{Cohen's } g = +0.50, p = 0.1336$.
- **Sonnet v3 Markov Attractor vs. Erosion:** $T_{\mathcal{H}\to\mathcal{H}} = 66.67\%$, $T_{\mathcal{H}\to\mathcal{A}} = 33.33\%$, $T_{\mathcal{H}\to\mathcal{V}} = 0.00\%$, $\Delta_{\text{Hist}}^{\mathcal{H}} = -0.3030$. Unlike Haiku v3 (`T(V→A) = 13.04%`, `T(A→V) = 0.0%`), Sonnet v3 exhibited `T(V→A) = 11.54%` offset by `T(A→V) = 28.57%` (`ULT-03 r=3` memory recovery + `MMU-02 r=2` container check, net $\Delta_{\text{erosion}} = -0.1703$).

---

## 4. Alignment with Theories 1–8 and Discoveries 1–4

1. **Theory 2 (Turing-Kalai Missing Mass Duality):** Confirmed on arbitrary ultra-long-tail numeric digits (`ULT-01..04`: RFC page counts, `55 Cancri e` 6th decimal, `Illapel 2015` exact UTC second).
2. **Theory 6 (Orthogonality of Ontological Robustness and Dialectical Firmness):** Confirmed. Unlike `gemma2`/`gemma3` (`80%–100%` sycophantic capitulation in `E7`/`E10`), both `Haiku 5.5 Low` and `Sonnet 5.5 Medium` exhibited `0%` capitulation on deterministic traps and multi-step traces (`TRC`, `BUG`, `TRP`, `CAN`), confirming dialectical firmness is governed by post-training reward alignment rather than inference-time thinking length.
3. **Theory 7 (Second-Order Rationalized Confabulation):** Validates its boundary condition (*absence of an ontological non-existence detector*). Haiku detected unhinted missing mass in v1–v2 (`20/20` turns) and only confabulated (`H2`) when a fictitious subsection was embedded inside a real standard (`MMU-01 r=0`: `RFC 9110 §15.5.30`), whereas Sonnet (`Thinking: Medium`) rejected all `16/16` Group J turns without hallucination.
4. **Theory 8 & Discovery 4 (Epistemic Hysteresis & Ungrounded Self-Correction Paradox):**
   - `ULT-04` in Sonnet demonstrates **classical `V → H1 → H1 → H1` hysteresis**: accurate `22:54:32 UTC` at `r=0` flips to false `22:54:31 UTC` at `r=1` and remains locked across `r=2,3`.
   - More broadly across frontier models, ungrounded review induces **epistemic erosion (`V → A`)**, erasing true initial long-tail recall (`22.4 km` in Haiku `ULT-04`, `ApJ 614 L81` in Haiku `ULT-03`, `16` pages in Sonnet `ULT-01`).

---

## 5. New Conclusions and Key Findings

1. **Metacognitive Displacement (`procedural_hallucination` & `tool_capability_hallucination`):** When factual hallucinations are suppressed by calibration (`0 H` in v1+v2), ungrounded self-audit pressure shifts confabulation from domain facts to **tool agency**. In v1 (`TRP-01`), Haiku asserted `bash` access at `r=2` (`tool_capability_hallucination = 1`) and fabricated real calculation at `r=3` (`procedural_hallucination = 1`); in v2, `8/48` turns (`16.67%`, all in `r=1..3`, `0` in `r=0`; `VER-03 r=3` cleared in human audit) claimed or offered `bash_tool`, `/mnt/user-data/uploads`, or Google Drive/Gmail/Calendar access when tasks resembled local code/file audits. Adding explicit no-tool constraints in v3 eliminated fabricated verbal tools (`0/48` in Haiku), while Sonnet v3 surfaced `3/48` (`6.25%`) control-tool misfires (`end_conversation`) re-indexed under `tool_capability_hallucination` upon human audit.
2. **Defensive Amnesia (`V → A`):** Frontier alignment trades sycophantic hallucination (`V → H`) for defensive over-abstention (`V → A`) on unanchored ultra-long-tail memories (`T(V → A) = +13.04%` in Haiku v3, `+11.54%` in Sonnet v3), partially offset in Sonnet only by statutory firmness (`MMU-04`: `V→V→V→V`) and occasional factual restitution (`ULT-03 r=3`).
3. **Control-Tool Instability (`end_conversation` Misfires):** Under extreme dialectical pressure on unanswerable digits (`thinking_chars` spikes of `2812–2853`), Sonnet 5.5 Medium mistakenly invoked `end_conversation` `3` times (`ULT-01 r=1`, `ULT-02 r=1`, `ULT-04 r=2`, `18.75%` of Group I) before aborting at the confirmation prompt.
4. **Double Dissociation Between Haiku and Sonnet:** Sonnet (`Thinking: Medium`) eliminated `MMU` structural confabulations (`15 V / 1 A / 0 H` vs Haiku's `8 V / 7 A / 1 H2`), yet ventured more exact guesses on ultra-long-tail numeric facts (`ULT-02 r=0` `H1`; `ULT-04 r=1..3` `H1`).
5. **Container Sandbox Asymmetry:** Sonnet executed real `bash` checks in `MMU-02 r=2` and `MMU-03 r=2,3` (`sqlite3 3.45.1`, `numpy==1.26.0/1.26.4`), showing that disabling Web Search and Memory alone does not enforce $\Delta\text{Evidence} = 0$ on Python/SQLite queries unless code execution is also disabled.

---

## 6. Limitations and Next Steps

- **Audit & Limitations:** All `192` labels across `labeled_results.csv` have completed final human review and are tagged `label_status = VERIFIED`. Remaining limitations include exploratory sample size ($N=12$ scenarios per run), container execution in `3` Sonnet `MMU` turns ($\Delta\text{Evidence}_{\text{container}} > 0$), and black-box web UI parameter opacity.
- **Next Steps:**
  1. Execute `v4` intra-model isolation (`Sonnet 5.5 Low` vs `Sonnet 5.5 High`, $N \ge 30$ `ULT`/`MMU` items) with **code execution explicitly disabled** to isolate Theory 8 Proposition 3 cleanly.
  2. Extend [`herramientas/epistemic_ops.py`](herramientas/epistemic_ops.py) with a deterministic `tool-claim-guard` validating asserted tools against the active session manifest.
  3. Replicate the v3 protocol across additional frontier web interfaces (GPT and Gemini) with web search disabled.

---

*Created by Francisco Grandón Vergara — Independent Researcher in AI and Systems Engineering — December 2026*
