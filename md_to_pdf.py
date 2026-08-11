#!/usr/bin/env python3
"""Convert a Markdown report to an A3 landscape PDF.

Usage:
    python md_to_pdf.py ARCHITECTURE-REPORT.md
    python md_to_pdf.py ARCHITECTURE-REPORT.md -o architecture-report.pdf

Relative images such as assets/network.png are resolved relative to the
Markdown file, so the script can be called from any working directory.
"""

from __future__ import annotations

import argparse
import asyncio
import html
import re
import sys
import tempfile
from pathlib import Path

import markdown
from playwright.async_api import async_playwright


DEFAULT_CSS = r"""
@page {
  size: A4 portrait;
  margin: 12mm 14mm 12mm;
}

:root {
  --navy: #0f2747;
  --blue: #1d4ed8;
  --orange: #ea580c;
  --green: #15803d;
  --purple: #7e22ce;
  --red: #b91c1c;
  --border: #cbd5e1;
  --muted: #475569;
}

* { box-sizing: border-box; }

html {
  font-family: Arial, "Noto Sans", sans-serif;
  color: #172033;
  font-size: 9.5pt;
  line-height: 1.35;
  print-color-adjust: exact;
  -webkit-print-color-adjust: exact;
}

body { margin: 0; }

h1, h2, h3, h4 {
  color: var(--navy);
  line-height: 1.15;
  page-break-after: avoid;
  break-after: avoid;
}

h1 {
  margin: 0 0 2mm;
  padding-bottom: 1.5mm;
  font-size: 18pt;
  text-align: center;
  border-bottom: 2px solid var(--navy);
}

h2 {
  margin: 3.5mm 0 1.5mm;
  padding: 1.2mm 2.5mm;
  color: white;
  background: var(--navy);
  border-radius: 1.2mm;
  font-size: 12pt;
  page-break-after: avoid;
  break-after: avoid;
}

h3 { margin: 2.5mm 0 1mm; font-size: 10.5pt; page-break-after: avoid; break-after: avoid; }
p { margin: 0 0 1.5mm; }
ul, ol { margin: 1mm 0 1.5mm 4mm; padding-left: 3.5mm; }
li { margin-bottom: 0.5mm; }

a { color: var(--blue); text-decoration: none; }
strong { color: var(--navy); }

img {
  display: block;
  max-width: 100%;
  max-height: 90mm;
  width: auto;
  height: auto;
  margin: 1.5mm auto 1mm;
  object-fit: contain;
  page-break-inside: avoid;
  break-inside: avoid;
}

/* Put an image and its following caption together where possible. */
p:has(> img) {
  margin: 1.5mm 0 0.5mm;
  page-break-inside: avoid;
  break-inside: avoid;
}

table {
  width: 100%;
  margin: 1.5mm 0 2.5mm;
  border-collapse: collapse;
  font-size: 8pt;
  page-break-inside: avoid;
  break-inside: avoid;
}

thead { display: table-header-group; }
tr { page-break-inside: avoid; break-inside: avoid; }

th {
  padding: 1.5mm 2mm;
  color: white;
  background: var(--navy);
  border: 1px solid var(--navy);
  text-align: left;
}

td {
  padding: 1.2mm 1.8mm;
  vertical-align: top;
  border: 1px solid var(--border);
}

tbody tr:nth-child(even) { background: #f8fafc; }

blockquote {
  margin: 1.5mm 0;
  padding: 1.5mm 2.5mm;
  background: #fff7ed;
  border-left: 3.5px solid var(--orange);
  page-break-inside: avoid;
  break-inside: avoid;
}

blockquote p:last-child { margin-bottom: 0; }

pre {
  margin: 1.5mm 0;
  padding: 2mm;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  background: #0f172a;
  color: #e2e8f0;
  border-radius: 1.2mm;
  font-size: 7.5pt;
  line-height: 1.25;
  page-break-inside: avoid;
  break-inside: avoid;
}

code {
  font-family: Consolas, "Liberation Mono", monospace;
  font-size: 0.9em;
}

:not(pre) > code {
  padding: 0.2mm 0.8mm;
  color: #9f1239;
  background: #fff1f2;
  border-radius: 0.8mm;
}

.mermaid {
  display: flex;
  justify-content: center;
  align-items: center;
  margin: 2mm auto 3mm;
  max-width: 100%;
  overflow: visible;
  page-break-inside: avoid;
  break-inside: avoid;
}

.mermaid svg {
  max-width: 100% !important;
  height: auto !important;
  max-height: 140mm !important;
}
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert Markdown to a print-ready PDF using Chromium."
    )
    parser.add_argument("input", type=Path, help="Input Markdown file")
    parser.add_argument("-o", "--output", type=Path, help="Output PDF path")
    parser.add_argument(
        "--css", type=Path, help="Optional CSS file appended after the default CSS"
    )
    parser.add_argument(
        "--format", default="A4", help="Paper format supported by Chromium (default: A4)"
    )
    parser.add_argument(
        "--landscape", action="store_true", help="Use landscape orientation"
    )
    parser.add_argument(
        "--title", help="Override the HTML/PDF document title"
    )
    return parser.parse_args()


def first_heading(markdown_text: str) -> str | None:
    match = re.search(r"^#\s+(.+?)\s*$", markdown_text, flags=re.MULTILINE)
    return match.group(1).strip() if match else None


def build_html(md_path: Path, custom_css: str, title_override: str | None) -> str:
    source = md_path.read_text(encoding="utf-8")
    title = title_override or first_heading(source) or md_path.stem

    body = markdown.markdown(
        source,
        extensions=[
            "extra",
            "tables",
            "fenced_code",
            "sane_lists",
            "toc",
            "attr_list",
        ],
        output_format="html5",
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>{DEFAULT_CSS}\n{custom_css}</style>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
</head>
<body>
{body}
</body>
</html>
"""


