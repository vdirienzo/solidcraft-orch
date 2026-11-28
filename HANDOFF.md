# SolidCraft — handoff para la próxima sesión

Actualizado: 2026-11-28 (final del día, sesión larga)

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
  bash bin/test-all.sh --fast        # la suite del orquestador (40 casos)
  bash bin/orch-state.sh             # slots, PRs y gates

Luego continúa lo que quedó a medias (ver "PENDIENTE" más abajo), responde y resuelve los hilos de
CodeRabbit que verifiques, y actualiza ORCH-PLAN.md y reports/lecciones-2026-11-27.md.

Nunca: fusionar, encolar, pedir `approved-for-ci` o `ready to merge`, ni pushear a `origin`.
```

## Dónde estamos

### Los tres PRs

| PR | Qué es | Estado |
|---|---|---|
| **#23431** | el OK del editor de features con un parámetro nuevo (#9223) | **FUSIONADO** 2026-11-28T07:28:09Z (`aa015c806c`) |
| **#23548** | el radio de un semicírculo exacto (#21119) | **FUSIONADO** 2026-11-28T18:11:42Z (`f10bbad842dc`), por la cola de merge: el maintainer puso `approved-for-ci` y `ready to merge`. Los 5 hilos de CodeRabbit están **respondidos y resueltos** |
| **#23672** | el Cancel y el Undo del seguimiento de #9223 | **FUSIONADO** 2026-11-28T19:19:41Z (`021dbc53fa5c`). El hilo de CodeRabbit está **respondido y resuelto** |
| **#23859** | seguimiento de #23548: la redundancia se juzga en una base y una pose | abierto, **listo para revisión**, 1 commit, 4 ficheros, **CI verde**. Falta: los hilos de CodeRabbit cuando el bot revise |
| **#23865** | seguimiento de #23672: un paso de rollback del usuario sobrevive al Cancel | abierto, **listo para revisión**, 1 commit, 2 ficheros. Falta: CI verde |

- Los issues **#9223** y **#21119** están CERRADOS (los cerraron los merges).
- **Los dos merges se llevaron SIN los arreglos de CodeRabbit**: la cola de merge fusionó #23548 a
  las 18:11Z y #23672 a las 19:19Z, y los arreglos llegaron a las ramas después. Por eso hay dos
  seguimientos: **#23859** (el de #21119) y **#23865** (el de #9223).
- **Lección operativa**: cuando el maintainer pone `approved-for-ci` + `ready to merge`, la cola
  fusiona en minutos. Un arreglo que llega después se va a un PR de seguimiento: hay que
  **pushear el arreglo antes** de que el maintainer lo pediría, o acceptar el seguimiento.

### El trabajo a medias (PENDIENTE)

**Los dos seguimientos tienen un hallazgo VALIDADO de CodeRabbit cada uno, y ambos están en un
subagente ahora mismo.** Los briefs para reanudar están en
`~/.local/share/solidcraft-orch/briefs/`:

- **#23859** (`brief-23859-coderabbit.md`): el guard de `lift_arc_centres` solo mira la longitud de
  la suma de los lifts, así que con dos arcos de cuerdas distintas la suma puede quedar **paralela
  a una de las cuerdas** y el centro se queda en ella → la fila del radio de ese arco sigue vacía →
  su dimensión de radio puede volver a ser rechazada. El guard tiene que medir la distancia del
  centro movido a **cada** cuerda. Y el lookup por centro es O(N²) en un camino que corre en cada
  solve: hay que ponerlo en lineal.
- **#23865** (`brief-23865-coderabbit.md`): el test de "paso del editor" compara contra la lista
  **viva** de parámetros ganados; un paso de **redo** guarda los parámetros como estaban antes
  del undo (puede tener más), así que el test falla, el paso se queda con el rollback temporal y un
  Redo posterior restaura el rollback del editor en vez del estado del diseño. El test tiene que
  usar los parámetros que **el paso** tiene por encima de `pinned`.
  **ARREGLADO Y PUSHEADO** (`d68b78e8fa` el RED + `6e640ce80c` el arreglo); el hilo de CodeRabbit
  está **respondido y resuelto**; falta el CI del head nuevo.

El hilo del kernel en #23859 ya está **respondido y resuelto** (mismo motivo que en #23548:
`crates/sketch` no está en la lista `CRATES` de `app-geometry`).

Después: **#23859**: responder y resolver los dos hilos válidos cuando el agente termine.
**#23865**: igual, con su hilo Major.

Y luego:

1. **Ciclo 5**: el candidato elegido es **#22983** (`snapshot` ignora el `pbr`); el brief de triage
   está en `~/.local/share/solidcraft-orch/briefs/brief-22983-triage.md`. La cola anterior está
   agotada; el scout está en `/tmp/opencode/candidates-2026-11-28.md`.
2. **Slots**: cerrar los de 9223 y 21119 cuando sus PRs estén verdes (`bash bin/close-slot.sh`).
   Los worktrees y los targets ocupan ~118 GB: `/home/user/solidcraft-wt/{issue-9223,issue-21119}` y
   `~/.local/share/solidcraft-orch/targets/{slot-9223,slot-21119,scratch9223,red-21119,triage}`.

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
| `brief-23672-fix2.md` | reanudar el arreglo del hallazgo de CodeRabbit en #23672 |
| `brief-21119-coderabbit.md` | el arreglo ya hecho en #23548 (su contenido explica el de #23859) |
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
| las lecciones | `reports/lecciones-2026-11-27.md` (27 a 28-11) |

## Lo que NO sobrevive

El chat, y los worktrees/targets de los slots cerrados (el disco: mira `df /home` y
`df /tmp` antes de empezar; el tmpfs de 7,7 GB se llena rápido).
