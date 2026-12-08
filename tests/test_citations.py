import asyncio
import time
import unicodedata
from unittest.mock import MagicMock

import pytest
from prometheus_client import REGISTRY

from app.citations import (
    extract_quotes,
    normalize,
    normativas_sin_desarrollar,
    verify_citations,
)
from app.models import CitationStats, QuestionnaireInput
from app.rag import _render_citation_section, run_pipeline


def _doc(text, source="RGPD.pdf"):
    d = MagicMock()
    d.page_content = text
    d.metadata = {"source": source}
    return d


def _metric_value(name: str) -> float:
    """Mirrors the `_metric`/`_sample_value` helper used in test_llm_fallback.py /
    test_metrics.py: metrics live in the shared global REGISTRY across the whole
    test run, so tests compare before/after rather than asserting absolute values.
    """
    for metric in REGISTRY.collect():
        for sample in metric.samples:
            if sample.name == name:
                return sample.value
    return 0.0


CHUNK = (
    "Artículo 5. Principios relativos al tratamiento. Los datos personales serán "
    "tratados de manera lícita, leal y transparente en relación con el interesado."
)


def test_extract_quotes_standard_format():
    answer = '> "tratados de manera lícita, leal y transparente" — RGPD, p. 36'
    assert extract_quotes(answer) == ["tratados de manera lícita, leal y transparente"]


def test_extract_quotes_typographic_and_guillemets():
    answer = (
        "> “tratados de manera lícita” — RGPD, p. 36\n"
        "> «leal y transparente» – LOPDGDD, p. 2\n"
    )
    assert extract_quotes(answer) == [
        "tratados de manera lícita",
        "leal y transparente",
    ]


def test_extract_quotes_without_dash_still_captures():
    assert extract_quotes('> "leal y transparente"') == ["leal y transparente"]


def test_extract_quotes_ignores_non_blockquote_lines():
    answer = 'El RGPD dice "algo" en el artículo 5.\n**Interpretación:** "nada"'
    assert extract_quotes(answer) == []


def test_normalize_removes_whitespace_quotes_hyphens_and_case():
    assert normalize('Trata-\nmient o "lícito"') == "tratamientolícito"


def test_verify_exact_quote_is_verified():
    stats = verify_citations(
        '> "tratados de manera lícita, leal y transparente" — RGPD, p. 36',
        [_doc(CHUNK)],
    )
    assert stats == CitationStats(total=1, verificadas=1, no_verificadas=[])


def test_verify_tolerates_pdf_extraction_spacing():
    chunk = "Los dat os personales ser án trat ados de manera líc ita, leal y transparen te."
    stats = verify_citations(
        '> "Los datos personales serán tratados de manera lícita" — RGPD',
        [_doc(chunk)],
    )
    assert stats.verificadas == 1


def test_verify_tolerates_line_break_hyphenation():
    chunk = "serán tratados de manera lícita, leal y trans-\nparente en relación"
    stats = verify_citations(
        '> "leal y transparente en relación" — RGPD', [_doc(chunk)]
    )
    assert stats.verificadas == 1


@pytest.mark.parametrize(
    "guion", [chr(c) for c in (0x2010, 0x2011, 0x2012, 0x2212, 0xAD)]
)
def test_verify_tolerates_unicode_hyphens_written_by_the_model(guion):
    """El modelo escribe el guion de corte de línea como U+2011 (o U+2010, U+2012, U+2212)
    donde el PDF tiene «-»: la cita es literal y debe verificarse (prueba con Claude Code,
    06/11/2026: 4 de 13 citas rechazadas solo por eso)."""
    chunk = "serán tratados de manera lícita, leal y trans- parente en relación"
    stats = verify_citations(
        f'> "leal y trans{guion} parente en relación" — RGPD', [_doc(chunk)]
    )
    assert stats.verificadas == 1


def test_verify_ellipsis_splits_into_segments():
    stats = verify_citations(
        '> "Los datos personales serán […] leal y transparente" — RGPD',
        [_doc(CHUNK)],
    )
    assert stats.verificadas == 1


