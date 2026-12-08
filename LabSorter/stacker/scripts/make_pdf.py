"""Builds docs/Dokumentacio.pdf from docs/Dokumentacio.md: Markdown -> HTML (mermaid rendered in the browser) -> headless Chrome PDF.
Run: python make_pdf.py   (needs the 'markdown' package and Google Chrome)
"""
import html, os, re, subprocess, sys, tempfile
import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1a1a1a; }
h1 { color: #123158; border-bottom: 3px solid #123158; padding-bottom: 4px; }
h2 { color: #123158; border-bottom: 1px solid #c8d3e3; margin-top: 1.6em; page-break-after: avoid; }
h3, h4 { color: #1d4270; page-break-after: avoid; }
img { max-width: 100%; max-height: 240mm; display: block; margin: 8px auto; page-break-inside: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 8px 0; }
th, td { border: 1px solid #c8d3e3; padding: 3px 5px; vertical-align: top; overflow-wrap: break-word; }
td a { word-break: break-all; }
th { background: #e8eef7; }
tr { page-break-inside: avoid; }
code { background: #f1f4f9; padding: 0 3px; border-radius: 3px; font-size: 9pt; }
pre { background: #f1f4f9; padding: 8px; white-space: pre-wrap; font-size: 8.5pt; }
pre.mermaid { background: none; text-align: center; page-break-inside: avoid; }
a { color: #1d5fae; }
blockquote { border-left: 4px solid #c8d3e3; margin-left: 0; padding-left: 10px; color: #444; }
"""

def main():
    md = open(os.path.join(DOCS, 'Dokumentacio.md'), encoding='utf-8').read()
    # Python-Markdown needs a blank line before a list (Obsidian doesn't); add it outside code blocks.
    out, fence, prev = [], False, ''
    for line in md.split('\n'):
        if line.startswith('```'):
            fence = not fence
        is_item = re.match(r'\s*([-*]|\d+\.)\s', line)
        if not fence and is_item and prev.strip() and not re.match(r'\s*([-*]|\d+\.)\s', prev) and not prev.lstrip().startswith('|'):
            out.append('')
        out.append(line.replace('- [ ] ', '- ☐ ') if not fence else line)
        prev = line
    md = '\n'.join(out)
    body = markdown.markdown(md, extensions=['tables', 'fenced_code', 'sane_lists', 'toc'])
    body = re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>',
                  lambda m: '<pre class="mermaid">' + html.escape(html.unescape(m.group(1)), quote=False) + '</pre>', body, flags=re.S)
    page = ('<!doctype html><html lang="hu"><head><meta charset="utf-8"><title>Stacker v2 dokumentáció</title><style>' + CSS +
            '</style><script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>'
            '<script>mermaid.initialize({startOnLoad:true, theme:"neutral"});</script></head><body>' + body + '</body></html>')
    src = os.path.join(DOCS, '_Dokumentacio.html')
    out = os.path.join(DOCS, 'Dokumentacio.pdf')
    open(src, 'w', encoding='utf-8').write(page)
    try:
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--user-data-dir=' + prof,
                            '--virtual-time-budget=20000', '--print-to-pdf=' + out, 'file:///' + src.replace(os.sep, '/')],
                           check=True, timeout=180)
    finally:
        os.remove(src)
    print('PDF', out, os.path.getsize(out))

if __name__ == '__main__':
    sys.exit(main())
