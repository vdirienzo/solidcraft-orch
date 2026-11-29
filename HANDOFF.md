# SolidCraft — handoff para la próxima sesión

Actualizado: 2026-11-29 (sesión del 29, la que cerró los slots de la noche del 28 y abrió el
ciclo 5)

Este fichero es lo que lee una sesión nueva **antes de hacer nada**. El estado vivo (qué corre
ahora, qué espera) está en `~/.local/share/solidcraft-orch/state/ORCH-PLAN.md` y en
`bash bin/orch-state.sh`; los hallazgos, en `reports/`; los briefs, en
`~/.local/share/solidcraft-orch/briefs/`.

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
  bash bin/rules-verdict.sh          # ¿movió upstream sus reglas?
  bash bin/test-all.sh --fast        # la suite del orquestador
  bash bin/orch-state.sh             # slots, PRs y gates
  bash bin/slot-lock.sh --list       # ¿hay un token pesado huérfano?

Luego continúa lo que quedó a medias (ver "PENDIENTE" más abajo), responde y resuelve los hilos de
CodeRabbit que verifiques, y actualiza ORCH-PLAN.md y reports/lecciones-2026-11-27.md.

Nunca: fusionar, encolar, pedir `approved-for-ci` o `ready to merge`, ni pushear a `origin`.
```

## Dónde estamos

### Los PRs

| PR | Qué es | Estado |
|---|---|---|
| **#23431** | el OK del editor de features con un parámetro nuevo (#9223) | **FUSIONADO** 2026-11-28T07:28:09Z (`aa015c806c`) |
| **#23548** | el radio de un semicírculo exacto (#21119) | **FUSIONADO** 2026-11-28T18:11:42Z (`f10bbad842dc`). 5 hilos de CodeRabbit: respondidos y resueltos |
| **#23672** | el Cancel y el Undo del seguimiento de #9223 | **FUSIONADO** 2026-11-28T19:19:41Z (`021dbc53fa5c`). Su hilo: respondido y resuelto |
| **#23859** | seguimiento de #23548: la redundancia en una base y una pose | **FUSIONADO** 2026-11-28T21:27:12Z (`d307c6d1a6`). Sus 3 hilos: respondidos y resueltos |
| **#23865** | seguimiento de #23672: un paso de rollback del usuario sobrevive al Cancel | **FUSIONADO** 2026-11-28T23:18:11Z (`05ba7e6119`), **con el arreglo del hallazgo Major dentro** (el arreglo se pusheó antes de la fusión). Hilo respondido y resuelto |
| **#23966** | seguimiento de #23859: el lift de un centro compartido sale de cada cuerda | **FUSIONADO** 2026-11-29T04:03:09Z (`fix-21119`). Sus 2 hilos: respondidos y resueltos |

- Los issues **#9223** y **#21119** están CERRADOS.
- **Seis merges y cero PRs abiertos**: la cola de merge del repo fusiona en minutos desde que el
  maintainer pone `approved-for-ci` y `ready to merge`, y se lleva lo que haya en la rama en ese
  momento. Los arreglos de la revisión llegaron después: por eso hay seguimientos.
- **Todos los hilos de CodeRabbit de los seis PRs están respondidos y resueltos** (0 sin resolver
  en los seis, verificado el 29-11 con la API de GraphQL de los `reviewThreads`). Dos de cada tres
  NO aplican y la respuesta enseña el motivo: `crates/sketch` está fuera de la lista `CRATES` de
  `cargo xtask app-geometry` (y el ledger no tiene una línea de `crates/sketch`), y ese check
  excluye el código de test.

### PENDIENTE

1. **Ciclo 5 — #22983: el PR #24062 está VERDE y espera al maintainer.**
   - El **triage ya está hecho**: el síntoma se reproduce exacto en `main` (`0a57c2ca86`, v0.52.0) y
     el alcance es **solo la mitad del `snapshot`** (el bug); la del `render` casi negro es una
     decisión de producto. Informe: `/tmp/opencode/findings-22983.md`.
   - El **arreglo está hecho** (3 commits, 11 ficheros): el acabado viaja con su `look` (`SceneMesh`
     lo lleva, el motor lo llena, la captura lo mete en la paleta y el shader acaba solo las caras
     que lo tienen). La imagen **sin** acabado es byte a byte la de antes. Informe:
     `/tmp/opencode/findings-22983-fix.md`.
   - El **hallazgo de CodeRabbit** (una paleta llena no puede darle su acabado a la entrada 0) está
     **arreglado, respondido y resuelto**: `7a42929d02`.
   - **CI verde con los tests pesados**: "ci success; 0 failed, 0 pending; heavy tests success; 0
     unresolved threads; labels: approved-for-ci". `mergeable_state: clean`. **No fusionamos, no
     encolamos y no pedimos `ready to merge`**: eso es del maintainer.
   - **El slot está CERRADO** (29-11): worktree, target y lock fuera. Queda el target tibio
     `targets/triage` (la caché caliente de la caja: el siguiente ciclo ahorra ~17 min de build).
   - **Lo que sigue**: esperar la fusión (la cola del repo fusiona en minutos cuando el maintainer
     pone `ready to merge`) y comprobar el estado del PR antes de darlo por fusionado.
2. **Los slots 9223 y 21119 están CERRADOS** (29-11): los worktrees y los targets se fueron, los
   locks se soltaron, 78 GB liberados. Y los restos de los ciclos cerrados también: los worktrees
   `red-21119`, `main-9223`, `main-wt` y `prmedia`, y los targets `scratch9223` (39 GB) y
   `red-21119` (6 GB). `/home` pasó del 93% al **62% (154 GB libres)** y el tmpfs de `/tmp` del 38%
   al 8%. Queda el target tibio `targets/triage` (11 GB, con el binario del CLI: reusarlo).
3. **La cron del bucle NO está instalada** (`crontab -l` vacío): esta sesión ES el bucle. Si
   quieres que el bucle siga solo entre sesiones: `bash bin/install-crontab.sh` (lee `bin/crons.txt`).
   Ojo: con la cron instalada, la wave arranca agentes sola; el ciclo 5 ya tiene su subagente.
4. **Token pesado huérfano**: si un subagente muere con el token tomado, el token queda huérfano y
   **toda la caja espera**: `bash bin/slot-lock.sh --list`, comprobar que el dueño está muerto
   (`cat ~/.local/share/solidcraft-orch/locks/heavy-token-*/pid` y `ps -p <pid>`) y
   `bash bin/slot-lock.sh --heavy --release`. Pasó esta noche (el agente de #23859 murió a las
   23:40Z con el token tomado a las 22:20Z).

### El job de las reglas

- Automatización `solidcraft-rules-watch` (`aut_2228f2ea80017aGM26OozSO5bM`): cada 6 h (cron
  `17 */6 * * *`, tz America/Sao_Paulo) corre `bash bin/rules-verdict.sh` y deja el veredicto en
  `~/.local/share/solidcraft-orch/state/rules-verdict.txt`. **Ya corrió y dijo OK.**
- Veredicto = OK / CAMBIÓ (con los ficheros y el diff stat) / NO SE PUDO COMPROBAR, más dos
  comprobaciones mecánicas: las rutas de upstream que citamos existen, y los briefs citan rutas
  vivas.
- Cuando diga CAMBIÓ: `bash bin/rules-snapshot.sh --diff`, revisar `RULES.md` y `prompts/`, y solo
  entonces `bash bin/rules-snapshot.sh --update`.

### Lo que esta sesión (29-11) cambió de verdad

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
| el veredicto de las reglas | `~/.local/share/solidcraft-orch/state/rules-verdict.txt` |
| los briefs | `~/.local/share/solidcraft-orch/briefs/` (NO en `/tmp`: se pierden) |
| el trabajo de un subagente que muere | su worktree (y `git diff > /tmp/...patch` como red) |
| las ramas y los PRs | el fork (`vdirienzo/solidcraft`) |
| las lecciones | `reports/lecciones-2026-11-27.md` (35 lecciones a 29-11) |

## Lo que NO sobrevive

El chat, y los worktrees/targets de los slots cerrados (el disco: mira `df /home` y `df /tmp` antes
de empezar; el tmpfs de 7,7 GB se llena rápido).
