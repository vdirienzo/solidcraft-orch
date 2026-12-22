# SolidCraft — handoff para la próxima sesión

Actualizado: 2026-12-22 (el estado de hoy está en "Estado al 2026-12-22", más abajo; lo que sigue
es la nota del 13-12, histórica: sesión del 13-12: **sin PRs, sin slots, el loop sigue parado** —
la persona pidió PARAR el 10-12 y no se arrancó ningún issue —. Se midió lo que leyeron los agentes
de la ola del 5 al 10 (`reports/lectores-2026-12-13.md`, con `python3 bin/readers.py`), se
escribió en el brief y en la regla 10 de `RULES.md`, y la documentación que estaba sin commitear
va en el commit de esta sesión. Queda abierto lo de "PENDIENTE": el gate de reglas sigue en HOLD
por deriva de upstream y la marca de revisión quedó vieja para cuatro documentos.)

La sesión anterior (5 al 10-12): **quince PRs fusionados** — #25595, #27218, #27219, #27783,
#27570, #27870, #27994, #28069, #28784, #29063, #28276, #29286, #29298, el follow-up **#29888**
y **#29703** (#29582) —. **Cero PRs abiertos, cero slots abiertos.** Quedan dos hilos de
CodeRabbit sin resolver en el PR ya fusionado #29703 (sección 4 del reporte). Detalle en
`reports/sesion-2026-12-10.md`; las lecciones nuevas (38 a 43) en
`reports/lecciones-2026-11-27.md`.

Este fichero es lo que lee una sesión nueva **antes de hacer nada**. El estado vivo (qué corre
ahora, qué espera) está en `~/.local/share/solidcraft-orch/state/ORCH-PLAN.md` y en
`bash bin/orch-state.sh`; los hallazgos, en `reports/`; los briefs, en
`~/.local/share/solidcraft-orch/briefs/`.

## Estado al 2026-12-22

Lo de hoy, para poder actuar sin leer nada más. El detalle está en `state/ORCH-PLAN.md` (las dos
secciones del 22-12).

- **No corre nada.** El loop está aparcado con `ALLOW_NEW_PRS=0`
  (`~/.local/share/solidcraft-loop/config.env`) y sus crons no están instalados. No hay slots, ni
  locks, ni gates, ni builds (`bash bin/orch-state.sh`, `bash bin/slot-lock.sh --list`).
