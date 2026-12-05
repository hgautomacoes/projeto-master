#!/usr/bin/env python3
"""Recorta bordas transparentes do logo 4K, aplica limiar opcional de fundo e gera master + web.
uso: finalize_logo.py <in-4k.png> <out-master.png> <out-web.png> [--limiar-preto N]"""
import sys, numpy as np
from PIL import Image
src, master, web = sys.argv[1:4]
lim = int(sys.argv[sys.argv.index('--limiar-preto') + 1]) if '--limiar-preto' in sys.argv else 0
im = Image.open(src).convert('RGBA'); a = np.array(im).astype(np.float32)
if lim:
    mx = a[..., :3].max(axis=2)
    a[..., 3] = np.where(mx < lim, 0, a[..., 3] * np.clip((mx - lim) / 40, 0, 1))
    im = Image.fromarray(a.astype(np.uint8))
alpha = np.array(im)[..., 3]
ys, xs = np.where(alpha > 24)
pad = int(max(im.size) * 0.01)
box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, im.width), min(ys.max() + pad, im.height))
im = im.crop(box)
s = 3840 / max(im.size); im4 = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) if s != 1 else im
im4.save(master, optimize=True)
w = im.copy(); w.thumbnail((600, 600), Image.LANCZOS); w.save(web, optimize=True)
print(src, '->', im4.size, w.size)