def test_verify_paraphrase_is_not_verified():
    stats = verify_citations(
        '> "los datos deben tratarse siempre con lealtad absoluta" — RGPD, p. 36',
        [_doc(CHUNK)],
    )
    assert stats.total == 1
    assert stats.verificadas == 0
    assert stats.no_verificadas == [
        "los datos deben tratarse siempre con lealtad absoluta"
    ]


def test_verify_too_short_quote_is_not_verified():
    stats = verify_citations('> "lícita" — RGPD', [_doc(CHUNK)])
    assert stats.verificadas == 0


def test_verify_quote_spanning_two_chunks_is_not_verified():
    stats = verify_citations(
        '> "fin del primero inicio del segundo" — RGPD',
        [_doc("texto fin del primero"), _doc("inicio del segundo texto")],
    )
    assert stats.verificadas == 0


def test_verify_no_quotes_gives_zero_total():
    assert verify_citations("Sin citas.", [_doc(CHUNK)]) == CitationStats(
        total=0, verificadas=0, no_verificadas=[]
    )


def test_verify_truncates_unverified_to_120_chars():
    long_quote = "x" * 200
    stats = verify_citations(f'> "{long_quote}" — RGPD', [_doc(CHUNK)])
    assert len(stats.no_verificadas[0]) == 120


def test_render_citation_section_empty_when_no_quotes():
    assert (
        _render_citation_section(
            CitationStats(total=0, verificadas=0, no_verificadas=[])
        )
        == ""
    )


def test_render_citation_section_lists_unverified():
    text = _render_citation_section(
        CitationStats(total=3, verificadas=2, no_verificadas=["cita inventada"])
    )
    assert "## Verificación de citas" in text
    assert "2 de 3" in text
    assert '- "cita inventada"' in text


def test_run_pipeline_reports_citation_stats(mock_reranker):
    inp = QuestionnaireInput(
        tipo_proyecto="app_web",
        descripcion_breve="App de gestión",
        tiene_usuarios_registrados=True,
        acceso_publico=False,
        tipos_datos_personales=["ninguno"],
        usuarios_menores=False,
        usuarios_ue=True,
        transferencia_datos_terceros=False,
        usa_ia=False,
        tipo_ia=None,
        usa_cookies=False,
        monetizacion=None,
        contenido_digital=False,
        ccaa="Madrid",
        es_empresa=False,
        colegiado=None,
    )
    state = MagicMock()
    state.vectorstore.similarity_search_with_relevance_scores.return_value = [
        (_doc(CHUNK), 0.9),
        (_doc(CHUNK + " Segundo fragmento."), 0.8),
    ]
    state.groq_client.invoke.return_value = MagicMock(
        content=(
            "## RGPD\n\n"
            '> "tratados de manera lícita, leal y transparente" — RGPD, p. 36\n\n'
            '> "esta cita no existe en ningún fragmento recuperado" — RGPD, p. 1\n'
        )
    )
    state.groq_fallback_client = None
    state.indexed_normativas = frozenset({"RGPD"})
    state.corpus_version = "v1"

    result = asyncio.run(run_pipeline(inp, state))

    assert result.citas.total == 2
    assert result.citas.verificadas == 1
    assert result.citas.no_verificadas == [
        "esta cita no existe en ningún fragmento recuperado"
    ]
    assert "## Verificación de citas" in result.respuesta_completa
    assert "1 de 2" in result.respuesta_completa


# ── Fix round 1 — review findings ────────────────────────────────────────────


def test_extract_quotes_wrapped_two_line_quote_joins_and_verifies():
    """[Important] A quote wrapped by the LLM across two blockquote lines must be
    joined into ONE quote, not silently dropped from `total`."""
    answer = (
        '> "Los datos personales seran tratados de manera licita, leal y\n'
        '> transparente en relacion con el interesado" — RGPD, p. 36\n'
    )
    assert extract_quotes(answer) == [
        "Los datos personales seran tratados de manera licita, leal y "
        "transparente en relacion con el interesado"
    ]
    chunk = (
        "Articulo 5. Los datos personales seran tratados de manera licita, "
        "leal y transparente en relacion con el interesado, segun el RGPD."
    )
    stats = verify_citations(answer, [_doc(chunk)])
    assert stats.total == 1
    assert stats.verificadas == 1