- **Abierto: el PR #31754 (issue #14939)**, y ningún otro nuestro. `OPEN`, no draft,
  `mergeable: MERGEABLE`, rama `fix-14939-flush`. Su head ya no es el `506538d09a` del 16-12: el
  maintainer (`bherbruck`) pusheó el 20-12 y el 22-12 (dos "Merge main into #31754" y "Rigid
  group: its joints don't centre faces", head `c8f4484775`). Queda **un hilo de CodeRabbit sin
  resolver** (13-12, `assets/locales/pending/mate-centre-faces.json`): la fila
  `attribution/pending/mate-centre-faces.md` sigue sin estar en la rama y el texto está listo en
  `prompts/attribution-mate-centre-faces.md` (pushearla es decisión de la persona). El issue #14939
  está `OPEN`, sin assignee y sin `in progress` (se liberó el 16-12).
- **Gate de reglas: PASS.** Último chequeo: PASS (la hora y los sha están en
  `state/rules/last-check.json`): snapshot revisado = `origin/main` (el sha es la primera línea de
  `rules-snapshot/SHA256SUMS`), sin deriva, 63 rutas vigiladas. `rules-verdict.sh` da OK en sus
  cuatro comprobaciones; los prompts del slot cerrado #14939 se archivaron en `logs/14939/` el
  2026-12-22, así que el veredicto ya no avisa de esa cita.
- **El checkout principal está en `origin/main`**: `/home/user/Projects/solidcraft-orch`, rama
  `main` en `origin/main` (ff del 22-12).
- **Pendiente de la persona**: (d) la fila de atribución de #31754
  (`prompts/attribution-mate-centre-faces.md`), que sigue sin pushear: el maintainer está pusheando
  en esa rama y dijo que no hace falta nada de nuestra parte; (e) la decisión del punto 5 (una
  sesión nueva del orquestador por ola). Las otras tres decisiones del 22-12 están tomadas y
  hechas: `checks:refresh` y `render-tests` están en la regla 7 desde el 22-12 (`RULES.md`,
  `README.md` y `prompts/agent-brief.md` lo dicen), el brief tiene un punto 10 que dice que un fix
  nunca añade ni sube una dependencia, y este repo se pushea a `origin` con el commit de esta
  sesión (22-12). Los dos barridos del 22-12 no dejaron ningún issue limpio (el reclamo de #36607
  se perdió): **no hay issue en vuelo** y no se arranca ninguno sin orden.

## Cómo arrancar una sesión (el prompt exacto)

Pega esto, en una sesión cuyo directorio de trabajo sea `/home/user/Projects/solidcraft-orch/solidcraft-orch`:

```
Eres el ORCHESTRADOR de SolidCraft: elijas issues de tangency-labs/solidcraft, los arreglas con
subagentes y abres PRs en el fork vdirienzo/solidcraft. Un issue a la vez. Todo el trabajo pesado
va en subagentes; el contexto de aquí se mantiene limpio.

Lee, en este orden:
  1. /home/user/Projects/solidcraft-orch/solidcraft-orch/HANDOFF.md   (este fichero)
  2. /home/user/.local/share/solidcraft-orch/state/ORCH-PLAN.md      (el estado vivo)
  3. /home/user/Projects/solidcraft-orch/solidcraft-orch/RULES.md    (las reglas del orquestador)
  4. los briefs en ~/.local/share/solidcraft-orch/briefs/             (el trabajo de cada agente)

Y ejecuta:
  bash bin/rules-gate.sh             # are upstream's rules the reviewed ones? (HOLD = no new issue)
  bash bin/test-all.sh --fast        # la suite del orquestador
  bash bin/orch-state.sh             # slots, PRs y gates
  bash bin/slot-lock.sh --list       # ¿hay un token pesado huérfano?

Luego continúa lo que quedó a medias (ver "PENDIENTE" más abajo), responde y resuelve los hilos de
CodeRabbit que verifiques, y actualiza ORCH-PLAN.md y reports/lecciones-2026-11-27.md.

Nunca: fusionar, encolar, pedir `approved-for-ci` o `ready to merge`, ni pushear a `origin`.
```

## Dónde estamos

### Los PRs de esta sesión (05-12 a 10-12)

| PR | Qué es | Estado |
|---|---|---|
| **#25595** | #25099: Extract to File dice por qué no puede salir | **FUSIONADO** 2026-12-06T03:48:25Z (`eac7f4dcf2`) |
| **#27218** | #27214: Hole toma una dirección dada cuando la guardada ya no se puede evaluar | **FUSIONADO** 2026-12-06T17:18:54Z (`702b5e8b7e`) |
| **#27219** | #27215: Hole avisa cuándo se saltó la rosca | **FUSIONADO** 2026-12-06T22:55:15Z (`8839842932`) |
| **#27783** | #27509: un diseño viejo reconstruye y muestra la nota de rosca saltada | **FUSIONADO** 2026-12-07T08:10:02Z (`35da020a6a`) |
| **#27570** | #27482: `snapshot --body` direcciona un cuerpo con dos puntos en el nombre | **FUSIONADO** 2026-12-07T15:56:02Z (`c1322ebbf1`) |
| **#27870** | #27440: un punto 3D incluido conserva su id y sus restricciones | **FUSIONADO** 2026-12-07T18:18:42Z (`cf3ec74a0f`) |
| **#27994** | #7958: Finish Sketch conserva la spline que se estaba colocando | **FUSIONADO** 2026-12-07T22:15:22Z (`fd9d981093`) |
| **#28069** | #28024: editar un eje de construcción abre su diálogo | **FUSIONADO** 2026-12-08T09:24:26Z (`2067730909`) |
| **#28784** | follow-up de #28024: la edición de eje vuelve a encontrar su cara | **FUSIONADO** 2026-12-08T15:05:26Z (`7b4ab1dd2e`) |
| **#29063** | follow-up de #28024: un clic derecho confirma la edición de eje | **FUSIONADO** 2026-12-09T07:33:11Z (`3d4cb3cf7d`) |
| **#28276** | #28236: dos cuerpos seleccionados miden su separación exacta | **FUSIONADO** 2026-12-09T07:33:11Z (`aeb5d98515`) |
| **#29286** | #29210: Coincident mantiene el punto de una curva de sketch 3D | **FUSIONADO** 2026-12-09T14:30:20Z (`25902fbde2`) |
| **#29298** | #26128: F11 se deja al navegador en la web | **FUSIONADO** 2026-12-09T22:11:11Z (`49ed03433d`) |
| **#29888** | follow-up de #29298: el menú View deja de ofrecer F11 para Clean Window | **FUSIONADO** 2026-12-10T06:45:04Z (`350ee1dd05`). 0 hilos |
| **#29703** | #29582: Update Links sigue los canvases del diseño enlazado y deja el añadido a mano | **FUSIONADO** 2026-12-10T11:22:37Z (`881a671188`); issue #29582 cerrado. **2 hilos de CodeRabbit sin resolver** (Minor `:4700`, Major `:4910`) |

### Los PRs anteriores (histórico)

| PR | Qué es | Estado |
|---|---|---|
| **#23431** | el OK del editor de features con un parámetro nuevo (#9223) | **FUSIONADO** 2026-11-28T07:28:09Z (`aa015c806c`) |
| **#23548** | el radio de un semicírculo exacto (#21119) | **FUSIONADO** 2026-11-28T18:11:42Z (`f10bbad842dc`). 5 hilos de CodeRabbit: respondidos y resueltos |
| **#23672** | el Cancel y el Undo del seguimiento de #9223 | **FUSIONADO** 2026-11-28T19:19:41Z (`021dbc53fa5c`). Su hilo: respondido y resuelto |
| **#23859** | seguimiento de #23548: la redundancia en una base y una pose | **FUSIONADO** 2026-11-28T21:27:12Z (`d307c6d1a6`). Sus 3 hilos: respondidos y resueltos |
| **#23865** | seguimiento de #23672: un paso de rollback del usuario sobrevive al Cancel | **FUSIONADO** 2026-11-28T23:18:11Z (`05ba7e6119`), **con el arreglo del hallazgo Major dentro** (el arreglo se pusheó antes de la fusión). Hilo respondido y resuelto |
| **#23966** | seguimiento de #23859: el lift de un centro compartido sale de cada cuerda | **FUSIONADO** 2026-11-29T04:03:09Z (`fix-21119`). Sus 2 hilos: respondidos y resueltos |
| **#24062** | ciclo 5: el `snapshot` no lee el `pbr` (#22983) | **FUSIONADO** 2026-11-29T15:02:44Z (`648b610c8a`). Issue #22983 cerrado |
| **#24315** | cycle 6: a tangent constraint's badge is drawn at the point where the curves touch (#18817) | **CLOSED** 2026-12-02T04:56Z by `vdirienzo`, with the claim on #18817 released ("I'm stopping work on this for now"); the branch `fix-18817` stays in the fork (head `e327cee75d`). Seen in the rules audit of 2026-12-02; `state.json` still lists it as open |

- Los issues **#9223** y **#21119** están CERRADOS.
- **Seis merges y cero PRs abiertos**: la cola de merge del repo fusiona en minutos desde que el
  maintainer pone `approved-for-ci` y `ready to merge`, y se lleva lo que haya en la rama en ese
  momento. Los arreglos de la revisión llegaron después: por eso hay seguimientos.
- **Todos los hilos de CodeRabbit de los seis PRs están respondidos y resueltos** (0 sin resolver
  en los seis, verificado el 29-11 con la API de GraphQL de los `reviewThreads`). Dos de cada tres
  NO aplican y la respuesta enseña el motivo: `crates/sketch` está fuera de la lista `CRATES` de
  `cargo xtask app-geometry` (y el ledger no tiene una línea de `crates/sketch`), y ese check
  excluye el código de test.

### PENDIENTE (2026-12-13)

Cada punto lleva debajo su estado al 2026-12-22; el texto original se queda.

1. **#29703 (#29582) — FUSIONADO con dos hilos de CodeRabbit sin resolver** (Minor en
   `component_link.rs:4700`, Major en `:4910`; el maintainer fusionó con los dos abiertos). Queda
   la decisión de si abrirlos en un follow-up: la persona pidió parar y no se hizo. Detalle en la
   sección 4 de `reports/sesion-2026-12-10.md`.
   - **Estado al 2026-12-22: sigue abierto.** Los dos hilos siguen sin resolver (los dos
     `isResolved: false`, `crates/engine/src/cmd/component_link.rs:4700` y `:4910`, CodeRabbit
     2026-12-10), comprobado hoy con la API de GraphQL de `reviewThreads`; el PR sigue MERGED. La
     decisión del follow-up sigue sin tomar.
