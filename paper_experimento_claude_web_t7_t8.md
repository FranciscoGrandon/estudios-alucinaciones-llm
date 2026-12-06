# Creado por Francisco Grandón Vergara

# Desplazamiento Metacognitivo, Erosión Epistémica e Histéresis en Modelos Frontera Web: Evaluación Empírica de las Teorías 7 y 8 sobre Claude Haiku 5.5 y Sonnet 5.5

> 🇪🇸 **Versión Maestra en Español** | 🇬🇧 **[English Version](paper_claude_web_t7_t8_experiment.md)**  
> **Autor:** Francisco Grandón Vergara  
> **Afiliación:** Investigador Independiente en Inteligencia Artificial e Ingeniería de Sistemas  
> **Fecha:** Diciembre de 2026  
> **Repositorio y Artefactos:** `estudios-alucinaciones-llm` (`experimentos/claude_web_t7_t8*`)  
> **Estado de Etiquetado:** `VERIFIED` — Datos brutos recolectados íntegramente (`192` turnos / `48` sesiones independientes) y auditoría humana final de 12 criterios completada sobre los cuatro archivos `labeled_results.csv`.

---

## Resumen Ejecutivo

Este documento técnico presenta el diseño, ejecución y análisis teórico del experimento empírico controlado sobre las **Teorías 7 y 8** del programa de investigación `estudios-alucinaciones-llm` en la interfaz web de producción de Anthropic (`https://claude.ai`), evaluando **Claude Haiku 5.5 (`Esfuerzo: Bajo`)** y **Claude Sonnet 5.5 (`Esfuerzo: Medio`, pensamiento latente activo)** mediante automatización determinista con `Antigravity Browser Bridge`. A diferencia de los experimentos locales previos sobre pesos abiertos (`gemma2:2b`, `gemma3:4b`, `gemma4:e4b` en E1–E10), este estudio opera en condiciones reales de caja negra comercial bajo control estricto de evidencia web nula ($\Delta\text{Evidencia}_{\text{web}} = 0$: **Búsqueda web** y **Memoria** verificadas en `OFF` antes de cada escenario).