def find_system_browser() -> str | None:
    """Locate system-installed Chrome/Chromium/Edge across Windows, Linux, and macOS."""
    import os
    import shutil

    for name in ["google-chrome", "chromium", "chromium-browser", "msedge", "chrome"]:
        path = shutil.which(name)
        if path and Path(path).exists():
            return path

    if sys.platform.startswith("darwin"):
        mac_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
        for p in mac_paths:
            if Path(p).exists():
                return p
    elif sys.platform.startswith("win32"):
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pfx86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", r"C:\Users\Default\AppData\Local")
        win_paths = [
            rf"{pf}\Google\Chrome\Application\chrome.exe",
            rf"{pfx86}\Google\Chrome\Application\chrome.exe",
            rf"{local_app}\Google\Chrome\Application\chrome.exe",
            rf"{pf}\Microsoft\Edge\Application\msedge.exe",
            rf"{pfx86}\Microsoft\Edge\Application\msedge.exe",
        ]
        for p in win_paths:
            if Path(p).exists():
                return p
    else:  # Linux
        linux_paths = [
            "/usr/bin/google-chrome",
            "/usr/bin/chromium-browser",
            "/usr/bin/chromium",
            "/snap/bin/chromium",
        ]
        for p in linux_paths:
            if Path(p).exists():
                return p
    return None


async def convert_file(md_path: Path, args: argparse.Namespace) -> Path:
    if not md_path.is_file():
        raise FileNotFoundError(f"Markdown file not found: {md_path}")

    if args.output and not args.input.is_dir():
        output = args.output.expanduser().resolve()
    else:
        # Default output directory: pdf-output/
        if md_path.parent.name == "md-source":
            output_dir = md_path.parent.parent / "pdf-output"
        else:
            output_dir = md_path.parent / "pdf-output"
        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / f"{md_path.stem}.pdf"

    custom_css = ""
    if args.css:
        css_path = args.css.expanduser().resolve()
        custom_css = css_path.read_text(encoding="utf-8")

    document = build_html(md_path, custom_css, args.title)

    # Temporary HTML created beside Markdown file so relative asset paths resolve
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".html",
        prefix=".md-to-pdf-",
        dir=md_path.parent,
        encoding="utf-8",
        delete=False,
    ) as tmp:
        tmp.write(document)
        html_path = Path(tmp.name)

    try:
        async with async_playwright() as playwright:
            try:
                browser = await playwright.chromium.launch(headless=True)
            except Exception:
                sys_browser = find_system_browser()
                if sys_browser:
                    browser = await playwright.chromium.launch(executable_path=sys_browser, headless=True)
                else:
                    raise
            page = await browser.new_page()
            await page.goto(html_path.as_uri(), wait_until="networkidle")
            
            # Render Mermaid diagrams if present
            await page.evaluate("""async () => {
                const mermaidNodes = document.querySelectorAll('pre code.language-mermaid, pre code.mermaid, pre.mermaid');
                if (mermaidNodes.length > 0) {
                    for (const node of mermaidNodes) {
                        const pre = node.closest('pre') || node;
                        const code = node.textContent;
                        const container = document.createElement('div');
                        container.className = 'mermaid';
                        container.textContent = code;
                        if (pre.parentNode) {
                            pre.parentNode.replaceChild(container, pre);
                        }
                    }
                    if (typeof mermaid !== 'undefined') {
                        mermaid.initialize({ startOnLoad: false, theme: 'default' });
                        try {
                            await mermaid.run();
                        } catch (e) {
                            console.error('Mermaid render error:', e);
                        }
                    }
                }
            }""")
            await page.wait_for_timeout(1000)
            
            await page.emulate_media(media="print")
            await page.pdf(
                path=str(output),
                format=args.format,
                landscape=args.landscape,
                print_background=True,
                prefer_css_page_size=True,
                display_header_footer=True,
                header_template="<div></div>",
                footer_template=(
                    '<div style="width:100%;font-size:8px;color:#64748b;'
                    'text-align:center;padding:0 10mm">'
                    '<span class="title"></span> — '
                    '<span class="pageNumber"></span>/<span class="totalPages"></span>'
                    "</div>"
                ),
                margin={"top": "14mm", "right": "16mm", "bottom": "16mm", "left": "16mm"},
            )
            await browser.close()
    finally:
        html_path.unlink(missing_ok=True)

    return output


async def convert(args: argparse.Namespace) -> list[Path]:
    target = args.input.expanduser().resolve()
    if target.is_dir():
        md_files = sorted([f for f in target.rglob("*.md") if f.is_file()])
        if not md_files:
            raise FileNotFoundError(f"No Markdown (.md) files found in directory: {target}")
        results = []
        for md_file in md_files:
            res = await convert_file(md_file, args)
            results.append(res)
        return results
    else:
        res = await convert_file(target, args)
        return [res]


def main() -> int:
    args = parse_args()
    try:
        results = asyncio.run(convert(args))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print(
            "If Chromium is missing, run: python -m playwright install chromium",
            file=sys.stderr,
        )
        return 1

    for res in results:
        print(f"Created: {res}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

