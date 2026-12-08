# Uso de herramientas de IA en el desarrollo

> Procede de la declaración de originalidad de la memoria del TFG (etiqueta `pre-recorte-2026-11` del repositorio de la memoria, `capitulos/00-declaracion.tex` y su comentario de origen). La declaración conserva en un párrafo las herramientas, las tareas y la forma de verificar el resultado. Aquí queda el detalle de qué modelo figura en cada commit y, desde el 8 de diciembre de 2026, el recuento del periodo del TFG y qué hizo cada uno.

> **Datos y vigencia.** El resumen del periodo del TFG se contó el 8 de diciembre de 2026 sobre las revisiones que da su tabla. El detalle por commit de los apartados siguientes se contó el 9 de noviembre de 2026 (hasta `832ac33`) y se completó el 8 de diciembre. Hay que repetirlo al depositar (ver «Pendiente»).

La herramienta fue Claude Code, el agente de programación de Anthropic, con modelos Claude. Cada commit asistido registra el modelo en una línea `Co-Authored-By: Claude <modelo> <noreply@anthropic.com>`. Las líneas `Claude-Session: https://claude.ai/code/...` de algunos commits identifican además la herramienta. Los modelos que forman parte del propio LegalDev (`openai/gpt-oss-120b` y su respaldo) no se cuentan aquí; su elección se justifica en el capítulo de alternativas de la memoria y en [decisiones-prototipo.md](decisiones-prototipo.md).

## Resumen: el prototipo y el periodo del TFG

La proporción que más se cita, 61 de 159 commits (38 %), es la del prototipo anterior al TFG. En el periodo del TFG la proporción es otra: llevan coautoría de Claude todos los commits de este repositorio, salvo las dos fusiones, todos los de la memoria, salvo los dos primeros, y todos los de la web, salvo sus dos fusiones.

| Qué | Rama y revisión (fecha del commit) | Commits | Con coautoría de Claude | Sin ella |
|---|---|---|---|---|
| legaldev, prototipo previo al TFG | `main@9f173ce` (12 de septiembre de 2026) | 159 | 61 (38 %) | 98 |
| legaldev, TFG, lo publicado en `main` | `main@23b6d5b` (21 de noviembre de 2026), rango `9f173ce..23b6d5b` | 77 | 75 | 2, las dos fusiones del 6 de noviembre |
| legaldev, TFG, con la versión 0.5.3 | `feat/mcp-server@685d05e` (8 de diciembre de 2026), rango `9f173ce..685d05e` | 88 | 86 | 2, las mismas fusiones |
| Memoria (`legaldev-tfg`) | `recorte-100@34ed8ff` (21 de noviembre de 2026) | 56 | 54 (96 %) | 2, los del 18 de septiembre |
| Web (`legaldev-web`), prototipo previo al TFG | `master@0a1f03c` (21 de mayo de 2026) | 30 | 13 (43 %) | 17 |
| Web (`legaldev-web`), TFG | `master@e6d54eb` (20 de noviembre de 2026), rango `0a1f03c..e6d54eb` | 36 | 34 | 2, las dos fusiones del 30 de octubre |

Notas a la tabla:

