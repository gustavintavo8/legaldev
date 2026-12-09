# Batería oficial de conformidad MCP (09/12/2026)

Resultado de `npx @modelcontextprotocol/conformance` en modo servidor contra `/mcp` en local.

| Dato | Valor |
|---|---|
| Fecha | 09/12/2026 |
| Herramienta | `@modelcontextprotocol/conformance` 0.1.16 (la última publicada en npm ese día) |
| Servidor | LegalDev 0.5.3, código del commit `0472f16` de la rama `feat/mcp-server` |
| Arranque | `tools/servidor_mcp_prueba.py --modelo-simulado` en 127.0.0.1:8766, con el índice real y sin llamadas a Groq |
| Proxy | `tools/proxy_clave_mcp.py` en 127.0.0.1:8767, que añade `X-API-Key` |
| Clave | Aleatoria, solo para esta prueba. No aparece en ninguna salida guardada. |

## Por qué hace falta el proxy

`/mcp` exige `X-API-Key`. La herramienta solo recibe `--url` y no tiene ninguna opción para
añadir cabeceras. `tools/proxy_clave_mcp.py` reenvía cada petición tal como llega (también
`Host` y `Origin`) y le añade la clave. La respuesta vuelve sin cambios y en flujo. Sus
pruebas están en `tests/test_proxy_clave_mcp.py`.

Para arrancar el servidor hubo que corregir `tools/servidor_mcp_prueba.py`. Con
`--modelo-simulado` fallaba al arrancar («unexpected keyword argument 'max_retries'»): el
sustituto de `_make_groq_client` solo aceptaba el modelo, y la función recibe también
`max_retries`.

## Qué revisión prueba

La 0.1.16 no conoce la revisión 2026-07-28. `--spec-version` solo admite `2025-03-26`,
`2025-06-18`, `2025-11-25`, `draft` y `extension`. Con `draft` no hay ningún escenario de
servidor. Tampoco existe la opción `--requirements` que proponía la revisión. Todos los
escenarios hablan la era de `initialize` (2025-11-25, uno con la cabecera 2025-03-26). La era
de `server/discover` (2026-07-28) queda sin cubrir con esta versión de la herramienta.

## Órdenes

```
npx -y @modelcontextprotocol/conformance@0.1.16 server --url http://127.0.0.1:8767/mcp -o salida-activa
npx -y @modelcontextprotocol/conformance@0.1.16 server --url http://127.0.0.1:8767/mcp --suite all -o salida-todas
```

La primera ejecuta la batería activa (30 escenarios, la opción por defecto). La segunda, todas
(32: añade `json-schema-2020-12` y `server-sse-polling`, que están pendientes).

## Resultado

Batería activa: **4 escenarios pasan y 26 fallan**. Con `--suite all`, 5 pasan y 27 fallan.
La línea final de la herramienta cuenta comprobaciones, no escenarios: «Total: 4 passed, 26
failed» en la activa y «Total: 4 passed, 27 failed» en la completa. Los escenarios de SSE
pasan con 0 comprobaciones, y `dns-rebinding-protection` falla con una superada y una fallida.

Pasan:

- `server-initialize`: respuesta a `initialize` con una estructura válida.
- `ping`.
- `tools-list`: las tres herramientas con una estructura válida.
- `server-sse-multiple-streams` (y `server-sse-polling` en la batería completa): la herramienta
  los da por buenos con 0 comprobaciones superadas y 0 fallidas. Solo dejan avisos, porque
  el servidor no da `Mcp-Session-Id` (no guarda estado, a propósito) y no manda evento de
  cebado ni campo `retry` en el flujo SSE. En realidad no prueban nada.

Fallan, por motivo:

| Motivo | Escenarios | Error |
|---|---|---|
| Piden herramientas del servidor de referencia de la batería (`test_simple_text`, `test_image_content`…) que LegalDev no tiene | `tools-call-simple-text`, `-image`, `-audio`, `-embedded-resource`, `-mixed-content`, `-error`, `-with-progress`, `-sampling`, `-elicitation`, `elicitation-sep1034-defaults`, `elicitation-sep1330-enums` (11) | -32602 «Herramienta desconocida» |
| Busca en `tools/list` la herramienta `json_schema_2020_12_tool` del servidor de referencia y no la encuentra | `json-schema-2020-12`, solo en la completa | Ninguno del servidor: la comprobación falla antes de llamarla («Tool 'json_schema_2020_12_tool' not found») |
| Usan métodos que LegalDev no ofrece: solo anuncia `tools` | `logging-set-level`, `completion-complete`, `tools-call-with-logging`, los seis de `resources-*` y los cinco de `prompts-*` (14) | -32601 «Method not found» |
| Comprobación de DNS rebinding con un `Origin` local | `dns-rebinding-protection`: pasa el rechazo de `Host`/`Origin` ajenos y falla «localhost-host-valid-accepted» | 403 «Origin no permitido» |