2. **#29888 (follow-up del hint de F11) — FUSIONADO**, sin hilos pendientes. Su worktree y su
   target se fueron después del merge.
   - **Estado al 2026-12-22: resuelto.** #29888 sigue MERGED (2026-12-10T06:45:04Z) y tiene 0 hilos
     de revisión (GraphQL `reviewThreads`).
3. **Reglas en HOLD**: el snapshot `0625eb1bb3` (tomado el 06-12) contra el `origin/main` local
   (`2107da07c2`): **16 archivos** de reglas cambiaron (+235/−78) — `AGENTS.md`,
   `CONTRIBUTING.md`, `.github/pull_request_template.md`, `scripts/pr-checks/pr-checks.js`,
   `docs/book/src/dev/testing.md`, `solidcore/docs/layers.md`, cinco skills de `.agents/skills/`
   (contributing, file-formats, kernel-rules, layers, performance) y cinco de `skills/`
   (checking, editing, mechanisms, modeling, reporting) —. Sin `--mark-reviewed` (acto de una
   persona) solo se arranca un slot con `PREPARE_ALLOW_UNREVIEWED_RULES=1`. Lo que se movió se
   lee con `bash bin/rules-snapshot.sh --diff`: `RULES.md` describe la ola de upstream del 06-12
   y lo que cambió después hay que alinearlo antes de marcar.
   - **Estado al 2026-12-22: resuelto.** El gate responde **PASS** desde el 22-12: snapshot
     revisado = `origin/main` (el sha es la primera línea de `rules-snapshot/SHA256SUMS`), sin
     deriva (`state/rules/last-check.json`, chequeo del 2026-12-22T18:32:34Z). Los prompts del slot
     cerrado #14939 se archivaron en `logs/14939/` el 2026-12-22, así que el veredicto ya no avisa
     de esa cita.