- El periodo del TFG empieza el 13 de septiembre de 2026, el día siguiente al punto de partida (`9f173ce`). El primer commit posterior es del 25 de septiembre, así que contar «desde el 13 de septiembre» y contar el rango `9f173ce..` dan lo mismo.
- `feat/mcp-server` es `main` más la versión 0.5.3, que el 9 de diciembre de 2026 está en la rama local, sin subir a GitHub y sin fusionar. El recuento es sobre `685d05e`; el commit que añade este apartado y los que vengan después en esa rama no entran, y también llevan la línea.
- Las dos fusiones de legaldev (`c3d412d` y `e367f58`) no llevan la línea porque las crea git, pero fusionan ramas cuyos commits sí la llevan.
- En la web, la rama entera son 66 commits y 47 con coautoría (71 %), pero esa proporción mezcla el prototipo con el TFG, igual que pasaba en legaldev. Los 30 primeros commits son la página estática del prototipo (9 a 21 de mayo de 2026): 13 con Claude Sonnet 4.6 y 17 sin la línea. Los 36 siguientes, todos del periodo del TFG (30 de octubre a 20 de noviembre de 2026), son el rediseño en React y su endurecimiento: 34 con Claude Opus 5.5, y los dos que no la llevan son las fusiones del 30 de octubre (`6d29720` y `85c978d`). Entre el 21 de mayo y el 30 de octubre no hay commits, así que el rango `0a1f03c..e6d54eb` y `--since=2026-09-13` dan lo mismo. La primera versión de este resumen (8 de diciembre de 2026) daba solo «47 de 66» y, en la tabla de modelos, solo los 12 commits del 20 de noviembre; lo corrigió la revisión de la 0.5.3. El trabajo del 8 de diciembre de 2026 está en una rama sin fusionar y no entra.
- El repositorio de la memoria no tiene remoto: su recuento no lo puede comprobar nadie de fuera. Los de legaldev y legaldev-web se comprueban en GitHub con las órdenes de «Cómo se reproduce», salvo el de `9f173ce..685d05e`: el 9 de diciembre de 2026 `feat/mcp-server` no se ha subido (en GitHub sigue en `23b6d5b`), y ese recuento solo se podrá comprobar cuando el autor la suba.

Modelos del periodo del TFG:

| Repositorio y rango | Modelo | Commits | Fechas |
|---|---|---|---|
| legaldev, `9f173ce..23b6d5b` | Claude Opus 5.5 | 75 | 25 de septiembre a 21 de noviembre de 2026 |
| legaldev, `23b6d5b..685d05e` (0.5.3) | Claude Fable 5.2 | 11 | 8 de diciembre de 2026 |
| Memoria, hasta `34ed8ff` | Claude Fable 5.1 | 7 | 22 a 25 de septiembre de 2026 |
| Memoria, hasta `34ed8ff` | Claude Opus 5.5 | 47 | 26 de septiembre a 21 de noviembre de 2026 |
| Web, `0a1f03c..e6d54eb` | Claude Opus 5.5 | 34 | 30 de octubre a 20 de noviembre de 2026 (20 el 30 de octubre, 2 el 6 de noviembre y 12 el 20 de noviembre) |

## Qué hizo el asistente y qué hizo el autor

La línea de coautoría dice que el asistente participó en el commit. No mide qué parte del contenido es suya, y este repositorio no guarda ese dato. Lo que sigue es lo que se puede afirmar.

**El asistente (Claude Code).** En el periodo del TFG escribió el código y las pruebas, ejecutó las suites y mediciones (no todas: `tools/medir_tokens.py`, que gasta cuota de Groq, lo ejecuta el autor), y redactó la documentación de este repositorio y el texto de la memoria, a partir de las decisiones del autor y de los datos medidos. Trabajó en sesiones, y eso se ve en las fechas: los 52 commits de legaldev posteriores a `832ac33` son de cinco días (9, 12, 13, 20 y 21 de noviembre de 2026), y los 11 de la 0.5.3, de uno. En algunas sesiones, como la revisión del 21 de noviembre de 2026 y su aplicación del 8 de diciembre, no trabajó un solo agente, sino varios coordinados: unos implementan, otros revisan lo hecho y otros comprueban contra el código cada hallazgo de los revisores antes de aceptarlo. Los commits los crea el asistente dentro de la sesión.

**El autor.** La idea de LegalDev, los objetivos, el alcance y las decisiones de diseño y de evaluación son suyos, como dice la declaración de la memoria. Dirige cada sesión: qué se hace, con qué criterio y qué no se toca. Revisa cada resultado antes de incorporarlo y acepta o rechaza cada cambio, decide qué hallazgos de una revisión se aplican y cuáles se descartan, y responde de las cifras: las de la memoria salen de mediciones guardadas o de las fuentes citadas, no de texto generado. Publicar, etiquetar y desplegar una versión son decisiones suyas.

