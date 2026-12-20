"""Bundle the website into one self-contained HTML file that also works offline.

Inlines site/style.css, site/data.js and site/app.js, and downloads KaTeX and the two web fonts
once to embed them as data URIs. Writes dist/awesome-ramsey-numbers.html.
"""
import base64
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT/"site"
OUT = ROOT/"dist/awesome-ramsey-numbers.html"
KATEX = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9/"
FONTS = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap"
# Google serves woff2 to a modern browser.
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def data_uri(url, mime):
    return f"data:{mime};base64," + base64.b64encode(get(url)).decode()


def fonts_css():
    css = get(FONTS).decode()
    # Keep the Latin subsets only. latin-ext covers names such as Erdős.
    blocks = re.findall(r"/\* ([a-z-]+) \*/\s*(@font-face\s*{[^}]*})", css)
    keep = [b for subset, b in blocks if subset in ("latin", "latin-ext")]
    return "\n".join(re.sub(r"url\((https://[^)]+)\)", lambda m: f"url({data_uri(m.group(1), 'font/woff2')})", b) for b in keep)


def katex_css():
    css = get(KATEX + "katex.min.css").decode()

    def src(m):
        woff2 = re.search(r"url\((fonts/[^)]+\.woff2)\)", m.group(0)).group(1)
        return f"src:url({data_uri(KATEX + woff2, 'font/woff2')}) format(\"woff2\")"
    return re.sub(r"src:[^;}]+", src, css)


def script(text):
    return "<script>" + text.replace("</script", "<\\/script") + "</script>"


def main():
    html = (SITE/"index.html").read_text(encoding="utf-8")
    html = re.sub(r'<link rel="preconnect"[^>]*>\n', "", html)
    swaps = {
        f'<link rel="stylesheet" href="{FONTS}">': f"<style>{fonts_css()}</style>",
        f'<link rel="stylesheet" href="{KATEX}katex.min.css">': f"<style>{katex_css()}</style>",
        '<link rel="stylesheet" href="style.css">': "<style>" + (SITE/"style.css").read_text(encoding="utf-8") + "</style>",
        '<script src="data.js"></script>': script((SITE/"data.js").read_text(encoding="utf-8")),
        f'<script src="{KATEX}katex.min.js"></script>': script(get(KATEX + "katex.min.js").decode()),
        '<script src="app.js"></script>': script((SITE/"app.js").read_text(encoding="utf-8")),
    }
    done = 0
    for old, new in swaps.items():
        if old in html:
            html = html.replace(old, new, 1)
            done += 1
    if done != 6 or re.search(r'(href|src)="(?!https?://github|#|data:)[^"]+\.(css|js)"', html):
        raise SystemExit("index.html changed shape: update scripts/bundle.py")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