def test_extract_quotes_two_self_contained_citations_on_consecutive_lines():
    """Two already-complete citations on consecutive `>` lines must NOT fuse into
    one when their paragraph gets joined for the wrapped-quote fix above."""
    answer = '> "cita" — RGPD, p. 36\n> "otra" — LSSI, p. 2\n'
    assert extract_quotes(answer) == ["cita", "otra"]


def test_extract_quotes_blank_line_separates_paragraphs():
    answer = (
        '> "primera cita completa aqui" — RGPD, p. 1\n'
        "\n"
        '> "segunda cita completa aqui" — RGPD, p. 2\n'
    )
    assert extract_quotes(answer) == [
        "primera cita completa aqui",
        "segunda cita completa aqui",
    ]


def test_verify_crlf_line_endings_behave_like_lf():
    answer = (
        '> "tratados de manera lícita" — RGPD, p. 36\r\n'
        '> "leal y transparente" — RGPD, p. 36\r\n'
    )
    stats = verify_citations(answer, [_doc(CHUNK)])
    assert stats.total == 2
    assert stats.verificadas == 2


def test_verify_same_line_nested_quote_greedy_overcapture_is_pinned():
    """[Minor] Documented trade-off of the "last closing quote before a dash" rule:
    when a SECOND quoted span follows the attribution on the SAME physical line
    (no line-wrap involved), the greedy match still fuses both into one blob
    instead of extracting two citations. Only paragraphs assembled by joining
    2+ raw blockquote lines go through `_split_paragraph`'s disambiguation
    (see extract_quotes) — a single physical line keeps the historical,
    deliberately naive behaviour pinned here."""
    answer = '> "cita real" — RGPD, p. 36 (vease tambien "art. 6" — LOPDGDD)'
    stats = verify_citations(answer, [_doc(CHUNK)])
    assert stats.total == 1
    assert stats.verificadas == 0


def test_normalize_strips_pipe_character():
    assert normalize("a | b") == "ab"


def test_verify_quote_with_pipe_does_not_bridge_chunks():
    """[Minor] "|" must be stripped by normalize() so a quote that happens to
    contain a literal "|" cannot align with the "|" verify_citations inserts
    between chunks and falsely verify a citation spanning two fragments."""
    stats = verify_citations(
        '> "fin del primero|inicio del segundo texto aqui" — RGPD',
        [_doc("texto fin del primero"), _doc("inicio del segundo texto aqui")],
    )
    assert stats.verificadas == 0


def test_verify_tolerates_zero_width_characters():
    chunk = "tratados de ma​nera licita y transparente en el texto"
    stats = verify_citations(
        '> "de manera licita y transparente" — RGPD', [_doc(chunk)]
    )
    assert stats.verificadas == 1


def test_extract_quotes_empty_quote_is_ignored():
    assert extract_quotes('> "" — RGPD') == []


def test_extract_quotes_multiline_paragraph_without_quotes_yields_nothing():
    """Covers _split_paragraph's degenerate case: a paragraph joined from 2+
    physical lines that contains no quote characters at all."""
    answer = "> Esto es una nota de dos líneas\n> sin ninguna cita literal.\n"
    assert extract_quotes(answer) == []


# ── Fix round 2 — linear _split_paragraph ────────────────────────────────────


def test_split_paragraph_is_linear_on_many_stray_quotes():
    """[Important] Regression for the non-linear slowdown: a paragraph joined
    from 2+ lines with many stray, never-completing quote characters must not
    make _split_paragraph re-scan an ever-larger prefix per quote."""
    fragment_count = 4000
    answer = "> " + ('"a" ' * fragment_count) + "\n> mas texto sin cierre\n"

    start = time.perf_counter()
    result1 = extract_quotes(answer)
    elapsed = time.perf_counter() - start

    assert elapsed < 1.0, f"extract_quotes took {elapsed:.3f}s, expected < 1.0s"
    result2 = extract_quotes(answer)
    assert result1 == result2


def test_split_paragraph_many_self_contained_quotes_stays_fast():
    quote_count = 2000
    answer = "".join(f'> "cita {i}" — RGPD\n' for i in range(quote_count))

    start = time.perf_counter()
    quotes = extract_quotes(answer)
    elapsed = time.perf_counter() - start

    assert elapsed < 1.0, f"extract_quotes took {elapsed:.3f}s, expected < 1.0s"
    assert len(quotes) == quote_count