**Las revisiones.** Las revisiones a las que remite la documentación con fecha del 13 y del 21 de noviembre de 2026 las hicieron también modelos de Claude (Fable 5.2; la del 21, con seis revisores y un verificador para cada uno). Sirven para encontrar defectos que el agente que escribió el código no vio, y encontraron varios (`CHANGELOG.md`, versiones 0.5.0 a 0.5.3). No sustituyen a la revisión de una persona ajena al proyecto.

**Lo que no se ha hecho.** No hay un registro de qué líneas escribió el asistente y cuáles corrigió el autor a mano, ni de las horas de cada uno. Según la declaración de la memoria, la integración continua no se ha ejecutado sobre el código del servidor MCP, y las suites se han pasado en la máquina del autor (`docs/mcp/README.md`, «Pendiente», «CI en Linux»).

## Cómo se reproduce

```bash
# Commits de una revisión o de un rango (A..B), con y sin fusiones
git rev-list --count <revisión>
git rev-list --count --no-merges <revisión>
# Commits con alguna línea de coautoría de Claude
git log <revisión> -i --grep="Co-Authored-By: Claude" --format=%h | wc -l
# Commits sin ella
git log <revisión> -i --grep="Co-Authored-By: Claude" --invert-grep --format='%h %ad %s' --date=short
# Commits que nombran un modelo concreto, con su fecha
git log <revisión> -i --grep="Co-Authored-By: Claude Sonnet 4.6" --format='%h %ad' --date=short
# Menciones por modelo (un commit fusionado por squash puede llevar varias)
git log <revisión> --format=%B | grep -i 'co-authored-by: claude' | sed 's/ <.*//' | sort | uniq -c
```

Un commit puede nombrar más de un modelo, así que la suma por modelo puede superar el número de commits con coautoría. Las revisiones de la tabla del resumen se escriben tal cual: `9f173ce`, `9f173ce..23b6d5b`, `9f173ce..685d05e` y, en la web, `0a1f03c` y `0a1f03c..e6d54eb`. El periodo del TFG también se puede pedir por fecha (`--since=2026-09-13`), con el mismo resultado.

## legaldev hasta el punto de partida (`main@9f173ce`, 12 de septiembre de 2026)

Llevan coautoría de Claude 61 de los 159 commits de la rama principal. Es la cifra del prototipo, la primera que dio la declaración de la memoria; la del periodo del TFG está en el resumen.

| Modelo | Commits | Fechas |
|---|---|---|
| Claude Sonnet 4.6 | 56 | 9 de mayo a 24 de junio de 2026 |
| Claude Haiku 4.5 | 1 | 11 de mayo de 2026 |
| Claude Sonnet 5 | 2 | 11 y 12 de septiembre de 2026 |
| Claude Fable 5.1 | 4 | 11 y 12 de septiembre de 2026 |

La suma es 63 porque `eb6a880` y `d58db19` nombran a la vez Claude Sonnet 5 y Claude Fable 5.1. La revisión de código de mayo se hizo con un modelo Claude Opus. El commit que aplicó sus correcciones, `f185893` (10 de mayo, «fix: 4 issues from Opus review»), lleva la línea de Claude Sonnet 4.6.

Commits por modelo:

- **Claude Sonnet 4.6.**
  - 9 de mayo: `40d29b8`, `54fd09a`, `6276737`, `65a4af1`, `708dbed`, `80dd181`, `847db56`, `91a785f`, `9f91747`, `b7e7650`, `d7871e1`, `edbda17`.
  - 10 de mayo: `0232fc5`, `234d6f5`, `6646f4b`, `6d8ab69`, `8213817`, `84415ea`, `9236d4c`, `926ea45`, `a3ba4d8`, `d66482d`, `f185893`.
  - 11 de mayo: `599864e`, `69d6314`, `db7b09b`.
  - 15 de mayo: `1c0c00c`, `2f41eab`, `394071d`, `3acc7be`, `56887bb`, `5b8f83f`, `6fee068`, `d9103f4`, `eebeff9`.
  - 21 a 25 de mayo: `25d32f9`, `e4d1769`, `7294b69`, `0dc2d42`, `4734902`, `6c8d439`, `086cc97`, `321f362`, `6151bb1`, `87ca656`, `b0776b2`, `c1358d6`, `3ea006d`, `a99dbdf`, `b3671a5`, `dbce32b`.
  - Junio: `1f724d9`, `67fb319`, `6b85460` (14 de junio), `c3ca811`, `e254fd4` (24 de junio).
