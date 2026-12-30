#!/usr/bin/env python3
"""Mittaa kuvien taustasävyt (src/data/savy.json) ja hiusviivaa tarvitsevat kuvat (src/data/kehys.json).

Julkaisu ajaa tämän automaattisesti, joten uudet kuvat saavat saman käsittelyn ilman käsityötä.
"""
import colorsys, io, json, math, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/data/kehys.json"
TONES = ROOT / "src/data/savy.json"
PAPER = 228          # --paper #e4e4e4
NEAR = 24            # näin lähellä taustaa oleva sävy sulautuu
SIDE_LIMIT = 0.45    # yksi sivu näin suurelta osin, tai
TOTAL_LIMIT = 0.22   # koko reunasta näin suuri osa

def melting(img):
    img = img.convert("RGB")
    w, h = img.size
    t = max(2, round(min(w, h) * 0.012))
    shares = []
    for box in ((0, 0, w, t), (0, h - t, w, h), (0, 0, t, h), (w - t, 0, w, h)):
        data = list(img.crop(box).getdata())
        hit = sum(1 for p in data if max(p) - min(p) <= 30 and abs(sum(p) / 3 - PAPER) <= NEAR)
        shares.append(hit / len(data))
    total = (shares[0] * w + shares[1] * w + shares[2] * h + shares[3] * h) / (2 * w + 2 * h)
    return max(shares), total

def tone(img):
    """Kuvan hallitseva sävy taustaa varten; mustavalkokuvalla jää harmaaksi."""
    img = img.convert("RGB")
    img.thumbnail((80, 80))
    x = y = weight = 0.0
    pixels = list(img.getdata())
    for r, g, b in pixels:
        hi, lo = max(r, g, b) / 255, min(r, g, b) / 255
        chroma = hi - lo
        if chroma < 0.06:
            continue
        hue = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)[0] * 2 * math.pi
        x += math.cos(hue) * chroma
        y += math.sin(hue) * chroma
        weight += chroma
    strength = min(0.6, weight / len(pixels) * 3.5)
    hue = (math.atan2(y, x) / (2 * math.pi)) % 1
    r, g, b = colorsys.hls_to_rgb(hue, 0.5, strength)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

def thumb(kuva):
    url = kuva.replace(" ", "%20")
    base, _, name = url.split("?")[0].rpartition("/")
    name = f"{name.rsplit('.', 1)[0]}_mobile.webp"
    if base:
        req = urllib.request.Request(f"{base}/thumbs/{name}", headers={"User-Agent": "frame-check"})
        return Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=20).read()))
    return Image.open(ROOT / "public/assets/thumbnails" / urllib.parse.unquote(name))

urls = sorted({m.strip().strip("'\"") for f in (ROOT / "src/data").glob("*.yml") if not f.name.startswith("._")
               for m in re.findall(r"^\s*(?:- )?kuva:\s*(.+)$", f.read_text(encoding="utf-8"), re.M)})
def previous(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

def measure(kuva):
    try:
        small = thumb(kuva)
        side, total = melting(small)
        ratio = round(small.width / small.height, 4) if side >= SIDE_LIMIT or total >= TOTAL_LIMIT else None
        return kuva, tone(small), ratio, None
    except Exception as error:
        return kuva, None, None, f"{kuva}: {error}"

old_tones, old_framed = previous(TONES), previous(OUT)
framed, tones, failed = {}, {}, []
with ThreadPoolExecutor(8) as pool:
    for kuva, colour, ratio, error in pool.map(measure, urls):
        if error:
            # A picture that cannot be fetched right now keeps what was measured before.
            failed.append(error)
            colour, ratio = old_tones.get(kuva), old_framed.get(kuva)
        if colour:
            tones[kuva] = colour
        if ratio:
            framed[kuva] = ratio

OUT.write_text(json.dumps(framed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
TONES.write_text(json.dumps(tones, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
summary = f"{len(urls)} kuvaa, uusia {len(set(tones) - set(old_tones))}, viiva {len(framed)}, mittaamatta {len(failed)}"
# In GitHub Actions the lines show up on the run page.
ci = os.environ.get("GITHUB_ACTIONS") == "true"
print(("::notice title=Kuvien mittaus::" if ci else "") + summary)
for line in failed[:8]:
    print(("::warning title=Kuvaa ei mitattu::" if ci else "") + line, file=None if ci else sys.stderr)
