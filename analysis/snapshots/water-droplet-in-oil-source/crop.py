"""Square crop around the rendered box.

Uses the margins of the old snapshot (box 655 px of 660 px).
"""

import numpy as np
from PIL import Image

im = Image.open("render.tga").convert("RGB")
a = np.asarray(im)
ys, xs = np.where((a < 245).any(-1))
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
side = round(max(xs.max() - xs.min(), ys.max() - ys.min()) * 660 / 655)
left, top = round(cx - side / 2), round(cy - side / 2)
im = im.crop((left, top, left + side, top + side))
im.save("../water-droplet-in-oil.jpg", quality=95)
print(im.size)