- **Claude Haiku 4.5.** `d4d13ca` (11 de mayo).
- **Claude Sonnet 5.** `eb6a880` (11 de septiembre), `d58db19` (12 de septiembre).
- **Claude Fable 5.1.** `eb6a880` (11 de septiembre), `07f7f3b`, `9f173ce`, `d58db19` (12 de septiembre).

## legaldev después del punto de partida (`9f173ce..832ac33`)

Son 25 commits, del 25 de septiembre al 6 de noviembre de 2026: andamiaje del TFG, correcciones de la revisión jurídica y servidor MCP. Llevan la línea de Claude Opus 5.5 todos menos las dos fusiones del 6 de noviembre, `c3d412d` y `e367f58`.

- 25 de septiembre: `026b5c3`, `8b46a2d`.
- 10 de octubre: `aa432e0`, `b597a08`, `c8d2d09`, `dc214fc`.
- 16 de octubre: `4cc1463`.
- 6 de noviembre: `1bcf0e8`, `2e63332`, `302b0b9`, `34c94fb`, `4dea740`, `5866b3f`, `593403e`, `601d010`, `70e7442`, `832ac33`, `83ea78b`, `a4951d8`, `a80c8b1`, `cf6b32d`, `e6f8944`, `ec827b4`.

El commit que añade esta carpeta (`df945db`) es posterior a `832ac33` y entra en el apartado siguiente.

## legaldev después de `832ac33` (`832ac33..685d05e`)

Son 63 commits, sin fusiones, y los 63 llevan coautoría. Recuento del 8 de diciembre de 2026.

**Claude Opus 5.5, 52 commits (`832ac33..23b6d5b`, publicados en `main`).** Saneado de la salida, modo stdio, tope diario, latencia y versiones 0.5.0 a 0.5.2.

- 9 de noviembre: `df945db`.
- 12 de noviembre: `828982a`, `4cd8444`, `ea4433c`, `d4442af`, `103be19`, `284056f`, `e362902`, `6e17f00`, `37d4ae0`, `62e858f`, `d2dbd8b`, `034dc7b`, `5e718bc`.
- 13 de noviembre: `ad1dd4c`, `98489cc`, `ab3e3a3`, `bb6a4cd`, `44039c8`, `207d1a5`, `70d6f9f`, `f0e5074`, `6e23426`, `fb90b0a`, `21f4009`, `5ac3692`, `bd228c6`, `9a0a271`, `78f42e6`, `55c0b61`, `48406b6`, `99918a4`, `87cea33`, `de771da`, `572f02d`, `cbab7df`, `b675ef8`, `5671ff1`, `7e87c8d`, `a07d204`.
- 20 de noviembre: `5e838f6`, `bd79da8`, `2d28b09`, `253aae0`, `8c41ab5`, `62fdeec`, `046752f`, `155c009`, `7a9a744`, `a80d494`, `1f9de2f`.
- 21 de noviembre: `23b6d5b`.

**Claude Fable 5.2, 11 commits (`23b6d5b..685d05e`, versión 0.5.3, en `feat/mcp-server`).** Arreglos de la revisión del 21 de noviembre de 2026 y su documentación.

- 8 de diciembre: `89725b7`, `4cad0b4`, `667faf4`, `c46a0f7`, `4501765`, `061e1a7`, `12d842d`, `cf9d8d3`, `1946527`, `1c38c27`, `685d05e`.

