"""Painting beside render.

    python -m kw3d.compare <painting> <render> <out.jpg>

Writes three rows: painting | render, then a half-and-half overlay | where light differs. Prints
numbers that only mean something against the previous round's numbers."""

import sys

import numpy as np
from PIL import Image, ImageFilter
from skimage.color import rgb2lab
from skimage.metrics import structural_similarity


def compare(a, b, out, w=960):
    A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    h = round(w * A.height / A.width)
    A, B = A.resize((w, h), Image.LANCZOS), B.resize((w, h), Image.LANCZOS)
    x, y = (np.asarray(i.filter(ImageFilter.GaussianBlur(w / 120)), np.float32) / 255 for i in (A, B))
    la, lb = rgb2lab(x), rgb2lab(y)
    dl = lb[..., 0] - la[..., 0]
    heat = np.stack([np.clip(0.5 + dl / 40, 0, 1), np.full_like(dl, 0.5) - np.abs(dl) / 80, np.clip(0.5 - dl / 40, 0, 1)], -1)
    sheet = Image.new("RGB", (w * 2 + 8, h * 2 + 8), (128, 128, 128))
    sheet.paste(A, (0, 0)); sheet.paste(B, (w + 8, 0))
    sheet.paste(Image.blend(A, B, 0.5), (0, h + 8))
    sheet.paste(Image.fromarray((np.clip(heat, 0, 1) * 255).astype(np.uint8)), (w + 8, h + 8))
    sheet.save(out, quality=90)
    ga, gb = (np.asarray(i.convert("L").filter(ImageFilter.GaussianBlur(2)), np.float32) for i in (A, B))
    s = structural_similarity(ga, gb, data_range=255, win_size=21)
    c = float(np.sqrt(((la - lb) ** 2).sum(-1)).mean())
    m = lambda l: " ".join(f"{v:.1f}" for v in l.reshape(-1, 3).mean(0))
    print(f"structure {s:.3f}  colour-distance {c:.1f}  mean Lab painting {m(la)}  render {m(lb)}")


if __name__ == "__main__":
    compare(*sys.argv[1:4])
