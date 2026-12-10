#!/usr/bin/env python3
"""Extrai logo de fundo liso (claro ou escuro) com alfa suave, sem halos de JPEG.

Uso: python3 _ferramentas/logo_ink.py <entrada> <saida.png> [--fundo claro|escuro] [--px 900] [--sr]
- Amplia (EDSR x4 se --sr e o modelo existir; senão Lanczos) e suaviza artefatos.
- Alfa = distância de cada pixel até a cor do fundo (amostrada nas bordas), normalizada.
- Cor = cor original "des-misturada" do fundo, para manter bordas limpas.
- Recorta as bordas transparentes e salva PNG com o lado maior = --px.
"""
import argparse, os
import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--fundo', default='auto')
ap.add_argument('--px', type=int, default=900)
ap.add_argument('--sr', action='store_true')
ap.add_argument('--lo', type=float, default=0.10, help='limiar inferior do alfa (0-1)')
ap.add_argument('--hi', type=float, default=0.55, help='limiar superior do alfa (0-1)')
a = ap.parse_args()

im = Image.open(a.src).convert('RGB')
w, h = im.size
scale = max(1, int(np.ceil(1600 / max(w, h))))
if a.sr and scale > 1:
    try:
        import cv2
        sr = cv2.dnn_superres.DnnSuperResImpl_create()
        sr.readModel(os.path.expanduser('~/models/EDSR_x4.pb')); sr.setModel('edsr', 4)
        im = Image.fromarray(cv2.cvtColor(sr.upsample(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)), cv2.COLOR_BGR2RGB))
    except Exception as e:
        print('SR falhou, usando Lanczos:', e)
        im = im.resize((w * scale, h * scale), Image.LANCZOS)
elif scale > 1:
    im = im.resize((w * scale, h * scale), Image.LANCZOS)
im = im.filter(ImageFilter.GaussianBlur(0.8))
arr = np.asarray(im).astype(np.float32) / 255
border = np.concatenate([arr[:4].reshape(-1, 3), arr[-4:].reshape(-1, 3), arr[:, :4].reshape(-1, 3), arr[:, -4:].reshape(-1, 3)])
bg = np.median(border, axis=0)
if a.fundo == 'claro':
    bg = np.maximum(bg, 0.85)
dist = np.sqrt(((arr - bg) ** 2).sum(-1)) / np.sqrt(3)
far = np.percentile(dist, 99.5)
alpha = np.clip((dist / max(far, 1e-3) - a.lo) / (a.hi - a.lo), 0, 1)
# des-mistura: C = (P - (1-α)·BG)/α
al = np.clip(alpha, 1e-3, 1)[..., None]
col = np.clip((arr - (1 - al) * bg) / al, 0, 1)
out = np.dstack([col, alpha]) 
img = Image.fromarray((out * 255).astype(np.uint8), 'RGBA')
bbox = img.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox()
img = img.crop(bbox)
img.thumbnail((a.px, a.px), Image.LANCZOS)
img.save(a.out, optimize=True)
print(a.out, img.size, 'bg', (bg * 255).round())
