# SolidCraft — handoff para la próxima sesión

Actualizado: 2026-11-29 (final de la noche larga del 28)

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
| **#23865** | seguimiento de #23672: un paso de rollback del usuario sobrevive al Cancel | abierto, **listo para revisión**, con `approved-for-ci`: **CI verde, suite pesada incluida**. El hallazgo Major de CodeRabbit **arreglado y pusheado** (`6e640ce80c`), hilo respondido y resuelto |
| **#23966** | seguimiento de #23859: el lift de un centro compartido sale de cada cuerda | abierto, **listo para revisión**, los dos hallazgos válidos **arreglados y pusheados** (`6ef625bbcb`) |

- Los issues **#9223** y **#21119** están CERRADOS.
- **Cuatro merges y tres seguimientos**: la cola de merge del repo fusiona en minutos desde que el
  maintainer pone `approved-for-ci` y `ready to merge`, y se lleva lo que haya en la rama en ese
  momento. Los arreglos de la revisión llegaron después: por eso hay seguimientos.
- **Todos los hilos de CodeRabbit de los cinco PRs están respondidos y resueltos** (0 sin resolver
  en #23548, #23672, #23859, #23865). Dos de cada tres NO aplican y la respuesta enseña el motivo:
  `crates/sketch` está fuera de la lista `CRATES` de `cargo xtask app-geometry` (y el ledger no
  tiene una línea de `crates/sketch`), y ese check excluye el código de test.

### PENDIENTE

1. **#23865** y **#23966**: el CI de los heads nuevos
   (`python3 -I .agents/skills/solidcraft-babysit-pr/scripts/pr-wait <pr> --until green --sha <sha>`)
   y, cuando CodeRabbit revise, responder y resolver sus hilos como en los otros.
2. **Ciclo 5**: el candidato elegido es **#22983** (`snapshot` ignora el `pbr`); el brief de triage
   está en `~/.local/share/solidcraft-orch/briefs/brief-22983-triage.md`. La cola anterior está
   agotada; el scout está en `/tmp/opencode/candidates-2026-11-28.md`.
3. **Slots**: cerrar los de 9223 y 21119 cuando sus PRs estén verdes (`bash bin/close-slot.sh`).
   Los worktrees y los targets ocupan ~118 GB: `/home/user/solidcraft-wt/{issue-9223,issue-21119}` y
   `~/.local/share/solidcraft-orch/targets/{slot-9223,slot-21119,scratch9223,red-21119,triage}`.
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

### Lo que esta sesión cambió de verdad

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
| `brief-22983-triage.md` | **el siguiente**: triage + reclamo de #22983 (`snapshot` ignora el `pbr`) |
| `brief-23859-coderabbit.md` | el arreglo de #23966 (el texto explica el hallazgo y la regla elegida) |
| `brief-23865-coderabbit.md` | el arreglo de #23865 (el hallazgo Major del redo) |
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
| las lecciones | `reports/lecciones-2026-11-27.md` (30 lecciones a 29-11) |

## Lo que NO sobrevive

El chat, y los worktrees/targets de los slots cerrados (el disco: mira `df /home` y `df /tmp` antes
de empezar; el tmpfs de 7,7 GB se llena rápido).
