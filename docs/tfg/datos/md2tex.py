"""Convierte la respuesta real de producción (Markdown) a LaTeX y extrae datos derivados.

Entrada:  datos/informe_ejemplo.json, datos/eval_13casos.txt
Salida:   datos/informe_ejemplo.md, datos/informe_ejemplo.tex, datos/eval_13casos.csv
Uso:      python datos/md2tex.py   (desde la raíz del repo legaldev-tfg)
"""

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Caracteres fuera de Latin-1 que pdflatex (inputenc utf8 + T1) no tiene definidos o que
# conviene normalizar. Todo lo demás fuera de la lista blanca se sustituye por "?" y se avisa.
CHAR_MAP = {
    "\u2011": "-",  # guion no separable (LSSI‑1)
    "\u2010": "-",
    "\u2012": "--",
    "\u00a0": "~",
    "\u2009": "\\,",
    "\u202f": "\\,",
    "\u200b": "",
    "\u200c": "",
    "\u200d": "",
    "\ufeff": "",
    "\u2192": "$\\rightarrow$",
    "\u2190": "$\\leftarrow$",
    "\u2265": "$\\geq$",
    "\u2264": "$\\leq$",
    "\u2260": "$\\neq$",
    "\u00d7": "$\\times$",
    "\u2022": "\\textbullet{}",
    "\u2713": "\\checkmark{}",
    "\u2714": "\\checkmark{}",
    "\u26a0": "\\textbf{(!)}",
    "\ufe0f": "",
    "\u2003": "\\quad{}",
    "\u2002": "\\enspace{}",
}
WHITELIST_EXTRA = set("–—‘’“”…«»¿¡°€·áéíóúñüÁÉÍÓÚÑÜàèìòùçÇ")


def escape_tex(text: str) -> str:
    out = []
    for ch in text:
        if ch in CHAR_MAP:
            out.append(CHAR_MAP[ch])
        elif ch == "\\":
            out.append("\\textbackslash{}")
        elif ch in "&%$#_{}":
            out.append("\\" + ch)
        elif ch == "~":
            out.append("\\textasciitilde{}")
        elif ch == "^":
            out.append("\\textasciicircum{}")
        elif ch == '"':
            out.append("\\textquotedbl{}")
        elif ord(ch) < 128 or ch in WHITELIST_EXTRA or unicodedata.category(ch).startswith("L"):
            out.append(ch)
        else:
            print(f"AVISO: carácter sin mapa U+{ord(ch):04X} ({unicodedata.name(ch, '?')}) -> '?'")
            out.append("?")
    return "".join(out)


def inline_md(text: str) -> str:
    """Negrita, cursiva y código en línea de Markdown → LaTeX (sobre texto YA escapado)."""
    text = re.sub(r"\\textasciitilde\{\}", "~", text)  # no aplica; conservado por claridad
    text = re.sub(r"`([^`]+)`", r"\\codigo{\1}", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)
    text = re.sub(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"\\textit{\1}", text)
    return text


def md_to_tex(md: str) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
    tex: list[str] = []
    in_list = False
    in_quote = False

    def close_list():
        nonlocal in_list
        if in_list:
            tex.append("\\end{itemize}")
            in_list = False

    def close_quote():
        nonlocal in_quote
        if in_quote:
            tex.append("\\end{quote}")
            in_quote = False

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            close_list()
            close_quote()
            tex.append("")
            continue
        if stripped == "---":
            close_list()
            close_quote()
            tex.append("\\medskip\\hrule\\medskip")
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            close_list()
            close_quote()
            level = len(m.group(1))
            title = inline_md(escape_tex(m.group(2)))
            cmd = "subsection*" if level <= 2 else "subsubsection*"
            tex.append(f"\\{cmd}{{{title}}}")
            continue
        if stripped.startswith(">"):
            close_list()
            if not in_quote:
                tex.append("\\begin{quote}\\small")
                in_quote = True
            tex.append(inline_md(escape_tex(stripped.lstrip("> ").strip())))
            continue
        m = re.match(r"^[-*]\s+(.*)$", stripped)
        if m:
            close_quote()
            if not in_list:
                tex.append("\\begin{itemize}")
                in_list = True
            tex.append("  \\item " + inline_md(escape_tex(m.group(1))))
            continue
        close_list()
        close_quote()
        tex.append(inline_md(escape_tex(stripped)))
    close_list()
    close_quote()
    return "\n".join(tex) + "\n"


def convert_report() -> None:
    data = json.loads((ROOT / "informe_ejemplo.json").read_text(encoding="utf-8"))
    md = data["respuesta_completa"]
    (ROOT / "informe_ejemplo.md").write_text(md, encoding="utf-8", newline="\n")
    (ROOT / "informe_ejemplo.tex").write_text(md_to_tex(md), encoding="utf-8", newline="\n")
    print("informe_ejemplo.md / .tex escritos;", len(md), "caracteres;",
          "normativas:", data["normativas_detectadas"], "citas:", data["citas"]["total"],
          "verificadas:", data["citas"]["verificadas"])


def convert_eval() -> None:
    rows = []
    for line in (ROOT / "eval_13casos.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(OK|NOK)\s+(\S+)\s+(\d+%|N/A)\s+(\d+)\s+(\d+)\s+(\d+)\s*(.*)$", line.strip())
        if m:
            status, label, recall, fp, chunks, sources, problems = m.groups()
            rows.append((label, status, recall, fp, chunks, sources, problems.strip()))
    out = ["caso,estado,recall,fp,chunks,fuentes,problemas"]
    out += [",".join(r) for r in rows]
    (ROOT / "eval_13casos.csv").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("eval_13casos.csv:", len(rows), "casos")


if __name__ == "__main__":
    convert_report()
    convert_eval()