def test_run_pipeline_records_citation_metrics(mock_reranker):
    inp = QuestionnaireInput(
        tipo_proyecto="app_web",
        descripcion_breve="App de gestión",
        tiene_usuarios_registrados=True,
        acceso_publico=False,
        tipos_datos_personales=["ninguno"],
        usuarios_menores=False,
        usuarios_ue=True,
        transferencia_datos_terceros=False,
        usa_ia=False,
        tipo_ia=None,
        usa_cookies=False,
        monetizacion=None,
        contenido_digital=False,
        ccaa="Madrid",
        es_empresa=False,
        colegiado=None,
    )
    state = MagicMock()
    state.vectorstore.similarity_search_with_relevance_scores.return_value = [
        (_doc(CHUNK), 0.9),
        (_doc(CHUNK + " Segundo fragmento."), 0.8),
    ]
    state.groq_client.invoke.return_value = MagicMock(
        content=(
            "## RGPD\n\n"
            '> "tratados de manera lícita, leal y transparente" — RGPD, p. 36\n\n'
            '> "esta cita no existe en ningún fragmento recuperado" — RGPD, p. 1\n'
        )
    )
    state.groq_fallback_client = None
    state.indexed_normativas = frozenset({"RGPD"})
    state.corpus_version = "v1"

    before_ratio_count = _metric_value("legaldev_citations_verified_ratio_count")
    before_unverified = _metric_value("legaldev_citations_unverified_total")

    asyncio.run(run_pipeline(inp, state))

    assert (
        _metric_value("legaldev_citations_verified_ratio_count")
        == before_ratio_count + 1
    )
    assert _metric_value("legaldev_citations_unverified_total") == before_unverified + 1


def test_run_pipeline_without_quotes_does_not_touch_citation_metrics(mock_reranker):
    inp = QuestionnaireInput(
        tipo_proyecto="app_web",
        descripcion_breve="App de gestión",
        tiene_usuarios_registrados=True,
        acceso_publico=False,
        tipos_datos_personales=["ninguno"],
        usuarios_menores=False,
        usuarios_ue=True,
        transferencia_datos_terceros=False,
        usa_ia=False,
        tipo_ia=None,
        usa_cookies=False,
        monetizacion=None,
        contenido_digital=False,
        ccaa="Madrid",
        es_empresa=False,
        colegiado=None,
    )
    state = MagicMock()
    state.vectorstore.similarity_search_with_relevance_scores.return_value = [
        (_doc(CHUNK), 0.9),
        (_doc(CHUNK + " Segundo fragmento."), 0.8),
    ]
    state.groq_client.invoke.return_value = MagicMock(
        content="## RGPD\n\nEste informe no incluye citas textuales en este ejemplo.\n"
    )
    state.groq_fallback_client = None
    state.indexed_normativas = frozenset({"RGPD"})
    state.corpus_version = "v1"

    before_ratio_count = _metric_value("legaldev_citations_verified_ratio_count")
    before_unverified = _metric_value("legaldev_citations_unverified_total")

    result = asyncio.run(run_pipeline(inp, state))

    assert result.citas.total == 0
    assert (
        _metric_value("legaldev_citations_verified_ratio_count") == before_ratio_count
    )
    assert _metric_value("legaldev_citations_unverified_total") == before_unverified


def test_verify_segment_exactly_min_chars_verifies():
    chunk = "abcdefghijkl texto adicional de relleno"
    stats = verify_citations('> "abcdefghijkl" — RGPD', [_doc(chunk)])
    assert stats.verificadas == 1


def test_verify_segment_below_min_chars_does_not_verify():
    chunk = "abcdefghijk texto adicional de relleno"
    stats = verify_citations('> "abcdefghijk" — RGPD', [_doc(chunk)])
    assert stats.verificadas == 0


def test_verify_empty_docs_list_all_unverified_without_exception():
    stats = verify_citations(
        '> "cualquier cita de al menos doce caracteres" — RGPD', []
    )
    assert stats.total == 1
    assert stats.verificadas == 0
    assert stats.no_verificadas == ["cualquier cita de al menos doce caracteres"]


