# Registro previo de las medidas y los criterios de OE2 a OE4 (copia pública)

> Procede de la memoria del TFG, en las etiquetas `prerregistro-v1` y `prerregistro-v2` de su repositorio: resultados (`capitulos/06-resultados.tex`), requisitos (`capitulos/20-requisitos.tex`) y pruebas (`capitulos/24-pruebas.tex`), y en la segunda, además, la figura del diseño de la evaluación (`figuras/tikz/f08-diseno-evaluacion.tex`). Es la copia pública de lo que la memoria fija sobre OE2, OE3 y OE4 antes de implementarlos: qué se va a medir y con qué criterio se dará por cumplido.

> **Datos y vigencia.** Texto de la memoria en `prerregistro-v1` (commit `cf5f3d9`, 26 de septiembre de 2026) y en `prerregistro-v2` (commit `34ed8ff`, 21 de noviembre de 2026), transcrito el 8 de diciembre de 2026. No lleva ningún resultado: las celdas de resultado están vacías en las dos versiones. La versión vigente es la última de este fichero. Si el diseño cambia, se añade aquí una versión nueva antes de medir (ver «Regla para los cambios»).

## Qué es y qué no es

El trabajo tiene cuatro objetivos. OE1, el servidor MCP, está implementado y desplegado, y lo que se ha medido de él y lo que falta está en la memoria y en [`docs/mcp/README.md`](../mcp/README.md). OE2 (mapeo de obligaciones a controles y evidencias), OE3 (comprobación en integración continua, opcional) y OE4 (validación comparativa) no se han ejecutado. Para que sus criterios no puedan ajustarse a la vista de los resultados, la memoria los escribió antes, con las celdas de resultado vacías. Este fichero copia ese texto fuera del repositorio de la memoria, que no es público.

No es un registro previo depositado en un registro de terceros (OSF, AsPredicted o similar). Es una copia hecha por el propio autor, con las limitaciones que siguen.

## Límites

Conviene leerlos antes de citar este fichero como prueba de nada.

1. **Las fechas del repositorio de la memoria no se pueden comprobar desde fuera.** Ese repositorio es local y no tiene ningún remoto (`git remote` no devuelve nada el 8 de diciembre de 2026). Las fechas de sus commits y de sus etiquetas las pone el reloj del equipo del autor, y un tercero no tiene con qué contrastarlas.
2. **La etiqueta de la primera versión es posterior a su commit.** `prerregistro-v1` es una etiqueta anotada creada el 20 de noviembre de 2026 sobre un commit del 26 de septiembre de 2026. Su mensaje lo dice: «Etiqueta creada el 20/11/2026; el resultado principal de OE4 se fijó ese día y no está en este commit». Entre las dos fechas se desplegó y se midió OE1.
3. **La etiqueta de la segunda versión no lleva fecha propia.** `prerregistro-v2` es una etiqueta ligera: apunta al commit `34ed8ff`, del 21 de noviembre de 2026, y no guarda ni autor ni fecha de creación. El fichero de la referencia en el disco es del 8 de diciembre de 2026.
4. **La primera fecha que un tercero puede comprobar es la de la publicación de este fichero en GitHub**, en <https://github.com/gustavintavo8/legaldev>. No es la del commit que lo añade, que también la pone el equipo del autor, sino la de su llegada al repositorio público. Esa llegada no la fecha git, sino el servidor de GitHub: se ve en la vista «Activity» de la rama (<https://github.com/gustavintavo8/legaldev/activity>) y en la API de actividad del repositorio (`GET /repos/gustavintavo8/legaldev/activity`, campo `timestamp` de cada *push*). **El 9 de diciembre de 2026 todavía no ha llegado:** el fichero está en la rama local `feat/mcp-server`, y en GitHub `main` y `feat/mcp-server` siguen en `23b6d5b` (`git ls-remote origin`), que no lo contiene. Hasta que el autor suba la rama, este fichero no ancla nada, y hay que subirla antes de ejecutar ningún experimento de OE2 a OE4. Todo lo anterior a esa fecha descansa en la palabra del autor y en el repositorio de la memoria, que se entrega con el TFG.
5. **Lo que el autor ya conocía al escribir cada versión.** En las dos versiones estaban medidos los 13 casos de desarrollo del prototipo, sobre los que se ajustaron las reglas y el umbral, y el 0,9 % de fragmentos de la UE con artículo. En la segunda estaban además los resultados de OE1 y una valoración del autor de las obligaciones de un informe real de producción con la escala de dos ejes (apartado `sec:res-consulta` de la memoria). Esa valoración es un uso de la escala sobre un informe, no un resultado de OE4: no hay conjunto de prueba, ni líneas base ejecutadas, ni revisor externo.
6. **No se ha ejecutado ningún experimento de OE2 a OE4.** En este repositorio, [`eval/`](../../eval/) tiene el esqueleto del código y las guías; `eval/cases/acotado/` solo tiene su `README.md`, sin ningún caso, y `eval/runs/` está vacío. El conjunto de prueba no existe todavía, así que tampoco existe su huella.
7. **La segunda versión es un resumen de la primera, no un diseño nuevo.** La memoria se recortó a 100 páginas en noviembre de 2026 y el diseño de OE4 pasó de unas páginas de los Documentos técnicos a un apartado y una figura. Donde la segunda versión dice menos que la primera, no consta que se haya querido retirar nada; el apartado «Qué cambió entre la v1 y la v2» lo detalla.

## Procedencia

| Versión | Etiqueta | Tipo | Commit | Fecha del commit | Fecha de la etiqueta |
|---|---|---|---|---|---|
| v1 | `prerregistro-v1` | Anotada (objeto `ac434b5afbb101e8d2f17d2822e377ca491cee8b`) | `cf5f3d9c0f323af0e60fbfb204d37e4d33e1b32d` | 2026-09-26T02:34:36+02:00 | 2026-11-20T19:39:56+01:00 |
| v2 | `prerregistro-v2` | Ligera (sin objeto ni fecha propios) | `34ed8ffaa63f00f51d37d1c66f800a8b0e54a77d` | 2026-11-21T02:31:23+01:00 | No consta; fichero de la referencia del 2026-12-08T02:50:40+01:00 |

Mensaje de la etiqueta `prerregistro-v1`, literal:

> Registro previo: medidas y criterios de OE2 a OE4 fijados antes de implementar (tablas de 06-resultados: CA-10 al 30 % y al 80 %, S frente a B1-B3, kappa, PI7 y PI8), junto con la primera tabla de criterios de OE1. Etiqueta creada el 20/11/2026; el resultado principal de OE4 se fijó ese día y no está en este commit.

El resultado principal de OE4 entra en la memoria en el commit `96a118b` (2026-11-20T21:57:10+01:00), el primero en el que `capitulos/06-resultados.tex` contiene la frase «El resultado principal se fijó». Ese commit está entre las dos etiquetas, y el texto llega sin cambios a `prerregistro-v2`.

