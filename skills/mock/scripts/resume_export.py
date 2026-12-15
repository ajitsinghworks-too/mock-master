#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Export an ATS-safe resume into 4 downloadable formats: .md, .txt, print-PDF .html, and native .docx.

Zero third-party dependencies — generates valid single-column OOXML `.docx` via stdlib `zipfile` + XML.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import OUTPUT_DIR, emit_json, find_project_root  # noqa: E402

_BOLD_MD_RE = re.compile(r"\*\*(.+?)\*\*")


def _slugify(raw: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    return s or "resume"


def _strip_md_inline(text: str) -> str:
    return _BOLD_MD_RE.sub(r"\1", text).strip()


def _parse_blocks(md_text: str) -> list[tuple[str, str]]:
    """Parse resume Markdown into linear blocks: (kind, text) preserving strict top-to-bottom order."""
    blocks: list[tuple[str, str]] = []
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            blocks.append(("title", _strip_md_inline(line[2:])))
        elif line.startswith("## "):
            blocks.append(("h2", _strip_md_inline(line[3:])))
        elif line.startswith("### "):
            blocks.append(("h3", _strip_md_inline(line[4:])))
        elif line.startswith(("- ", "* ", "• ")):
            blocks.append(("bullet", _strip_md_inline(line[2:])))
        else:
            blocks.append(("p", _strip_md_inline(line)))
    return blocks


def to_plain_text(md_text: str) -> str:
    """Linear ATS copy-paste preview matching exact text-extraction order."""
    lines: list[str] = []
    for kind, text in _parse_blocks(md_text):
        if kind == "title":
            lines.append(text.upper())
        elif kind == "h2":
            lines.extend(["", text.upper(), "-" * len(text)])
        elif kind == "h3":
            lines.extend(["", text])
        elif kind == "bullet":
            lines.append(f"- {text}")
        else:
            lines.append(text)
    return "\n".join(lines).strip() + "\n"


def to_print_html(md_text: str) -> str:
    """Single-column, system-font, print-to-PDF HTML with zero tables, icons, or headers/footers."""
    body_parts: list[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            body_parts.append("</ul>")
            in_list = False

    for kind, text in _parse_blocks(md_text):
        safe = html.escape(text)
        if kind == "bullet":
            if not in_list:
                body_parts.append("<ul>")
                in_list = True
            body_parts.append(f"  <li>{safe}</li>")
        else:
            close_list()
            if kind == "title":
                body_parts.append(f"<h1>{safe}</h1>")
            elif kind == "h2":
                body_parts.append(f"<h2>{safe}</h2>")
            elif kind == "h3":
                body_parts.append(f"<h3>{safe}</h3>")
            else:
                body_parts.append(f"<p>{safe}</p>")
    close_list()
    inner = "\n".join(body_parts)
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\" />\n"
        "<title>ATS-Safe Resume</title>\n<style>\n"
        "  body { font-family: Calibri, Arial, Helvetica, sans-serif; font-size: 11pt; line-height: 1.38; "
        "color: #111827; background: #f3f4f6; margin: 0; padding: 24px; }\n"
        "  .toolbar { max-width: 780px; margin: 0 auto 12px; display: flex; justify-content: flex-end; gap: 8px; }\n"
        "  .btn { background: #0f172a; color: #fff; border: 0; padding: 8px 14px; border-radius: 6px; "
        "cursor: pointer; font-size: 10pt; }\n"
        "  .page { max-width: 780px; margin: 0 auto; background: #fff; padding: 0.6in 0.7in; "
        "box-shadow: 0 2px 12px rgba(0,0,0,.08); }\n"
        "  h1 { font-size: 18pt; margin: 0 0 4px; letter-spacing: 0.2px; }\n"
        "  h2 { font-size: 12.5pt; margin: 14px 0 6px; border-bottom: 1px solid #cbd5e1; "
        "padding-bottom: 2px; text-transform: uppercase; }\n"
        "  h3 { font-size: 11pt; margin: 10px 0 3px; }\n"
        "  p { margin: 2px 0 6px; }\n"
        "  ul { margin: 2px 0 8px 18px; padding: 0; }\n"
        "  li { margin: 2px 0; }\n"
        "  @media print { body { background: #fff; padding: 0; } .toolbar { display: none; } "
        ".page { box-shadow: none; padding: 0.5in; max-width: none; } }\n"
        "</style>\n</head>\n<body>\n"
        "<div class=\"toolbar\"><button class=\"btn\" onclick=\"window.print()\">Print / Save as PDF</button></div>\n"
        f"<main class=\"page\">\n{inner}\n</main>\n</body>\n</html>\n"
    )


def _docx_paragraph(kind: str, text: str) -> str:
    safe = xml_escape(text)
    if kind == "title":
        return (
            '<w:p><w:pPr><w:spacing w:after="60"/></w:pPr>'
            f'<w:r><w:rPr><w:b/><w:sz w:val="36"/></w:rPr><w:t>{safe}</w:t></w:r></w:p>'
        )
    if kind == "h2":
        return (
            '<w:p><w:pPr><w:spacing w:before="180" w:after="60"/>'
            '<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="CBD5E1"/></w:pBdr></w:pPr>'
            f'<w:r><w:rPr><w:b/><w:sz w:val="26"/></w:rPr><w:t>{xml_escape(text.upper())}</w:t></w:r></w:p>'
        )
    if kind == "h3":
        return (
            '<w:p><w:pPr><w:spacing w:before="120" w:after="40"/></w:pPr>'
            f'<w:r><w:rPr><w:b/><w:sz w:val="22"/></w:rPr><w:t>{safe}</w:t></w:r></w:p>'
        )
    if kind == "bullet":
        return (
            '<w:p><w:pPr><w:ind w:left="360" w:hanging="180"/><w:spacing w:after="40"/></w:pPr>'
            f'<w:r><w:rPr><w:sz w:val="21"/></w:rPr><w:t xml:space="preserve">• {safe}</w:t></w:r></w:p>'
        )
    return (
        '<w:p><w:pPr><w:spacing w:after="60"/></w:pPr>'
        f'<w:r><w:rPr><w:sz w:val="21"/></w:rPr><w:t>{safe}</w:t></w:r></w:p>'
    )


def write_docx(md_text: str, out_path: Path) -> None:
    """Create a valid, single-column ATS-safe `.docx` file with pure stdlib `zipfile`."""
    paragraphs = "".join(_docx_paragraph(kind, text) for kind, text in _parse_blocks(md_text))
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/>'
        "</w:rPr></w:rPrDefault></w:docDefaults>"
        "</w:styles>"
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paragraphs}"
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="864" w:right="1008" w:bottom="864" w:left="1008"/></w:sectPr>'
        "</w:body></w:document>"
    )
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/document.xml", document_xml)