def test_verify_nfd_decomposed_chunk_matches_nfc_quote():
    composed_quote = "protección de datos personales completa"
    decomposed_chunk = unicodedata.normalize("NFD", composed_quote)
    stats = verify_citations(f'> "{composed_quote}" — RGPD', [_doc(decomposed_chunk)])
    assert stats.verificadas == 1


def test_verify_all_caps_accented_chunk_verifies():
    chunk = "TRATAMIENTO LÍCITO Y TRANSPARENTE DE DATOS PERSONALES"
    stats = verify_citations(
        '> "tratamiento lícito y transparente" — RGPD', [_doc(chunk)]
    )
    assert stats.verificadas == 1


# --- Tolerancia en los extremos (casos reales del despliegue del sprint 3, 2026-09-12) ---

_AI_ACT_CHUNK = (
    "organismos notificados y otras entidades pertinentes, como centros europeos de "
    "innovación digital, instalaciones de ensayo y experimentación e investigadores, "
    "deben tener acceso a conjuntos de datos de alta calidad en sus campos de actividad "
    "relacionados con el presente Reglamento y deben poder utilizarlos. Los espacios "
    "comunes europeos de datos establecidos"
)


def test_verify_tolerates_trailing_period_added_by_llm():
    chunk = (
        "un consentimiento informado con el fin de asegurar que los usuarios de esos"
    )
    stats = verify_citations(
        '> "un consentimiento informado con el fin de asegurar que los usuarios." — Cookies',
        [_doc(chunk)],
    )
    assert stats.verificadas == 1


def test_verify_tolerates_leading_word_cut_by_chunk_boundary():
    # El chunk empieza a mitad de frase ("organismos…"); el LLM cita la frase
    # completa con su artículo ("los organismos…"). Diferencia: 3 chars de 269.
    stats = verify_citations(
        '> "los organismos notificados y otras entidades pertinentes, como centros '
        "europeos de innovación digital, instalaciones de ensayo y experimentación e "
        "investigadores, deben tener acceso a conjuntos de datos de alta calidad en sus "
        'campos de actividad relacionados con el presente Reglamento y deben poder utilizarlos." — EU AI Act, p. 5',
        [_doc(_AI_ACT_CHUNK)],
    )
    assert stats.verificadas == 1


def test_verify_tolerates_page_footer_glued_to_chunk_end():
    chunk = "la modificación de las opciones de privacidad37Agencia Española de Protección de Datos"
    stats = verify_citations(
        '> "la modificación de las opciones de privacidad." — Guía AEPD, p. 37',
        [_doc(chunk)],
    )
    assert stats.verificadas == 1


def test_verify_rejects_more_than_ten_percent_missing_at_the_start():
    # 40 chars de prefijo inventado sobre una cita de ~100 chars → no verificada.
    stats = verify_citations(
        '> "según establece el artículo cuarenta y dos, organismos notificados y otras '
        'entidades pertinentes, como centros europeos de innovación digital" — EU AI Act',
        [_doc(_AI_ACT_CHUNK)],
    )
    assert stats.verificadas == 0


def test_verify_rejects_difference_in_the_middle_of_the_quote():
    stats = verify_citations(
        '> "organismos notificados y otras entidades IRRELEVANTES, como centros europeos '
        'de innovación digital, instalaciones de ensayo" — EU AI Act',
        [_doc(_AI_ACT_CHUNK)],
    )
    assert stats.verificadas == 0


def test_verify_still_rejects_quote_absent_from_context():
    # Caso real: cita del considerando 12 del AI Act que NO estaba en los chunks.
    stats = verify_citations(
        '> "Debe definirse con claridad el concepto de «sistema de IA» en el presente '
        'reglamento y armonizarlo estrictamente." — EU AI Act',
        [_doc(_AI_ACT_CHUNK)],
    )
    assert stats.verificadas == 0
    assert stats.no_verificadas[0].startswith("Debe definirse con claridad")