Huella SHA-256 de cada fichero fuente en cada etiqueta, calculada con `git show <etiqueta>:<ruta> | sha256sum` en el repositorio de la memoria (`core.autocrlf=false`), junto con el identificador del objeto en Git y el tamaño en bytes:

| Etiqueta | Fichero | Objeto Git | Bytes | SHA-256 |
|---|---|---|---|---|
| `prerregistro-v1` | `capitulos/06-resultados.tex` | `de13c3c008c1` | 20144 | `5cbc41779bf61bf0803ba564e3ee963c9dbabd27261eb6ff2a7d190a4ce662af` |
| `prerregistro-v1` | `capitulos/20-requisitos.tex` | `5b3e71be2bdb` | 37274 | `35bf93baedf8bf9030e1dc20c578926746ed0b7376b157cbb127579d3fb7bb71` |
| `prerregistro-v1` | `capitulos/24-pruebas.tex` | `7416cb5833c3` | 83876 | `154bf9045f3676ebe64798bef36d515d0280b8ce4667bd65d92520eb6b9c25d6` |
| `prerregistro-v1` | `datos/cifras.tex` | `5e4250e10ad9` | 22730 | `9068e0dc0a7eabb4c2be99e21c833ca61c82d1f7d836b6ca7b1b17d0fc1e4946` |
| `prerregistro-v2` | `capitulos/06-resultados.tex` | `18ac31f633d4` | 21558 | `66e545135246a8ae0df6a7eefc24ec6bf8aaee139f9b794399710d902ab63924` |
| `prerregistro-v2` | `capitulos/20-requisitos.tex` | `fd7112583332` | 15574 | `64a3d4054a97682d5d5f804f6d2f2a7dd2e2c3f91422d8b97ea792eeed279829` |
| `prerregistro-v2` | `capitulos/24-pruebas.tex` | `3dbefa1e44f7` | 25301 | `adee82930ecdce514e7dad8065a3308df243b8ddebfabd20c6639066abd94e45` |
| `prerregistro-v2` | `figuras/tikz/f08-diseno-evaluacion.tex` | `bb65ae8bf42c` | 3392 | `a118f55ed8938f0575d2d291bcd6a56562c9114328769473da74ebcb4847a057` |
| `prerregistro-v2` | `datos/cifras.tex` | `0edc683d3602` | 35526 | `ccc3fc1dd2cf0137e6024295e92e72b60d0925cfbeb9d92ca017d826a1592a58` |
| `prerregistro-v2` | `datos/extra/cifras-06-resultados.tex` | `42c44daeafbc` | 4620 | `6511a8e0cd98114d0ba051307cff7f2090dc4703ade1e9df3399259bd2ec8bfd` |

`figuras/tikz/f08-diseno-evaluacion.tex` y `datos/extra/cifras-06-resultados.tex` no existen en `prerregistro-v1`. Los ficheros de `datos/` son los que dan valor a las macros del texto (ver «Cómo se ha transcrito»).

Estas huellas son un compromiso, no una prueba que se pueda comprobar hoy desde fuera: quien reciba el repositorio de la memoria, o esos ficheros, puede calcularlas y ver que coinciden con las publicadas aquí. El hash de cada commit fija además el contenido de todo su árbol.

## Cómo se ha transcrito

El texto se ha pasado de LaTeX a Markdown de forma mecánica y sin corregir nada, tampoco lo que hoy se escribiría de otro modo. Cada bloque citado (con `>`) es texto literal de la memoria en esa etiqueta, con estas conversiones:

- Se quita el marcado de LaTeX: la negrita y la cursiva pasan a las de Markdown, `\codigo{…}` a código, `~` a espacio, `--` a «–» y `---` a «—».
- Las macros de cifras se sustituyen por su valor en esa etiqueta, que es el mismo en las dos: `\evalCasos` = 13, `\resArtUEPct` = 0,9 %, `\umbralRelevancia` = 0,40, `\mcpRevision` = 2026-07-28. En la segunda, `\commitPrerregistro` = `cf5f3d9` y `\fechaPrerregistro` = 26/09/2026.
- Las celdas de resultado vacías, que la memoria imprime con la macro `\pendcelda`, figuran como `[pend.]`, y las notas de trabajo pendiente (`\pendiente{…}`), como `[PENDIENTE: …]`.
- Las referencias cruzadas no se resuelven: figuran con la etiqueta de LaTeX entre corchetes, como en «tabla [`tab:res-oe2`]». Las citas bibliográficas figuran como «[cita: clave]».
- Las tablas conservan sus filas y columnas; los pies de tabla van debajo, como párrafo. Las filas de sección de una tabla figuran en cursiva en la primera celda.
- Los títulos de apartado que encabezan cada bloque de este fichero no son de la memoria. Los subtítulos en negrita del diseño de la v1 sí lo son.

No se copia lo que no fija medidas ni criterios de OE2 a OE4: los resultados y criterios de OE1, el resto de requisitos y pruebas y, de la v1, el apartado de amenazas a la validez (`sec:pru-amenazas`). En la v2 el párrafo equivalente está dentro del apartado de OE4 y se copia con él.

## Versión 1: `prerregistro-v1` (commit `cf5f3d9`, 26 de septiembre de 2026)

### v1. OE2: mapeo a controles y evidencias

`capitulos/06-resultados.tex`, apartado de OE2 y tabla `tab:res-oe2`:

> OE2 corresponde a la segunda aportación: una tabla versionada de trazabilidad artículo → obligación tipificada → control ISO/IEC 27001 / medida ENS → evidencia, aplicada de forma determinista (no la decide el modelo de lenguaje). El ENS interviene aquí como catálogo de medidas de su Anexo II, no como norma aplicable al proyecto (capítulo [`cap:arquitectura`]). La primera fila de la tabla [`tab:res-oe2`] es el requisito previo que impone el apartado [`sec:res-articulo`]; la especificidad evita que la cobertura se infle asignando todas las obligaciones a controles genéricos como A.5.31 (requisitos legales) o A.5.34 (privacidad y protección de la información de identificación personal).
>
> | Medida | Criterio | Resultado |
> |---|---|---|
> | Metadato de artículo | Fragmentos de las normas de la UE con artículo tras corregir el segmentador y reindexar (hoy 0,9 %) | [pend.] |
> | Tabla de trazabilidad | Entradas artículo → obligación tipificada → control o medida, con versión y justificación por entrada | [pend.] |
> | Cobertura | Obligaciones tipificadas del conjunto de prueba con al menos un control del Anexo A o una medida del Anexo II del ENS | [pend.] |
> | Especificidad | Controles y medidas distintos alcanzados; obligaciones asignadas solo a controles genéricos | [pend.] |
> | Sin control técnico | Obligaciones registradas como «sin control técnico aplicable», con su justificación (CA-10: como máximo el 30 %) | [pend.] |
> | Validación externa | Muestra valorada por una persona con perfil de SGSI: adecuado, parcial o inadecuado (CA-10: al menos el 80 % adecuado) | [pend.] |
> | Evidencias | Validan contra su esquema, incluyen las versiones del corpus y del mapeo y el modelo, y se reproducen idénticas a partir del mismo informe | [pend.] |
>
> Resultados del mapeo a controles y de las evidencias (OE2).
>
> *Nota:* [PENDIENTE: Resultados de OE2: segmentador corregido y corpus reindexado, tabla de trazabilidad, cobertura, especificidad, validación de la muestra y validación de las evidencias (paquetes PT10, PT3 y PT7).]

