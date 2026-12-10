#!/usr/bin/env python3
"""Gera o site de um hotel/pousada a partir do JSON de dados.

Uso:  python3 _templates/hospedagem/build.py _dados/<slug>.json [--fotos <pasta>]

- Lê o JSON (dados reais coletados no Google, Booking e Instagram).
- Renderiza site.html.j2 + style.css.j2 com a paleta da marca.
- Copia e otimiza as fotos para <slug>/img/.
"""
import argparse, colorsys, datetime, json, shutil, sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return '#' + ''.join(f'{max(0, min(255, round(x * 255))):02X}' for x in rgb)


def shade(h, light=None, sat=None):
    hh, ll, ss = colorsys.rgb_to_hls(*hex_to_rgb(h))
    return rgb_to_hex(colorsys.hls_to_rgb(hh, ll if light is None else light, ss if sat is None else sat))


def lum(h):
    def ch(x):
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def rgba(h, a):
    r, g, b = (round(x * 255) for x in hex_to_rgb(h))
    return f'rgba({r},{g},{b},{a})'


def palette(cfg):
    p = cfg['primary']
    hh, ll, ss = colorsys.rgb_to_hls(*hex_to_rgb(p))
    c = {'primary': p, 'accent': cfg.get('accent', p)}
    # botão precisa de contraste com o texto
    if contrast(p, '#FFFFFF') >= 3.2:
        c['on_primary'] = '#FFFFFF'
    else:
        c['on_primary'] = '#14171C'
    c['dark'] = cfg.get('dark') or shade(p, light=max(0.16, ll - 0.14))
    link = p
    l2 = ll
    while contrast(link, '#FFFFFF') < 4.5 and l2 > 0.08:
        l2 -= 0.03
        link = shade(p, light=l2)
    c['link'] = cfg.get('link') or link
    c['soft'] = rgba(p, .12)
    c['bg'] = '#FFFFFF'
    c['bg_alt'] = cfg.get('bg_alt') or shade(p, light=0.965, sat=min(ss, 0.45))
    c['footer_bg'] = cfg.get('footer_bg') or shade(p, light=0.09, sat=min(ss, 0.35))
    c['primary_shadow'] = rgba(p, .55)
    c['hero_hl'] = cfg.get('hero_hl') or shade(p, light=0.78, sat=min(1, ss + 0.1))
    c['hero_from'] = cfg.get('hero_from') or shade(p, light=0.16, sat=min(ss, 0.55))
    c['hero_to'] = cfg.get('hero_to') or shade(p, light=0.30, sat=min(ss, 0.6))
    c['glow'] = rgba(shade(p, light=0.6), .35)
    c['band_overlay'] = rgba(shade(p, light=0.12), .74)
    c['band_overlay2'] = rgba(shade(p, light=0.2), .42)
    return c


NAV = [('quartos', 'Quartos'), ('sobre', 'Sobre'), ('galeria', 'Galeria'), ('avaliacoes', 'Avaliações'), ('contato', 'Localização')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dados')
    ap.add_argument('--fotos')
    args = ap.parse_args()
    d = json.loads(Path(args.dados).read_text(encoding='utf-8'))
    out = ROOT / d['slug']
    (out / 'img').mkdir(parents=True, exist_ok=True)
    env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(['html', 'j2']))
    c = palette(d['cores'])
    d.setdefault('textos', {})
    tipo = d.get('tipo', 'pousada')
    d['de_nome'] = ('do ' if tipo in ('hotel', 'hostel', 'flat', 'apart') else 'da ') + d['nome']

    gal = d.get('galeria', [])
    for g in gal:
        g['cls'] = ''
    if gal:
        gal[0]['cls'] = 'wide tall'
        faltam = (4 - (4 + len(gal) - 1) % 4) % 4
        for g in gal[1:][::-1][:faltam]:
            g['cls'] = 'wide'

    nav = [{'href': f'#{k}', 'label': lbl} for k, lbl in NAV
           if k == 'contato' or d.get({'avaliacoes': 'depoimentos'}.get(k, k))]
    js_data = json.dumps({'nome': d['nome'], 'de_nome': d['de_nome'], 'whatsapp': d['whatsapp'],
                          'quartos': [{'nome': q['nome'], 'preco': q.get('preco'), 'hospedes': q.get('hospedes')}
                                      for q in d.get('quartos', [])]}, ensure_ascii=False)
    (out / 'style.css').write_text(env.get_template('style.css.j2').render(c=c), encoding='utf-8')
    html = env.get_template('site.html.j2').render(d=d, c=c, nav=nav, js_data=js_data, ano=datetime.date.today().year)
    (out / 'index.html').write_text(html, encoding='utf-8')

    if args.fotos:
        from PIL import Image
        src = Path(args.fotos)
        wanted = {d['hero']['imagem']} | ({d['hero']['imagem2']} if d['hero'].get('imagem2') else set())
        if d.get('sobre'):
            wanted.add(d['sobre']['imagem'])
        if d.get('cta_imagem'):
            wanted.add(d['cta_imagem'])
        wanted |= {g['img'] for g in gal}
        wanted |= {q['img'] for q in d.get('quartos', []) if q.get('img')}
        for name in sorted(wanted):
            im = Image.open(src / name).convert('RGB')
            im.thumbnail((1600, 1600))
            im.save(out / 'img' / name, quality=82, optimize=True, progressive=True)
        if d.get('logo'):
            shutil.copy(src / d['logo'], out / 'img' / d['logo'])
    print(f"{d['slug']}: quartos={len(d.get('quartos', []))} galeria={len(gal)} link={c['link']} on={c['on_primary']}")


if __name__ == '__main__':
    sys.exit(main())