def test_verify_tolerance_does_not_shorten_below_min_segment():
    # Segmento de 13 chars normalizados con 1 char sobrante: el núcleo tendría 12,
    # justo el mínimo → se acepta; con 2 chars sobrantes el núcleo bajaría de 12 → no.
    assert (
        verify_citations(
            '> "abcdefghijklm" — X', [_doc("abcdefghijkl zzz")]
        ).verificadas
        == 1
    )
    assert (
        verify_citations(
            '> "abcdefghijklmn" — X', [_doc("abcdefghijkl zzz")]
        ).verificadas
        == 0
    )


# ------------------------------------------------- normativas detectadas sin desarrollar


def _doc_de(texto, source):
    d = _doc(texto)
    d.metadata = {"source": source}
    return d


DOCS_TRES = [
    _doc_de(
        "Los datos personales serán tratados de manera lícita, leal y transparente.",
        "RGPD.pdf",
    ),
    _doc_de(
        "El consentimiento de un menor solo será lícito si es mayor de catorce años.",
        "LOPDGDD.pdf",
    ),
    _doc_de(
        "Los sistemas de IA destinados a interactuar con personas físicas informarán de ello.",
        "EU AI Act.pdf",
    ),
]


def test_sin_desarrollar_lists_detected_normativas_without_heading_or_quote():
    """Pruebas con Claude Code (06/11/2026): el informe no desarrollaba normativas que él
    mismo daba por detectadas, y el asistente tenía que consultarlas aparte."""
    informe = "\n".join(
        [
            "## RGPD",
            '> "tratados de manera lícita, leal y transparente" — RGPD, p. 36',
            "Interpretación: ...",
        ]
    )
    assert normativas_sin_desarrollar(
        informe, DOCS_TRES, ["RGPD", "LOPDGDD", "EU AI Act"]
    ) == ["LOPDGDD", "EU AI Act"]


def test_sin_desarrollar_accepts_a_heading_with_other_punctuation():
    informe = "## Eu ai act (Reglamento de IA)\nTexto sin citas."
    assert normativas_sin_desarrollar(informe, DOCS_TRES, ["EU AI Act"]) == []


def test_sin_desarrollar_accepts_a_verified_quote_without_heading():
    informe = (
        '## Menores\n> "solo será lícito si es mayor de catorce años" — Ley 3/2018'
    )
    assert normativas_sin_desarrollar(informe, DOCS_TRES, ["LOPDGDD"]) == []


def test_sin_desarrollar_ignores_quotes_that_do_not_verify():
    informe = '## Menores\n> "requiere el consentimiento de ambos progenitores siempre" — LOPDGDD'
    assert normativas_sin_desarrollar(informe, DOCS_TRES, ["LOPDGDD"]) == ["LOPDGDD"]


@pytest.mark.parametrize(
    ("stem", "encabezado"),
    [
        (
            "Guía de Privacidad desde el Diseño - AEPD",
            "## Guía de Privacidad desde el Diseño (AEPD)",
        ),
        ("LSSI", "## LSSI\u20111 (Ley 34/2002)"),
        ("LOPDGDD", "### Ley Orgánica 3/2018 (LOPDGDD)"),
    ],
)
def test_sin_desarrollar_matches_headings_whatever_the_punctuation(stem, encabezado):
    assert normativas_sin_desarrollar(encabezado + "\nTexto.", [], [stem]) == []


# El nombre de una normativa dentro del de otra (revisión del 21/11/2026, elemento 5): «RGPD»
# es parte del nombre de la guía de la AEPD, y el encabezado de la guía no desarrolla el RGPD.

GUIA_IA = "Adecuación al RGPD de tratamientos que incorporan IA - AEPD"
DOCS_GUIA = [
    DOCS_TRES[0],
    _doc_de(
        "El responsable ha de definir qué tratamientos se realizan en cada etapa del "
        "ciclo de vida de la solución de IA.",
        f"{GUIA_IA}.pdf",
    ),
]
CITA_GUIA = '> "qué tratamientos se realizan en cada etapa del ciclo de vida" — Guía'
CITA_RGPD = '> "tratados de manera lícita, leal y transparente" — RGPD, art. 5'