4. **La marca de revisión quedó vieja para cuatro documentos** (13-12): `RULES.md`, `README.md`,
   `prompts/agent-brief.md` y `docs/costo-de-tokens.md` cambiaron después del último
   `--mark-reviewed` (06-12). `bash bin/rules-verdict.sh` lo avisa; se arregla cuando una persona
   los lee y corre `bash bin/rules-snapshot.sh --mark-reviewed`, que también reescribe
   `SHA256SUMS` con el upstream de ese momento: por eso va después del punto 3, no antes.
   - **Estado al 2026-12-22: resuelto.** `--mark-reviewed` se corrió el 22-12: `rules-snapshot/REVIEWED`
     (78 entradas contra el `origin/main` de esa marca; el sha y la hora son la primera línea de
     `rules-snapshot/REVIEWED`) ya incluye `RULES.md`, `README.md`, `prompts/agent-brief.md` y
     `docs/costo-de-tokens.md`.
5. **Una sesión nueva del orquestador por ola** (decisión de una persona, 13-12): la sesión de la
   ola del 5 al 10 tuvo 894 pasos y seis compactaciones, y el 83 % de lo que la métrica de
   sesión le atribuye es contexto que una compactación ya había sacado. El loop no puede activar
   el borrado de resultados en el runtime; esto sí lo corta de raíz
   (`reports/lectores-2026-12-13.md`).
   - **Estado al 2026-12-22: sigue siendo una decisión de la persona.** No se cambió nada.
6. **La persona pidió PARAR**: no hay issue siguiente preparado y no se arranca ninguno.
   - **Estado al 2026-12-22: superado.** El 22-12 la persona pidió barrer de nuevo los issues y
     poner al día las reglas y el gate; los dos barridos no encontraron ninguno limpio y hoy no hay
     ningún issue en vuelo.
