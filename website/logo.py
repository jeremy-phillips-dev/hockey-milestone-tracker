"""Optional: regenerate the transparent crest with Pillow; never modify the source."""
from pathlib import Path
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
with Image.open(here.parent / 'logo-home.JPG') as source:
    logo = source.convert('RGBA')
ImageDraw.floodfill(logo, (0, 0), (0, 0, 0, 0), thresh=155)
logo = logo.crop(logo.getbbox())
logo.thumbnail((780, 780), Image.Resampling.LANCZOS)
logo.save(here / 'public/raiders.webp', quality=93, method=6)
