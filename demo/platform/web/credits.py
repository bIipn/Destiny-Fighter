#!/usr/bin/env python3
"""Puts the credits on the page: the table in THIRD_PARTY.md becomes the list under "Credits", and the licence texts become one file beside the page.

    python3 platform/web/credits.py <folder of the finished page>

THIRD_PARTY.md is the only place where credits are written down, so the page can never fall behind it."""
import html, pathlib, re, sys

web = pathlib.Path(__file__).resolve().parent; demo = web.parents[1]; out = pathlib.Path(sys.argv[1])
CC = {'3.0': 'https://creativecommons.org/licenses/by/3.0/', '4.0': 'https://creativecommons.org/licenses/by/4.0/'}
# what the page leaves out: tools that make files but are not in them, and libraries only the PS5 build has
SKIP = ('Tool that makes', '`third_party/khronos`')


def rich(text):
    """The little bit of Markdown the table uses, as HTML."""
    text = html.escape(text, quote=False)
    text = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', lambda m: f'<a href="{html.escape(m[2])}" target="_blank" rel="noopener">{m[1]}</a>', text)
    return re.sub(r'`([^`]+)`', r'\1', text)


rows = [[c.strip() for c in line.strip().strip('|').split('|')] for line in (demo / 'THIRD_PARTY.md').read_text().splitlines() if line.startswith('|')][2:]
items = []
for what, where, licence in rows:
    if what.startswith(SKIP): continue
    what = re.sub(r'^`third_party/(\w+)`$', r'Program part', what); what = what.split(': `')[0]
    licence = re.sub(r'CC BY (3\.0|4\.0)', lambda m: f'[CC BY {m[1]}]({CC[m[1]]})', licence)
    items.append(f'<li><b>{rich(what)}</b> {rich(where)}. <i>{rich(licence)}</i></li>')
assert len(items) > 15, 'the table in THIRD_PARTY.md is not where it was'
page = out / 'index.html'; text = page.read_text(); mark = '<!-- credits -->'
assert text.count(mark) == 1, f'{page} has no place for the credits'
page.write_text(text.replace(mark, ''.join(items)))

parts = [(p.stem, p) for p in sorted((web / 'licences').glob('*.txt'))] + [('ufbx', demo / 'third_party/ufbx/LICENSE'), ('stb', demo / 'third_party/stb/LICENSE'), ('Barlow', demo / 'assets/fonts/OFL.txt')] \
    + [(p.name.split('-')[0], p) for p in sorted((demo / 'tools/env/fonts').glob('*.txt'))]
(out / 'licences.txt').write_text('\n\n'.join(f'{"=" * 100}\n{name}\n{"=" * 100}\n\n{p.read_text(errors="replace").strip()}' for name, p in parts) + '\n')
print(f'credits: {len(items)} lines, {len(parts)} licences')