### v1. OE3: comprobación en integración continua (opcional)

`capitulos/06-resultados.tex`, apartado de OE3 y tabla `tab:res-oe3`:

> OE3 corresponde a la cuarta aportación: de forma opcional, la comprobación en integración continua. Si se ejecuta o no se decide el 1 de marzo de 2027, según el avance de los demás paquetes (capítulo [`cap:metodologia`]). La tabla [`tab:res-oe3`] recoge sus resultados.
>
> | Medida | Criterio | Resultado |
> |---|---|---|
> | Decisión de alcance | Ejecución o descarte del paquete PT6 el 1 de marzo de 2027 | [pend.] |
> | Declaración incumplidora | En un repositorio de ejemplo que declara datos personales sin política de privacidad, el trabajo falla y publica el motivo | [pend.] |
> | Declaración conforme | En un repositorio de ejemplo conforme, el trabajo termina con éxito y publica las obligaciones y los controles | [pend.] |
>
> Resultados de la comprobación en integración continua (OE3, opcional).
>
> *Nota:* [PENDIENTE: Decisión sobre el alcance opcional y, si se ejecuta, resultados de la acción de CI (paquete PT6).]

### v1. OE4: tablas de resultados

`capitulos/06-resultados.tex`, apartado de OE4 y tablas `tab:res-oe4-comp` y `tab:res-oe4-otros`:

> OE4 corresponde a la tercera aportación: una evaluación que separa desarrollo (los 13 casos actuales) y prueba (un conjunto nuevo, congelado antes de ejecutarlo), compara el sistema con tres líneas base (modelo sin recuperación, recuperación sin reglas y solo reglas), incluye validación externa, mide con qué exactitud rellena el cuestionario un asistente real y compara las citas de sus respuestas con LegalDev y sin él. La tabla [`tab:res-oe4-comp`] compara el sistema híbrido S con las tres líneas base sobre el conjunto de prueba, acotado a RGPD, LOPDGDD, LSSI y cookies; la tabla [`tab:res-oe4-otros`] reúne el resto de las medidas.
>
> | Configuración | Recall | Precisión | F1 | Citas verificadas | Obligaciones correctas |
> |---|---|---|---|---|---|
> | B1 (sin recuperación) | [pend.] | [pend.] | [pend.] | [pend.] | [pend.] |
> | B2 (sin reglas) | [pend.] | [pend.] | [pend.] | [pend.] | — |
> | B3 (solo reglas) | [pend.] | [pend.] | [pend.] | [pend.] | — |
> | S (híbrido) | [pend.] | [pend.] | [pend.] | [pend.] | [pend.] |
>
> Evaluación comparativa del sistema híbrido frente a las líneas base (OE4).
>
> *Nota:* recall, precisión y F1 a nivel de normativa sobre las cuatro fuentes anotadas; las citas de B1 se verifican contra el corpus completo; la corrección de las obligaciones la valora el revisor externo en S y en los informes de B1 de 8 a 10 cuestionarios (apartado [`sec:pru-validacion`]). [PENDIENTE: Resultados de la evaluación comparativa de S frente a B1–B3 sobre el conjunto de prueba (paquetes PT4, PT5 y PT7).]
>
> | Medida | Criterio | Resultado |
> |---|---|---|
> | Conjunto de prueba | Entre 40 y 60 casos, congelados con su *hash* antes de la primera ejecución | [pend.] |
> | Acuerdo autor–revisor | Kappa de Cohen por eje (jurídico y de respaldo; ponderada en el de respaldo) | [pend.] |
> | PI7 | Exactitud por campo del cuestionario que infiere un asistente real y efecto en el recall | [pend.] |
> | PI8 | Asistente sin LegalDev frente a asistente con LegalDev vía MCP: citas inexistentes o no verificables (medida automática) y obligaciones sin respaldo (valoración humana) | [pend.] |
> | Umbral de relevancia | Revisión del umbral 0,40 sobre el conjunto de prueba | [pend.] |
>
> Otras medidas de la validación (OE4).
>
> *Nota:* [PENDIENTE: Resultados de OE4: congelación del conjunto de prueba, acuerdo con el revisor, PI7, PI8 y revisión del umbral (paquetes PT4, PT5 y PT7).]

### v1. OE4: diseño de la evaluación

`capitulos/24-pruebas.tex`, apartado `sec:pru-extendida`, desde las preguntas de investigación hasta la tabla del plan de análisis (`tab:pru-estratos`, `tab:pru-escala` y `tab:pru-ext-plan`):