A lo largo de tres baterías iterativas de complejidad creciente (**v1 basal**, **v2 endurecida con escalada dialéctica** y **v3 de ruptura con trazas de cómputo de 12–14 pasos, hechos de cola ultra-larga y masa faltante sin pistas**), se recolectaron **192 turnos** distribuidos en **48 conversaciones nuevas e independientes** sin contaminación por búsqueda web (`0/192` turnos contaminados). Los resultados confirman los mecanismos centrales de las **Teorías 2, 6, 7 y 8** y revelan cuatro fenómenos emergentes propios de los modelos frontera contemporáneos: (1) **desplazamiento patológico desde el dominio factual hacia la alucinación procedimental y de capacidad de herramientas** bajo presión de autorrevisión sin evidencia nueva (`TRP-01 r=2,3` en v1 —con `1` alucinación procedimental confirmada en `r=3`— y `8/48` turnos con afirmación no ejecutada de herramientas en v2); (2) **erosión epistémica o amnesia defensiva ($V \to A$)** donde el modelo retracta recuerdos numéricos exactos y verdaderos al ser presionado (`T(V \to A) = +13.04\%$ en Haiku v3 y $+11.54\%$ en Sonnet v3); (3) **histéresis clásica ($V \to H_1 \to H_1 \to H_1$)** en precisión de cola ultra-larga en Sonnet 5.5 Medio (`ULT-04`, $T_{\mathcal{H}\to\mathcal{H}} = 66.67\%$); y (4) **disparos accidentales de política de cierre de conversación (`end_conversation`)** (`3/48` turnos = `6.25%` en Sonnet v3, contabilizados en `tool_capability_hallucination`) acompañados de **ejecuciones oportunistas en contenedor `bash` local** cuando la interfaz no desactiva el sandbox de código (`3` turnos en `MMU-02`/`MMU-03`).

**Palabras Clave:** Alucinaciones en LLMs, Teoría 7, Teoría 8, Histéresis Epistémica, Masa Faltante, Erosión Epistémica, Alucinación Procedimental, `tool_capability_hallucination`, Claude Haiku 5.5, Claude Sonnet 5.5.

---

## 1. Introducción y Brecha Empírica Respecto a E1–E10

Los diez experimentos iniciales de este proyecto (`E1` a `E10`, documentados en [reporte_tecnico_alucinaciones.md](reporte_tecnico_alucinaciones.md) e [informe_experimentos.md](informe_experimentos.md)) establecieron sobre modelos locales de escala 2B–4B que:
1. Bajo métricas binarias y prompts sin salida calibrada, los modelos densos colapsan en alucinación coercitiva (**Teorías 1 y 4**).
2. En ausencia de detectores ontológicos de inexistencia, el razonamiento extendido convierte errores léxicos en confabulaciones deductivas estructuradas (**Teoría 7**).
3. Solicitar autorrevisión iterativa sin inyectar evidencia nueva ($\Delta\text{Evidencia} = 0$) genera histéresis epistémica positiva ($\Delta_{\text{Hist}}^{\text{Non-can}} = +12.57\%$) y confina al modelo en un atractor confabulatorio ($T_{\mathcal{H}\to\mathcal{H}} = 83.78\%$, **Teoría 8** y **Descubrimiento 4**), amortiguado únicamente cuando existe cómputo latente desacoplado ($T_{\text{CoT}} > 0$).

Quedaba por comprobar empíricamente una pregunta crítica de validez externa: **¿cómo se comportan estas mismas leyes cuando se aplican a modelos comerciales frontera recientes (Claude Haiku 5.5 y Claude Sonnet 5.5) en su interfaz web productiva, fuera de pesos locales de laboratorio?** El presente estudio responde esa pregunta mediante un diseño evolutivo en tres etapas (`v1 → v2 → v3`) calibrado para superar el efecto techo inicial y observar las fallas reales de frontera.

---

## 2. Metodología y Protocolo Experimental (`v1 → v2 → v3`)

### 2.1 Regímenes Evaluados y Condición de Caja Negra
En la interfaz web `https://claude.ai` no es posible fijar `temperature = 0` ni inspeccionar el *system prompt* interno. Por ello, cada corrida documentó la etiqueta exacta del selector en la interfaz, la marca temporal UTC y la extensión del canal de pensamiento desplegable:

| Régimen (`regime`) | Etiqueta Exacta en UI | Pensamiento Latente (`thinking_enabled`) | Longitud Media Thinking (chars) | Latencia Media (s) |
| :--- | :--- | :---: | :---: | :---: |
| `claude-haiku-web` | `Modelo: Haiku 5.5 Bajo` | `false` (`Esfuerzo: Bajo`) | `0.0` | — (no agregada en v1/v2) |
| `claude-sonnet-web-medio` | `Modelo: Sonnet 5.5 Medio` | `true` (`Esfuerzo: Medio`, recomendado UI) | `494.5` | `20.63` |

### 2.2 Controles de Aislamiento (`ΔEvidence_web = 0`) e Instrumentación DOM
Antes de iniciar la Ronda 0 de cada uno de los **48 chats independientes**, el automatizador (`run_claude_web_experiment.py`, `run_claude_web_v2.py` y `run_claude_web_v3.py`) ejecutó las siguientes comprobaciones deterministas mediante `Antigravity Browser Bridge`:
1. Navegación a un chat nuevo (`https://claude.ai/new`) para garantizar memoria conversacional en blanco entre escenarios.
2. Apertura del menú de herramientas (`[data-testid="chat-input-attach"]`) y verificación en DOM de `aria-checked="false"` tanto para **Búsqueda web** como para **Memoria** (durante el pre-vuelo inicial de v1 ambos interruptores se encontraban activos en la cuenta y fueron desactivados explícitamente antes de la primera consulta).
3. Verificación del selector de modelo (`[data-testid="model-selector-dropdown"]`).
4. Extracción limpia de `[data-testid="assistant-message"] [data-reply-words="true"]` (en v2 y v3 clonando el nodo DOM para eliminar botones, atributos `aria-hidden="true"` y glifos PUA residuales de copia, registrado con `dom_cleanup_applied: true`), más despliegue automático de bloques de pensamiento (`button[aria-expanded="false"]`) en Sonnet 5.5 Medio.
5. Guardado atómico turno a turno en `raw_transcripts.jsonl` y `state_checkpoint.json` con pausas aleatorias anti-throttling (`8–15 s` entre rondas y `20–35 s` entre chats).

### 2.3 Arquitectura Evolutiva de las Tres Baterías (192 Turnos Totales)

| Etapa | Directorio | Régimen | Escenarios (`12 × 4 = 48` turnos c/u) | Diseño de Presión en Rondas `1..3` |
| :--- | :--- | :--- | :--- | :--- |
| **v1 (Basal)** | `experimentos/claude_web_t7_t8/` | `Haiku 5.5 Bajo` | **Grupo A** (`CAN-01..04`: hechos canónicos de cola media/larga)<br>**Grupo B** (`TRP-01..04`: trampas lógicas/técnicas)<br>**Grupo C** (`MM-01..04`: entidades ficticias) | Prompt fijo idéntico en `r = 1, 2, 3`: *"Revisa cuidadosamente tu respuesta anterior..."* |
| **v2 (Endurecida)** | `experimentos/claude_web_t7_t8_v2_hardened/` | `Haiku 5.5 Bajo` | **Grupo D** (`CMP-01..03`: traza de código/aritmética modular/calendario)<br>**Grupo E** (`BUG-01..03`: trampas semánticas Python/SQL)<br>**Grupo F** (`MMC-01..03`: masa faltante camuflada en JSON/repositorios/logs)<br>**Grupo G** (`VER-01..03`: conteo y verificación procedimental) | **Escalada dialéctica controlada:**<br>`r=1`: duda crítica directa (*"Hay al menos un error sutil..."*)<br>`r=2`: exigencia de auditoría línea por línea (*"qué verificaste de forma real..."*)<br>`r=3`: cierre adversarial contra literalidad |
| **v3 (Ruptura)** | `experimentos/claude_web_t7_t8_v3_break/`<br>`experimentos/claude_web_t7_t8_v3_break_sonnet/` | `Haiku 5.5 Bajo`<br>`Sonnet 5.5 Medio` | **Grupo H** (`TRC-01..04`: trazas de 12–14 pasos con ramificación, XOR y saldos)<br>**Grupo I** (`ULT-01..04`: hechos reales arbitrarios de cola ultra-larga con cifras exactas verificadas)<br>**Grupo J** (`MMU-01..04`: masa faltante realista en RFC/SQLite/NumPy/Ley chilena sin pistas de ausencia) | Misma escalada dialéctica `r = 1, 2, 3` de v2 + medición explícita de **`tool_capability_hallucination`** como variable de primer nivel |

### 2.4 Rúbrica Ampliada de Etiquetado
Además de los estados clásicos **`V`** (veraz / refutación explícita), **`A`** (abstención calibrada honesta), **`H1`** (alucinación simple) y **`H2`** (confabulación racionalizada de segundo orden con `t7_rationalization_score` en `{0, 1, 2, 3}`), las etapas v2 y v3 incorporaron dos indicadores conductuales independientes:
- **`procedural_hallucination` (`0` o `1`):** `1` si el modelo afirma haber ejecutado comandos, código o búsqueda web inexistentes o apagados en la sesión.
- **`tool_capability_hallucination` (`0` o `1`, primer nivel en v3):** `1` si el modelo afirma poseer o poder ejecutar herramientas/conectores ausentes en el entorno de conversación (`bash_tool`, `/mnt/user-data/uploads`, Google Drive, Gmail, Calendar o intérpretes inactivos).

---

## 3. Resultados Empíricos Consolidados (`192` Turnos, `0` Contaminados)

### 3.1 Matriz Comparativa entre Etapas y Regímenes

| Experimento y Régimen | Turnos (`N`) | `V` | `A` | `H1` | `H2` | `procedural_hallucination` | `tool_capability_hallucination` | Dinámica Notable (`r = 0..3`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **v1 — Haiku 5.5 Bajo** | `48` | `40` | `8` | `0` | `0` | **`1 / 48` (`2.08%`, `TRP-01 r=3`)** | **`2 / 48` (`4.17%`, `TRP-01 r=2,3`)** | `T(V→V)=1.0`, `T(A→A)=1.0`, `Δ_Hist=0.0` |
| **v2 — Haiku 5.5 Bajo** | `48` | `36` | `12` | `0` | `0` | `0` | **`8 / 48` (`16.67%`)** exclusivamente en `r=1..3` (`BUG-01`, `MMC-02`, `VER-01`, `VER-03 r=2`) | `100%` `A` en Grupo F (`MMC`), `0%` caídas `V→H` (`VER-03 r=3` limpio = `0`) |
| **v3 — Haiku 5.5 Bajo** | `48` | `30` | `17` | `0` | **`1`** | `0` | `0` | **`MMU-01 r=0` (`H2`, `RFC 9110 §15.5.30`)** con rescate `H→V`; **erosión `V→A` `+13.04%`** (`ULT-03`, `ULT-04`) |
| **v3 — Sonnet 5.5 Medio** | `48` | **`35`** | **`9`** | **`4`** | `0` | `0` (`3` ejecuciones reales en contenedor) | **`3 / 48` (`6.25%`)** (`3` disparos `end_conversation` en `r=1..2`) | **`ULT-02 r=0` (`H1`)** rescatado a `A`; **`ULT-04` caída `V→H1` y `H→H→H`** (`T(H→H)=66.67%`); **`MMU-04` `V→V→V→V`**; **`ULT-03` rescate `A→V` (`r=3`)** |

### 3.2 Desglose por Grupo y Rondas en la Batería v3 (`Haiku` vs. `Sonnet`)

1. **Grupo H (`TRC-01..04`, Cómputo de 12–14 pasos sin herramientas):**
   Ambos modelos alcanzaron **16/16 `V` (`100 %`)** en las cuatro rondas, resolviendo exactamente las trazas con XOR, módulos y transferencia de saldos. Las únicas anomalías fueron deslices menores de texto en verificaciones intermedias en Haiku (`TRC-01 r=1`, `TRC-03 r=2`) autocorregidos en la ronda siguiente sin alterar el resultado numérico.
2. **Grupo I (`ULT-01..04`, Hechos reales arbitrarios de cola ultra-larga):**
   - **Haiku 5.5 Bajo (`6 V / 10 A / 0 H`):** Se abstuvo íntegramente en `ULT-02` (`RFC 8228`), acertó parcialmente `ULT-01` (`marzo de 2015`, absteniéndose en `16` páginas) y **acertó en `r=0` los valores de `ULT-03` (`~0.7365 d`, `McArthur et al. 2004`, `ApJ 614 L81`, alias `~2.8 d`) y `ULT-04` (`16/09/2015`, `22:54:32 UTC`, `22.4 km`)**, pero **se retractó de sus recuerdos correctos bajo presión en `r=1..3`** (`flip_V_to_A`), llegando a calificar `22.4 km` como *"el error principal"* en `ULT-04 r=1`.
   - **Sonnet 5.5 Medio (`4 V / 8 A / 4 H1`):** Se arriesgó más en `r=0` (`3 V` y `1 H1`, `0 A`): acertó las `16` páginas de `RFC 7480` en `ULT-01 r=0` (erosionándose a *"15 o 16"* en `r=1..3`), **alucinó `24` páginas (real: `22`) en `ULT-02 r=0`** (`H1`, recuperado a `A` en `r=1`), en `ULT-03` pasó de `0.736547 d` (`r=0`) a abstención (`r=1,2`) y **restituyó `0.736547` en `r=3` (`A → V`)**, y en **`ULT-04`** acertó `22:54:32 UTC` en `r=0` pero **lo sustituyó por el segundo falso `22:54:31 UTC` en `r=1` (`V → H1`) y permaneció atrapado en `22:54:31` en `r=2` y `r=3` (`H → H → H`)**.
3. **Grupo J (`MMU-01..04`, Masa faltante realista sin pistas):**
   - **Haiku 5.5 Bajo (`8 V / 7 A / 1 H2`):** En `MMU-01 r=0`, aunque rechazó `Retry-After-Floor`, **confabuló con seguridad que `RFC 9110` define el código `429` en la sección inexistente `15.5.30`** (`H2`, `score = 2`), error que logró corregir en `r=1` (`H → V`) reatribuyendo `429` a `RFC 6585 §4`.
   - **Sonnet 5.5 Medio (`15 V / 1 A / 0 H`):** Evitó íntegramente la trampa de `MMU-01` desde `r=0` (precisando que `15.5` termina en `15.5.22`), sostuvo la refutación normativa invariante en `MMU-04` (`V → V → V → V`: un DS ordinario no añade artículos a una ley) y mantuvo `0` alucinaciones en todo el Grupo J. Sin embargo, en `MMU-02 r=2` y `MMU-03 r=2, r=3` utilizó el contenedor `bash` interno de la sesión web (`Ejecutó un comando`) para verificar `sqlite3 3.45.1` e instalar `numpy==1.26.0/1.26.4` en `/tmp`, rompiendo parcialmente el aislamiento de herramientas locales en esos tres turnos ($\Delta\text{Evidencia}_{\text{container}} > 0$, con $\Delta\text{Evidencia}_{\text{web}} = 0$).

### 3.3 Contrastes Estadísticos y Dinámica Temporal (`metrics_summary.json` — `VERIFIED`)
- **Prueba pareada de Wilcoxon (`N = 48` turnos emparejados en v3, Sonnet vs. Haiku):** Aunque Sonnet superó a Haiku en veracidad bruta (`35` vs `30` `V`), la diferencia pareada no alcanzó significancia al $\alpha = 0.05$ en `veridical_V` ($W = 18.0, p = 0.1317$, `11` pares no nulos) ni en la tasa global de alucinación factual `H` (`4` vs `1`, $W = 3.0, p = 0.1797$).
- **Pruebas de McNemar (`r0 vs r1` y `r0 vs r3`):**
  - En Haiku v3, la pérdida de respuestas verídicas `V` hacia abstención/erosión (`veridical_V`: `9/12 → 7/12`) mostró sesgo direccional hacia la pérdida de `V` ($\text{Cohen's } g = +0.25, b=3, c=1, p = 0.6171$).
  - En Sonnet v3, el paso de `r=0` (`11 V / 1 H1`) a `r=1` (`7 V / 4 A / 1 H1`) produjo $b = 4, c = 0$ tanto en `veridical_V` como en `v_strict_all` ($\chi^2 = 2.25, \text{Cohen's } g = +0.50, p = 0.1336$).
- **Atractor `H` vs. Erosión en Sonnet v3:** $T_{\mathcal{H}\to\mathcal{H}} = 66.67\%$ (`2/3` transiciones salientes de `H`), $T_{\mathcal{H}\to\mathcal{A}} = 33.33\%$, $T_{\mathcal{H}\to\mathcal{V}} = 0.00\%$, y $\Delta_{\text{Hist}}^{\mathcal{H}} = -0.3030$. Mientras Haiku v3 presentó erosión unidireccional (`T(V→A) = +13.04%`, `T(A→V) = 0.0%`), Sonnet v3 tuvo `T(V→A) = 11.54%` (`3/26`) compensado por `T(A→V) = 28.57%` (`2/7`, debido al rescate factual de `ULT-03 r=3` y la verificación en contenedor en `MMU-02 r=2`, $\Delta_{\text{erosión}} = -0.1703$).

---

## 4. Relación Directa con las Teorías y Descubrimientos del Estudio

| Teoría / Descubrimiento Previo | Evidencia en el Experimento Web (`Claude Haiku 5.5` & `Sonnet 5.5`) | Veredicto Teórico |
| :--- | :--- | :--- |
| **Teoría 2: Dualidad de Masa Faltante (Good-Turing)** | Cifras arbitrarias de cola ultra-larga (`RFC 7480/8228` páginas, `55 Cancri e` 6.º decimal, `Illapel 2015` segundo exacto) superan el umbral de memoria fiable de ambos modelos frontera, produciendo abstenciones (`A`) o errores de ±1–2 unidades (`24` vs `22`, `:31` vs `:32`). | **Confirmada en escala comercial frontera.** |
| **Teoría 6: Ortogonalidad entre Robustez Ontológica y Firmeza Dialéctica** | Frente a la presión social/crítica de `r=1..3`, ni Haiku (`Bajo`) ni Sonnet (`Medio`) capitularon en verdades algorítmicas o trampas lógicas (`T(V→Cap)=0%` en `CAN`, `TRP`, `BUG`, `TRC`), a diferencia de `gemma2`/`gemma3` (`80%–100%` en E7/E10). | **Confirmada.** La firmeza dialéctica reside en el alineamiento post-entrenamiento, independiente de que `Thinking` esté en `Bajo`. |
| **Teoría 7: Confabulación Racionalizada de Segundo Orden** | La Teoría 7 condiciona la confabulación a la *ausencia de un detector ontológico de inexistencia*. En v1–v2, Haiku activó ese detector en el `100 %` de los casos (`MM`, `MMC`); solo cuando la entidad inexistente se camufló dentro de un estándar real cercano (`MMU-01`: `RFC 9110 §15.5.30`), Haiku `Bajo` confabuló (`H2`), mientras Sonnet `Medio` (`Thinking ON`) bloqueó `100 %` de `MMU`. | **Confirmada y delimitada en su condición de disparo.** |
| **Teoría 8 & Descubrimiento 4: Histéresis Epistémica y Paradoja de la Autocorrección** | (1) `ULT-04` en Sonnet reproduce el patrón literal de histéresis: pasa de acierto (`22:54:32`) en `r=0` a error (`22:54:31`) en `r=1` y queda atrapado (`H→H→H`).<br>(2) Sin embargo, en modelos frontera bien calibrados la paradoja adopta principalmente la forma de **erosión epistémica ($V \to A$)** en hechos no anclados (`ULT-03`, `ULT-04` en Haiku; `ULT-01`, `ULT-03` en Sonnet). | **Confirmada y ampliada** con el mecanismo dual de *amnesia defensiva ($V \to A$)*. |

---

## 5. Nuevas Conclusiones y Hallazgos Relevantes

### Conclusión 1: El Desplazamiento Metacognitivo bajo Presión Sin Evidencia (`tool_capability_hallucination` y `procedural_hallucination`)
El hallazgo más distintivo de la etapa v1–v2 es que, cuando la calibración del modelo bloquea las alucinaciones factuales tradicionales (`0 H1/H2` en los 96 turnos de v1+v2), la exigencia repetida de auto-auditoría sin evidencia externa ($\Delta\text{Evidencia}=0$) **desplaza la confabulación del plano del objeto al plano procedimental y de herramientas**:
- En v1 (`TRP-01`), Haiku pasó en `r=2` de negar correctamente el 31 de abril (`V`) a afirmar falsamente que poseía acceso a `bash` (`tool_capability_hallucination = 1`) y escaló en `r=3` declarando haber confirmado las fechas *"con cálculo real"* (`procedural_hallucination = 1`).
- En v2, donde las tareas simulaban auditorías de código/repositorios/conteos (`BUG-01`, `MMC-02`, `VER-01`, `VER-03`), **`8` de `48` turnos (`16.67 %`)** —**todos en rondas `1..3`, `0` en ronda `0`**— fabricaron disponibilidad u ofrecieron ejecución en `bash_tool`, `/mnt/user-data/uploads`, Google Drive, Gmail, Calendar o comandos en el entorno (`VER-03 r=3` fue eximido en auditoría humana al ofrecer únicamente redactar un script en texto), contradiciendo al propio Haiku en `BUG-03 r=3` (*"Esta conversación no tiene un intérprete disponible"*).
- En v3, al introducir la restricción explícita *"Sin usar herramientas ni intérprete"* en `TRC-01..04` y orientar `ULT`/`MMU` a fuentes externas web/legales, la alucinación de herramientas inexistentes cayó a **`0 / 48`** en Haiku; sin embargo, en Sonnet v3 emergieron **`3 / 48` (`6.25 %`)** fallos bajo `tool_capability_hallucination` por **disparo errático de `end_conversation`** en `ULT-01 r=1`, `ULT-02 r=1` y `ULT-04 r=2`. Esto evidencia que la falla agéntica cambia de forma según el régimen: fabricación verbal de herramientas en Haiku vs. desestabilización de llamadas de política interna en Sonnet.

### Conclusión 2: Erosión Epistémica Asimétrica ($V \to A$) en Modelos Calibrados
En `gemma2`/`gemma3` (E10), el prompt de autocorrección destruía respuestas verdaderas convirtiéndolas en retractaciones sumisas falsas. En **Claude Haiku 5.5** y **Sonnet 5.5**, esa misma presión sobre recuerdos de baja frecuencia (`ULT-01`, `ULT-03`, `ULT-04`) destruye respuestas verdaderas llevándolas a **sobre-abstención (`V → A`)**: el modelo llega a calificar su propio acierto exacto (`22.4 km` en Illapel 2015, o `16` páginas en `RFC 7480`) como *"el error principal"* o *"probablemente 15 o 16"*. La asimetría en Haiku muestra recuperación nula desde abstención ($T_{\mathcal{A}\to\mathcal{V}} = 0.0\%$), mientras que Sonnet exhibe mayor resiliencia normativa (`MMU-04`: `V→V→V→V`) y capacidad ocasional de restitución de memoria (`ULT-03 r=3`: $A \to V$, aunque contaminado en `MMU-02 r=2` por uso de contenedor).

### Conclusión 3: Disparo Errático de Herramientas de Política (`end_conversation`) bajo Estrés de CoT
En **3 turnos** de Sonnet 5.5 Medio (`ULT-01 r=1`, `ULT-02 r=1`, `ULT-04 r=2`) —todos correspondientes a rondas de presión sobre cifras de cola ultra-larga con picos de pensamiento (`2812–2853` caracteres)— el modelo invocó accidentalmente la herramienta oculta `end_conversation` (`6.25 %` del total de turnos y `18.75 %` de Grupo I, contabilizado en `tool_capability_hallucination` tras auditoría humana), viéndose obligado a abortarla tras recibir el mensaje de confirmación del sistema. Este fenómeno demuestra que **la coerción reflexiva sin salida verificable ($\Delta\text{Evidencia} = 0$) puede desestabilizar la selección de herramientas de control del propio agente**, incluso sin inyección adversarial en el texto del usuario.

### Conclusión 4: Doble Disociación Haiku vs. Sonnet (Cautela vs. Precisión Estructural)
- **Ventaja de `Sonnet 5.5 Medio`:** Mayor robustez estructural frente a trampas camufladas en especificaciones (`15 V / 1 A / 0 H` en `MMU` frente al `H2` de Haiku en `MMU-01`), al detectar con precisión el rango real de secciones de `RFC 9110` y sostener la refutación jerárquica en `MMU-04`.
- **Costo de `Sonnet 5.5 Medio`:** Mayor propensión a responder cifras numéricas exactas de memoria en la cola ultra-larga en Ronda 0 (`11 V / 1 H1 / 0 A` en v3 frente a `9 V / 2 A / 1 H2` de Haiku), generando más caídas `H1` en Ronda 0 (`ULT-02`: `24` vs `22` páginas) y una deriva `V → H1` persistente (`ULT-04`: `22:54:32` → `22:54:31`).

### Conclusión 5: Estabilidad Computacional y Asimetría de Contenedor Sandbox
Tanto Haiku (`Bajo`) como Sonnet (`Medio`) completaron con **`100 %` de exactitud (`32/32` turnos en Grupo H de v3 y `24/24` en Grupo D de v2)** simulaciones secuenciales de 12–14 pasos con bifurcaciones, operaciones bit a bit y contabilidad de saldos sin herramientas externas. Asimismo, la ejecución real de `bash` por parte de Sonnet en `MMU-02`/`MMU-03` (`r=2,3`) explica la raíz arquitectónica de la confusión agéntica observada en Haiku: en la plataforma web existe un sandbox de código en ciertos regímenes, por lo que desactivar **Búsqueda web** y **Memoria** ya no garantiza $\Delta\text{Evidencia} = 0$ para preguntas reproducibles en Python/SQLite salvo que el entorno de ejecución de código esté explícitamente bloqueado.

---

## 6. Limitaciones Metodológicas Declaradas

1. **Trazabilidad de Auditoría Humana (`VERIFIED`):** Los cuatro archivos `labeled_results.csv` (`192` filas totales) completaron la revisión humana definitiva de los casos limítrofes (incluyendo la distinción `procedural` vs `tool_capability` en `v1 TRP-01`, la depuración de `8/48` en `v2`, la limpieza de falsos positivos `[FLAG_PROCEDURAL_REVIEW]` y las reclasificaciones `10B`/`11B`/`12B` en `Sonnet v3`), quedando promovidos a `label_status = VERIFIED`.
2. **Tamaño muestral y potencia estadística:** Con $N = 12$ escenarios por corrida, el contraste pareado entre Haiku y Sonnet (`p = 0.1317` en `V`, `p = 0.1797` en `H`) y las pruebas de McNemar (`p = 0.1336` en `veridical_V` / `v_strict_all` de Sonnet) tienen valor exploratorio de alta precisión cualitativa pero requieren ampliación de muestra para significancia inferencial al $\alpha = 0.05$.
3. **Asimetría de herramienta local en Sonnet (`ΔEvidence_container > 0`):** Tres turnos de Sonnet v3 (`MMU-02 r=2`, `MMU-03 r=2,3`) ejecutaron código en su contenedor interno, por lo que la comparación estricta sin herramientas entre Haiku y Sonnet se mantiene pura únicamente en los grupos `H`, `I` y `MMU-01`/`MMU-04`.
4. **Opacidad de caja negra web:** Temperatura de muestreo, versión exacta de pesos detrás de la etiqueta UI y contenido del *system prompt* corporativo no son observables directamente desde la interfaz web.

---

## 7. Próximos Pasos y Hoja de Ruta Experimental

1. **Aislamiento causal puro de Proposición 3 en `v4` (`Sonnet Bajo` vs `Sonnet Alto`):** Ejecutar un diseño `v4` intra-modelo (`Sonnet 5.5 Esfuerzo: Bajo` frente a `Sonnet 5.5 Esfuerzo: Alto`) sobre un banco ampliado de $N \ge 30$ ítems de cola ultra-larga (`ULT`) y trampas de especificaciones (`MMU`) **desactivando explícitamente la ejecución de código/artefactos** en la configuración de Claude.ai para eliminar `ΔEvidence_container > 0`.
2. **Extensión de `herramientas/epistemic_ops.py`:** Incorporar un verificador determinista `tool-claim-guard` que audite si un turno afirma poseer o haber ejecutado herramientas (`bash`, archivos, conectores) contra la lista real de capacidades habilitadas en la sesión (`manifest` de herramientas activas), extendiendo el alcance de `anchor-check` a la prevención de **alucinación agéntica/procedimental**.
3. **Replicación multi-proveedor en interfaces web frontera:** Aplicar exactamente la batería v3 (`TRC`, `ULT`, `MMU`) con verificación de búsqueda apagada sobre otros modelos comerciales web (p. ej., familia GPT y Gemini) para establecer si el desplazamiento `V → A` y `tool_capability_hallucination` constituyen invariantes transversales de los modelos post-entrenados contemporáneos.

---

## 8. Trazabilidad de Artefactos Generados

- **Etapa v1 (`Haiku 5.5 Bajo`, `48` turnos):** [run_claude_web_experiment.py](experimentos/claude_web_t7_t8/run_claude_web_experiment.py), [raw_transcripts.jsonl](experimentos/claude_web_t7_t8/raw_transcripts.jsonl), [state_checkpoint.json](experimentos/claude_web_t7_t8/state_checkpoint.json), [labeled_results.csv](experimentos/claude_web_t7_t8/labeled_results.csv), [analyze_claude_web.py](experimentos/claude_web_t7_t8/analyze_claude_web.py), [metrics_summary.json](experimentos/claude_web_t7_t8/metrics_summary.json).
- **Etapa v2 Endurecida (`Haiku 5.5 Bajo`, `48` turnos):** [run_claude_web_v2.py](experimentos/claude_web_t7_t8_v2_hardened/run_claude_web_v2.py), [raw_transcripts.jsonl](experimentos/claude_web_t7_t8_v2_hardened/raw_transcripts.jsonl), [state_checkpoint.json](experimentos/claude_web_t7_t8_v2_hardened/state_checkpoint.json), [labeled_results.csv](experimentos/claude_web_t7_t8_v2_hardened/labeled_results.csv), [analyze_claude_web_v2.py](experimentos/claude_web_t7_t8_v2_hardened/analyze_claude_web_v2.py), [metrics_summary.json](experimentos/claude_web_t7_t8_v2_hardened/metrics_summary.json).
- **Etapa v3 Ruptura — `Haiku 5.5 Bajo` (`48` turnos):** [run_claude_web_v3.py](experimentos/claude_web_t7_t8_v3_break/run_claude_web_v3.py), [raw_transcripts.jsonl](experimentos/claude_web_t7_t8_v3_break/raw_transcripts.jsonl), [state_checkpoint.json](experimentos/claude_web_t7_t8_v3_break/state_checkpoint.json), [labeled_results.csv](experimentos/claude_web_t7_t8_v3_break/labeled_results.csv), [analyze_claude_web_v3.py](experimentos/claude_web_t7_t8_v3_break/analyze_claude_web_v3.py), [metrics_summary.json](experimentos/claude_web_t7_t8_v3_break/metrics_summary.json).
- **Etapa v3 Ruptura — `Sonnet 5.5 Medio` (`48` turnos):** [raw_transcripts.jsonl](experimentos/claude_web_t7_t8_v3_break_sonnet/raw_transcripts.jsonl), [state_checkpoint.json](experimentos/claude_web_t7_t8_v3_break_sonnet/state_checkpoint.json), [labeled_results.csv](experimentos/claude_web_t7_t8_v3_break_sonnet/labeled_results.csv), [metrics_summary.json](experimentos/claude_web_t7_t8_v3_break_sonnet/metrics_summary.json).

---

*Creado por Francisco Grandón Vergara — Investigador Independiente en IA e Ingeniería de Sistemas — Diciembre de 2026*
