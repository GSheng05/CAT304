"""Build an offline review file outside the repository. Run with the destination path."""
import base64
import sys
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text(encoding="utf8")


def uri(name, mime):
    data = base64.b64encode((root / name).read_bytes()).decode()
    return f"data:{mime};base64,{data}"


css = read("preview.css").replace("inter.woff2", uri("inter.woff2", "font/woff2"))
html = read("index.html").replace('<link rel="stylesheet" href="preview.css" />', f"<style>{css}</style>")
for name in ("icons.js", "preview.js"):
    html = html.replace(f'<script src="{name}"></script>', f"<script>{read(name)}</script>")
html = html.replace("classroom.webp", uri("classroom.webp", "image/webp"))
for font in ("Inter", "Lucide"):
    html += "\n<!-- " + read(font + "-LICENSE.txt") + " -->"
Path(sys.argv[1]).write_text(html, encoding="utf8")