Lectura de los fallos:

- Los 25 primeros no son defectos. Los escenarios de llamada dan por hecho el servidor de
  ejemplo de la batería, con herramientas de nombre fijo. El error que devuelve LegalDev
  ante una herramienta que no existe es el que pide la especificación (-32602, error del
  protocolo). Los métodos de registro, autocompletado, recursos y prompts responden -32601
  porque LegalDev no los implementa ni los anuncia («Capacidades anunciadas» en
  `docs/mcp/README.md`).
- `dns-rebinding-protection` falla por la configuración de la prueba, no por el servidor.
  `tools/servidor_mcp_prueba.py` arranca con `MCP_ALLOWED_ORIGINS` vacío, y así `McpGuard`
  rechaza cualquier petición que traiga `Origin`, también `http://127.0.0.1:8767`. Repetido
  solo ese escenario con `MCP_ALLOWED_ORIGINS=http://127.0.0.1:8769` (servidor en el 8768 y
  proxy en el 8769), pasan las dos comprobaciones: «Passed: 2/2, 0 failed, 0 warnings». La
  orden de esa repetición acabó con código 127 por un fallo de libuv de Node al cerrar en
  Windows («Assertion failed: !(handle->flags & UV_HANDLE_CLOSING)»), después de imprimir
  el resultado. `tools/servidor_mcp_prueba.py` pone `MCP_ALLOWED_ORIGINS` vacío al arrancar
  y no tiene opción para cambiarlo, así que esta repetición no se puede hacer con el script
  tal como está. Aquí no se guarda cómo se arrancó el servidor de esa repetición.
- El rechazo de `Host`/`Origin` ajenos lo da la comprobación de `Origin` de `McpGuard`. La de
  `Host` del SDK está desactivada a propósito (`app/mcp_server.py`). Una petición con un
  `Host` ajeno y sin `Origin` pasaría, y esta batería no la prueba.

Ningún fallo es un defecto del servidor en lo que LegalDev ofrece (`initialize`, `ping`,
`tools/list` y el error de una herramienta desconocida).

## Registro del servidor

Según el registro de `tools/servidor_mcp_prueba.py` (las dos baterías y una llamada a mano):
65 `initialize` con 2025-11-25 (61 con 200 y 4 con 403, los de `dns-rebinding-protection`),
60 `notifications/initialized` con 202, 60 GET con 405, 23 `tools/call` y ninguna petición
con `MCP-Protocol-Version` 2026-07-28. Ninguna llamada a Groq.

## Ficheros

| Fichero | Contenido |
|---|---|
| `2026-12-09-salida-activa.txt` | Salida completa de la batería activa |
| `2026-12-09-salida-todas.txt` | Salida completa de `--suite all` |
| `2026-12-09-salida-dns-origen-permitido.txt` | Repetición de `dns-rebinding-protection` con un `Origin` permitido |
| `2026-12-09-checks-*.json` | Las comprobaciones de cada escenario (los `checks.json` de `-o`), juntas en un fichero por ejecución |

Se han quitado los códigos de color ANSI de las salidas de texto. Las rutas `salida-activa\…`
que aparecen en ellas son las del directorio temporal donde se ejecutó.

## Cómo repetirlo

Con una clave de prueba en `LEGALDEV_API_KEY`, desde la raíz del repositorio y en tres
terminales:

```
uv run python tools/servidor_mcp_prueba.py --modelo-simulado
uv run python tools/proxy_clave_mcp.py --destino http://127.0.0.1:8766 --puerto 8767
npx -y @modelcontextprotocol/conformance@0.1.16 server --url http://127.0.0.1:8767/mcp -o <carpeta>
```

Al terminar, `git checkout -- chroma_db/chroma.sqlite3` (Chroma abre el índice en escritura).