def export_all(md_text: str, out_dir: Path, slug: str) -> dict[str, Any]:
    """Write .md, .txt, .html, and .docx into `out_dir/resumes/<slug>/`."""
    target_dir = out_dir / "resumes" / _slugify(slug)
    target_dir.mkdir(parents=True, exist_ok=True)
    clean_slug = _slugify(slug)

    md_path = target_dir / f"{clean_slug}.md"
    txt_path = target_dir / f"{clean_slug}.txt"
    html_path = target_dir / f"{clean_slug}.html"
    docx_path = target_dir / f"{clean_slug}.docx"

    md_path.write_text(md_text.rstrip() + "\n", encoding="utf-8")
    txt_path.write_text(to_plain_text(md_text), encoding="utf-8")
    html_path.write_text(to_print_html(md_text), encoding="utf-8")
    write_docx(md_text, docx_path)

    return {
        "output_dir": str(target_dir),
        "files": {
            "markdown": str(md_path),
            "ats_plain_text": str(txt_path),
            "print_pdf_html": str(html_path),
            "word_docx": str(docx_path),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Export ATS-safe resume to .md, .txt, .html, and .docx.")
    ap.add_argument("--input", "-i", required=True, type=Path, help="Input Markdown resume.")
    ap.add_argument("--slug", default="resume", help="Output filename slug (e.g. jane-doe-marketing-mgr).")
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None, help="Explicit output directory (defaults to _mock-output).")
    args = ap.parse_args()

    md_text = args.input.read_text(encoding="utf-8-sig")
    if args.out_dir:
        out_root = args.out_dir.resolve()
    else:
        root = (args.project_root or find_project_root() or Path.cwd()).resolve()
        out_root = root / OUTPUT_DIR
    emit_json(export_all(md_text, out_root, args.slug))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
