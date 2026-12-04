"""Prepara imágenes de ODOS.
  python tools/prepare_assets.py web      -> www/assets (icono sin fondo blanco, banner)
  python tools/prepare_assets.py android  -> íconos y splash dentro de android/
Fuentes (reemplaza estos archivos con los tuyos): assets/icon.png y assets/banner.png
"""
import sys, os, glob
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_BG = "#E8F3FC"          # color de fondo del ícono adaptable de Android (cámbialo si quieres)
WHITE_THR = 232              # lo que sea más claro que esto y conecte con el borde se vuelve transparente

def hex2rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def remove_white(im):
    im = im.convert("RGBA"); a = np.array(im)
    white = (a[:, :, :3].min(axis=2) >= WHITE_THR) | (a[:, :, 3] < 12)
    lab, _ = ndi.label(white)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    bg = ndi.binary_dilation(bg, iterations=2)       # come el borde claro anti-aliasing
    a[bg, 3] = 0
    out = Image.fromarray(a)
    box = out.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    return out.crop(box) if box else out

def fit(im, size, scale=1.0, bg=None):
    canvas = Image.new("RGBA", (size, size), bg or (0, 0, 0, 0))
    t = int(size * scale); r = min(t / im.width, t / im.height)
    s = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    canvas.alpha_composite(s, ((size - s.width) // 2, (size - s.height) // 2))
    return canvas

def load_logo():
    return remove_white(Image.open(os.path.join(ROOT, "assets", "icon.png")))

def web():
    logo = load_logo(); out = os.path.join(ROOT, "www", "assets"); os.makedirs(out, exist_ok=True)
    fit(logo, 512, .92).save(os.path.join(out, "icon.png"))
    fit(logo, 512, .92).save(os.path.join(out, "icon-512.png"))
    fit(logo, 192, .92).save(os.path.join(out, "icon-192.png"))
    fit(logo, 180, .80, hex2rgb(ICON_BG) + (255,)).convert("RGB").save(os.path.join(out, "apple-touch-icon.png"))
    b = Image.open(os.path.join(ROOT, "assets", "banner.png")).convert("RGBA")
    if b.width > 1400: b = b.resize((1400, int(b.height * 1400 / b.width)), Image.LANCZOS)
    b.save(os.path.join(out, "banner.png"))
    print("web ok")

def android():
    res = os.path.join(ROOT, "android", "app", "src", "main", "res")
    logo = load_logo(); bg = hex2rgb(ICON_BG)
    for d, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
        p = os.path.join(res, "mipmap-" + d); os.makedirs(p, exist_ok=True)
        leg = fit(logo, px, .92)
        leg.save(os.path.join(p, "ic_launcher.png")); leg.save(os.path.join(p, "ic_launcher_round.png"))
    for d, px in {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}.items():
        fit(logo, px, .60).save(os.path.join(res, "mipmap-" + d, "ic_launcher_foreground.png"))
    any26 = os.path.join(res, "mipmap-anydpi-v26"); os.makedirs(any26, exist_ok=True)
    xml = ('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
           '    <background android:drawable="@color/odos_icon_bg"/>\n    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n')
    for n in ("ic_launcher.xml", "ic_launcher_round.xml"):
        open(os.path.join(any26, n), "w").write(xml)
    vals = os.path.join(res, "values"); os.makedirs(vals, exist_ok=True)
    open(os.path.join(vals, "odos_colors.xml"), "w").write(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="odos_icon_bg">%s</color>\n</resources>\n' % ICON_BG)
    for p in glob.glob(os.path.join(res, "**", "splash.png"), recursive=True):
        w, h = Image.open(p).size; c = Image.new("RGBA", (w, h), bg + (255,)); m = min(w, h)
        s = fit(logo, int(m * .38)); c.alpha_composite(s, ((w - s.width) // 2, (h - s.height) // 2)); c.convert("RGB").save(p)
    sx = os.path.join(vals, "strings.xml")
    if os.path.exists(sx):
        import re; t = open(sx, encoding="utf-8").read()
        t = re.sub(r'(<string name="app_name">)[^<]*', r"\1ODOS", t)
        t = re.sub(r'(<string name="title_activity_main">)[^<]*', r"\1ODOS", t)
        open(sx, "w", encoding="utf-8").write(t)
    print("android ok")

if __name__ == "__main__":
    {"web": web, "android": android}[sys.argv[1] if len(sys.argv) > 1 else "web"]()
