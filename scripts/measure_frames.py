#!/usr/bin/env python3
"""Mittaa, mitkä kuvat sulautuvat harmaaseen taustaan, ja kirjaa ne tiedostoon src/data/kehys.json."""
import colorsys, io, json, math, re, sys, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/data/kehys.json"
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

urls = sorted({m.strip().strip("'\"") for f in (ROOT / "src/data").glob("*.yml")
               for m in re.findall(r"^\s*(?:- )?kuva:\s*(.+)$", f.read_text(encoding="utf-8"), re.M)})
framed, tones, failed = {}, {}, []
for kuva in urls:
    try:
        small = thumb(kuva)
        side, total = melting(small)
        tones[kuva] = tone(small)
    except Exception as error:
        failed.append(f"{kuva}: {error}")
        continue
    if side >= SIDE_LIMIT or total >= TOTAL_LIMIT:
        framed[kuva] = round(small.width / small.height, 4)
OUT.write_text(json.dumps(framed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
(ROOT / "src/data/savy.json").write_text(json.dumps(tones, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"{len(urls)} kuvaa, viiva {len(framed)}, mittaamatta {len(failed)}")
print("\n".join(failed[:8]), file=sys.stderr)
