"""SI snapshot of the (7,7) tube.

Stack the three segments (z = 0-51, 51-102, 102-152 A) top to bottom, left-aligned at
the same scale.
"""

import numpy as np
from PIL import Image

rows = []
for seg in range(3):
    im = Image.open(f"r7/seg{seg}.tga").convert("RGB")
    ys, xs = np.where((np.asarray(im) < 245).any(-1))
    rows.append(im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)))
gap = 40
canvas = Image.new(
    "RGB", (max(r.width for r in rows), sum(r.height for r in rows) + 2 * gap), "white"
)
y = 0
for r in rows:
    canvas.paste(r, (0, y))
    y += r.height + gap
canvas.save("../water-in-carbon-nanotube-pdf-r7.jpg", quality=95)
print(canvas.size)
