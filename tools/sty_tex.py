"""v0.44: redraw one character texture in the stylized look. python3 tools/sty_tex.py IN OUT.png
A painted 256 px texture becomes a few flat, saturated colour areas: a light smoothing, stronger colour and contrast,
then 20 colours with no dithering (clean areas, like a hand-painted toy). Used by tools/sty_people.mjs."""
import sys
from PIL import Image, ImageEnhance, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
im = im.filter(ImageFilter.MedianFilter(3))
im = ImageEnhance.Color(im).enhance(1.4)
im = ImageEnhance.Contrast(im).enhance(1.12)
im = ImageEnhance.Brightness(im).enhance(1.04)
im = im.quantize(colors=20, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)   # kept as a 20-colour palette PNG: smaller than the old JPEG
im.save(dst, optimize=True)
