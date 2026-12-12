"""Erzeugt app/icon.ico und docs/icon.png (Buch + Lupe + «EAG»)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
S = 1024
BG = (29, 78, 216)       # blau
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle([40, 40, S - 40, S - 40], radius=170, fill=BG)
# Buch
d.rounded_rectangle([180, 330, 505, 800], radius=28, fill=(255, 255, 255))
d.rounded_rectangle([519, 330, 844, 800], radius=28, fill=(226, 236, 255))
for i in range(5):
    y = 420 + i * 80
    d.rectangle([240, y, 445, y + 22], fill=BG)
    d.rectangle([580, y, 785, y + 22], fill=(150, 175, 230))
# Lupe
cx, cy, r = 650, 610, 140
d.line([cx + 95, cy + 95, cx + 290, cy + 290], fill=(30, 41, 59), width=70)
d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(30, 41, 59), width=50)
# Schrift
font = None
for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
    if Path(f).exists():
        font = ImageFont.truetype(f, 230); break
d.text((S / 2, 190), "EAG", font=font, fill=(255, 255, 255), anchor="mm")
(ROOT / "docs").mkdir(exist_ok=True)
im.resize((256, 256), Image.LANCZOS).save(ROOT / "docs" / "icon.png")
im.save(ROOT / "app" / "icon.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("ok")
