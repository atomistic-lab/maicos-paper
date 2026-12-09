"""Composite of the perspective view of the tube and the front view as an inset circle.

Uses the layout of the old snapshot (1024 px: tube bounding box x 36-717, y 19-717; ring
centre (737, 737), outer radius 270), here on a 2048 px canvas.
"""

import numpy as np
from PIL import Image, ImageDraw

SIZE = 2048
f = SIZE / 1024


def content(name):
    """Open an image and crop it to its non-white content."""
    im = Image.open(name).convert("RGB")
    ys, xs = np.where((np.asarray(im) < 245).any(-1))
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


canvas = Image.new("RGB", (SIZE, SIZE), "white")

tube = content("sideways.tga")
w = round((717 - 36) * f)
tube = tube.resize((w, round(tube.height * w / tube.width)), Image.LANCZOS)
canvas.paste(tube, (round(36 * f), round(19 * f)))

front = content("front.tga")
d = round(2 * 270 * f)
front = front.resize((d, d), Image.LANCZOS)
mask = Image.new("L", (d, d), 0)
ImageDraw.Draw(mask).ellipse((0, 0, d - 1, d - 1), fill=255)
canvas.paste(front, (round(737 * f - d / 2), round(737 * f - d / 2)), mask)

canvas.save("../water-in-carbon-nanotube.jpg", quality=95)
print(canvas.size, "tube", tube.size, "front", front.size)
