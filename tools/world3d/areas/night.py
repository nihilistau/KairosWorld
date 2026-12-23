"""The wet night outside: shared by every place with a window."""
import math
import random

import numpy as np

from kit import linear_free


def rain():
    """Drops and runs on the glass: a see-through picture."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1024, 1024
    r = random.Random(3)
    im = Image.new('L', (w, h))
    d = ImageDraw.Draw(im)
    for _ in range(170):
        x, y, n = r.uniform(0, w), r.uniform(-100, h), r.uniform(20, 170)
        v = r.randint(35, 95)
        for k in range(int(n / 5)):
            d.line([x + math.sin(k * .5 + x) * .8, y + k * 5, x + math.sin(k * .5 + .5 + x) * .8, y + k * 5 + 5], fill=v if r.random() < .8 else 20, width=1 + (r.random() < .25))
    for _ in range(2300):
        x, y, s = r.uniform(0, w), r.uniform(0, h), r.choice([.6, .8, 1, 1.2, 1.7])
        d.ellipse([x - s, y - s * 1.35, x + s, y + s * 1.35], fill=r.randint(90, 235))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.55)), np.float32) / 255
    rgb = np.empty((h, w, 4), np.float32)
    rgb[..., :3] = linear_free('#c3c8e6')
    rgb[..., 3] = np.clip(a * 1.1 + .02, 0, 1)
    return rgb
