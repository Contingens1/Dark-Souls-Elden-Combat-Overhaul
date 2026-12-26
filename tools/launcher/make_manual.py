#!/usr/bin/env python3
"""make_manual.py --version X --out DIR : the manual of the package, one page per language (Manual_PL.html, Manual_EN.html).

Sources: native/er_engine/docs/*_pl.md and *_en.md; the table of options comes from native/er_engine/setup/options.json, so the
manual always says the same as the window. Needs markdown-it-py (pip install markdown-it-py).
"""
import argparse
import html
import json
import re
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2] / "native" / "er_engine"
TEXT = {"pl": {"title": "Podręcznik", "options": "Wszystkie opcje", "coop": "Seamless Co-op", "testers": "Dla testerów: co warto sprawdzić", "option": "Opcja", "what": "Co robi"},
        "en": {"title": "Manual", "options": "All options", "coop": "Seamless Co-op", "testers": "For testers: what is worth checking", "option": "Option", "what": "What it does"}}
CSS = """
:root{color-scheme:dark;--bg:#12110e;--side:#0c0b0a;--card:#1b1915;--line:#3a352b;--text:#e9e2d2;--muted:#a59c88;--gold:#d9b25f;--link:#e6c06c}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:20px}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 "Segoe UI",Inter,"Noto Sans",system-ui,sans-serif;display:grid;grid-template-columns:270px minmax(0,1fr)}
nav{background:var(--side);border-right:1px solid var(--line);padding:26px 0;height:100vh;position:sticky;top:0;overflow:auto}
nav b{display:block;font:500 21px/1.25 Marcellus,Georgia,serif;color:var(--gold);padding:0 22px}nav small{display:block;color:var(--muted);padding:3px 22px 18px}
nav a{display:block;color:var(--text);text-decoration:none;padding:6px 22px;font-size:14.5px}nav a:hover{background:var(--card);color:var(--gold)}
main{max-width:900px;padding:34px 40px 90px}h1,h2,h3{font-family:Marcellus,Georgia,serif;font-weight:500;line-height:1.25}
h2{font-size:27px;color:var(--gold);margin:56px 0 14px;padding-top:18px;border-top:1px solid var(--line)}main>h2:first-child{margin-top:0;border:0;padding:0}
h3{font-size:20px;margin:30px 0 8px}h4{font-size:16px;color:var(--gold);margin:22px 0 6px}
a{color:var(--link)}li{margin:5px 0}ul,ol{padding-left:24px}em{color:var(--muted);font-style:normal;font-size:.92em}
code{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:1px 5px;font:13.5px Consolas,"DejaVu Sans Mono",monospace;overflow-wrap:anywhere}
blockquote{margin:18px 0;padding:10px 18px;background:#2a1a10;border-left:3px solid #c0621f;border-radius:0 6px 6px 0}blockquote p{margin:4px 0}
.wide{overflow-x:auto}table{border-collapse:collapse;width:100%;margin:14px 0;font-size:15px}th,td{text-align:left;vertical-align:top;padding:8px 12px;border-bottom:1px solid var(--line)}th{color:var(--muted);font-weight:500}
@media(max-width:820px){body{display:block}nav{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}nav a{display:inline-block;padding:4px 10px}nav b,nav small{padding-left:10px}main{padding:22px 18px 60px}}
"""


def options(lang: str) -> str:
    cat, t, out = json.loads((ROOT / "setup" / "options.json").read_text("utf-8")), TEXT[lang], []
    cell = lambda s: s.replace("|", "\\|").replace("\n", " ")
    for g in cat["groups"]:
        out += [f"\n### {g['title'][lang]}\n", f"| {t['option']} | {t['what']} |", "|---|---|"]
        for o in cat["options"]:
            if o["group"] == g["id"]:
                more = " " + o["reward"][lang] if o.get("reward") else ""
                out.append(f"| **{cell(o['title'][lang])}** | {cell(o['text'][lang] + more)} |")
    return "\n".join(out)


def page(lang: str, version: str) -> str:
    t = TEXT[lang]
    read = lambda n: (ROOT / "docs" / f"{n}_{lang}.md").read_text("utf-8-sig").replace("\r\n", "\n").strip()
    deeper = lambda s: re.sub(r"(?m)^(#{2,3}) ", r"#\1 ", s)
    md = read("manual")
    for mark, value in (("{OPTIONS}", options(lang)), ("{COOP}", f"## {t['coop']} {{#coop}}\n\n" + deeper(read("coop"))),
                        ("{TESTERS}", f"## {t['testers']} {{#testy}}\n\n" + deeper(read("testers"))), ("{CHANGES}", read("changes"))):
        if md.count(mark) != 1:
            raise SystemExit(f"make_manual.py: {mark} must be in manual_{lang}.md once")
        md = md.replace(mark, value)
    md = md.replace("{VERSION}", version)
    if not re.search(rf"(?m)^### {re.escape(version)}$", md):
        raise SystemExit(f"make_manual.py: changes_{lang}.md has no entry for {version}")
    toc, body = [], MarkdownIt("commonmark", {"html": False}).enable("table").render(md)

    def heading(m):
        title, ident = m.group(1), m.group(2)
        toc.append(f'<a href="#{ident}">{title}</a>')
        return f'<h2 id="{ident}">{title}</h2>'
    body = re.sub(r"<h2>(.*?) \{#([a-z]+)\}</h2>", heading, body)
    if "<h2>" in body or "{" in re.sub(r"<code>.*?</code>", "", body, flags=re.S):
        raise SystemExit(f"make_manual.py: a chapter without an id or a placeholder left in manual_{lang}.md")
    body = body.replace("<table>", '<div class="wide"><table>').replace("</table>", "</table></div>")
    return (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>ER-Inspired DSR Remake {html.escape(version)}: {t['title']}</title>\n<style>{CSS}</style>\n</head>\n<body>\n"
            f"<nav><b>ER-Inspired DSR Remake</b><small>{t['title']}, v{html.escape(version)}</small>{''.join(toc)}</nav>\n<main>\n{body}</main>\n</body>\n</html>\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    pages = {lang: page(lang, a.version) for lang in TEXT}
    ids = {lang: re.findall(r'<h2 id="(\w+)"', p) for lang, p in pages.items()}
    if ids["pl"] != ids["en"]:
        raise SystemExit(f"make_manual.py: the chapters differ: {ids}")
    for lang, p in pages.items():
        (a.out / f"Manual_{lang.upper()}.html").write_text(p, "utf-8", newline="\n")
    print(f"manual: {len(ids['pl'])} chapters, " + ", ".join(f"Manual_{x.upper()}.html {len(p.encode()) // 1024} KB" for x, p in pages.items()))


main()