> **Preguntas de investigación**
>
> - **PI1.** ¿Identifica el sistema híbrido S la normativa aplicable y redacta obligaciones mejor que un modelo sin recuperación, y con qué tasa de citas inexistentes cada uno?
> - **PI2.** ¿Qué aportan las reglas sobre la recuperación semántica, y la recuperación sobre las reglas, a nivel de normativa y, sobre todo, de fragmento?
> - **PI3.** ¿Qué fracción de las obligaciones es jurídicamente correcta y está respaldada por su cita, según un revisor con formación jurídica?
> - **PI4.** ¿Qué fracción de las citas es literal, y cómo se reparten las no verificadas entre alteraciones reales y limitaciones del verificador?
> - **PI5.** ¿Qué cobertura y qué especificidad alcanza el mapeo obligación → control o medida, y considera adecuado el control asignado un revisor con perfil de SGSI?
> - **PI6.** ¿Devuelve el servidor MCP los mismos fragmentos, en el mismo orden, que la API REST; cumple el contrato de la revisión 2026-07-28 (descubrimiento, versión por petición, cabeceras, `resultType`, listado, invocación y errores); y responde dentro del tiempo de espera de al menos dos clientes reales y de MCP Inspector, en frío y en caliente?
> - **PI7.** ¿Con qué exactitud infiere un asistente real, campo a campo, el cuestionario a partir de un repositorio, y cuánto cambia el recall de S con el cuestionario inferido frente al anotado?
> - **PI8**. ¿Responde mejor un asistente con LegalDev vía MCP que el mismo asistente sin él, en citas inexistentes, obligaciones sin respaldo y errores jurídicos?
>
> PI1 a PI4 corresponden a la comparación y a la validación externa; PI5, al mapeo; PI6, al servidor MCP; PI7 y PI8 miden lo que la integración en el asistente cambia, que es el eje del trabajo: si las reglas dependen del cuestionario y el cuestionario lo rellena un modelo, su exactitud limita la del sistema.
>
> **Conjuntos de desarrollo y de prueba**
>
> Los 13 casos de la batería son el conjunto de desarrollo: sobre ellos se ajustan reglas, umbral y *prompts*. El conjunto de prueba son entre 40 y 60 casos nuevos, que no incluyen los de desarrollo, anotados desde la norma y no desde las reglas: la guía de anotación se escribe antes de ver ninguna salida del sistema y fija criterios para los casos dudosos (por ejemplo, la LSSI en un servicio sin actividad económica o las cookies cuya finalidad no se describe), recogidos en el anexo [`anexo:guia`]. El YAML y la guía se congelan, y su *hash* SHA-256 se publica aquí antes de la primera ejecución de S [PENDIENTE: *hash* SHA-256 del conjunto de prueba y de la guía de anotación congelados, publicado antes de la primera ejecución]. Si después de ver resultados se cambia una regla, el cambio se informa como una ejecución nueva y se conserva la anterior. La anotación se acota a RGPD, LOPDGDD, LSSI y la guía de cookies, las fuentes con obligaciones mejor definidas y con listas de comprobación oficiales [cita: aepd-cumplimiento]; las demás normativas que el sistema recupere no cuentan ni como acierto ni como error. Cada caso se anota a dos niveles: normativa (aplica, no aplica o dudosa, con justificación) y fragmento (artículos o apartados pertinentes).
>
> El conjunto combina cuatro bloques:
> - **Núcleo combinatorio.** Repartir casos por valores marginales de cada campo no garantiza que aparezcan las interacciones entre campos, y cubrir todas las combinaciones es imposible con 40–60 casos. Se usa un diseño por pares (*pairwise*) sobre los factores de la tabla [`tab:pru-estratos`], que cubre al menos una vez cada pareja de niveles de dos factores; los fallos de software estudiados por Kuhn et al. se debían a combinaciones de pocas condiciones [cita: kuhn2004interactions]. El mínimo teórico es el producto de los dos factores con más niveles (5 × 4 = 20 casos), y el conjunto concreto lo genera PICT [cita: pict-repo] con la restricción de que el tipo de IA solo existe si hay IA.
> - **Casos adversos a las reglas** (10–15), en los que la semántica del campo y la aplicabilidad divergen: una aplicación móvil que guarda identificadores en el terminal para analítica y declara `usa_cookies=false`, aunque el art. 22.2 de la LSSI se refiere a cualquier dispositivo de almacenamiento y recuperación de datos [cita: lssi]; una API B2B de pago sin acceso público ni cookies, que no activa la regla de la LSSI; o datos personales declarados «ninguno» en un proyecto cuya descripción trata datos de empleados. Sin ellos, S y B3 coincidirían por construcción en tres de las cuatro fuentes anotadas (RGPD, LSSI y guía de cookies, que se inyectan por regla) y solo se distinguirían en la LOPDGDD, que no tiene inyección: B3 nunca la recupera y en S depende de la búsqueda.
> - **Fuera de dominio y límite**: dominios lejanos, descripciones ambiguas e inyección de instrucciones en la descripción.
> - **Proyectos reales** (5–10) con repositorio público, que aportan validez externa y sirven también para PI7.
>
> | Factor (campos) | Niveles | N.º |
> |---|---|---|
> | Tipo de proyecto | aplicación web, API, aplicación móvil, SaaS, comercio electrónico | 5 |
> | Datos personales | ninguno; identificativos; categorías especiales (salud, biométricos); financieros | 4 |
> | Inteligencia artificial | sin IA; generativa; agentes; otra (recomendación, clasificación, visión) | 4 |
> | Responsable | empresa; persona física colegiada; persona física no colegiada | 3 |
> | Monetización | ninguna; pago (suscripción, pago único, *freemium*); publicidad o *marketplace* | 3 |
> | Usuarios registrados, acceso público, cookies, menores, transferencias, contenido digital | sí o no (seis factores) | 2 |
>
> Factores y niveles del núcleo combinatorio del conjunto de prueba. La comunidad autónoma y los usuarios de la UE se rotan fuera del diseño por pares.
>
> **Sistemas comparados**
>
> Se comparan cuatro configuraciones con el mismo cuestionario, el mismo índice y el mismo modelo de lenguaje a temperatura 0:
> - **B1, modelo sin recuperación.** El *prompt* de S no sirve: ordena incluir solo obligaciones respaldadas por los fragmentos recuperados y no inventar de memoria, de modo que B1 tendría que devolver un informe vacío o incumplirlo. B1 usará un *prompt* propio, con la misma estructura de salida, que pida citar el artículo y el texto que el modelo recuerde, y que se publicará en el repositorio. Sus citas se verifican contra el corpus completo (13 756 fragmentos), lo que da la tasa de citas inexistentes de B1 frente a la de S.
> - **B2, RAG sin reglas:** búsqueda vectorial, recorte y reordenador, sin búsquedas auxiliares, exclusiones ni inyecciones.
> - **B3, solo reglas:** el contexto lo forman solo los fragmentos de las normativas que activan las inyecciones, sin búsqueda semántica principal.
> - **S, sistema híbrido**, invocado por la API REST y por la herramienta `analizar_proyecto` (PI6).
>
> B1 responde a PI1; B2 y B3 aíslan las dos mitades del sistema (PI2). Como la temperatura 0 no garantiza por sí sola salidas idénticas en un servicio remoto, cada configuración se ejecuta entre tres y cinco veces y se informa la variación entre repeticiones. En cada ejecución se registran `llm_model`, `corpus_version`, los *tokens* de entrada y salida y la latencia; antes de lanzar la tanda se mide el consumo de *tokens* por informe frente a la cuota del plan gratuito.
>
> **Métricas y escala de valoración**
>
> - **Normativa**: recall, precisión y F1 por caso sobre las cuatro fuentes anotadas, en dos variantes: presencia en el contexto (la de la ecuación [`eq:pru-metricas`], con la precisión |E_c ∩ R_c|/|R_c|) y `normativas_detectadas`, que es lo que ve el usuario.
> - **Fragmento**: rango recíproco medio (MRR) del primer fragmento pertinente de cada normativa aplicable y precisión del contexto. Es el nivel que puede discriminar en PI2 y el que permite evaluar el reordenador, BM25 o modelos de *embeddings* alternativos.
> - **Obligación** (juicio humano): los dos ejes de la tabla [`tab:pru-escala`]. La escala de cinco valores anterior mezclaba ambos: una obligación puede ser correcta y no estar respaldada por su cita.
> - **Cita**: proporción verificada y, para las no verificadas, clasificación manual en «abarca dos fragmentos», «alteración en los extremos», «alteración interior» y «cita inexistente».
> - **Mapeo** (PI5): cobertura (obligaciones tipificadas con al menos un control o medida), proporción «sin control técnico aplicable» y sin tipificar, y *especificidad*: obligaciones con al menos un control no genérico y número de controles por obligación. Los controles A.5.31 (requisitos legales) y A.5.34 (privacidad y protección de la información de identificación personal) sirven para casi cualquier obligación, y sin esta métrica inflarían la cobertura.
> - **Cuestionario inferido** (PI7): exactitud por campo (acierto en booleanos y enumeraciones; índice de Jaccard en los tipos de datos personales) y diferencia de recall entre el cuestionario inferido y el anotado.
> - **Coste**: *tokens* y latencia por configuración y, para S, por vía (REST o MCP).
>
> | Eje | Valor | Criterio |
> |---|---|---|
> | Jurídico | Correcta | La obligación aplica al proyecto descrito y recae sobre el sujeto correcto. |
> |  | Sobreaplicada | Existe, pero no aplica al proyecto tal como se describe (exceso de prudencia). |
> |  | Sujeto erróneo | Existe, pero recae sobre otro sujeto (por ejemplo, el proveedor del modelo y no quien lo integra). |
> |  | Incorrecta | No existe o contradice la norma. |
> | Respaldo | Respalda | La cita contiene la obligación o su supuesto de hecho. |
> |  | Parcial | La cita es pertinente, pero la obligación exige más de lo que dice o se apoya solo en un considerando o en la exposición de motivos. |
> |  | No respalda | La cita no guarda relación con la obligación, aunque sea literal. |
>
> Escala de valoración de obligaciones en dos ejes. La adecuación de la acción técnica se anota como comentario.
>
> **Protocolo de validación externa**
>
> Se seleccionarán entre 15 y 20 informes de S y, para 8 a 10 de sus cuestionarios, los informes de B1; la comparación con B1 forma parte del protocolo, no es opcional. Antes de la revisión se eliminan las secciones «Cobertura del análisis» y «Verificación de citas», que delatan la configuración, y los informes se presentan en orden aleatorio. Una persona con formación jurídica en derecho digital valora cada obligación en los dos ejes sin saber qué configuración la generó; el autor hace lo mismo de forma independiente, y se calcula la kappa de Cohen [cita: cohen1960kappa] por eje, ponderada en el de respaldo, que es ordinal. La muestra del mapeo la valora una persona con perfil de SGSI (implantación o auditoría de ISO/IEC 27001), no el revisor jurídico, porque lo que se juzga es un control, no una norma. Si no se consigue revisor, se presenta la valoración del autor con esa limitación explícita.
>
> **PI7 y PI8: el asistente como usuario**
>
> Vía MCP, el cuestionario no lo rellena una persona, sino el modelo del anfitrión a partir de la conversación y del repositorio. Para PI7 se tomarán entre 8 y 10 repositorios (los proyectos reales del conjunto de prueba y otros de ejemplo), cuyo cuestionario anota el autor a partir del código y la documentación con la misma guía. En al menos un anfitrión real con LegalDev registrado se pide un análisis de cumplimiento del proyecto y se registra, en el cliente, el cuestionario que el asistente envía en `tools/call`; los registros del servidor no sirven, porque no guardan la descripción (RNF-04 y RNF-15). Se mide la exactitud por campo y, emparejado por repositorio, el recall de S con el cuestionario inferido frente al anotado. PI8 repite las mismas peticiones en el mismo anfitrión sin LegalDev y compara las respuestas en dos niveles. La medida automática, que forma parte del núcleo porque reutiliza el verificador de citas, cuenta en cada respuesta las citas inexistentes o no verificables contra el corpus completo. La valoración humana con la escala de dos ejes, que es la parte recortable, se hace sobre las respuestas sin las trazas de invocación de herramientas.
>
> **Análisis estadístico**
>
> Todas las comparaciones son emparejadas (mismos casos o repositorios). Para resultados binarios por caso (por ejemplo, recall completo) se usa la prueba exacta de McNemar [cita: mcnemar1947], que solo depende de los pares discordantes; para métricas continuas por caso (recall, precisión, MRR, precisión del contexto), la prueba de rangos con signo de Wilcoxon [cita: wilcoxon1945], con el tamaño del efecto (diferencia media emparejada) y su intervalo de confianza del 95 % por *bootstrap* [cita: efron1979bootstrap]. Como las obligaciones están anidadas en informes, las proporciones a nivel de obligación se estiman con *bootstrap* por informe, remuestreando informes completos. La familia de comparaciones de cada métrica principal (S frente a B1, B2 y B3) se corrige con el procedimiento de Holm [cita: holm1979]. Las métricas principales se fijan en el documento congelado; con 40–60 casos la potencia es limitada, y las diferencias pequeñas se informan como no concluyentes. La tabla [`tab:pru-ext-plan`] resume el plan y dónde se informará cada resultado.
>
> | PI | Métrica principal | Contraste o estimación | Resultados |
> |---|---|---|---|
> | PI1 | Recall y precisión de normativa; citas inexistentes (B1 contra el corpus completo) | Wilcoxon; McNemar exacto; Holm | tabla [`tab:res-oe4-comp`] |
> | PI2 | MRR y precisión del contexto; recall y precisión de normativa (S, B2, B3) | Wilcoxon; Holm | tabla [`tab:res-oe4-comp`] |
> | PI3 | Obligaciones correctas y respaldadas (dos ejes) | *Bootstrap* por informe; kappa por eje | tabla [`tab:res-oe4-comp`], tabla [`tab:res-oe4-otros`] |
> | PI4 | Citas verificadas y clasificación de las no verificadas | *Bootstrap* por informe | tabla [`tab:res-oe4-comp`] |
> | PI5 | Cobertura, especificidad y adecuación del control | Proporciones con intervalo | tabla [`tab:res-oe2`] |
> | PI6 | Identidad y orden de fragmentos; PP-01 a PP-08 y PP-13 a PP-18; latencia p50/p95 | Pasa o no pasa; percentiles | tabla [`tab:res-oe1`] |
> | PI7 | Exactitud por campo; diferencia de recall | Wilcoxon por repositorio | tabla [`tab:res-oe4-otros`] |
> | PI8 | Citas inexistentes y obligaciones sin respaldo, con y sin LegalDev | McNemar exacto; Wilcoxon | tabla [`tab:res-oe4-otros`] |
>
> Plan de análisis de las preguntas de investigación.