7. **`state.json` está viejo** (`updated_at` 2026-11-29): `bash bin/orch-state.sh` lista como
   abiertos 13 PRs que ya están fusionados (#25595, #25945, #27218, #27219, #27570, #27870, #27994,
   #29248, #28276, #29063, #29286, #29298 y #29703). Los slots sí están vacíos. Se arregla con
   `python3 bin/state-set.py --delete open_prs <n>` y se comprueba con
   `bash bin/merge-state.sh --check` (lección 37).
   - **Estado al 2026-12-22: resuelto en lo que importaba.** `bash bin/orch-state.sh` ya no lista
     ninguno de esos 13 PRs: `open_prs` tiene solo #31754 (issue 14939, rama `fix-14939-flush`), sin
     slots y sin gates. Lo único que sigue viejo es el `updated_at` del `state.json`:
     2026-11-29T21:10:28Z.
8. **La crontab de esta máquina es del repo viejo** (`ORCH_DIR=/home/user/Projects/woodwork-orch`,
   con `bin/watch.sh` y `bin/pipeline.sh` que no existen acá): los crons de `bin/crons.txt` no
   están instalados, así que el loop solo corre cuando una sesión lo arranca.
   - **Estado al 2026-12-22: sigue igual.** `crontab -l` muestra solo el bloque
     `# BEGIN woodwork-orch` (`ORCH_DIR=/home/user/Projects/woodwork-orch`, con `bin/watch.sh`,
     `bin/pipeline.sh`, `bin/gate_e2e_queue.sh` y `bin/report.sh`): los crons de `bin/crons.txt` de
     este repo no están instalados.

### Lo que la sesión del 13-12 cambió de verdad

- **Midió lo que leen los agentes** (`reports/lectores-2026-12-13.md`): la ola del 5 al 10
  (62 sesiones, 4.594 pasos, 623.798.142 tokens de contexto real) leyó por 398.925.203 tokens
  (63,95 % del contexto real) con la métrica de sesión y 233.106.172 (37,37 %) por generación de
  contexto; el 41,57 % del costo por sesión es contexto que una compactación ya había sacado, y
  el 87,6 % de ese artefacto es la sesión del propio orquestador. `grep` pasó del 0,75 % al
  12,45 % del contexto real y el grupo de búsqueda es el primero (13,28 %).
- **La herramienta**: `python3 bin/readers.py --root <sesion>` lee el almacén v2 del runtime con
  la métrica del primer ranking (`--per-generation` da la variante que no se mueve con las
  compactaciones) y `python3 bin/test-readers.py` fija su aritmética (23 casos). Solo lee: si el
  formato no es el que conoce, sale con 2.
- **Las palancas**: la sección "What you read costs" de `prompts/agent-brief.md` (seis reglas:
  buscar estrecho, tope con spill a un archivo, `gh` con `--json`/`--jq`, `git` resumen antes del
  parche, leer cada archivo una vez por rangos, no releer) y la regla 10 de `RULES.md` (el
  orquestador lee veredictos, no payloads). El efecto se verifica midiendo la ola siguiente con
  `--per-generation`. La ola del 5 al 10 corrió dentro de la sesión del orquestador, que no
  renderiza briefs (el último es del 03-12): una ola así tiene que llevar la sección al prompt
  de cada subagente.
- **La documentación pendiente va en el commit de esta sesión**: la que otra sesión dejó sin
  commitear (Tickets MCP: `docs/tickets-mcp.md`, los cuatro prompts del loop, `workflow.yaml` y
  los índices; las reglas de upstream del 06-12 en `RULES.md`, `README.md` y el brief;
  `rules-snapshot/` refrescado el 06-12) y la de esta sesión.
- **No se tocó**: ningún slot, ningún lock, `state.json`, ni la marca de revisión (acto de una
  persona).

### PENDIENTE (histórico: 30-11 y 03-12)

1. **Ciclo 6 — #18817: el PR #24315 está VERDE, en DRAFT, y la persona paró el ciclo (30-11).**
   **Update 2026-12-02: PR #24315 is CLOSED (04:56Z) and the claim on #18817 was released.
   What follows only applies if the issue is claimed again, with a new draft.**
   - **El trabajo está HECHO y PUSHEADO**: rama `fix-18817` en el fork, head `e327cee75d`
     (test RED `2799ac38fa` → arreglo `16d538cee5` → merge de `main` `e327cee75d`). Diff: 5
     ficheros, +98/−9. El badge de una tangente se dibuja ahora en el punto de contacto; el
     motor (`sketch.glyphs`) y la UI (`glyph_anchors`) preguntan al sketch por ese punto
     (`crates/sketch::tangent_touch_point`).
   - **El body del PR está completo** (Change, `Fixes #18817`, `Changes a default: no`,
     Validation con los valores medidos, Screenshots, Integration status) y **la media está
     publicada** en la rama `pr-media-18817` del fork (`evidence/18817/`).
   - **El PR está verde y sin conflictos**: `mergeable: MERGEABLE`, `mergeStateStatus: CLEAN`,
     32 checks en verde.
   - **El slot está CERRADO** (30-11): worktree, target y lock fuera (la persona lo pidió:
     "cancela el issue para los agentes y vacía el worktree"). Quedan en el fork las ramas
     `fix-18817` y `pr-media-18817`.
   - **El body del PR tiene dos frases viejas** (la persona paró el ciclo en mitad del gate):
     `## Integration status` nombra la base vieja (`80e86a9f68` / `516c0a15a4`) y el párrafo del
     gate dice "tres fallos preexistentes" cuando en el árbol ya mergeado se vieron **nueve** y
     **la comparación contra el `main` de upstream no terminó** (la matamos). Hay que corregir
     esas dos frases antes de marcar el PR listo: el body no puede afirmar que los nueve son
     preexistentes.
   - **Lo que sigue, si la persona lo retoma**: (1) corregir esas dos frases del body;
     (2) `gh pr edit --title "Sketch: a tangent constraint's badge sits on the point where the
     curves touch" -R tangency-labs/solidcraft` (el título listo **no** lleva el `(#18817)`) y
     `gh pr ready 24315`; (3) el CI de upstream (los tests pesados los arranca el maintainer con
     `approved-for-ci`: no lo pedimos); (4) responder y resolver los hilos de CodeRabbit;
     (5) `bash bin/close-slot.sh 18817 24315` otra vez (o nada: el slot ya está cerrado).
   - **Ojo**: `origin/main` se mueve muy rápido (el PR quedó `CONFLICTING` dos veces el 29-11 y
     el 30-11). Si se retoma, mergear `origin/main` y **volver a medir el RED/GREEN**.
2. **Ciclo 5 — #22983: FUSIONADO.** El PR #24062 se fusionó el 29-11T15:02:44Z (`648b610c8a`) y
   el issue #22983 está cerrado. Su hallazgo de CodeRabbit ya estaba arreglado, respondido y
   resuelto antes del merge (`7a42929d02`). No queda nada pendiente de este ciclo.
3. **Los slots 9223 y 21119 están CERRADOS** (29-11): los worktrees y los targets se fueron, los
   locks se soltaron, 78 GB liberados. Y los restos de los ciclos cerrados también: los worktrees
   `red-21119`, `main-9223`, `main-wt` y `prmedia`, y los targets `scratch9223` (39 GB) y
   `red-21119` (6 GB). `/home` pasó del 93% al **62% (154 GB libres)** y el tmpfs de `/tmp` del 38%
   al 8%. Queda el target tibio `targets/triage` (11 GB, con el binario del CLI: reusarlo).
4. **La cron del bucle NO está instalada** (`crontab -l` vacío): esta sesión ES el bucle. Si
   quieres que el bucle siga solo entre sesiones: `bash bin/install-crontab.sh` (lee `bin/crons.txt`).
   Ojo: con la cron instalada, la wave arranca agentes sola; el ciclo 5 ya tiene su subagente.
5. **Token pesado huérfano**: si un subagente muere con el token tomado, el token queda huérfano y
   **toda la caja espera**: `bash bin/slot-lock.sh --list`, comprobar que el dueño está muerto
   (`cat ~/.local/share/solidcraft-orch/locks/heavy-token-*/pid` y `ps -p <pid>`) y
   `bash bin/slot-lock.sh --heavy --release`. Pasó esta noche (el agente de #23859 murió a las
   23:40Z con el token tomado a las 22:20Z).

### The rules gate (2026-12-02)

- `bash bin/rules-gate.sh` decides before every new issue: **PASS** (0), **PASS_DRIFT** (0, the
  brief carries the diff), **PASS_FALLBACK** (0, upstream could not be read and the last good check
  is younger than 24 h), **HOLD** (1) or **UNKNOWN** (6). On HOLD or UNKNOWN no new issue starts.
  `bin/prepare-slot.sh` (exit 7), `bin/wave.sh` and the cron `solidcraft-rules-gate` call it (every
  6 h, in `bin/crons.txt`; it is installed with `bash bin/install-crontab.sh`).
- The external automation `solidcraft-rules-watch` (`aut_2228f2ea80017aGM26OozSO5bM`) is replaced
  by that cron and can be turned off. `bash bin/rules-verdict.sh` stays as the long diagnosis.
- When it holds: `bash bin/rules-snapshot.sh --diff`, align `RULES.md`, `prompts/agent-brief.md`
  and `README.md`, and only then `bash bin/rules-snapshot.sh --mark-reviewed` (a person's act: the
  gate never runs it). The trace: `~/.local/share/solidcraft-orch/state/rules/`.

### Lo que esta sesión (03-12) cambió de verdad

- **Cuatro ciclos cerrados**: **#25700 (#25693) FUSIONADO** el 03-12T08:38Z (el lanzador sin
  archivo trae la ventana al frente); **#25876 (#25739) FUSIONADO** el 03-12T15:10Z (`model.edges`
  mide en la curva exacta, no en la polilínea); **#25736 (#25663) FUSIONADO** el 03-12T20:20Z (el
  motivo del import de plugin llega al reporte); **#25945 (#25908)** listo (una malla soltada se
  inserta aunque el documento esté vacío). #25747 ya estaba arreglado upstream: no se abrió PR.
  **Ojo con #25945**: su `gates/25908/scope.verdict` quedó ROJO por el HOME de la máquina (plugin
  `woodwork` instalado y `ui_scale` 0.85); los 7 tests que fallan pasan con
  `XDG_DATA_HOME`/`XDG_CONFIG_HOME` vacíos, y el CI del PR está en verde. La repetición del gate
  con el entorno limpio se cortó cuando la persona pidió parar.
