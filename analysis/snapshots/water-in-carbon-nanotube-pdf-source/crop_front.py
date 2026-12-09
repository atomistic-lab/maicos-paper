"""Central 500 x 500 px of the 720 px front views (the size of the old snapshots).

Saved as r<n>/tube-front.jpg for plot_water-in-carbon-nanotube_pdf.ipynb.
"""

from PIL import Image

for n in (7, 10, 20):
    im = Image.open(f"r{n}/tube-front.tga").convert("RGB")
    o = (im.width - 500) // 2
    im.crop((o, o, o + 500, o + 500)).save(f"r{n}/tube-front.jpg", quality=95)