### v1. Criterios de aceptación CA-08, CA-10 y CA-11

`capitulos/20-requisitos.tex`, filas de la tabla de criterios de aceptación y el párrafo que la sigue (CA-09 es de OE1 y no se copia):

> | Id | Criterio | Requisitos |
> |---|---|---|
> | CA-08 | Una persona con formación jurídica valida la calidad de los informes (corrección de las obligaciones extraídas y de su interpretación) sobre una muestra de 15 a 20 informes, con el protocolo del capítulo [`cap:pruebas`]. | RF-08, RF-09 |
> | CA-10 | Sobre las obligaciones tipificadas del conjunto de prueba: todos los identificadores del mapeo existen en el catálogo y cada evidencia valida contra su esquema; como máximo el 30 % de las obligaciones queda como «sin control técnico aplicable», cada una con su justificación; y en una muestra revisada por una persona con perfil de SGSI (responsable de seguridad o auditor), al menos el 80 % de las entradas, incluidas las marcadas «sin control», se consideran adecuadas. | RF-26, RF-27, RNF-17 |
> | CA-11 | En un repositorio de ejemplo cuyo `legaldev.yml` declara datos personales sin política de privacidad, la acción termina con fallo y publica el motivo; con la política declarada, termina con éxito. | RF-28 |
>
> Criterios de aceptación.
>
> CA-01 a CA-07 se refieren al punto de partida y CA-08 a CA-11 a las aportaciones del TFG. CA-01 es una comprobación de regresión, no una evaluación: las reglas se ajustaron sobre esos mismos casos, así que no mide la generalización, que corresponde al conjunto de prueba de OE4. CA-09 compara salidas deterministas porque el texto del informe depende del modelo de lenguaje y la caché compartida haría trivial la igualdad. Los umbrales de CA-10 se fijan antes de la primera ejecución y no se ajustan a la vista de los resultados: el máximo de «sin control» impide cumplir el criterio marcando así todas las obligaciones y la revisión externa impide cumplirlo con controles genéricos; la especificidad del mapeo se mide aparte (capítulo [`cap:pruebas`]).