- **El mantenedor corrigió un caso borde nuestro en #25700** (`20d2b2037`): un lanzamiento con
  opción propia y sin archivo entraba a la rama del hand-off, contaba como entregado y salía sin
  ventana. La condición vieja (`files.is_empty() || …`) era una sonda, no un “tengo algo que
  entregar”. Leer la rama entera antes de reusarla.
- **Las reglas se movieron dos veces en una sesión**: 08ddd4cd09 (feature crates) y su **revert**
  794cb25980 (#25669/#25695). `RULES.md`, `README.md`, `prompts/agent-brief.md`,
  `bin/issue-card.py`, `bin/test-briefs.sh` y el brief de triage quedaron alineados con el revert;
  el rules gate dice **PASS** sobre 3a5d7b3d5d (commits `3b48663` y `1ba7e97`).
- **El grafo ya no inventa trabajo**: `workflow-runner.sh` cuenta un veredicto `SKIP` y un slot
  fuera del estado/locks como no pendientes; test en `bin/test-workflow-runner.sh` (commit
  `f3d84db`). `workflow-validate` OK (16 nodos, 19 aristas).
- **Baseline refrescado** desde el `junit` del CI de `main` (run 47005164050, 08ddd4cd09), sin
  compilar acá: dos fallos que el catálogo no lista (commit `bf36bed`).
- **El modelo del loop** (`minimax` directo) estaba sin cuota: `$LOOP_DIR/config.env` usó
  `opencode-go/minimax-m3.1-flash` (política de la máquina, no del repo). **Actualizado el
  05-12**: `config.env` usa `minimax/MiniMax-M4` por el proveedor directo (probado: responde),
  y el repo ya no trae ningún modelo por defecto en el código: `MODEL` de `config.env` es el
  único lugar donde se define (commit `ed074e8`).
- **El estado** ya no lista #24315 (cerrado) y sí los tres PRs vivos; `merge-state --check`
  IDÉNTICO.
- **Lección de memoria**: el gate del slot y el build de otro agente a la vez matan `clippy` con
  `signal 9` (un rojo falso). Un build pesado a la vez, y el gate espera a que no haya ningún
  `cargo`, no solo a tener el token.
- **Pendiente**: #25595 sigue BLOCKED por el fallo preexistente `frame_member_refusals` (su
  arreglo es #25718, de upstream); las Actions del fork siguen deshabilitadas (422); la crontab de
  la wave no está instalada (esta sesión fue el loop).

### Lo que esta sesión (30-11) cambió de verdad

- **El ciclo 5 (#22983) está FUSIONADO**: el PR #24062 aterrizó el 29-11T15:02:44Z (`648b610c8a`) y
  el issue #22983 está cerrado. La cola del repo lo llevó (el maintainer puso `approved-for-ci` y
  `ready to merge`): **nosotros nunca fusionamos**.
- **El ciclo 6 (#18817) está a medio camino pero con TODO el trabajo pusheado**: PR #24315 en
  draft, verde (32 checks) y sin conflictos, con el test RED, el arreglo, el merge de `main`, el
  body completo y las capturas publicadas. Lo único que falta es la mecánica de publicarlo
  (título sin el número + `gh pr ready`) y la espera del CI.
- **La persona paró el ciclo 6** ("cancela el issue para los agentes y vacía el worktree"): se
  mataron los procesos del subagente (un `nextest` de `solidcraft-ui-egui` a medio hacer), se
  soltaron el token pesado y el lock del slot, se borraron el worktree y el target del slot, y se
  limpió lo nuestro de `/tmp` (el binario de la app, 1,3 GB, y los scripts de captura). **Lo que
  no se tocó**: la otra sesión que corre en esta caja (`/home/user/Projects/solidcraft-woodwork`,
  procesos `ww-*` en `/tmp/opencode`) — no es nuestra.
- **La regla del upstream se movió** (la skill `solidcraft-ui-text` ahora lee los mensajes con
  `tr!("ui.id")`, no con `app.tr(...)`): un subagente revisó `RULES.md` y los prompts, los
  corrigió y refrescó el snapshot → el veredicto de las reglas dice OK en las cuatro
  comprobaciones.
- **Dos lecciones nuevas** (36 y 37) en `reports/lecciones-2026-11-27.md`: buscar el **texto** del
  error en el historial de upstream (el `-S` de `git log`) antes de gastar un triage (así se
  detectó que #23298 ya estaba arreglado), y el orden real de los argumentos de `state-set.py`.
- **El disco**: `/home` está al **42% (234 GB libres)**. El 30-11 se borraron las dos cachés: la
  de builds `targets/triage` (108 GB) y la de sccache (61 GB) — **la caja arranca sin caché
  caliente**: el primer build de un slot vuelve a pagar el cold build (~20 min para
  `solidcraft-ui-egui`). Los dos directorios siguen existiendo (y el symlink
  `~/.local/share/solidcraft-orch/targets/triage` sigue resolviendo), así que los scripts que los
  esperan no se quejan.
- **El estado** quedó limpio y comprobado: `merge-state.sh --check` dice IDENTICO, sin slots, con
  el PR #24315 anotado en `open_prs`.

### Lo que la sesión anterior (29-11) cambió de verdad

- **Los slots de los ciclos 3 y 4 están cerrados**: los worktrees y los targets se fueron (78 GB),
  los locks sueltos y el estado sin slots ni PRs abiertos. `#23966` se fusionó a las 04:03Z, así
  que la cola del 28 ya no tenía nada pendiente.
- **Los 13 hilos de CodeRabbit de los seis PRs: 0 sin resolver** (comprobado uno a uno con la API
  de GraphQL de los `reviewThreads`, no a ojo).
- El **ciclo 5 (#22983)** está en marcha con un subagente de triage y reclamo.
- El **estado** se limpió a mano: `state-set.py` no puede escribir `updated_at` (que es un escalar
  y no un cubo) y dejó una clave inventada en el artefacto; se reparó editando `state/meta.json` y
  reconstruyendo con `merge-state.sh --force`. La lección es la 32 de
  `reports/lecciones-2026-11-27.md`.
- La **suite del orquestador** está verde (35 pasaron, 0 fallaron, 5 saltadas con `--fast`) y el
  **veredicto de las reglas** dice OK.

### Lo que la sesión anterior (28-11) cambió de verdad

- Las **reglas locales** están alineadas con la ola de upstream del 25 y 28 de noviembre (RULES.md,
  README.md, `prompts/agent-brief.md`): el gate local es `cargo xtask fast --base origin/main` +
  `cargo xtask app-geometry` + los path-gates que toque; el draft de reclamo lleva el número del
  issue en el título y el PR listo no; la media solo si el cambio se ve en la UI o cambia cómo se ve
  el modelo; `Test change:` solo si el diff toca fuente del kernel y cambia un test existente.
- El **tooling** (`bin/paths.sh`, 24 scripts, `bin/pipeline.py` llamando al parser de upstream,
  `verify-pr.sh`, `gate.sh`, los prompts de `loop/`) está alineado; la suite del orquestador está
  **40/40 verde**.
- El **/tmp** de la caja (tmpfs de 7,7 GB) estaba lleno y rompía builds: ya no.
- Dos **citas rotas** que el veredicto encontró y se corrigieron (`skills/solidcraft-contributing/`
  → `.agents/skills/…`; `crates/ui-egui/src/feature_highlight_tests.rs` → dentro de `viewport.rs`).

## Los briefs (qué lee cada agente)

En `~/.local/share/solidcraft-orch/briefs/` (este repo los enlaza, así que se ven también aquí):

| brief | para qué |
|---|---|
| `brief-22983-fix.md` | **el que está corriendo**: el arreglo de #22983 (el `snapshot` no lee el `pbr`) |
| `brief-22983-triage.md` | el triage de #22983 (medir y reclamar), ya hecho: el reclamo es el PR #24062 |
| `brief-23859-coderabbit.md` | el arreglo de #23966 (el texto explica el hallazgo y la regla elegida), ya hecho |
| `brief-23865-coderabbit.md` | el arreglo de #23865 (el hallazgo Major del redo), ya hecho |
| `brief-23672-fix2.md`, `brief-23672-coderabbit.md` | los arreglos de #23672, ya hechos |
| `brief-21119-coderabbit.md` | el arreglo de #23859, ya hecho |
| `brief-9223-*.md`, `brief-10830.md`, `brief-14305*.md` | los ciclos ya cerrados: sirven de patrón |

La plantilla general está en `prompts/agent-brief.md` (el orquestador la rellena por issue).

## Lo que sobrevive al final de una sesión

| Qué | Dónde |
|---|---|
| el estado vivo | `~/.local/share/solidcraft-orch/state/ORCH-PLAN.md` y `bash bin/orch-state.sh` |
| the verdict of the rules | `~/.local/share/solidcraft-orch/state/rules/last-check.json` (the gate) and `state/rules-verdict.txt` (the long diagnosis) |
| los briefs | `~/.local/share/solidcraft-orch/briefs/` (NO en `/tmp`: se pierden) |
| el trabajo de un subagente que muere | su worktree (y `git diff > /tmp/...patch` como red) |
| las ramas y los PRs | el fork (`vdirienzo/solidcraft`) |
| las lecciones | `reports/lecciones-2026-11-27.md` (43 lecciones a 13-12) |

## Lo que NO sobrevive

El chat, y los worktrees/targets de los slots cerrados (el disco: mira `df /home` y `df /tmp` antes
de empezar; el tmpfs de 7,7 GB se llena rápido).
