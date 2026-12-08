# LegalDev

**API RAG de normativa legal para developers en España. Describe tu proyecto de software y obtén un informe orientativo sobre las normativas europeas y españolas que pueden aplicarte, con implicaciones técnicas concretas.**

> ⚠️ Esta herramienta es de orientación informativa y no constituye asesoramiento legal. Para decisiones con impacto legal, consulta con un abogado especializado en derecho digital.

[![Python](https://img.shields.io/badge/Python-3.11+-3776ab?logo=python&logoColor=white)](https://python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-1.5-ff6b35)](https://www.trychroma.com/)
[![Groq](https://img.shields.io/badge/Groq-gpt--oss--120b-f55036?logo=groq)](https://groq.com/)
[![HF Spaces](https://img.shields.io/badge/🤗_Space-LegalDev-yellow)](https://huggingface.co/spaces/gustavintavo8/legaldev)
[![Tests](https://img.shields.io/badge/Tests-1403_passed-22c55e?logo=pytest)](./tests/)
[![Coverage](https://img.shields.io/badge/Coverage-96%25-22c55e?logo=pytest)](https://github.com/gustavintavo8/legaldev/actions/workflows/ci.yml)

[Highlights](#-highlights-técnicos) · [Cómo funciona](#-cómo-funciona) · [Tech Stack](#️-tech-stack) · [Decisiones técnicas](#-decisiones-técnicas) · [Instalación](#-instalación) · [API](#-api) · [Privacidad](#-privacidad-y-datos) · [Deploy](#-deploy) · [Licencia](#-licencia)

---

## ⚡ Highlights técnicos

- **RAG sobre 22 documentos legales** — 10 normativas europeas (RGPD, EU AI Act, NIS2, DSA, CRA, DORA, ePrivacy, Data Act, DGA, Productos defectuosos (Directiva 2024/2853)), 4 españolas (LOPDGDD, ENS, LSSI, LPI), Código Ético CCII y 7 guías oficiales de la AEPD, indexados en ChromaDB con embeddings locales.
- **Score threshold anti-alucinación** — Si ningún chunk supera el umbral de relevancia, devuelve 404 en vez de inventar normativas con contexto basura.
- **Temperatura 0 + citas forzadas** — El LLM no "improvisa" en dominio legal: temperatura 0 para reducir la variación entre llamadas y prompt que exige citar textualmente el fragmento que justifica cada obligación.
- **Cuestionario estructurado como query semántica** — Los campos del formulario (16) se traducen a términos legales que se añaden a la query del retrieval, detrás de la descripción. Con un límite medido: el modelo de embeddings solo lee los primeros 128 tokens, así que con descripciones largas los últimos campos no llegan a la búsqueda vectorial (ver "Limitaciones conocidas"). Las reglas y el prompt reciben el cuestionario entero.
- **Vector store pre-generado en la imagen Docker** — El `chroma_db/` se bake en el build, así que el arranque no indexa: carga los dos modelos y abre el índice. En el Space, `/health` respondió a los 20,7 s de un reinicio (20/11/2026).
- **Chunks de 500 chars para documentos legales** — Artículos atómicos para retrieval preciso, frente a los típicos 1000 chars que mezclan artículos distintos.

---

## 🔍 Cómo funciona

```
POST /v1/analyze (QuestionnaireInput)
          │
          ├─ 1. Build semantic query
          │      descripcion_breve + tipo_proyecto + datos_personales + usa_ia + ccaa + ...
          │
          ├─ 2. Retrieval (_retrieve — única implementación, la usan API y eval; corre en
          │      un hilo bajo un timeout global RETRIEVAL_TIMEOUT=60s)
          │      similarity_search_with_relevance_scores(query, k=100) → score ≥ 0.40
          │      → EXCLUSIONS (5, aplicadas ANTES del recorte, no después): ENS always
          │         (el cuestionario no recoge si es sector público o proveedor suyo);
          │         LPI if !contenido_digital; Adecuación RGPD+IA and IA Agéntica AEPD
          │         if !usa_ia / !agentes; LOPDGDD if no data and no users
          │      → recorte a RERANKER_TOP_K (25)
          │      → AUXILIARY_SEARCHES (condicionales, score ≥ 0.40, sin excluidas,
          │         deduped by content hash; semánticas sobre todo el corpus, SIN
          │         filtro por fuente):
          │         if tipos_datos_personales: consulta de protección de datos (k=6)
          │         if usa_cookies: consulta de cookies (k=6)
          │         if colegiado: consulta deontológica (k=6)
          │      → Cross-encoder rerank (BAAI/bge-reranker-base) sobre TODOS los candidatos
          │         (no solo el top-k final)
          │      → _select_diverse: top TOP_K_CHUNKS=12, máx. MAX_CHUNKS_PER_SOURCE=4
          │         chunks por normativa (evita que 1-2 guías AEPD acaparen el contexto)
          │      → INJECTIONS (6, búsqueda filtrada por fuente, sin umbral — una garantía,
          │         no una sugerencia): RGPD if personal data; EU AI Act if usa_ia; LSSI if
          │         cookies or public web; guía de cookies AEPD if usa_cookies; IA Agéntica
          │         AEPD if agentes; Código Ético CCII if colegiado
          │      → if no chunks pass: HTTP 404 (no coverage)
          │
          ├─ 3. LLM call (Groq · openai/gpt-oss-120b · temperature=0 · reasoning_effort=low)
          │      SystemPrompt: rules + mandatory citation format
          │      UserMessage: questionnaire context + retrieved chunks (con artículo si
          │      el chunk proviene de uno)
          │      → fallback: openai/gpt-oss-20b si el principal falla (modelo retirado, 429, 5xx)
          │
          ├─ 4. Saneado de la salida (app/sanitize.py, RNF-20)
          │      resuelve las referencias de carácter y las formas de ancho completo,
          │      codifica «<», «[», «@», el «&» de una referencia, «://», «//» y «www.»
          │      (las imágenes, enlaces y HTML del modelo se ven como texto) y retira
          │      bloques que imitan llamadas a herramientas y caracteres invisibles o de
          │      control
          │
          ├─ 5. Verificación de citas (app/citations.py)
          │      cada cita del informe saneado se busca literalmente (normalizada, ±10 % en los
          │      extremos) en los chunks recuperados — determinista
          │
          └─ 6. RAGResponse
                 respuesta_completa  ← aviso de no asesoramiento + LLM output saneado
                                        + "## Cobertura del análisis"
                                        + "## Saneado de la salida" (si retiró algo)
                                        + "## Verificación de citas" + aviso
                 normativas_detectadas ← unique sources con ≥ 2 chunks recuperados
                 chunks_utilizados · citas {total, verificadas, no_verificadas}
                 disclaimer · llm_model · corpus_version
                 saneado {recuentos por tipo} · generado_por_ia {modelo, proveedor, fecha}
```

**Indexación offline** (una vez, antes del Docker build):
```
docs/*.pdf → pypdf → legal_splitter (Artículo/Art./Considerando boundaries, metadato
           →          "article", sub-chunks largos con prefijo "Artículo N (cont.): "
           →          → fallback RecursiveCharacterTextSplitter)
           → filtro ≥ MIN_CHUNK_CHARS=40 (se conservan los chunks con artículo aunque
           →          sean más cortos — solo se descarta ruido de cabecera/pie de página)
           → HuggingFaceEmbeddings(paraphrase-multilingual-MiniLM-L12-v2)
           → ChromaDB en chroma_db.building/ → .corpus_version + .index_meta.json
           → swap atómico a chroma_db/ (nunca se borra el índice viejo antes de tener el nuevo)
```

---

## 🛠️ Tech Stack

```
API framework      FastAPI 0.136 + uvicorn
Vector store       ChromaDB 1.5 (local, SQLite-backed)
Embeddings         sentence-transformers · paraphrase-multilingual-MiniLM-L12-v2 (~500 MB)
Reranker           CrossEncoder BAAI/bge-reranker-base (precargado en el arranque)
PDF loading        pypdf (lectura directa; ya no depende de LangChain para cargar PDFs)
LLM                Groq API · openai/gpt-oss-120b (respaldo openai/gpt-oss-20b)
Prompt framework   LangChain (langchain-core, langchain-chroma, langchain-groq, langchain-text-splitters, langchain-huggingface)
Rate limiting      slowapi (token bucket por IP)
Validation         Pydantic v2 + pydantic-settings
Testing            pytest · unittest.mock (sin llamadas reales a Groq ni ChromaDB)
Packaging          pyproject.toml + uv.lock · dev/runtime separados
Deploy             Hugging Face Spaces (Docker SDK) · chroma_db baked en imagen
```

---

## 🧠 Decisiones técnicas

### RAG en vez de fine-tuning

Fine-tuning modifica el comportamiento del modelo; RAG le da acceso a información que no tiene. Los documentos legales son extensos (el RGPD tiene 88 páginas, el EU AI Act 144) y se actualizan con cierta frecuencia — nuevas guías de la AEPD, actualizaciones de normativas. Con RAG, añadir un documento nuevo es cuestión de copiarlo en `docs/` y re-ejecutar `ingest.py`. Fine-tuning requeriría re-entrenar, lo que es inviable en términos de coste y tiempo para un proyecto open source.

### ChromaDB local en vez de Pinecone o Qdrant

Para un corpus de 22 documentos con ~14.300 chunks fijos que no cambian en runtime, una base vectorial en disco es suficiente y tiene latencia de consulta < 10ms. Pinecone añadiría latencia de red (~80-150ms por query), coste mensual y una dependencia de servicio externo. ChromaDB persiste en SQLite con su propio formato binario y se copia directamente al Docker image sin configuración adicional.

### Embeddings pre-generados, no en startup

La indexación de 22 PDFs tarda ~45 segundos e implica descargar el modelo de sentence-transformers (~80 MB) la primera vez. Ejecutar `ingest.py` en startup de la API añadiría ese overhead a cada cold start en Railway. La solución es generar el `chroma_db/` localmente, commitearlo al repo, y bakearlo en la imagen Docker. La API solo hace retrieval: al arrancar carga el modelo de embeddings y el reranker y abre el índice. El `chroma_db/` pesa ~100 MB en el repo (vectores HNSW + SQLite); es el trade-off consciente que hacemos a cambio de no indexar en cada arranque y de no depender de infraestructura adicional. Los «cold starts < 3s» que se leían aquí eran del prototipo, anterior al reranker; lo medido hoy es otra cosa: tras un reinicio del Space, `/health` respondió a los 20,7 s y la primera consulta por MCP a los 27,9 s (20/11/2026, `docs/mcp/README.md`, «Latencia»).

### paraphrase-multilingual-MiniLM-L12-v2 en vez de all-MiniLM-L6-v2

Originalmente usábamos `all-MiniLM-L6-v2` (~80 MB): el modelo multilingual (~500 MB) crasheaba en el free tier de Railway (512 MB de RAM). Al migrar a Hugging Face Spaces, ese límite dejó de ser el cuello de botella, y el cambio de modelo pasó de bloqueado a trivial.

`paraphrase-multilingual-MiniLM-L12-v2` fue entrenado en 50+ idiomas con texto nativo en español — mejora el recall en consultas con terminología jurídica española ("responsable del tratamiento", "bases legitimadoras", "interés legítimo"). `all-MiniLM-L6-v2` funcionaba gracias al overlap léxico español-inglés en su corpus, pero las representaciones de pares como "protección de datos" / "data protection" eran subóptimas para búsqueda semántica estricta. El cambio es una sola línea en `EMBEDDING_MODEL` — y exige re-indexar el `chroma_db/` porque los vectores generados por un modelo no son compatibles con los del otro.

### Score threshold como guardia anti-alucinación

Sin umbral, el retriever siempre devuelve `k` chunks aunque la query tenga poca cobertura en la base de documentos. El LLM, ante chunks poco relevantes, tiende a completar con conocimiento paramétrico — inventando obligaciones plausibles pero no fundamentadas. El umbral de 0.40 (configurable vía `MIN_RELEVANCE_SCORE`) hace que si ningún chunk supera ese score, la API devuelva HTTP 404 con "no se encontraron normativas aplicables" en vez de pasarle contexto basura al modelo.

> **Prerrequisito: embeddings normalizados.** La escala del score `[-0.41, 1]` solo es válida cuando los embeddings son vectores unitarios. LangChain-Chroma calcula el score con la fórmula `1 - d/√2`, donde `d` es la distancia L2. Para vectores de norma 1, `d ∈ [0, 2]` y el score queda acotado en `[-0.41, 1]`. Sin normalización, `d` puede superar `√2` y el score se vuelve indefinidamente negativo — cualquier threshold falla y el retrieval devuelve vacío.
>
> No todos los modelos de `sentence-transformers` incluyen un módulo `Normalize` al final de su pipeline: `all-MiniLM-L6-v2` sí lo lleva; `paraphrase-multilingual-MiniLM-L12-v2` no. Por eso **todo `HuggingFaceEmbeddings` instanciado en este proyecto debe incluir `encode_kwargs={"normalize_embeddings": True}`**. Quien añada un modelo nuevo debe verificar si su pipeline termina en `Normalize` — si no, el kwarg es obligatorio o los scores serán inútiles.

### Temperatura 0 para respuestas legales

La creatividad del LLM es un defecto en dominio legal. Con temperatura 0 el modelo elige en cada paso el token más probable, lo que reduce la variación entre llamadas y deja las respuestas más pegadas al texto de los documentos. No las hace deterministas: no se ha medido cuánto cambia el informe entre dos llamadas con el mismo cuestionario, y cuando una repetición devuelve exactamente lo mismo es porque sale de la caché (una hora), no del modelo. Con temperatura 0.7 la variación sería mayor, un mal punto de partida cuando el output se presenta como interpretación de normativas.

### Citas textuales forzadas en el prompt

El system prompt no solo dice "no inventes normativas". Exige que cada obligación técnica vaya acompañada de la cita literal del fragmento que la justifica:
```
> "[cita textual del fragmento]" — {Nombre normativa}
```
Esto ancla cada afirmación del modelo a texto real de los documentos. Si el modelo no puede citar, no puede incluir la obligación. Es el mecanismo de grounding más efectivo sin necesidad de un reranker o un paso de verificación adicional.

### Chunk size 500 en vez de 1000

Los documentos legales tienen artículos cortos y bien delimitados. Un chunk de 1000 chars a menudo captura partes de dos artículos distintos — un artículo sobre consentimiento y otro sobre datos de menores, por ejemplo. Al hacer retrieval, ese chunk aparece en queries sobre ambos temas pero no es específico en ninguno de los dos. Chunks de 500 chars con overlap de 100 producen fragmentos atómicos (un artículo o parte de él) que el retriever puede posicionar con más precisión.

### Cuestionario estructurado como interfaz de entrada

En vez de texto libre ("tengo una app de salud para menores"), el cuestionario extrae campos específicos que `_build_query()` traduce a términos legales. `descripcion_breve` encabeza la query —el texto del developer define el contexto base— y los campos estructurados añaden sus términos a continuación: `usuarios_menores=True` añade "usuarios menores de edad", y `usa_ia=True + tipo_ia="generativa"`, "inteligencia artificial generativa". La intención es que esos términos orienten la búsqueda hacia los artículos sobre menores o hacia el EU AI Act sin depender de que el usuario sepa qué palabras clave usar.

Eso solo se cumple mientras la query quepa en la ventana del modelo de embeddings, que lee los primeros 128 tokens y descarta el resto sin avisar. Como la descripción va delante, cuanto más larga es, menos campos llegan al vector. Medido el 08/12/2026 (`tools/medir_ventana_embeddings.py`): con las descripciones cortas de la batería (24 a 97 caracteres) cabe la query entera en 12 de 13 casos; con descripciones de 87 a 103 caracteres y más campos activos ya se corta el final en los cinco casos medidos; y con una descripción de 499 caracteres cargada de nombres de tecnologías no llega ningún campo: dos cuestionarios opuestos dan el mismo vector. Las cifras están en "Limitaciones conocidas". No está corregido.

Lo que se corta no se pierde para el resto del pipeline. Las reglas (`EXCLUSIONS`, `INJECTIONS`), las búsquedas auxiliares y el prompt leen el cuestionario, no ese vector, y el reranker recibe la query como texto, con su propia ventana, que esa medida no cubre. `usuarios_menores` no activa ninguna regla: cambia la consulta, si cabe, y llega al modelo como dato del proyecto, pero nada garantiza por él el art. 8 RGPD ni el art. 7 LOPDGDD.

### Query descriptiva + búsqueda auxiliar por dominio

El retrieval usa una sola query semántica construida desde el cuestionario. El problema: las guías operativas de la AEPD (cookies, análisis de riesgos, privacidad por diseño) tienen centenares de chunks muy específicos que repiten sus términos clave en cada uno. Cuando el cuestionario incluye `usa_cookies=True`, la palabra "cookies" en la query hacía que la *Guía sobre uso de cookies* ocupara las primeras 100+ posiciones del ranking por densidad léxica — desplazando RGPD a la posición #142 y EU AI Act fuera del top 200, aunque ambos son reglamentos directamente aplicables y previsiblemente pertinentes para ese proyecto.

Medición sobre 5 cuestionarios representativos:

| Query | RGPD (antes) | RGPD (después) | EU AI Act (antes) | Cookies AEPD |
|-------|-------------|----------------|-------------------|--------------|
| SaaS B2B con cookies + IA | #142 | #2 | no aparece | #98 |
| Ecommerce con cookies | #52 | #5 | #30 | #57 |
| App de salud con IA (sin cookies) | #6 | #6 | #30 | sin cambio |

La solución: la query principal no menciona "cookies" — describe el proyecto, sus datos y sus señales regulatorias generales. El mismo problema se detectó para RGPD/LOPDGDD (posición #29 con `overfetch_k=100` en queries complejas) y para el Código Ético CCII. El patrón se generalizó a `AUXILIARY_SEARCHES`: una lista de búsquedas condicionales que se activan cuando su condición es verdadera, deduplicando por hash de contenido. Todas aplican el mismo umbral `MIN_RELEVANCE_SCORE=0.40`.

Son búsquedas semánticas sobre todo el corpus, sin filtro por fuente. Cada una usa el vocabulario de su materia y puede traer fragmentos de cualquier documento no excluido. Por ejemplo, la consulta de cookies puede recuperar la LSSI o la Directiva ePrivacy además de la guía de la AEPD. Solo las INJECTIONS filtran por fuente.

| Búsqueda auxiliar (`name`) | Condición | Query |
|------------|-----------|-------|
| Protección de datos (`rgpd`) | `tipos_datos_personales != ["ninguno"]` | `"protección datos personales responsable tratamiento..."` |
| Cookies (`cookies`) | `usa_cookies=True` | `"cookies consentimiento banner rastreo..."` |
| Deontología (`colegiado`) | `colegiado=True` | `"código deontológico ingeniero informático..."` |

### Filtrado por reglas: EXCLUSIONS e INJECTIONS

El reranker (CrossEncoder) selecciona los fragmentos más accionables para el developer, pero esa optimización tiene un efecto colateral: prefiere las guías explicativas de la AEPD sobre el texto legal puro de los reglamentos, porque son más útiles para responder "¿qué tengo que cumplir?". El resultado es que la propia normativa que aplica puede no llegar a la respuesta, y que documentos temáticamente cercanos se cuelan aunque no apliquen al proyecto.

Para resolverlo, dos capas de reglas deterministas —condicionadas por los campos del cuestionario— rodean al reranker: **EXCLUSIONS** actúa antes (ver "Exclusiones antes del reranker y tope por fuente" más abajo) y **INJECTIONS** después.

**EXCLUSIONS** (5 reglas) retiran del contexto los documentos que, según el cuestionario, no son pertinentes para el proyecto o cuya aplicación no se puede determinar. El ENS se excluye siempre. Aplica al sector público y a sus proveedores privados por contrato (art. 2 RD 311/2022), pero el cuestionario no captura ninguna de las dos condiciones. También se excluyen la Ley de Propiedad Intelectual salvo que haya contenido digital, los dos documentos de IA de la AEPD salvo que el proyecto use IA (la guía de IA Agéntica, salvo que sea de tipo agentes) y la LOPDGDD en proyectos sin datos personales ni usuarios registrados.

**INJECTIONS** (6 reglas) garantizan que llegue al contexto la normativa que el cuestionario señala como pertinente. Inyectan sus mejores fragmentos (búsqueda filtrada por fuente, sin umbral) después del reranker: el RGPD cuando hay datos personales, el EU AI Act cuando se usa IA, la LSSI en webs públicas o con cookies, la guía de cookies de la AEPD cuando el proyecto declara cookies, la guía de IA Agéntica cuando el proyecto es de agentes y el Código Ético CCII cuando el responsable es colegiado.

Algunas condiciones son indicios, no el criterio legal. La LSSI depende de que haya un servicio de la sociedad de la información, normalmente con actividad económica (anexo a) LSSI), y del establecimiento del prestador. La guía de cookies se refiere a las cookies no exceptuadas en un servicio de ese tipo. Sin cookies ni web pública, la LSSI no está garantizada, aunque jurídicamente pueda aplicar.

Las reglas tampoco cubren todo el corpus. Diez de los 22 documentos tienen alguna regla (una exclusión, una inyección o ambas). Los otros doce (NIS2, DSA, CRA, DORA, ePrivacy, Data Act, DGA, Directiva 2024/2853 y cuatro guías de la AEPD) solo entran por similitud semántica, sin comprobar su ámbito, y el informe no distingue unos de otros. Comprobar el ámbito de cada norma antes de redactar obligaciones está pendiente (hallazgo C-01 de la revisión jurídica del 10.10.2026).

### Evaluación: gold standard con precision y fidelidad a producción

El retrieval se evalúa contra un gold standard de 13 casos que cubren las combinaciones representativas del cuestionario (datos personales, IA, cookies, colegiación, proyectos fuera de dominio). Cada caso define no solo qué normativas deben aparecer (recall) sino cuáles no deben aparecer (precision, vía `negative_expected`).

La decisión de diseño más importante de esta evaluación fue hacerla fiel a producción. Una primera versión medía el recall sobre los ~100 candidatos del retrieval vectorial, pero producción aplica un recorte (`reranker_top_k=25`), el CrossEncoder y las exclusiones antes de construir la respuesta. Ese desfase hacía que el eval reportara como "recuperados" documentos que producción descartaba silenciosamente. Al alinear el eval con el pipeline real, salió a la luz que el RGPD —la normativa más básica del sistema— solo llegaba a la respuesta en 2 de 10 casos: rankeaba en posiciones 46-90 del retrieval vectorial y el reranker lo descartaba en favor de las guías. El problema no era visible porque el instrumento de medida no replicaba el sistema medido.

Esto motivó la arquitectura de EXCLUSIONS + INJECTIONS. Resultados, medidos sobre el eval ya fiel:

| Métrica | Antes | Después |
|---|---|---|
| Recall (normativa aplicable presente) | 2/10 | 11/11 |
| Falsos positivos | 16 | 2 |

Los falsos positivos se redujeron mediante las EXCLUSIONS condicionales; el recall se garantizó mediante las INJECTIONS. La lección: un sistema de evaluación que no replica producción no solo es incompleto, es activamente engañoso, porque genera confianza falsa.

### Groq en vez de OpenAI

Groq tiene un plan gratuito, y para un proyecto open source dirigido a developers individuales el coste cero en inferencia es fundamental. Lo que limita no es el precio, sino los límites de la cuenta: para `openai/gpt-oss-120b`, 8.000 tokens por minuto y 1.000 peticiones por día (cabeceras `x-ratelimit-*` de la cuenta, 20/11/2026). Un informe gasta unos 5.700 tokens (media de cinco; máximo 6.209), así que cabe un análisis por minuto, y unos 35 al día si rige el límite de 200.000 tokens por día de la tabla de Groq, que no está confirmado para el plan gratuito. Tampoco responde en milisegundos: un análisis sin caché tardó entre 15,9 y 22,7 s por MCP contra el Space (p50 de 20,9 s, n = 10, 13/11/2026). El detalle está en `docs/mcp/README.md`, «Cuántos análisis caben en la cuenta de Groq» y «Latencia». Las cifras que se leían aquí hasta la 0.5.2 (500.000 tokens al día y unos 200 ms por respuesta) no salían de ninguna medida.

El modelo por defecto es `openai/gpt-oss-120b` (131k de contexto, 65k de salida). Groq retira modelos con pocos meses de aviso —`llama-4-scout`, el modelo original de LegalDev, dejó de existir el 17/07/2026 y la API estuvo devolviendo 503 hasta detectarlo—, así que el sistema (1) comprueba al arrancar que `GROQ_MODEL` existe (`GET /openai/v1/models/{model}`) y lo registra en `/health/deep`, (2) mantiene un segundo modelo (`GROQ_FALLBACK_MODEL`, por defecto `openai/gpt-oss-20b`) al que recurre si el principal falla por cualquier causa, y (3) informa en cada respuesta qué modelo la generó (`llm_model`). En gpt-oss los tokens de razonamiento cuentan como salida: `GROQ_REASONING_EFFORT=low` y `GROQ_MAX_TOKENS=8000`.

Groq recibe el cuestionario completo, incluida la descripción libre del proyecto. Según su política de datos (consultada el 10.10.2026), por defecto no conserva los datos de las peticiones, pero puede registrar entradas y salidas para resolver errores de la plataforma o investigar abusos. Esos registros se guardan hasta 30 días en EE. UU., salvo que se active la retención cero (ZDR). En este repositorio no consta que esté activada. Qué implica para el servicio y qué queda pendiente se explica en [Privacidad y datos](#-privacidad-y-datos).

### Un solo retrieval para API y eval

El retrieval vivía por duplicado: `run_pipeline` (la ruta async de producción, con timeouts por búsqueda) y `retrieve_docs_sync` (la ruta síncrona que usa el evaluador) implementaban la misma secuencia —construir la query, buscar, aplicar auxiliares, rerankear, excluir, inyectar— en dos sitios distintos, sujetos solo por tres comentarios `keep in sync` y un único test de sincronía. Cualquier cambio en el retrieval, como los de este mismo sprint, había que hacerlo dos veces y confiar en que no divergieran.

Ahora `_retrieve(inp, vs, threshold) -> RetrievalResult` es la única implementación. Es síncrona porque tanto ChromaDB como el CrossEncoder son bloqueantes; `run_pipeline` la ejecuta con `asyncio.to_thread` bajo un único `asyncio.wait_for(timeout=settings.retrieval_timeout)` — un timeout global (`RETRIEVAL_TIMEOUT=60`) que sustituye al timeout por búsqueda que había antes (`CHROMA_TIMEOUT=10`), porque el cuello de botella real es el reranker (hasta ~20 s en el tier gratuito de HF Spaces), no una consulta individual a Chroma. `retrieve_docs_sync` queda como un envoltorio de una línea que devuelve `RetrievalResult.docs`, así que `tools/eval_retrieval.py` ejecuta exactamente el mismo código que `/v1/analyze`. Lo que no coincide es la cuenta: la columna **Fuentes** del evaluador y su recall cuentan una normativa en cuanto llega al contexto con un fragmento, y el informe solo le abre sección (y `normativas_detectadas` solo la lista) con dos o más. Desde el 13/11/2026 el barrido (`--sweep`) da también el recall con ese criterio del producto, separado entre las normativas que garantiza una INJECTION en cada caso y las que dependen de la búsqueda; con los 13 casos actuales coinciden (20 de 20 pares caso-normativa, 16 por regla y 4 por búsqueda, todos de la LOPDGDD).

### Exclusiones antes del reranker y tope por fuente

El reranker devolvía un top-12 y las EXCLUSIONS se aplicaban después, sobre ese top-12 ya cerrado: una normativa excluida por regla (el ENS, siempre; la Ley de Propiedad Intelectual sin contenido digital; las guías de IA sin IA) ya había ocupado una plaza del recorte a 25 candidatos y del top-12 del CrossEncoder, desplazando a normativas que sí aplican. Medido sobre los 13 casos del eval con el CrossEncoder real:

| Caso | Excluidos tras el recorte (antes) | Contexto del reranker (antes) |
|---|---|---|
| datos-sensibles-salud | 2 (Adecuación RGPD+IA, ENS) | 10 |
| ia-agente | 1 (ENS) | 11 |
| ccii-ingeniero-colegiado | 1 (ENS) | 11 |
| query-compleja-rgpd-colegiado-ia | 3 (IA Agéntica, ENS ×2) | 9 |
| sin-datos-personales | 3 (LPI, ENS ×2) | 9 |

El orden nuevo aplica las EXCLUSIONS justo después de la búsqueda principal, antes del recorte a `RERANKER_TOP_K` (25) y antes de las auxiliares: una normativa excluida ya no compite por una plaza. El CrossEncoder rankea siempre el conjunto completo de candidatos (`rerank(query, docs, top_k=len(docs))`, no solo los 12 finales) y `_select_diverse` recorre ese orden completo aceptando como máximo `MAX_CHUNKS_PER_SOURCE` (4) fragmentos de la misma normativa, rellenando las plazas sobrantes con lo que quedó fuera del tope — antes de este cambio, el top-12 solía estar compuesto por 5-6 chunks de una sola guía AEPD (p. ej. "Privacidad desde el Diseño") más 5 de LOPDGDD, como en menores-datos-personales o ia-generativa.

El efecto combinado de ambos cambios (exclusiones antes del recorte + tope de 4 por fuente) sobre el eval completo, manteniendo recall 13/13 y 0 falsos positivos (el DSA ya no llega al contexto en los dos casos que lo tienen en `negative_expected`; su estado en producción, en "Limitaciones conocidas"):

| Caso | Chunks antes | Fuentes antes | Chunks después | Fuentes después |
|---|---|---|---|---|
| rgpd-lopdgdd-basico | 14 | 5 | 15 | 7 |
| datos-sensibles-salud | 13 | 5 | 15 | 6 |
| ia-generativa | 18 | 5 | 18 | 8 |
| ia-agente | 19 | 6 | 20 | 9 |
| menores-datos-personales | 15 | 4 | 15 | 7 |
| cookies-webapp | 16 | 7 | 19 | 7 |
| ccii-ingeniero-colegiado | 16 | 5 | 17 | 5 |
| query-compleja-rgpd-colegiado-ia | 19 | 9 | 24 | 10 |
| lssi-web-publica | 16 | 6 | 17 | 6 |
| sin-datos-personales | 9 | 3 | 12 | 4 |
| off-topic-recetas | 5 | 2 | 5 | 2 |
| probe-8-plantas-dominio-lejano | 16 | 7 | 19 | 7 |
| sin-ia-sin-cookies-app-basica | 14 | 5 | 15 | 5 |

"Fuentes" no baja en ningún caso y sube en la mayoría. Este mismo eval, corriendo con el nuevo orden, sacó a la luz un efecto colateral útil: al dejar de gastar plazas del reranker en normativas excluidas, la guía de cookies de la AEPD pasó a caer en las posiciones 13-14 del CrossEncoder —justo fuera del top-12— en los proyectos con `usa_cookies=True`. La solución fue tratarla como una garantía más: se añadió como INJECTION, igual que RGPD, LSSI o el Código CCII. La regla garantiza que se recupere cuando el proyecto declara cookies. No decide si su criterio es pertinente, que depende de que haya cookies no exceptuadas en un servicio de la sociedad de la información.

### Verificación de citas en código

El `SYSTEM_PROMPT` exige que cada obligación vaya acompañada de una cita textual entre comillas, con normativa y página — es el mecanismo de grounding que este documento lleva describiendo desde el principio. Pero hasta este sprint nadie comprobaba que esas citas fueran reales: un modelo a temperatura 0 puede parafrasear o interpolar dentro de las comillas con total naturalidad, y no había forma de saberlo sin abrir el PDF al lado.

`app/citations.py` es un módulo puro (sin red, sin LangChain) que hace esa comprobación de forma determinista. `extract_quotes` recorre las líneas de blockquote (`> "..." — Normativa, p. X`) del informe y captura el texto entre comillas; `verify_citations` normaliza cada cita y cada chunk recuperado con NFKC + `casefold` y elimina **todo el espacio en blanco**, además de comillas y guiones, antes de comparar. Ese nivel de normalización —no solo minúsculas, también espacios— existe porque el texto extraído de los PDFs trae artefactos de extracción ("tratamient o", "prot ecci ón") y saltos de línea con guion que el LLM corrige de forma natural al citar; comparando cadena a cadena con esos espacios de por medio, citas perfectamente reales se habrían marcado como no verificadas. Las citas con elipsis (`...`, `…`) se dividen en segmentos, y cada segmento de 12 o más caracteres debe aparecer en el corpus recuperado; una cita sin segmentos suficientemente largos cuenta como no verificada — es una guardia conservadora, no optimista.

El resultado se expone en `RAGResponse.citas` (`total`, `verificadas`, `no_verificadas`) y, cuando hay al menos una cita, en una sección final del informe, "## Verificación de citas". Qué NO hace este módulo: no bloquea ni reescribe la respuesta del LLM, y no decide si el informe se sirve o no — es información añadida para que quien lo lea sepa cuánto confiar en cada cita, no un filtro. Verificarlo en código es determinista, gratis en latencia de LLM y trivial de testear; pedirle al propio modelo que se autoverifique no tiene ninguna de esas tres propiedades.

### Medir antes de construir: BM25, guardia por reranker e int8

Tres ideas que sonaban razonables sobre el papel se midieron antes de escribir código de producción, y las tres se descartaron con datos:

- **Retrieval híbrido BM25 + denso (RRF, k=60).** BM25 rescata normativas que el retrieval denso entierra (RGPD pasa de la posición #44 a la #10, Código CCII de #76 a #5, la guía de cookies de #100 a #25), pero pierde por completo el EU AI Act (#18 en denso, fuera del top-100 en BM25 puro, #39 tras la fusión) y cuesta +200–270 ms/query en Python puro. Sin un gold standard a nivel de chunk no hay forma de demostrar que el contexto final mejora, solo que cambia — queda diferido (spec, sección 9).
- **Guardia anti-alucinación sobre la puntuación del reranker**, pensada para sustituir el umbral de similitud casi inútil (ver "Limitaciones conocidas"). Descartada: en `off-topic-recetas` el CrossEncoder puntúa "Privacidad desde el Diseño" con 0,37 y "Deber de informar" con 0,20, mientras que en `ccii-ingeniero-colegiado` los chunks correctos del Código CCII puntúan 0,05–0,07. El reranker ordena por género textual (guías explicativas por encima del texto legal plano), no por aplicabilidad, así que un umbral que filtrase ese ruido off-topic filtraría también normativa correcta.
- **Cuantización dinámica int8 del reranker**, para bajar la latencia en CPU (ver "Limitaciones conocidas"). Con 2 hilos gana 1,6×, pero el top-12 solo coincide con el de fp32 en 8, 8, 8, 7 y 11 de 12 fragmentos según la query, y el orden del top-5 cambia en las 5 queries probadas.

Ninguna de las tres llegó a `main`. El único cambio que sí se implementó en el reranker fue precargarlo en el arranque (`warmup()` en `lifespan`), que no toca el ranking.

---

## 📂 Estructura del proyecto

```
legaldev/
├── app/
│   ├── main.py        # FastAPI app, lifespan, endpoints, rate limiting
│   ├── rag.py         # Pipeline: query building, retrieval, score filter, LLM call
│   ├── citations.py   # Verificación determinista de citas (extract_quotes, verify_citations)
│   ├── sanitize.py    # Saneado de la salida del modelo (RNF-20)
│   ├── ingest.py      # Script de indexación offline (no importado por la app)
│   ├── models.py      # QuestionnaireInput, RAGResponse (Pydantic)
│   ├── config.py      # Settings desde .env (pydantic-settings)
│   └── corpus.py      # REQUIRED_DOCS y EMBEDDING_MODEL: fuente canónica del corpus
├── docs/              # Documentación (mcp/, tfg/, ejemplo-cuestionario.json) y, solo en local, los PDFs legales (no commiteados)
├── tests/
│   ├── conftest.py              # Fixtures y mocks (sin llamadas reales)
│   ├── test_api.py               # Tests de endpoints HTTP
│   ├── test_rag.py               # Tests del pipeline RAG y construcción de queries
│   ├── test_retrieval_selection.py # Exclusiones pre-reranker y tope por fuente
│   ├── test_citations.py         # Extracción y verificación de citas
│   ├── test_sanitize.py          # Saneado de la salida: codificación, llamadas y ataques
│   ├── _casos_saneado.py         # Entradas de ataque e informes legítimos del saneado
│   ├── _pp18.py                  # Cargas y oráculo de PP-18 (markdown-it con linkify)
│   ├── test_llm_fallback.py      # Factoría de cliente Groq, comprobación de modelo, respaldo
│   ├── test_lifespan_guard.py    # Guardia de arranque ante índice/modelo incompatibles
│   ├── test_ingest.py            # Tests del mapeo doc_type por documento
│   ├── test_ingest_build.py      # Carga con pypdf, filtro de chunks, swap atómico del índice
│   └── test_models.py            # Tests de validación Pydantic
├── chroma_db/         # Vector store generado por ingest.py (commiteado; textos de terceros, ver NOTICE.md)
├── NOTICE.md          # Licencias y atribución de los textos de terceros del índice
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml     # Dependencias runtime + dev; lockfile en uv.lock
├── uv.lock
└── .env.example
```

---

## 🚀 Instalación

### Requisitos

- Python 3.11+
- Cuenta en [Groq](https://console.groq.com) (gratuita)
- Docker + Docker Compose (opcional)

### Setup

```bash
git clone https://github.com/gustavintavo8/legaldev
cd legaldev
uv sync                # instala runtime + dev (pytest, ruff)
cp .env.example .env   # añade tu GROQ_API_KEY
```

### Añadir los PDFs

Copia los 22 documentos en `docs/` (ver lista completa en [Normativas indexadas](#-normativas-indexadas)). Los documentos de la UE se descargan desde [EUR-Lex](https://eur-lex.europa.eu) y los españoles desde el [BOE](https://boe.es).

### Indexar

```bash
make ingest   # python -m app.ingest (el paquete app debe resolverse desde la raíz del repo)
```

Genera `chroma_db/`. Si falta alguno de los 22 PDFs, el script aborta con un error explícito antes de tocar el índice existente.

### Arrancar

```bash
make dev    # uvicorn app.main:app --reload → http://localhost:8000
make test   # pytest -v (1.425 tests en la 0.5.3: 1.404 pasan, 20 se omiten y 1 es un fallo esperado; CI ejecuta los 1.424 de -m "not slow" con cobertura, y el E2E, que usa ChromaDB y embeddings reales, en un job aparte)
```

---

## 🔑 Variables de entorno

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
GROQ_FALLBACK_MODEL=openai/gpt-oss-20b
GROQ_REASONING_EFFORT=low
GROQ_VERIFY_MODEL_ON_STARTUP=true
GROQ_TIMEOUT=30
GROQ_TEMPERATURE=0.0
GROQ_MAX_TOKENS=8000
CHROMA_DB_PATH=./chroma_db
DOCS_PATH=./docs
TOP_K_CHUNKS=12
COOKIES_K=6
RGPD_K=6
COLEGIADO_K=6
OVERFETCH_K=100
RERANKER_TOP_K=25
MAX_CHUNKS_PER_SOURCE=4
MIN_RELEVANCE_SCORE=0.40
RETRIEVAL_TIMEOUT=60
RATE_LIMIT=10/minute
ALLOWED_ORIGINS=*
```

| Variable | Descripción | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | API key de [GroqCloud](https://console.groq.com) | — |
| `GROQ_MODEL` | Modelo de Groq a usar | `openai/gpt-oss-120b` |
| `GROQ_FALLBACK_MODEL` | Modelo de respaldo si el principal falla; vacío lo desactiva | `openai/gpt-oss-20b` |
| `GROQ_REASONING_EFFORT` | Esfuerzo de razonamiento (solo modelos `openai/gpt-oss*`) | `low` |
| `GROQ_VERIFY_MODEL_ON_STARTUP` | Comprueba al arrancar que `GROQ_MODEL` existe en Groq | `true` |
| `GROQ_TEMPERATURE` | Temperatura del LLM (0 = la menor variación entre llamadas; no está medido que dé respuestas idénticas) | `0.0` |
| `GROQ_MAX_TOKENS` | Límite de tokens en la respuesta del LLM | `8000` |
| `GROQ_MAX_RETRIES` | Reintentos de `ChatGroq` ante 429 y 5xx, antes del modelo de respaldo; vacío, los de `ChatGroq` (2). PP-18 (`docs/mcp/pp18/medir.py`) arranca la API con `0` | vacío |
| `MIN_RELEVANCE_SCORE` | Umbral mínimo de relevancia para chunks | `0.40` |
| `RERANKER_TOP_K` | Candidatos de la búsqueda principal que llegan al reranker tras el recorte | `25` |
| `MAX_CHUNKS_PER_SOURCE` | Tope de chunks de una misma normativa en el contexto final (`0` desactiva) | `4` |
| `TOP_K_CHUNKS` | Tamaño del contexto final (tras reranker + tope por fuente) enviado al LLM | `12` |
| `COOKIES_K` | Chunks de la búsqueda auxiliar de cookies | `6` |
| `RGPD_K` | Chunks de la búsqueda auxiliar de protección de datos (sin filtro por fuente) | `6` |
| `COLEGIADO_K` | Chunks de la búsqueda auxiliar deontológica (sin filtro por fuente) | `6` |
| `OVERFETCH_K` | Candidatos a recuperar antes de filtrar por score | `100` |
| `RETRIEVAL_TIMEOUT` | Timeout global del retrieval (búsquedas ChromaDB + reranker CPU), en segundos | `60` |
| `RATE_LIMIT` | Límite de requests por IP en `/v1/analyze` y `/v1/feedback` (cubos independientes) | `10/minute` |
| `ALLOWED_ORIGINS` | CORS origins (coma-separados) | `*` |
| `API_KEYS` | Claves de API (coma-separadas) para `/v1/analyze`; vacía, la API queda abierta | — |
| `MCP_ENABLED` | Monta el servidor MCP en `POST /mcp` (solo si hay claves para él) | `false` |
| `MCP_API_KEYS` | Claves propias de `/mcp`; vacía, usa las de `API_KEYS`. `/mcp` nunca queda abierto | — |
| `MCP_ALLOWED_ORIGINS` | Orígenes de navegador admitidos en `/mcp` (sin `*`); los clientes de escritorio no envían `Origin` | — |
| `MCP_DAILY_LIMIT` | Tope diario de `analizar_proyecto` por clave en `/mcp` (`20/day` o `20`), además de `RATE_LIMIT`; vacío o `0`, sin tope. En el Space vale `20/day` | — |
| `MCP_TOOLS_RATE_LIMIT` | Cupo por clave para toda llamada `tools/call` en `/mcp`, sea de la herramienta que sea, con contador propio y antes que los dos de `analizar_proyecto`; mismo formato que `RATE_LIMIT`; vacío o `0`, sin cupo | `60/minute` |

Cualquier clave de `.env` que no coincida con un setting conocido se ignora (`extra="ignore"` en `Settings`) — un `.env` con una variable renombrada o retirada no rompe el arranque.

---

## 📡 API

### `POST /v1/analyze`

Recibe un cuestionario sobre el proyecto y devuelve las normativas aplicables.

```bash
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "tipo_proyecto": "app_web",
    "descripcion_breve": "Plataforma SaaS para gestión de contratos entre empresas",
    "tiene_usuarios_registrados": true,
    "acceso_publico": false,
    "tipos_datos_personales": ["nombre", "email", "financieros"],
    "usuarios_menores": false,
    "usuarios_ue": true,
    "transferencia_datos_terceros": true,
    "usa_ia": true,
    "tipo_ia": "generativa",
    "usa_cookies": true,
    "monetizacion": "suscripcion",
    "contenido_digital": false,
    "ccaa": "Madrid",
    "es_empresa": true,
    "colegiado": null
  }'
```

Para no copiar el JSON a mano, [`docs/ejemplo-cuestionario.json`](docs/ejemplo-cuestionario.json) trae un cuestionario completo, con los 16 campos: el caso de ejemplo del Manual de usuario de la memoria del TFG, una plataforma para freelances con un asistente de IA generativa. Desde la raíz del repositorio:

```bash
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d @docs/ejemplo-cuestionario.json
```

En PowerShell la orden es `curl.exe` y la barra del final de cada línea se cambia por un acento grave. `tests/test_ejemplo_cuestionario.py` valida ese fichero contra `QuestionnaireInput` y lo envía a `POST /v1/analyze` tal como lo manda curl, así que no puede quedarse atrás si cambia el modelo de entrada.

```json
{
  "respuesta_completa": "> ⚠️ Esta información es orientativa...\n\n## RGPD\n\n**Consentimiento explícito** ...\n> \"El tratamiento solo será lícito si...\" — RGPD ...\n\n> ⚠️ Esta información es orientativa...",
  "normativas_detectadas": ["RGPD", "LOPDGDD", "EU AI Act"],
  "chunks_utilizados": 8,
  "disclaimer": "⚠️ Esta información es orientativa...",
  "corpus_version": "7a2029a4dfd8",
  "llm_model": "openai/gpt-oss-120b",
  "citas": {"total": 8, "verificadas": 7, "no_verificadas": ["…"]},
  "saneado": {"bloques_herramienta": 0, "imagenes": 0, "enlaces": 0, "html": 0, "urls": 0, "caracteres_control": 0, "caracteres_invisibles": 0, "bloques_codigo_sin_cerrar": 0},
  "generado_por_ia": {"modelo": "openai/gpt-oss-120b", "proveedor": "Groq", "fecha": "2026-11-12T10:15:03.123456Z"}
}
```

`respuesta_completa` empieza y termina con el aviso de no asesoramiento, el mismo texto del campo `disclaimer`, en una línea de cita (`> ⚠️ …`). Así el aviso acompaña al informe aunque se copie o un cliente de la API solo muestre ese campo. Antes del aviso final puede haber hasta tres secciones generadas en código, no por el LLM: `## Cobertura del análisis` (normativas indexadas sin fragmentos relevantes para este proyecto, las detectadas que el informe no desarrolla y, si la respuesta del modelo se cortó al llegar a `GROQ_MAX_TOKENS`, un aviso de que el informe está incompleto), `## Saneado de la salida` si el saneado retiró algo del texto del modelo (cuenta qué, sin repetirlo; detalle en `saneado`), y, si hay al menos una cita, `## Verificación de citas` (resume `citas.verificadas`/`citas.total` y lista las citas de `citas.no_verificadas`; ver "Verificación de citas en código" más abajo).

`generado_por_ia` marca el informe como generado por IA en un formato legible por máquina (Reglamento de IA, art. 50.2): el modelo que lo redactó, el proveedor y la fecha de generación en UTC. El saneado y sus decisiones están en `docs/mcp/README.md`, «Salida segura».

Salvo el Código CCII, una normativa con un único fragmento recuperado no abre sección en el informe (lo indica el prompt) ni figura en `## Cobertura del análisis`, porque sí se recuperó. Hoy desaparece del informe sin aviso (hallazgo C-02 de la revisión jurídica del 10.10.2026).

**Errores:**
- `404` — Ningún chunk supera el umbral de relevancia. El proyecto descrito no tiene cobertura en la base de documentos.
- `422` — Input inválido (campos obligatorios ausentes, `descripcion_breve` > 500 chars).
- `429` — Rate limit superado.
- `503` — Groq API no disponible.

### `GET /normativas`

Lista los documentos indexados en ChromaDB.

```bash
curl http://localhost:8000/normativas
# {"normativas": ["RGPD.pdf", "LOPDGDD.pdf", ...], "total": 22}
```

### `GET /health`

```bash
curl http://localhost:8000/health
# {"status": "ok", "docs_indexed": 13756, "corpus_version": "7a2029a4dfd8"}
```

### `GET /health/deep`

Comprueba el índice (un recuento en ChromaDB) y los dos modelos de Groq, el principal y el de respaldo, con una consulta al catálogo por modelo (`GET /openai/v1/models/{model}`). No genera texto.

```bash
curl http://localhost:8000/health/deep
# {"chroma": "ok", "groq": "ok", "groq_fallback": "ok", "groq_model": "openai/gpt-oss-120b", "groq_fallback_model": "openai/gpt-oss-20b", "groq_model_available_at_startup": true, "corpus_version": "7a2029a4dfd8"}
```

| Campo | Valores |
|---|---|
| `chroma` | `ok`, o `error: <excepción>` si el índice no responde |
| `groq` | Modelo principal en el catálogo de Groq: `ok`; `error: ModelNotFound` si Groq responde 404 (retirado o desconocido); `error: CheckInconclusive` si no se pudo saber (sin red, 401, 429 o 5xx) |
| `groq_fallback` | Lo mismo para el modelo de respaldo; `null` si `GROQ_FALLBACK_MODEL` está vacío |
| `groq_model_available_at_startup` | Lo que respondió esa misma consulta al arrancar (`true`, `false` o `null`) |

La respuesta es 200 aunque falle un componente, cuyo fallo va en su campo; el único otro código es el 429 del cupo por IP (abajo).

**Cambio de significado en la 0.5.3.** Hasta la 0.5.2, `groq` era el resultado de una generación real (un «ping» al modelo). Ahora dice si el modelo existe para la clave del servicio, que es lo que falló en la retirada de julio de 2026; `ok` ya no quiere decir que quede cuota para generar. Los fallos del modelo principal al generar se cuentan en `legaldev_llm_fallback_total` (`/metrics`). `groq_fallback` es un campo nuevo; los demás no cambian.

La ruta es pública y no lleva clave, así que tiene tres límites: el resultado se guarda 60 segundos (también si lleva un error), con la caché caducada solo una petición hace la comprobación y las demás esperan y reciben ese resultado, y hay un cupo de 60 peticiones por minuto y por IP (429 al superarlo). Con eso, por muchas peticiones que lleguen, hay como mucho una comprobación cada 60 segundos: dos consultas al catálogo de Groq y ninguna generación. La defensa que vale es la caché con el cerrojo. El cupo por IP depende de `TRUST_PROXY_HEADERS`: con `true` se elude cambiando `X-Forwarded-For` en cada petición, y con `false`, detrás del proxy de Hugging Face, es un único cubo para todos los clientes (ver «Rate limit spoofeable» en «Limitaciones conocidas»). Lo que queda: cualquiera, sin clave, puede provocar esas dos consultas autenticadas por minuto, 2.880 al día. No está medido si las consultas al catálogo cuentan en los límites de la cuenta de Groq (1.000 peticiones al día en las cabeceras de las generaciones): `_check_groq_model` no lee las cabeceras `x-ratelimit-*`. Si contaran, bastaría subir `_DEEP_HEALTH_TTL` a 300 o 600 segundos (576 o 288 consultas al día), que sigue detectando la retirada de un modelo el mismo día.

---

### `POST /mcp` (servidor MCP)

Servidor [MCP](https://modelcontextprotocol.io) con tres herramientas de solo lectura para asistentes de programación (Claude Code, VS Code, Cursor): `analizar_proyecto` (el mismo análisis que `/v1/analyze`, con la misma caché), `listar_normativas` y `consultar_obligaciones` (fragmentos de una normativa, sin LLM). Atiende la revisión 2026-07-28 del protocolo y la anterior (2025-11-25). Está desactivado por defecto: se activa con `MCP_ENABLED=true` y una clave en `MCP_API_KEYS` (o en `API_KEYS`), y exige siempre la cabecera `X-API-Key`.

Desde la 0.5.3 el servidor anuncia solo la capacidad `tools`: no tiene prompts ni recursos, y `prompts/list`, `resources/list` y los otros tres métodos de esas primitivas responden -32601. Toda llamada `tools/call` tiene un cupo por clave (`MCP_TOOLS_RATE_LIMIT`, 60 por minuto por defecto), y las de `analizar_proyecto`, además, el cupo por minuto de la API (`RATE_LIMIT`) y el tope diario (`MCP_DAILY_LIMIT`). Al agotarse cualquiera de los tres, 429 con `Retry-After`. Por stdio no hay límites.

**Desviación declarada de la especificación.** «Security Considerations» de Tools obliga al servidor a cuatro cosas: validar las entradas, controlar el acceso, limitar las invocaciones y sanear las salidas. Las tres primeras se cumplen en las tres herramientas por HTTP, en `/mcp` (la tercera, desde la 0.5.3). La cuarta se cumple en `analizar_proyecto`, cuyo informe lo redacta un modelo y se sanea antes de salir, pero no en `consultar_obligaciones`: devuelve el texto literal de los fragmentos del corpus oficial tal como está en el índice, sin pasar por el modelo. Ese índice lo construye el autor fuera de línea a partir de los PDF oficiales y el servicio solo lo lee, así que se toma como de confianza; sanearlo cambiaría el texto de 1.151 de los 13.756 fragmentos, que dejaría de ser literal. Si el índice dejara de ser de confianza (ingesta en línea o corpus de terceros), habría que sanear también esa salida. Hay una segunda desviación: por stdio, que es el mismo servidor, no hay control de acceso ni límite de invocaciones, porque es un proceso local de un solo usuario, que lanza su propio cliente y gasta su propia cuota de Groq; si ese proceso se expusiera a otros, habría que usar `/mcp`. Detalle en [`docs/mcp/README.md`](docs/mcp/README.md), «Salida segura» y «Cupo de todas las herramientas».

```bash
claude mcp add --transport http legaldev https://<username>-legaldev.hf.space/mcp \
  --header "X-API-Key: <clave>"
```

En local también funciona por stdio, sin clave y con la clave de Groq propia:

```bash
claude mcp add legaldev -- uv run --directory <ruta del repositorio> python -m app.mcp_stdio
```

Diseño, seguridad, decisiones, modo stdio y configuración de VS Code y Cursor (ejemplos en `docs/mcp/clients/`, con una variante stdio en `docs/mcp/clients/stdio/`): [`docs/mcp/README.md`](docs/mcp/README.md). `make mcp-inspect` comprueba `/mcp` con MCP Inspector en las dos eras (necesita `LEGALDEV_API_KEY` y, si no es la API local, `LEGALDEV_URL`). `tools/medir_latencia_mcp.py` mide la latencia p50 y p95 por MCP, y `tools/medir_tokens.py`, los tokens de cada análisis y cuántos caben en los límites de Groq (lo ejecuta el autor: gasta N + 1 llamadas).

## 🔒 Privacidad y datos

Esta sección describe qué datos trata hoy (10.10.2026) el servicio público: la API en Hugging Face Spaces y la web en Vercel. Todavía no se publica toda la información que exige el art. 13 RGPD, y lo que falta se indica al final.

> **No incluyas datos personales en la descripción del proyecto.** El texto se envía tal cual al proveedor del modelo de lenguaje.

Qué se trata y dónde:

- **Cuestionario y descripción.** Se envían a la API de Groq para generar el informe. Según la política de datos de Groq (consultada el 10.10.2026), Groq no los conserva por defecto, pero puede registrar entradas y salidas para resolver errores de la plataforma o investigar abusos. Guarda esos registros hasta 30 días en EE. UU., salvo que la ley le obligue a más o que se active la retención cero (ZDR). En este repositorio no consta que esté activada.
- **Caché de respuestas.** La API guarda cada respuesta en memoria durante una hora como máximo (256 entradas), con una clave SHA-256 del cuestionario. Se pierde al reiniciar el proceso.
- **Dirección IP.** La API la usa como clave del límite de peticiones (`RATE_LIMIT`). Hugging Face, que aloja la API en EE. UU., registra además la IP de cada petición según su política de privacidad.
- **Registros de la aplicación.** No guardan la descripción, sino su longitud y un resumen SHA-256 truncado a 8 caracteres hexadecimales (32 bits). También guardan el tipo de proyecto, el identificador de petición y, de la llamada al modelo, por qué terminó (`llm_finish_reason`) y cuántos tokens gastó (`llm_tokens`), solo recuentos. Ese identificador lo genera el servidor, pero hoy se acepta sin validar el que envíe el cliente en `X-Request-ID`.
- **Valoraciones (`POST /v1/feedback`).** Se añaden a `feedback.jsonl` dentro del contenedor, con el identificador de petición, la puntuación y un comentario libre opcional de hasta 2000 caracteres. El disco de un Space no es persistente, así que hoy no se conservan de forma fiable.
- **Web.** La sirve Vercel. Su ubicación y su mecanismo de transferencia están por comprobar. La página no carga nada de terceros: las tipografías, los estilos y el código salen del propio dominio, y su `Content-Security-Policy` (`default-src 'self'`, en el `vercel.json` de `legaldev-web`) solo deja conectar con la API del Space. Hasta el rediseño en React del 30/10/2026 sí cargaba las tipografías desde Google Fonts y la biblioteca marked desde jsDelivr; ya no (comprobado en su código el 08/12/2026). La página `/docs` de la API es otra cosa: carga swagger-ui desde jsDelivr y su icono desde fastapi.tiangolo.com, y esos dos servicios reciben la IP de quien la abre.

Groq, Hugging Face y Vercel tratan estos datos por cuenta del servicio, es decir, como encargados del tratamiento (art. 28 RGPD). Groq y Hugging Face lo hacen en EE. UU., lo que exige las garantías del capítulo V del RGPD.

Pendiente de decidir y de publicar (hallazgo C-04 de la revisión jurídica del 10.10.2026):

- Quién figura como responsable del tratamiento y cómo contactar con él.
- La base jurídica de cada tratamiento.
- Los términos de encargo de Groq, Hugging Face y Vercel y el mecanismo de transferencia de cada uno (adhesión al EU-U.S. Data Privacy Framework o cláusulas contractuales tipo, por comprobar).
- La activación de la retención cero en Groq, con su fecha.
- El plazo de conservación de cada tratamiento y dónde se guardan las valoraciones.
- Cómo ejercer los derechos de protección de datos.
- El registro de actividades de tratamiento (art. 30 RGPD).

---

## 🚢 Deploy en Hugging Face Spaces

El `chroma_db/` está commiteado y el Dockerfile lo copia a la imagen. HF Spaces nunca ejecuta `ingest.py` — el vector store ya está listo en el build.

> ⚠️ El `chroma_db/` debe coincidir con el `EMBEDDING_MODEL` configurado. Tras cambiar el modelo de embeddings, re-indexar es obligatorio.

### Estrategia dos READMEs

HF Spaces requiere frontmatter YAML en `README.md` del Space. GitHub y HF son repos distintos (remotes separados), así que mantenemos dos ficheros:

- `README.md` — este fichero, para GitHub (sin frontmatter).
- `README_hf.md` — frontmatter + descripción breve, solo para el Space.

El truco: una rama local `hf-space` = `main` + un commit de intercambio de README. `make push-space` la regenera y la empuja al remote `space`. El `README.md` original y el `README_hf.md` nunca llegan tal cual al Space — solo el `README.md` ya swappeado.

### Primer despliegue

```bash
# 1. Crea el Space en https://huggingface.co/spaces (SDK: Docker, puerto: 8000)
#    Añade el repo del Space como remote:
git remote add space https://huggingface.co/spaces/<username>/legaldev

# 2. Genera el índice localmente (necesitas los 22 PDFs en docs/ y GROQ_API_KEY):
make ingest

# 3. Verifica tamaño antes de commitear (ningún archivo debe superar 50 MB):
du -sh chroma_db/
find chroma_db -size +50M   # si hay salida, NO continuar

# 4. Evalúa el retrieval con el nuevo modelo y revisa tools/eval_results.md:
python tools/eval_retrieval.py --sweep --model paraphrase-multilingual-MiniLM-L12-v2

# 5. Commitea el índice:
git add chroma_db/ && git commit -m "chore: rebuild ChromaDB index with multilingual model"
git push   # GitHub main

# 6. Añade GROQ_API_KEY como Secret en la UI del Space (Settings → Secrets)

# 7. Push al Space (swap automático de README):
make push-space
```

### Actualizaciones posteriores

```bash
# Solo si cambias PDFs o modelo (requiere re-indexación). Runbook completo,
# con verificación de .index_meta.json y del eval, en CONTRIBUTING.md
# ("Re-indexing the corpus"):
make ingest
git add chroma_db/ && git commit -m "chore: rebuild index"
git push            # GitHub main
make push-space     # HF Space (re-genera hf-space sobre el main actualizado)
```

### Activar el servidor MCP en el Space

En *Settings → Variables and secrets* del Space:

- `MCP_ENABLED` = `true` (variable).
- `MCP_API_KEYS` = una o varias claves separadas por comas (secreto). Son las que se reparten a quien vaya a usar el MCP.
- `API_KEYS` se deja vacía mientras la web llame a `/v1/analyze` sin clave.
- `MCP_DAILY_LIMIT` = tope diario de `analizar_proyecto` por clave, por ejemplo `20/day`, el valor del Space (variable, opcional).
- `MCP_TOOLS_RATE_LIMIT` = cupo por clave de toda llamada `tools/call` (variable, opcional, desde la 0.5.3). Sin definirla vale `60/minute`; vacía o `0`, sin cupo.

El Space se reinicia solo al guardar. La URL del servidor es `https://<username>-legaldev.hf.space/mcp`; `GET /health` sigue respondiendo como siempre y `POST /mcp` sin clave responde 401.

### Qué hace make push-space

1. Verifica que no haya cambios sin commitear.
2. Sitúa la rama `hf-space` exactamente en `main` (descartando el swap commit anterior).
3. Copia `README_hf.md` → `README.md` y crea el commit de intercambio.
4. Empuja `hf-space` como `main` del remote `space` con `--force-with-lease`.
5. Vuelve a la rama original.

El `README.md` de GitHub nunca se toca; `README_hf.md` no llega al Space (solo se usa como fuente del copy).

---

## 📚 Normativas indexadas

| Documento | Tipo |
|-----------|------|
| RGPD | Normativa europea |
| EU AI Act | Normativa europea |
| Directiva NIS2 | Normativa europea |
| Directiva (UE) 2024/2853 sobre responsabilidad por los daños causados por productos defectuosos (fichero: «Directiva de Responsabilidad por Productos con IA») | Normativa europea |
| Digital Services Act (Reglamento UE 2022/2065) | Normativa europea |
| Cyber Resilience Act (Reglamento UE 2024/2847) | Normativa europea |
| Directiva ePrivacy (2002/58/CE consolidada) | Normativa europea |
| Data Act (Reglamento UE 2023/2854) | Normativa europea |
| Data Governance Act (Reglamento UE 2022/868) | Normativa europea |
| DORA (Reglamento UE 2022/2554) | Normativa europea |
| LOPDGDD | Normativa española |
| Real Decreto 311/2022 ENS | Normativa española |
| LSSI | Normativa española |
| Ley de Propiedad Intelectual | Normativa española |
| Guía para el cumplimiento del deber de informar (AEPD, APDCAT y AVPD, 26.1.2017; «EN REVISIÓN», anterior a la aplicación del RGPD y a la LOPDGDD) | Guía AEPD |
| Gestión del riesgo y evaluación de impacto en tratamientos de datos personales (junio de 2021; fichero: «Guía de Análisis de Riesgos…») | Guía AEPD |
| Guía de Privacidad desde el Diseño (v. octubre 2019) | Guía AEPD |
| Guía sobre uso de cookies (actualizada en mayo de 2024) | Guía AEPD |
| Orientaciones y garantías en los procedimientos de anonimización de datos personales (13.10.2016; «EN REVISIÓN»; fichero: «Guía de Anonimización») | Guía AEPD |
| Adecuación al RGPD de tratamientos que incorporan Inteligencia Artificial. Una introducción (febrero de 2020; «EN REVISIÓN») | Guía AEPD |
| Inteligencia artificial agéntica desde la perspectiva de protección de datos (V1.2, febrero de 2026) | Guía AEPD |
| Código Ético y Deontológico CCII (2019) | Deontología |

Las guías de la AEPD recogen el criterio de la autoridad, no normas. La AEPD marca hoy tres de ellas como «EN REVISIÓN» en su listado de guías. Las fuentes, versiones y advertencias de cada documento (por ejemplo, que el RGPD indexado es el texto original, sin sus correcciones de errores) están en [`docs/CORPUS_SOURCES.md`](docs/CORPUS_SOURCES.md).

---

---

## ⚠️ Limitaciones conocidas

- **Los modelos de Groq se retiran.** Groq da de baja modelos con solo unos meses de aviso: `llama-4-scout`, el modelo original de LegalDev, dejó de existir el 17/07/2026 y produjo cerca de dos meses de 503 en producción hasta detectarlo. Por eso el sistema comprueba `GROQ_MODEL` al arrancar (`GROQ_VERIFY_MODEL_ON_STARTUP`), mantiene un modelo de respaldo (`GROQ_FALLBACK_MODEL`) para cuando el principal falla, e informa en cada respuesta qué modelo la generó (`llm_model`). Conviene vigilar [console.groq.com/docs/deprecations](https://console.groq.com/docs/deprecations) para anticiparse a la próxima retirada.

- **El servicio necesita unos 2 GB de memoria.** Medido en producción el 09/12/2026 con la 0.5.3 (memoria residente del proceso, `process_resident_memory_bytes` de `/metrics`): 1,7 GB nada más arrancar, con el modelo de embeddings, el reordenador y el índice cargados, y 2,1 GB después de dos consultas y un análisis (`docs/mcp/produccion/verificacion-0.5.3-2026-12-09.json`). Las cifras que daba este README hasta la 0.5.2 (unos 500 MB para el modelo de embeddings y 700 MB libres como mínimo) eran anteriores al reordenador y no estaban medidas. La memoria residente no sirve para dimensionar cuando el proceso lleva horas en marcha, porque el sistema retira las páginas que no se usan: el 08/12/2026, con el proceso arrancado unas 13 horas antes, eran 31 MB, y 689 MB después de dos consultas (`docs/mcp/produccion/memoria-0.5.2-2026-12-08.json`). `all-MiniLM-L6-v2` es un modelo de embeddings más pequeño, pero exige volver a indexar `chroma_db/` y no está medido.

- **La ventana del modelo de embeddings es de 128 tokens.** `paraphrase-multilingual-MiniLM-L12-v2` lee los primeros 128 tokens de cada texto (`max_seq_length`; 126 de contenido y 2 especiales) y descarta el resto sin avisar. Medido el 08/12/2026 sobre `4501765` con `tools/medir_ventana_embeddings.py`, sin red, sin Groq y sin tocar la query ni el retrieval (`docs/mcp/embeddings/resultado-2026-12-08-4501765.json`). En el índice pasan de la ventana 1.337 de los 13.756 fragmentos (9,7 %; el 17,5 % de los del Reglamento de IA y el 4,3 % de los del RGPD), y queda sin leer el 2,6 % de sus tokens. En la query de `_build_query()` la descripción va delante y los campos del cuestionario detrás, así que lo que se corta son los campos: de los 13 casos de la batería (descripciones de 24 a 97 caracteres, 67–156 tokens) solo se corta uno; las cinco queries de la medición de tokens del 20/11/2026 (descripciones de 87–103 caracteres) tienen 131–173 tokens y se cortan todas, entre 3 y 45 tokens; y un cuestionario con todos los campos activos no cabe ni con la descripción de 24 caracteres (207 tokens: quedan fuera el contenido digital, la empresa, el colegiado y la comunidad autónoma). Con una descripción de 499 caracteres llena de nombres de tecnologías (136 tokens en la query), dos cuestionarios opuestos dan el mismo vector, porque el modelo lee el mismo texto de los dos (coseno 1); con el mismo proyecto contado en prosa (486 caracteres, 100 tokens), el coseno es 0,977; con la descripción corta, 0,48. Las reglas (`EXCLUSIONS`, `INJECTIONS`) y el prompt no pasan por ese vector y reciben el cuestionario entero. El reranker tampoco pasa por él: recibe la query como texto (`_reranker.rerank(query, …)`, paso 3 de `_retrieve`), con una ventana propia de 512 tokens para el par query + fragmento, así que los campos que el vector no ve sí cuentan al ordenar los candidatos. Lo que se pierde es el efecto de los campos cortados en las búsquedas por similitud, que usan el vector: qué candidatos llegan al reranker (paso 1) y qué fragmentos trae cada inyección (paso 4, que no se reordena). La ventana del reranker no la mide el script: la query más larga de la medida tiene 337 tokens y el p90 de los fragmentos es 128, así que la mayoría de los pares cabe; pero con una query y un fragmento largos (el mayor tiene 452 tokens) el par pasa de 512 y el reranker también recorta, y cuántos pares se recortan no está medido (los recuentos son del tokenizador de embeddings; el del reranker dio los mismos para esas queries en una comprobación del 09/12/2026 que no está en el resultado). No está corregido ni se ha medido cuánto cambia el informe: poner los campos delante de la descripción o partir la query en subconsultas cambia el retrieval, y habría que repetir antes la batería y las demás medidas.

- **Corpus estático.** Las 22 normativas están indexadas a una fecha fija. LegalDev no detecta nuevas directivas, reglamentos delegados, ni modificaciones publicadas en el BOE o DOUE posteriores a la indexación. Algunas ya publicadas tampoco están indexadas: el Reglamento de IA no incorpora el Reglamento (UE) 2026/1744 y el RGPD no incorpora sus correcciones de errores (detalle en `docs/CORPUS_SOURCES.md`). Siempre contrasta con fuentes oficiales actualizadas.

- **El LLM puede alucinar pese al grounding.** El sistema obliga a citar textualmente fragmentos recuperados, pero un modelo a temperatura 0 puede interpolar o extrapolar más allá de lo que el chunk dice. Toda respuesta debe ser revisada por un profesional antes de actuar sobre ella.

- **Cobertura limitada.** Solo están indexadas las 22 normativas de la base de conocimiento. Legislación autonómica específica, convenios colectivos sectoriales, circulares de la AEPD posteriores a 2024, o normativa de países fuera de la UE no están cubiertas.

- **Rate limit spoofeable sin proxy de confianza.** El límite de 10 req/min se aplica por IP. Con `TRUST_PROXY_HEADERS=true` y sin un proxy de confianza delante, un atacante puede enviar headers `X-Forwarded-For` arbitrarios y bypassear el límite. Actívalo solo en entornos con proxy verificado. Con el valor por defecto (`false`) y detrás del proxy de Hugging Face, el límite puede aplicarse a la IP del proxy y compartir un único cubo entre todos los usuarios. El valor que usa el Space en producción no consta en este repositorio. Documentarlo, con una prueba de que el límite distingue entre clientes, está pendiente (hallazgo C-39 de la revisión jurídica del 10.10.2026).

- **DSA sin regla: dudoso en sistemas cerrados y ausente donde aplica.** El Reglamento de Servicios Digitales se aplica a los servicios intermediarios, incluido el alojamiento de datos que aportan los propios usuarios (arts. 2.1 y 3.g.iii). Las obligaciones de plataforma en línea exigen además difundir esos contenidos al público (art. 3.i). En una app cerrada con usuarios su aplicación es dudosa (posible alojamiento), y ningún campo del cuestionario lo decide. El DSA no tiene regla, así que solo entra por similitud semántica. Hoy no llega al contexto en ninguno de los dos casos de la batería que lo tienen en `negative_expected` (web con cookies y gestión de equipos con seguimiento). En una consulta real de producción del 18.9.2026 llegó con un único fragmento, y la regla de dos fragmentos lo dejó fuera del informe sin aviso. El fallo contrario es más grave. Según `tools/diagnose_retrieval.py` (P4), falta en un marketplace C2C y en una red social pública con contenidos de usuarios, donde aplica (art. 3.i). `monetizacion=marketplace` permitiría ya inyectarlo en el primer caso, y la red social exige un campo sobre contenidos publicados por los usuarios (pendiente: hallazgo C-07 de la revisión jurídica del 10.10.2026).

- **Latencia del reranking.** El CrossEncoder corre sobre CPU. Medido sobre 35 pares (query de ~740 caracteres + chunk de ~460, mediana 253 tokens, máximo 393): 6,5–8,3 s con 6 hilos (portátil de desarrollo) y 17,6–20,5 s con 2 hilos (aprox. el tier gratuito de HF Spaces). La carga del modelo desde disco cuesta otros ~2 s; desde este sprint se precarga en el arranque (`warmup()` en `lifespan`), así que ya no se paga en la primera petición real. Se evaluó acelerar con cuantización dinámica int8 y se descartó con datos: con 2 hilos gana 1,6× (17,58 → 11,06 s/query), pero el top-12 resultante solo coincide con el de fp32 en 8, 8, 8, 7 y 11 de 12 fragmentos según la query, y el orden del top-5 cambia en las 5 queries probadas (correlación de puntuaciones fp32/int8 hasta 0,23). Un contexto distinto a cambio de latencia no es aceptable cuando ese contexto decide el informe. Las vías de mejora que quedan —un reranker más pequeño, o migrar a CPU dedicada— siguen pendientes.

- **La guardia por umbral es débil, y el reranker no la sustituye.** Con el modelo multilingüe, el score de relevancia (`1 - d/√2`) vive en un rango muy comprimido: de los 100 candidatos de la búsqueda principal, pasan el umbral de 0,40 el 100 % en proyectos con vocabulario legal normal, el 49 % en un proyecto sin datos personales, el 17 % en una consulta off-topic (una app de recetas) y solo el 4 % en un dominio muy lejano (una consulta sobre plantas). El umbral solo filtra en dominios muy alejados; en cualquier proyecto con vocabulario legal pasan los 100 candidatos, así que el 404 por falta de cobertura solo es alcanzable si además no se activa ninguna INJECTION. Se evaluó sustituirlo por una guardia sobre la puntuación del CrossEncoder y se descartó con datos: en `off-topic-recetas` (una app de recetas sin usuarios ni datos) la guía "Privacidad desde el Diseño" puntúa 0,37 y "Deber de informar" 0,20, mientras que en `ccii-ingeniero-colegiado` los chunks correctos del Código CCII puntúan 0,05–0,07 — un umbral que eliminase ese ruido eliminaría también normativa correcta, porque el reranker ordena por género textual (guías explicativas por encima de texto legal), no por aplicabilidad. Las EXCLUSIONS e INJECTIONS, reglas deterministas sobre el cuestionario, deciden qué entra o sale de los diez documentos que tienen regla. Los otros doce dependen solo de la similitud semántica (ver "Filtrado por reglas: EXCLUSIONS e INJECTIONS").

---

## 📓 Qué aprendí construyendo esto

- **Splitter vs. retrieval: el orden importa.** Empecé con `RecursiveCharacterTextSplitter(500/100)` y los resultados parecían aceptables. Al inspeccionar chunks reales, vi que partía artículos por la mitad: un chunk terminaba con "...el responsable del trata-" y el siguiente empezaba con "miento deberá...". El reranker mejoraba eso pero no lo resolvía. Escribir el `legal_splitter.py` con regex por límites de artículo subió el recall en los casos de evaluación más que cualquier otro cambio individual.

- **Saturación léxica en retrieval multidocumento.** Para un proyecto con `tipos_datos_personales=["nombre","email"]` y `usa_cookies=true`, la query principal siempre recuperaba chunks de cookies bien rankeados, desplazando a RGPD/LOPDGDD. No era un fallo del modelo: era dilución semántica por vocabulario compartido. La solución fue añadir búsquedas auxiliares por dominio (query especializada + k propio). Aprendí que en RAG sobre corpus heterogéneos, una sola query generalmente no basta.

- **Un evaluador que escribe su conclusión fija acaba diciendo lo que la tabla no dice.** El umbral empezó siendo una intuición (0.35, luego 0.40), y la primera tabla de `--sweep` pareció confirmar que estaba en el codo de la curva. Con las reglas y el índice actuales ya no lo está: entre 0,20 y 0,45 el recall y los falsos positivos son los mismos y solo baja un poco el ruido (de 5,2 a 4,9 normativas no esperadas por caso), porque las INJECTIONS y EXCLUSIONS deciden lo que llega y el umbral solo filtra en dominios muy lejanos (ver "Limitaciones conocidas"). Pero `tools/eval_results.md` seguía terminando con «Chosen threshold: 0.4 — best recall/noise tradeoff», una frase escrita en el código y no sacada de los datos, y la tabla mostraba que 0,45 tenía menos ruido. Desde el 13/11/2026 la conclusión la calcula el evaluador, y el fichero dice con qué commit, índice, modelos y ajustes se generó.

- **Las APIs privadas de librerías son una trampa silenciosa.** `vectorstore._collection.count()` y `._collection.get(...)` funcionaban perfectamente. El problema era que podían romperse en cualquier minor release sin warning. Encapsularlas en `app/store.py` no fue un refactor de diseño — fue seguro de mantenimiento. Si ChromaDB cambia la API interna, hay exactamente un lugar para arreglarlo.

- **Los tests aislados del rate limiter son más difíciles de lo que parecen.** Añadir la caché de respuestas al test suite hizo que tests de middleware anteriores empezaran a fallar con 429. El problema era que los tests extra de caché agotaban el límite de 10 req/min antes de que corrieran los tests de middleware. La solución fue un fixture `autouse` que resetea el storage del limiter tras cada test. Aprendí que los efectos globales de estado (rate limiter, caché, registry de Prometheus) necesitan cleanup explícito en cada test, no solo al principio de la sesión.

- **Windows y ChromaDB en tests temporales: los archivos se niegan a borrarse.** En el test E2E, el `TemporaryDirectory` fallaba con `PermissionError` al limpiarse porque SQLite y HNSWLIB (el motor de índices de Chroma) mantenían file handles abiertos. `ignore_cleanup_errors=True` (Python 3.12+) resuelve el síntoma, pero el origen es que ChromaDB no cierra todos sus handles en `__del__`. Es el tipo de bug que solo aparece en Windows y que no encontrarás en la documentación — lo encontré inspeccionando el traceback completo del error.

- **Un modelo puede desaparecer sin que nadie te avise.** Groq retiró `llama-4-scout-17b`, el modelo con el que arrancó este proyecto, el 17/07/2026, y durante casi dos meses `POST /v1/analyze` devolvió 503 en producción sin que yo lo supiera — nada monitorizaba el modelo en sí, solo si el proceso seguía vivo. Lo encontré revisando `/health/deep` a mano, por casualidad. Ahora el arranque comprueba que `GROQ_MODEL` existe en Groq (`GROQ_VERIFY_MODEL_ON_STARTUP`), hay un `GROQ_FALLBACK_MODEL` para cuando el principal falla por cualquier motivo, y cada respuesta declara qué modelo la generó (`llm_model`). La próxima retirada se verá en `/health/deep` el mismo día, no dos meses después.

- **Medir antes de construir ahorra construir cosas que no sirven.** Antes de tocar el retrieval de este sprint medí tres ideas que sonaban bien sobre el papel — retrieval híbrido BM25+denso, una guardia anti-alucinación basada en la puntuación del reranker, y cuantización int8 del reranker — y las tres tenían datos que las descartaban (detalle en "Decisiones técnicas"): la primera pierde el EU AI Act por completo, la segunda puntúa el ruido off-topic por encima de normativa correcta, la tercera cambia el ranking para ganar velocidad. Ninguna llegó a `main`. Y el propio eval, corriendo con los cambios que sí se implementaron, encontró algo que no estaba buscando: en cuanto dejé de desperdiciar plazas del reranker en normativas excluidas, la guía de cookies de la AEPD cayó justo fuera del top-12 en vez de dentro — tuvo que convertirse en una INJECTION más, como RGPD o LSSI. Medir con el sistema real, no con la intuición, sigue siendo la parte del trabajo que más se salta y la que más rápido se paga.

---

## 📄 Licencia

El código se publica con licencia MIT © 2026 gustavintavo8 (fichero `LICENSE`). La licencia MIT cubre solo el código.

El índice `chroma_db/`, que se publica en este repositorio y en la imagen del Space, contiene fragmentos de textos de terceros que conservan sus propias condiciones:

- **Guías de la AEPD:** licencia CC BY-NC-SA 4.0, que solo permite el uso no comercial, con atribución y con las mismas condiciones. Los fragmentos están troceados y algunos llevan prefijos añadidos por LegalDev.
- **Textos del BOE y de EUR-Lex:** se reutilizan con la atribución que piden sus avisos legales. Las disposiciones legales no son objeto de propiedad intelectual (art. 13 LPI).
- **Código Ético y Deontológico del CCII:** no lleva aviso de licencia. Queda pendiente decidir si se pide autorización al CCII o se retira del índice público (hallazgo C-31, decisión D-13 de la revisión jurídica del 10.10.2026).

Atribuciones completas, enlaces y fechas en [`NOTICE.md`](NOTICE.md).