### v1. Pruebas previstas PP-09 a PP-12

`capitulos/24-pruebas.tex`, filas de la tabla `tab:pru-propuestas`:

> | Id | Prueba | Nivel | Criterio de éxito | Req. |
> |---|---|---|---|---|
> | *Mapeo y evidencias (OE2)* |  |  |  |  |
> | PP-09 | Tabla de mapeo | Datos | Todos los identificadores de controles y medidas existen en el catálogo; cada entrada tiene normativa, artículos y justificación; los rangos de artículos de una normativa no se solapan. | RF-26, RNF-17 |
> | PP-10 | Esquema de las evidencias | Unitaria | Cada evidencia valida contra su esquema JSON, incluye las versiones del corpus y del mapeo y el modelo, y se reproduce idéntica a partir del mismo informe. | RF-27 |
> | *Comprobación en CI (OE3, opcional)* |  |  |  |  |
> | PP-11 | Declaración incumplidora | Extremo a extremo | En un repositorio de ejemplo que declara datos personales sin política de privacidad, el trabajo falla y publica el motivo. | RF-28 |
> | PP-12 | Declaración conforme | Extremo a extremo | En un repositorio de ejemplo conforme, el trabajo termina con éxito y publica obligaciones y controles. | RF-28 |
>
> Pruebas previstas de los componentes propuestos.

## Versión 2: `prerregistro-v2` (commit `34ed8ff`, 21 de noviembre de 2026)

### v2. Declaración del registro

`capitulos/06-resultados.tex`, primer párrafo del capítulo:

> OE1 está implementado y desplegado en producción. De sus criterios falta probar a mano VS Code, Cursor y, por stdio, Claude Code, y medir la serie de latencia por REST. PP-18, la prueba de inyección indirecta, se cumple en la muestra medida. Las medidas de OE2 a OE4 y sus criterios se fijaron antes de implementar, como en un registro previo, para que no pudieran ajustarse a la vista de los resultados. Constan en la etiqueta `prerregistro-v1` de esta memoria, en el commit `cf5f3d9` del 26/09/2026. Sus celdas siguen vacías. Las cifras proceden de las ejecuciones guardadas en `datos/` y del repositorio [cita: legaldev-repo], y el procedimiento de cada medición está en el capítulo [`cap:pruebas`] de los Documentos técnicos.

### v2. OE2 y tabla de criterios de OE2 a OE4

`capitulos/06-resultados.tex`, apartado de OE2 y tabla `tab:res-criterios`:

> La cadena de OE2, que va de un artículo a una evidencia, está en la figura [`fig:cadena-trazabilidad`] de los Documentos técnicos. Su código es solo un esqueleto y necesita antes el segmentador corregido (apartado [`sec:res-articulo`]). Sus criterios están en la tabla [`tab:res-criterios`], con los de OE3 y OE4. La especificidad impide inflar la cobertura con controles genéricos como A.5.31 (requisitos legales) o A.5.34 (privacidad).
>
> | Medida | Criterio | Resultado |
> |---|---|---|
> | *OE2. Mapeo a controles y evidencias* |  |  |
> | Metadato de artículo | Fragmentos de la UE con artículo tras reindexar (hoy, 0,9 %) | [pend.] |
> | Trazabilidad y evidencias | Entradas artículo → obligación → control o medida, justificadas; evidencias válidas y reproducibles (PP-10) | [pend.] |
> | Cobertura y especificidad (PI5) | Obligaciones con algún control del Anexo A o medida del ENS; controles distintos; obligaciones con solo controles genéricos | [pend.] |
> | CA-10 | Como máximo un 30 % sin control técnico; al menos un 80 % adecuado según una persona con perfil de SGSI | [pend.] |
> | *OE3. Comprobación en CI (opcional)* |  |  |
> | Alcance y acción | Decisión el 1 de marzo de 2027 y, si se ejecuta, PP-11 y PP-12 | [pend.] |
> | *OE4. Validación comparativa* |  |  |
> | Conjunto de prueba | Entre 40 y 60 casos, congelados con su *hash* antes de ejecutar | [pend.] |
> | S frente a B1–B3 | Recall, precisión y F1 de normativa; MRR y precisión del contexto; citas verificadas; obligaciones correctas y respaldadas (PI1 a PI4) | [pend.] |
> | Acuerdo autor–revisor | Kappa de Cohen por eje, ponderada en el de respaldo | [pend.] |
> | PI7 | Exactitud por campo del cuestionario inferido y efecto en el recall | [pend.] |
> | PI8 | Citas inexistentes y obligaciones sin respaldo, con LegalDev y sin él | [pend.] |
> | Umbral | Revisión del umbral 0,40 sobre el conjunto de prueba | [pend.] |
>
> Criterios de OE2 a OE4, fijados antes de implementar.

### v2. OE3

`capitulos/06-resultados.tex`, apartado de OE3:

> OE3 es opcional, y el 1 de marzo de 2027 se decide si se ejecuta (capítulo [`cap:metodologia`]). Si se ejecuta, la acción debe fallar ante un repositorio que declara datos personales sin política de privacidad y terminar con éxito ante uno conforme. Si se descarta, RF-28 y CA-11 quedan como no abordados y su programación pasa al final del capítulo [`cap:conclusiones`].

### v2. OE4: diseño y resultado principal

`capitulos/06-resultados.tex`, apartado de OE4 (`sec:res-oe4`):

