"""
Meridian Executive Rentals — personalized invitation generator.

Supports two layouts:
  - 'square'    1200x1200  (Instagram / email; placeholders baked into base.png)
  - 'landscape' 2292x1200  (1.91:1, WhatsApp template header; clean base)

Both stamp the guest name + discount code into the navy personalization panel.
"""

import io, os, re, random, hashlib
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
FONT_SERIF = os.path.join(BASE_DIR, "fonts", "Playfair.ttf")
FONT_SANS  = os.path.join(BASE_DIR, "fonts", "Montserrat.ttf")

PANEL_BG   = (21, 50, 84)
CREAM      = (244, 239, 230)
GOLD       = (201, 169, 110)
LABEL_GREY = (150, 165, 185)

LAYOUTS = {
    "square": {
        "base": os.path.join(BASE_DIR, "base.png"),
        "center_x": 600,
        "clear_boxes": [(80, 952, 1120, 1010), (250, 1029, 950, 1053)],
        "name_cy": 981, "name_max_w": 1000, "name_max": 66, "name_min": 34,
        "code_cy": 1041, "code_size": 22, "code_track": 4, "code_gap": 26,
    },
    "landscape": {
        "base": os.path.join(BASE_DIR, "base_landscape.png"),
        "center_x": 1146,
        "clear_boxes": [],  # base panel is already clean
        "name_cy": 660, "name_max_w": 1380, "name_max": 100, "name_min": 52,
        "code_cy": 744, "code_size": 34, "code_track": 6, "code_gap": 40,
    },
}


@lru_cache(maxsize=None)
def _font(path, size, weight):
    f = ImageFont.truetype(path, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f


def _tracked(draw, text, font, cx, cy, fill, tracking):
    ws = [draw.textbbox((0,0),c,font=font)[2]-draw.textbbox((0,0),c,font=font)[0] for c in text]
    total = sum(ws) + tracking*(len(text)-1)
    asc, desc = font.getmetrics()
    x = cx - total/2; y = cy - (asc-desc)/2 - desc/2
    for c, w in zip(text, ws):
        draw.text((x, y), c, font=font, fill=fill); x += w + tracking
    return total


def _clean_name(name):
    name = re.sub(r"\s+", " ", (name or "").strip())
    small = {"de","del","la","las","los","y","da","do"}
    parts = []
    for i, w in enumerate(name.split(" ")):
        lw = w.lower()
        parts.append(lw if (i>0 and lw in small) else (lw[:1].upper()+lw[1:]))
    return (" ".join(parts))[:40] or "Huésped"


def _fit_name(draw, name, cfg):
    size = cfg["name_max"]
    while size > cfg["name_min"]:
        f = _font(FONT_SERIF, size, 500)
        if draw.textlength(name, font=f) <= cfg["name_max_w"]:
            return f
        size -= 2
    return _font(FONT_SERIF, cfg["name_min"], 500)


def make_code(prefix="MRD"):
    ab = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return f"{prefix}-" + "".join(random.choice(ab) for _ in range(4))


def generate(name, code=None, layout="landscape"):
    cfg = LAYOUTS[layout]
    code = (code or make_code()).upper()
    img = Image.open(cfg["base"]).convert("RGB")
    draw = ImageDraw.Draw(img)
    cx = cfg["center_x"]

    for box in cfg["clear_boxes"]:
        draw.rectangle(box, fill=PANEL_BG)

    # guest name (hero)
    nm = _clean_name(name)
    nf = _fit_name(draw, nm, cfg)
    nw = draw.textlength(nm, font=nf)
    asc, desc = nf.getmetrics()
    ny = cfg["name_cy"] - (asc-desc)/2 - desc/2
    draw.text((cx - nw/2, ny), nm, font=nf, fill=CREAM)

    # code line: "CÓDIGO" (grey) + value (gold)
    lf = _font(FONT_SANS, cfg["code_size"], 600)
    vf = _font(FONT_SANS, cfg["code_size"], 700)
    tr, gap = cfg["code_track"], cfg["code_gap"]
    def width(t, f): return sum(draw.textbbox((0,0),c,font=f)[2]-draw.textbbox((0,0),c,font=f)[0] for c in t)+tr*(len(t)-1)
    lw, cw = width("CÓDIGO", lf), width(code, vf)
    start = cx - (lw+gap+cw)/2
    _tracked(draw, "CÓDIGO", lf, start+lw/2, cfg["code_cy"], LABEL_GREY, tr)
    _tracked(draw, code, vf, start+lw+gap+cw/2, cfg["code_cy"], GOLD, tr)
    return img


def generate_bytes(name, code=None, layout="landscape", fmt="PNG"):
    img = generate(name, code, layout)
    buf = io.BytesIO(); img.save(buf, fmt, optimize=True); buf.seek(0)
    return buf.getvalue(), (code or "").upper()


if __name__ == "__main__":
    for lay in ("landscape","square"):
        for n,c in [("María José Giménez","MRD-7K2Q"),
                    ("Maria Fernanda de los Santos Rodríguez","MRD-3B8N")]:
            out = generate(n, c, lay)
            fn = f"out_{lay}_{n.split()[0]}.png"
            out.save(os.path.join(BASE_DIR, fn), optimize=True)
            print("wrote", fn, out.size)
