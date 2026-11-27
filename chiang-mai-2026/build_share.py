"""Build a single self-contained HTML (images + Leaflet inlined) for sharing.

Usage: python build_share.py  ->  清邁家庭旅行.html
"""
import base64, hashlib, io, re, urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent
SRC = ROOT / "index.html"
OUT = ROOT / "清邁家庭旅行.html"
MAX_W, QUALITY = 900, 72


def data_uri(rel):
    img = Image.open(ROOT / rel).convert("RGB")
    img.thumbnail((MAX_W, MAX_W * 2))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def fetch_verified(url, integrity):
    body = urllib.request.urlopen(url, timeout=30).read()
    algo, expected = integrity.split("-", 1)
    actual = base64.b64encode(hashlib.new(algo, body).digest()).decode()
    if actual != expected:
        raise SystemExit(f"Integrity mismatch for {url}")
    return body.decode("utf-8")


html = SRC.read_text(encoding="utf-8")
html = re.sub(r'images/[\w\-]+\.jpg', lambda m: data_uri(m.group(0)), html)

css_tag = re.search(r'<link rel="stylesheet" href="(https://unpkg[^"]+)" integrity="([^"]+)"[^>]*>', html)
css = fetch_verified(css_tag.group(1), css_tag.group(2))
html = html.replace(css_tag.group(0), f"<style>\n{css}\n</style>")

js_tag = re.search(r'<script src="(https://unpkg[^"]+)" integrity="([^"]+)"[^>]*></script>', html)
js = fetch_verified(js_tag.group(1), js_tag.group(2))
if "</script" in js.lower():
    raise SystemExit("Leaflet JS contains </script>; cannot inline safely")
html = html.replace(js_tag.group(0), f"<script>\n{js}\n</script>")

OUT.write_text(html, encoding="utf-8")
print(f"Built {OUT.stat().st_size / 1024 / 1024:.2f} MB", ascii(OUT.name))