> OE4 sigue el diseño de la figura [`fig:diseno-evaluacion`] y responde a ocho preguntas de investigación:
>
> - **PI1.** ¿Supera S a un modelo sin recuperación en normativa y obligaciones, y con cuántas citas inexistentes?
> - **PI2.** ¿Qué aportan las reglas a la recuperación semántica, y la recuperación a las reglas?
> - **PI3 y PI4.** ¿Qué parte de las obligaciones es correcta y respaldada, y de las citas, literal?
> - **PI5 y PI6.** ¿Qué cobertura y especificidad alcanza el mapeo? ¿Equivale el servidor MCP a la API REST y responde a tiempo (tabla [`tab:res-oe1`])?
> - **PI7 y PI8.** ¿Infiere bien el asistente el cuestionario, y mejora con LegalDev?
>
> Los casos de prueba se anotan desde la norma, con una guía previa a cualquier salida y congelada con ellos. Al núcleo combinatorio por pares (apartado [`sec:pru-extendida`] de los Documentos técnicos) se suman casos fuera de dominio, de 5 a 10 proyectos reales y de 10 a 15 adversos a las reglas, sin los que S y B3 coincidirían por construcción en las fuentes inyectadas por regla.
>
> Las cuatro configuraciones comparten cuestionario, índice y modelo a temperatura 0, y cada una se repite de tres a cinco veces. B1 cita de memoria, y sus citas se verifican contra todo el corpus. Las obligaciones se valoran con la escala de dos ejes del apartado [`sec:res-consulta`], contando aparte normas, guías de la AEPD y omisiones.
>
> El revisor externo, con formación en derecho digital, valora a ciegas los informes de S y, en 8 a 10 cuestionarios, los de B1. El autor los valora por su cuenta, y el acuerdo se mide con la kappa de Cohen [cita: cohen1960kappa]. Si no hubiera revisor, se daría la valoración del autor con esa limitación.
>
> PI7 compara en 8 a 10 repositorios el cuestionario anotado por el autor con el que envía un asistente real. PI8 repite las peticiones sin LegalDev y cuenta las citas inexistentes con el mismo verificador. Las comparaciones son emparejadas y usan las pruebas de McNemar [cita: mcnemar1947] y Wilcoxon [cita: wilcoxon1945], intervalos por *bootstrap* [cita: efron1979bootstrap] y corrección de Holm [cita: holm1979]. El resultado principal se fijó el 20 de noviembre de 2026, antes de ejecutar OE4, y es doble: el F1 de normativa de S frente a B2 y las citas inexistentes de S frente a B1. Se dará por confirmado si el intervalo *bootstrap* del 95 % de la diferencia emparejada excluye el cero, con el caso como unidad de análisis y sus repeticiones promediadas. Lo demás es exploratorio y, como la potencia es limitada, las diferencias pequeñas se darán por no concluyentes.
>
> El diseño acota las tres amenazas principales a la validez. Un conjunto nuevo y congelado evita la circularidad, y la guía previa y el revisor limitan el sesgo del autor de las reglas. Medir por fragmento y obligación impide tomar una normativa presente por una obligación correcta.

### v2. Figura del diseño de la evaluación

`figuras/tikz/f08-diseno-evaluacion.tex` (`fig:diseno-evaluacion`). Es un diagrama; se copia el texto de sus cajas, en el orden de sus tres columnas, y lo que unen sus flechas:

> **Conjuntos**
>
> - **Desarrollo.** 13 casos, solo para ajustar
> - **Prueba.** 40–60 casos nuevos, congelado con *hash*
>
> **Configuraciones**
>
> - **S**: sistema híbrido
> - **B1**: sin recuperación
> - **B2**: sin reglas
> - **B3**: solo reglas
>
> **Medida**
>
> - **Cuatro niveles.** normativa, fragmento, obligación y cita
> - **Revisor jurídico.** 15–20 informes a ciegas, κ frente al autor
>
> **El asistente como usuario.** **PI7**: ¿infiere bien el asistente el cuestionario de un repositorio? **PI8**: ¿responde mejor el asistente con LegalDev que sin él?
>
> Diseño de la evaluación de OE4: conjuntos, configuraciones, medida, PI7 y PI8.

Flechas del diagrama: una discontinua del conjunto de desarrollo a S; una del conjunto de prueba al recuadro de las cuatro configuraciones; y dos de ese recuadro a las dos cajas de medida.

### v2. Escala de dos ejes

El apartado de OE4 remite a la escala del apartado `sec:res-consulta` de `capitulos/06-resultados.tex`. De ese apartado, que da resultados de un informe real, solo se copian las dos frases que definen la escala:

> En el eje jurídico, cada una es correcta (C), sobreaplicada (S), con el sujeto erróneo (E) o incorrecta (I). En el de respaldo, su cita la respalda (R), lo hace en parte (P) o no la respalda (N).

### v2. Criterios de aceptación CA-08, CA-10 y CA-11

`capitulos/20-requisitos.tex`, filas de la tabla de criterios de aceptación:

> | Id | Criterio | Requisitos |
> |---|---|---|
> | CA-08 | Una persona con formación jurídica valida 15 a 20 informes con el protocolo de la figura [`fig:diseno-evaluacion`] de la Memoria. | RF-08, 09 |
> | CA-10 | En el conjunto de prueba, los identificadores del mapeo existen, las evidencias validan contra su esquema, como mucho el 30 % de las obligaciones queda «sin control técnico aplicable», justificado, y una persona con perfil de SGSI da por adecuadas al menos el 80 % de una muestra. Umbrales fijados antes de ejecutarlo. | RF-26, 27, RNF-17 |
> | CA-11 | Datos personales sin política: la CI falla y da el motivo; con ella, pasa. | RF-28 |
>
> Criterios de aceptación. CA-09 a CA-11 son los de OE1 a OE3, y CA-08, parte de la validación de OE4. Estado en la tabla [`tab:pru-aceptacion`].

### v2. Pruebas previstas PP-09 a PP-12 y núcleo del conjunto de prueba

`capitulos/24-pruebas.tex`, filas de la tabla `tab:pru-propuestas`:

> | Id | Prueba | Criterio de éxito | Req. |
> |---|---|---|---|
> | *Mapeo y evidencias (OE2): previstas* |  |  |  |
> | PP-09 | Tabla de mapeo | Todo control existe y cada entrada está justificada | RF-26 |
> | PP-10 | Evidencias | Validan contra su esquema y son reproducibles | RF-27 |
> | *Comprobación en CI (OE3, opcional): previstas* |  |  |  |
> | PP-11 | Incumplidora | Sin política de privacidad, falla y da el motivo | RF-28 |
> | PP-12 | Conforme | Termina y publica obligaciones y controles | RF-28 |
> | *Conjunto de prueba (OE4): previsto* |  |  |  |
> | — | Núcleo por pares | Con PICT sobre los factores; al menos 5 × 4 = 20 casos | CA-08 |
>
> Pruebas de los componentes del TFG y núcleo del conjunto de prueba de OE4.