Claude Fable 5.2 no figuraba en ningún commit hasta el 8 de diciembre de 2026. Antes había revisado el código, el 13 y el 21 de noviembre, sin escribirlo.

## legaldev-web (rama `master`, `92b586f`)

Llevan coautoría de Claude 35 de los 54 commits de la rama.

| Modelo | Commits | Fechas |
|---|---|---|
| Claude Sonnet 4.6 | 13 | 9 a 21 de mayo de 2026 (página estática) |
| Claude Opus 5.5 | 22 | 30 de octubre a 6 de noviembre de 2026 (rediseño en React y correcciones) |

Después de `92b586f` y hasta `master@e6d54eb` hay 12 commits más, todos del 20 de noviembre de 2026 y todos con Claude Opus 5.5 (endurecimiento de la web: CSP y saneado): `bf3a350`, `9245094`, `52f401e`, `797cf63`, `1cf30e1`, `f962a93`, `33a6b4f`, `1c9b955`, `802466a`, `f4a19fe`, `ba8aa05`, `e6d54eb`. Con ellos son 47 de 66.

## Repositorio de la memoria (`legaldev-tfg`, etiqueta `pre-recorte-2026-11`)

Llevan coautoría 26 de los 28 commits. Los dos del 18 de septiembre de 2026 (`237a920` y `998a2f4`, especificación, datos y esqueleto LaTeX) no la llevan.

| Modelo | Commits | Fechas |
|---|---|---|
| Claude Fable 5.1 | 7 | 22 a 25 de septiembre de 2026 |
| Claude Opus 5.5 | 19 | 26 de septiembre a 9 de noviembre de 2026 |

- **Claude Fable 5.1.** 22 de septiembre: `8d6ffba` (primera redacción completa), `db4054d`, `2c61467`, `9624cb0`. 25 de septiembre: `0e7478c`, `89e79c8`, `1dfc3cd`.
- **Claude Opus 5.5.** 26 de septiembre: `cf5f3d9` (cinco documentos, recorte y corrección). 1 de octubre: `ee89494` (revisión de estilo), `e3804f0` (correcciones estructurales), `db125f1`, `ea25131`. 6 de noviembre: `115c062`, `3d0f8b8`, `3d172e9`, `41cb465`, `4642701`, `773031c`, `8c1c2c3`, `933e551`, `a7b0039`, `a8eaa73`, `b7a1453`, `cd19ea9`, `d5fcdf5`. 9 de noviembre: `5715a53`.

## Repositorio de la memoria después de `pre-recorte-2026-11` (hasta `recorte-100@34ed8ff`)

Son 28 commits, del 9 al 21 de noviembre de 2026, y los 28 llevan la línea de Claude Opus 5.5. Con los 28 anteriores son 54 de 56. Recuento del 8 de diciembre de 2026; el repositorio no tiene remoto.

- 9 de noviembre: `6c101bb`, `d897969`.
- 10 de noviembre: `808f1cf`, `9a3f844`, `0fe12f8`, `0388f4a`, `29cc9c3`, `a1178e4`.
- 12 de noviembre: `c06b66d`, `d7f80a8`.
- 13 de noviembre: `61396d7`, `943a617`, `b16a7f8`, `65a984b`, `a5b67b3`.
- 14 de noviembre: `938ec0f`, `7c909e4`, `969bd15`, `15cc1b3`.
- 20 de noviembre: `e266ffd`, `7631479`, `d993768`, `2018fbb`, `21a6015`, `96a118b`, `44d26d4`.
- 21 de noviembre: `cf01dc0`, `34ed8ff`.

## Pendiente

- **ADM-modelos.** Al depositar hay que repetir los recuentos sobre la etiqueta de depósito (`tfg-deposito-2027-06`) y sobre la revisión final de la memoria, y actualizar con ellos la declaración. Los recuentos de `feat/mcp-server`, de la memoria y de la web del 8 de diciembre de 2026 son de ramas con trabajo en curso y habrán crecido. La declaración tiene que nombrar también Claude Fable 5.2, que figura en commits desde ese día.
