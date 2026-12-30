#!/usr/bin/env python3
"""Packs the finished app folder so that unpacking the zip onto a USB stick is all there is to do.

    make_zip.py <app folder> <INSTALL.md> <result.zip>

The guide goes in as a web page, because that opens with a double click everywhere, on a phone too.
SPDX-License-Identifier: GPL-3.0-or-later"""
import html, re, sys, zipfile
from pathlib import Path

STYLE = """body{max-width:46rem;margin:2rem auto;padding:0 1rem;font:17px/1.55 system-ui,sans-serif;color:#22201c;background:#fbf9f4}
h1,h2{line-height:1.2;margin:2em 0 .6em}h1{margin-top:0}li{margin:.4em 0}pre,code{font-family:ui-monospace,Consolas,monospace;font-size:.92em;background:#efeadf;border-radius:4px}
code{padding:.1em .3em}pre{padding:.8em 1em;overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.6em .7em;border-top:1px solid #d9d2c3}
td:first-child{width:34%}hr{border:0;border-top:1px solid #d9d2c3;margin:2.5em 0 1em}a{color:#8a4b00}
@media(prefers-color-scheme:dark){body{color:#ece8de;background:#151412}pre,code{background:#26231e}th,td,hr{border-color:#3a362f}a{color:#ffbe5a}}"""

def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s); s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s))

def web_page(text):
    """Turns the few kinds of Markdown that INSTALL.md uses into a web page."""
    out, open_list, open_code, open_table = [], None, False, False
    def close(tag=None):
        nonlocal open_list
        if open_list and open_list != tag: out.append(f"</li></{open_list}>"); open_list = None
    for line in text.splitlines():
        code = line.startswith("        "); item = re.match(r"(\d+\.|\*) +(.*)", line); row = line.startswith("|")
        if open_code and not code: out.append("</pre>"); open_code = False
        if open_table and not row: out.append("</table>"); open_table = False
        if code: out.append(("" if open_code else "<pre>") + html.escape(line[8:])); open_code = True
        elif not line.strip(): continue
        elif item:
            tag = "ul" if item[1] == "*" else "ol"; close(tag); out.append("</li>" if open_list else f"<{tag}>"); open_list = tag; out.append("<li>" + inline(item[2]))
        elif row:
            close(); cells = [inline(c.strip()) for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"): continue
            kind = "td" if open_table else "th"; out.append(("" if open_table else "<table>") + "<tr>" + "".join(f"<{kind}>{c}</{kind}>" for c in cells) + "</tr>"); open_table = True
        elif line.startswith("   "): out.append(f"<p>{inline(line.strip())}</p>")
        else:
            close(); head = re.match(r"(#+) +(.*)", line)
            out.append("<hr>" if line == "---" else f"<h{len(head[1])}>{inline(head[2])}</h{len(head[1])}>" if head else f"<p>{inline(line)}</p>")
    close(); return f'<!doctype html>\n<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Headlights on your PS5</title>\n<style>{STYLE}</style>\n' + "\n".join(out) + "\n</html>\n"

if __name__ == "__main__":
    app, guide, result = (Path(a).resolve() for a in sys.argv[1:4]); part = result.with_name(result.name + ".part")
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("READ ME FIRST.html", web_page(guide.read_text(encoding="utf-8")).encode("utf-8"))
        for f in sorted(app.rglob("*")):
            if not f.is_file(): continue
            info = zipfile.ZipInfo.from_file(f, f"homebrew/{app.name}/{f.relative_to(app)}"); info.external_attr = 0o100777 << 16; info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes(), compresslevel=6)
    with zipfile.ZipFile(part) as z:
        if broken := z.testzip(): sys.exit(f"{broken} came out damaged")
    part.replace(result); print(f"{result} ({result.stat().st_size / 1e6:.0f} MB)")