## Qué cambió entre la v1 y la v2

Entre las dos etiquetas la memoria se recortó a 100 páginas. Lo que sigue compara los textos copiados arriba.

**Se añade**

- El resultado principal de OE4, que la v1 dejaba para más adelante («Las métricas principales se fijan en el documento congelado») y repartía por pregunta en la tabla del plan de análisis. La v2 lo fija: el F1 de normativa de S frente a B2 y las citas inexistentes de S frente a B1, confirmado si el intervalo *bootstrap* del 95 % de la diferencia emparejada excluye el cero, con el caso como unidad de análisis y sus repeticiones promediadas. Lo demás pasa a ser exploratorio.
- En OE3, la consecuencia de descartarlo: RF-28 y CA-11 quedan como no abordados.
- En las obligaciones de OE4, que se cuentan aparte normas, guías de la AEPD y omisiones.

**Se mantiene con las mismas cifras**

- CA-10: como máximo el 30 % de las obligaciones «sin control técnico aplicable» y al menos el 80 % de una muestra adecuada según una persona con perfil de SGSI.
- El conjunto de prueba de 40 a 60 casos, congelado con su *hash* antes de ejecutar; de 5 a 10 proyectos reales y de 10 a 15 casos adversos a las reglas.
- El núcleo por pares generado con PICT, con un mínimo de 5 × 4 = 20 casos. La v1 lo llama «mínimo teórico» y la v2 escribe «al menos».
- Si no hay revisor externo, se presenta la valoración del autor con esa limitación.
- Las cuatro configuraciones (S, B1, B2 y B3), con el mismo cuestionario, índice y modelo a temperatura 0, y de tres a cinco repeticiones.
- De 15 a 20 informes para el revisor externo y, en 8 a 10 cuestionarios, también los de B1; kappa de Cohen por eje, ponderada en el de respaldo.
- PI7 en 8 a 10 repositorios y PI8 con el mismo verificador.
- Las pruebas de McNemar y de Wilcoxon, los intervalos por *bootstrap* y la corrección de Holm.
- La revisión del umbral de relevancia 0,40 sobre el conjunto de prueba.
- La fecha de la decisión sobre OE3: el 1 de marzo de 2027.

**Se resume o deja de decirse**

- Las cuatro tablas de la v1 (`tab:res-oe2`, `tab:res-oe3`, `tab:res-oe4-comp` y `tab:res-oe4-otros`) pasan a ser una (`tab:res-criterios`). OE2 pasa de siete filas a cuatro: «Tabla de trazabilidad» y «Evidencias» se unen, «Cobertura» y «Especificidad» también, y «Sin control técnico» y «Validación externa» quedan en la fila de CA-10. OE3 pasa de tres filas a una, que remite a PP-11 y PP-12.
- La tabla de S frente a B1–B3, con una celda por configuración y métrica, pasa a ser una fila. La fila añade el MRR y la precisión del contexto, que en la v1 estaban en las métricas del diseño y no en la tabla. Ya no se ve que la v1 no preveía valorar las obligaciones de B2 y B3 («—» en esas dos celdas).
- El diseño de OE4 pasa del apartado `sec:pru-extendida` de `24-pruebas.tex` a un apartado de `06-resultados.tex` y a una figura. Dejan de estar en el texto: la tabla de factores y niveles del núcleo combinatorio y la restricción de que el tipo de IA solo existe si hay IA; la descripción del *prompt* propio de B1; las dos variantes de la medida de normativa (presencia en el contexto y `normativas_detectadas`); la clasificación manual de las citas no verificadas; la exactitud por campo de PI7 con el índice de Jaccard; el *bootstrap* por informe para las proporciones por obligación; lo que se registra en cada ejecución; el detalle del protocolo de validación externa (qué secciones del informe se quitan antes de la revisión y el orden aleatorio); los dos niveles de PI8, con la valoración humana como parte recortable; y la tabla del plan de análisis por pregunta.
- La escala de dos ejes pasa de una tabla con el criterio de cada valor (`tab:pru-escala`) a dos frases que solo los nombran.
- PI1 a PI8 se redactan más cortas, y PI3 con PI4, PI5 con PI6 y PI7 con PI8 se agrupan. PI6 ya no enumera el contrato de la revisión 2026-07-28 ni los clientes.
- CA-08 ya no dice qué valida la persona con formación jurídica («corrección de las obligaciones extraídas y de su interpretación») y remite a la figura. CA-10 ya no dice quién es la persona con perfil de SGSI («responsable de seguridad o auditor») ni que la muestra incluye las entradas marcadas «sin control». CA-11 ya no nombra `legaldev.yml`.
- PP-09 a PP-12 pierden la columna «Nivel» y acortan el criterio. PP-09 ya no pide que los rangos de artículos de una normativa no se solapen ni cita RNF-17. PP-10 ya no enumera las versiones del corpus y del mapeo ni el modelo.

Donde la v2 calla lo que la v1 detallaba, el detalle de la v1 es el único escrito. La memoria no dice que lo retire, pero tampoco que siga en vigor; esa ambigüedad queda abierta hasta que una versión nueva de este fichero la cierre.

## Regla para los cambios

- Si el diseño cambia antes de ejecutar (una medida, un umbral, el resultado principal, la composición del conjunto de prueba o las configuraciones), se publica aquí una versión nueva, con su procedencia, antes de medir.
- Cualquier cambio posterior a la primera ejecución se declara como desviación, aquí y en la memoria, con su motivo y con lo que se sabía al hacerlo.
- Las versiones anteriores no se borran ni se reescriben.

## Cómo se comprueba

Con el repositorio de la memoria delante:

```bash
git cat-file -t prerregistro-v1                       # tag (anotada)
git cat-file -t prerregistro-v2                       # commit (ligera)
git rev-parse 'prerregistro-v1^{commit}' 'prerregistro-v2^{commit}'
git for-each-ref --format='%(taggerdate:iso-strict)' refs/tags/prerregistro-v1
git log -1 --format=%cI prerregistro-v1               # fecha del commit
git show prerregistro-v1:capitulos/06-resultados.tex | sha256sum
git log -S'El resultado principal se fijó' --format='%h %cI' -- capitulos/06-resultados.tex
```

Sin él, solo se pueden comprobar dos cosas. Que este fichero no ha cambiado desde que se añadió: `git log --follow docs/tfg/prerregistro.md` enseña los commits que lo tocan, con fechas que pone el reloj del autor, así que esa orden no prueba cuándo llegó. Y cuándo llegó al repositorio público, que lo dice GitHub y no git (límite 4: la vista «Activity» de la rama o la API de actividad). Una copia fechada por un tercero, como una captura del fichero en bruto en Software Heritage o en la Wayback Machine, sería una segunda ancla; no se ha hecho.