def test_sin_desarrollar_heading_of_the_aepd_guide_does_not_develop_the_rgpd():
    """El caso real: proyecto con IA, con el RGPD y la guía detectados, y un informe que
    solo desarrolla la guía. Hasta la 0.5.2 devolvía [] y el aviso no salía."""
    informe = f"## {GUIA_IA}\n{CITA_GUIA}\nInterpretación: ..."
    assert normativas_sin_desarrollar(informe, DOCS_GUIA, ["RGPD", GUIA_IA]) == ["RGPD"]
    # El orden de las detectadas no cambia el resultado.
    assert normativas_sin_desarrollar(informe, DOCS_GUIA, [GUIA_IA, "RGPD"]) == ["RGPD"]


def test_sin_desarrollar_guide_heading_with_other_punctuation_is_still_the_guide():
    informe = "### Adecuación al RGPD de tratamientos que incorporan IA (AEPD)\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == ["RGPD"]


def test_sin_desarrollar_each_normativa_with_its_own_heading():
    informe = f"## RGPD\nTexto.\n## {GUIA_IA}\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == []


def test_sin_desarrollar_one_heading_can_name_two_normativas():
    """Una sección conjunta desarrolla las dos: lo que no cuenta es un nombre que solo
    aparece como parte de otro más largo."""
    assert (
        normativas_sin_desarrollar("## RGPD y LOPDGDD\nTexto.", [], ["RGPD", "LOPDGDD"])
        == []
    )
    informe = f"## {GUIA_IA} y RGPD\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == []


def test_sin_desarrollar_rgpd_quote_under_the_guide_heading_still_counts():
    """La otra vía no cambia: una cita literal que se verifica en los fragmentos del propio
    RGPD lo da por desarrollado aunque el único encabezado sea el de la guía."""
    informe = f"## {GUIA_IA}\n{CITA_GUIA}\n\n{CITA_RGPD}"
    assert normativas_sin_desarrollar(informe, DOCS_GUIA, ["RGPD", GUIA_IA]) == []


def test_sin_desarrollar_guide_quote_does_not_develop_the_rgpd():
    """Una cita de la guía se verifica en los fragmentos de la guía, no en los del RGPD."""
    informe = f"## Inteligencia artificial\n{CITA_GUIA}"
    assert normativas_sin_desarrollar(informe, DOCS_GUIA, ["RGPD", GUIA_IA]) == ["RGPD"]


def test_sin_desarrollar_a_name_inside_an_unknown_longer_one_still_counts():
    """Solo se descuentan los nombres que el análisis conoce (las normativas detectadas y
    los documentos de los fragmentos recuperados): si la guía no está entre ellos, el
    encabezado nombra el RGPD, como antes."""
    assert normativas_sin_desarrollar(f"## {GUIA_IA}\nTexto.", [], ["RGPD"]) == []
    assert (
        normativas_sin_desarrollar(f"## {GUIA_IA}\nTexto.", [DOCS_TRES[0]], ["RGPD"])
        == []
    )


def test_sin_desarrollar_a_guide_retrieved_with_one_fragment_also_owns_its_heading():
    """Revisión de la 0.5.3. `normativas` solo lleva los documentos con dos fragmentos o
    más (app/rag.py); una guía recuperada con uno no está en la lista, pero su encabezado
    sigue siendo el suyo y no desarrolla el RGPD."""
    informe = f"## {GUIA_IA}\n{CITA_GUIA}\nInterpretación: ..."
    assert normativas_sin_desarrollar(informe, DOCS_GUIA, ["RGPD"]) == ["RGPD"]


@pytest.mark.parametrize(
    "encabezado",
    [
        "## Adecuación al RGPD de tratamientos que incorporan IA",
        "## Guía de la AEPD: Adecuación al RGPD de tratamientos que incorporan IA",
        "## Guía de la AEPD: adecuación al RGPD de tratamientos que incorporan IA",
        "## Adecuación al RGPD de los tratamientos que incorporan IA (AEPD)",
        "## Adecuación al RGPD de tratamientos que incorporan Inteligencia Artificial - AEPD",
        "## Guía de adecuación al RGPD (AEPD)",
        "### Guía AEPD: el RGPD de tratamientos que incorporan IA",
    ],
)
def test_sin_desarrollar_a_paraphrased_guide_heading_is_still_the_guide(encabezado):
    """Revisión de la 0.5.3 (los dos revisores). El prompt no fija el título de las
    secciones, y el modelo puede no copiar el nombre entero de la guía. «RGPD» con las dos
    palabras que lo rodean en el nombre de la guía («adecuación al» delante o «de
    tratamientos» detrás) es el nombre de la guía, no el del RGPD: la guía tiene sección y
    el RGPD no."""
    informe = encabezado + "\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == ["RGPD"]
    assert normativas_sin_desarrollar(informe, [], [GUIA_IA, "RGPD"]) == ["RGPD"]


