#!/usr/bin/env python3
"""Gera um wordmark tipográfico (PNG transparente) quando o negócio não tem logo publicada.

Uso: python3 wordmark.py "Pousada" "Aconchego" saida.png --cor "#1F6F5C" [--acento "#E0A800"]
Linha 1 (pequena, espaçada) + linha 2 (grande, serifada) + filete de acento.
"""
import argparse
from PIL import Image, ImageDraw, ImageFont

SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SANS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'

ap = argparse.ArgumentParser()
ap.add_argument('l1'); ap.add_argument('l2'); ap.add_argument('out')
ap.add_argument('--cor', default='#1F2937'); ap.add_argument('--acento', default=None)
a = ap.parse_args()

f2 = ImageFont.truetype(SERIF, 150)
f1 = ImageFont.truetype(SANS, 52)
tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
w2 = tmp.textlength(a.l2, font=f2)
l1 = ' '.join(a.l1.upper())
w1 = tmp.textlength(l1, font=f1)
W = int(max(w1, w2) + 60); H = 300
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.text(((W - w1) / 2, 18), l1, font=f1, fill=a.cor)
d.text(((W - w2) / 2, 78), a.l2, font=f2, fill=a.cor)
ac = a.acento or a.cor
d.rounded_rectangle([W / 2 - 70, H - 26, W / 2 + 70, H - 16], radius=5, fill=ac)
im = im.crop(im.getbbox())
im.save(a.out)
print(a.out, im.size)