def test_sin_desarrollar_paraphrased_guide_heading_next_to_an_rgpd_heading():
    informe = "## RGPD\nTexto.\n## Guía de adecuación al RGPD (AEPD)\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == []
    informe = "## RGPD y guía de adecuación al RGPD (AEPD)\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == []


@pytest.mark.parametrize(
    "encabezado",
    [
        "## Obligaciones del RGPD",
        "## Reglamento General de Protección de Datos (RGPD)",
        "## 1. RGPD: obligaciones de transparencia",
        "## Aplicación del RGPD al proyecto",
    ],
)
def test_sin_desarrollar_rgpd_heading_without_the_guide_context_is_the_rgpd(encabezado):
    """Sin las palabras que rodean a «RGPD» en el nombre de la guía, el encabezado nombra
    el RGPD, aunque la guía esté detectada (y entonces la que no tiene sección es ella)."""
    informe = encabezado + "\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == [GUIA_IA]


# Tildes (revisión de la 0.5.3): el nombre de un documento del índice puede no llevarlas
# («IA Agentica desde la perspectiva de proteccion de datos - AEPD») y el modelo, que
# escribe en español correcto, las pone en el encabezado. Y al revés.

IA_AGENTICA = "IA Agentica desde la perspectiva de proteccion de datos - AEPD"


@pytest.mark.parametrize(
    ("stem", "encabezado"),
    [
        (
            IA_AGENTICA,
            "## IA Agéntica desde la perspectiva de protección de datos - AEPD",
        ),
        (GUIA_IA, "## Adecuacion al RGPD de tratamientos que incorporan IA - AEPD"),
        (
            "Guía de Privacidad desde el Diseño - AEPD",
            "### Guia de privacidad desde el diseño (AEPD)",
        ),
    ],
    ids=["tilde_en_el_encabezado", "tilde_en_el_nombre", "enie"],
)
def test_sin_desarrollar_matches_headings_with_or_without_accents(stem, encabezado):
    assert normativas_sin_desarrollar(encabezado + "\nTexto.", [], [stem]) == []


def test_sin_desarrollar_accents_do_not_hide_the_guide_from_the_rgpd():
    """El encabezado de la guía sin tildes sigue siendo el de la guía: no desarrolla el
    RGPD."""
    informe = "## Adecuacion al RGPD de tratamientos que incorporan IA - AEPD\nTexto."
    assert normativas_sin_desarrollar(informe, [], ["RGPD", GUIA_IA]) == ["RGPD"]


def _tiempo_minimo(funcion, *args) -> float:
    """El menor de tres tiempos, como en tests/test_sanitize.py."""
    tiempos = []
    for _ in range(3):
        t0 = time.perf_counter()
        funcion(*args)
        tiempos.append(time.perf_counter() - t0)
    return min(tiempos)


def test_sin_desarrollar_cost_grows_linearly_with_a_repetitive_heading():
    """Revisión de la 0.5.3: con un encabezado que repite un nombre («RGPD RGPD …»), cada
    aparición recorría la lista de todas las anteriores, y el coste crecía con el cuadrado:
    2,1 s con 8.000 repeticiones (40 kB), en el bucle de eventos. El saneado deja pasar ese
    encabezado tal cual. Se compara 1.000 con 8.000 repeticiones: 8 veces más texto debe
    tardar unas 8 veces más, no 64."""

    def medir(n: int) -> float:
        informe = "## " + "RGPD " * n + "\nTexto."
        return _tiempo_minimo(
            normativas_sin_desarrollar, informe, [], ["RGPD", GUIA_IA]
        )

    t_corto, t_largo = medir(1000), medir(8000)
    assert t_largo < 0.5
    assert t_largo < 24 * max(t_corto, 0.002)
