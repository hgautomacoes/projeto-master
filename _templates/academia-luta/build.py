#!/usr/bin/env python3
"""Gera o site de uma academia de luta a partir do JSON de dados.

Uso:  python3 _templates/academia-luta/build.py _dados/<slug>.json [--fotos <pasta>]

- Lê o JSON da empresa (dados reais coletados) e o nível definido (1, 2 ou 3).
- Renderiza o template-mestre (site.html.j2 + style.css.j2) com a paleta da marca.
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
    return '#' + ''.join(f'{max(0, min(255, round(c * 255))):02X}' for c in rgb)


def shade(h, light=None, sat=None):
    r, g, b = hex_to_rgb(h)
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    return rgb_to_hex(colorsys.hls_to_rgb(hh, ll if light is None else light, ss if sat is None else sat))


def luminance(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def rgba(h, a):
    r, g, b = (round(c * 255) for c in hex_to_rgb(h))
    return f'rgba({r},{g},{b},{a})'


def build_palette(cfg):
    """Monta o mapa de cores da marca (Seção 5-B), mantendo a função de cada cor."""
    p = cfg['primary']
    dark_theme = cfg.get('tema') == 'escuro'
    c = {
        'primary': p,
        'bright': cfg.get('bright') or shade(p, light=0.6),
        'dark': cfg.get('dark') or shade(p, light=0.3),
        'accent': cfg.get('accent', p),
        'dark_theme': dark_theme,
    }
    c['on_primary'] = '#111111' if contrast(p, '#111111') > contrast(p, '#FFFFFF') else '#FFFFFF'
    if dark_theme:
        c.update(bg='#0B0B0D', bg_alt='#121215', surface='#17171B', border='rgba(255,255,255,.08)',
                 text='#D9D9DE', muted='#A2A2AB', heading='#FFFFFF', footer_bg='#060607',
                 icon_bg=rgba(p, .14), band=p, band_text=c['on_primary'])
        # cor de destaque legível sobre fundo escuro
        c['link'] = c['bright'] if contrast(c['bright'], '#17171B') >= 4.5 else shade(p, light=0.68)
    else:
        c.update(bg='#FFFFFF', bg_alt=cfg.get('bg_alt') or shade(p, light=0.97, sat=0.35), surface='#FFFFFF',
                 border='rgba(15,20,30,.08)', text='#30343B', muted='#5C626C', heading='#111317',
                 footer_bg=cfg.get('footer_bg', '#0E0F12'), icon_bg=rgba(p, .1), band=cfg.get('band') or c['dark'],
                 band_text='#FFFFFF')
        # texto/realce na cor da marca precisa de 4,5:1 sobre branco (WCAG AA)
        link = p
        light = colorsys.rgb_to_hls(*hex_to_rgb(p))[1]
        while contrast(link, '#FFFFFF') < 4.5 and light > 0.1:
            light -= 0.03
            link = shade(p, light=light)
        c['link'] = link
        if contrast(c['band'], '#FFFFFF') < 4.5:
            c['band'] = link
    c['hero_tint'] = rgba(p, .35)
    return c


NAV_N2 = [('modalidades', 'Modalidades'), ('horarios', 'Horários'), ('planos', 'Planos'),
          ('equipe', 'Professores'), ('depoimentos', 'Avaliações'), ('contato', 'Contato')]

SECTIONS = {
    1: ['hero', 'stats', 'modalidades', 'equipe', 'depoimentos', 'contato'],
    2: ['hero', 'stats', 'modalidades', 'sobre', 'beneficios', 'horarios', 'planos', 'equipe', 'galeria',
        'depoimentos', 'cta', 'contato'],
}

PAGES_N3 = {
    'index': {'file': 'index.html', 'label': 'Início',
              'sections': ['hero', 'stats', 'sobre', 'modalidades', 'beneficios', 'equipe', 'galeria', 'depoimentos', 'cta']},
    'modalidades': {'file': 'modalidades.html', 'label': 'Modalidades', 'sections': ['page-hero', 'modalidades', 'cta']},
    'horarios': {'file': 'horarios.html', 'label': 'Horários', 'sections': ['page-hero', 'horarios', 'cta']},
    'planos': {'file': 'planos.html', 'label': 'Planos', 'sections': ['page-hero', 'planos', 'cta']},
    'contato': {'file': 'contato.html', 'label': 'Contato', 'sections': ['page-hero', 'contato']},
}


def has(d, key):
    return bool(d.get(key))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dados')
    ap.add_argument('--fotos', help='pasta com as fotos originais da empresa')
    args = ap.parse_args()

    d = json.loads(Path(args.dados).read_text(encoding='utf-8'))
    out = ROOT / d['slug']
    (out / 'img').mkdir(parents=True, exist_ok=True)

    env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(['html', 'j2']),
                      trim_blocks=False, lstrip_blocks=False)
    c = build_palette(d['cores'])
    # Galeria em mosaico sem buracos (grade de 4 colunas): 1ª foto 2x2, demais 1x1 e,
    # se sobrar espaço na última linha, algumas fotos viram 2x1.
    gal = d.get('galeria', [])
    if gal:
        for g in gal:
            g['cls'] = ''
        gal[0]['cls'] = 'wide tall'
        faltam = (4 - (4 + len(gal) - 1) % 4) % 4
        for g in gal[1:][::-1][:faltam]:
            g['cls'] = 'wide'
    ano = datetime.date.today().year

    # CSS
    css = env.get_template('style.css.j2').render(c=c, stats=d.get('stats', []))
    (out / 'style.css').write_text(css, encoding='utf-8')

    tpl = env.get_template('site.html.j2')
    nivel = d['nivel']
    files = []
    if nivel in (1, 2):
        sections = [s for s in SECTIONS[nivel] if s in ('hero', 'stats', 'cta', 'contato') or has(d, s if s != 'horarios' else 'grade')]
        nav = [{'href': f'#{k}', 'label': lbl} for k, lbl in NAV_N2 if k in sections]
        html = tpl.render(d=d, sections=sections, nav=nav, page=None, page_key='index', pages_map={},
                          page_title=f"{d['nome']} | {d['titulo_seo']}", ano=ano,
                          show_prices_in_cards=not has(d, 'planos'))
        (out / 'index.html').write_text(html, encoding='utf-8')
        files.append('index.html')
    else:
        pages = {k: v for k, v in PAGES_N3.items()
                 if k in ('index', 'contato') or has(d, {'modalidades': 'modalidades', 'horarios': 'grade', 'planos': 'planos'}[k])}
        pages_map = {k: v['file'] for k, v in pages.items()}
        pages_map.setdefault('modalidades', 'index.html#modalidades')
        for key, pg in pages.items():
            nav = [{'href': v['file'], 'label': v['label'], 'active': k == key} for k, v in pages.items()]
            sections = [s for s in pg['sections'] if s in ('hero', 'page-hero', 'stats', 'cta', 'contato')
                        or has(d, s if s != 'horarios' else 'grade')]
            meta = d.get('paginas', {}).get(key, {})
            title = d['nome'] + (f" | {meta.get('titulo_aba', pg['label'])}" if key != 'index' else f" | {d['titulo_seo']}")
            html = tpl.render(d=d, sections=sections, nav=nav, page=meta, page_key=key, pages_map=pages_map,
                              page_title=title, ano=ano, show_prices_in_cards=(key != 'index'))
            (out / pg['file']).write_text(html, encoding='utf-8')
            files.append(pg['file'])

    # Fotos e logo
    if args.fotos:
        from PIL import Image
        src = Path(args.fotos)
        wanted = {d['hero']['imagem']}
        if d.get('sobre'):
            wanted.add(d['sobre']['imagem'])
        wanted |= {g['img'] for g in d.get('galeria', [])}
        wanted |= {p['foto'] for p in d.get('equipe', []) if p.get('foto')}
        wanted |= {pg.get('imagem') for pg in d.get('paginas', {}).values() if pg.get('imagem')}
        for name in sorted(wanted):
            im = Image.open(src / name).convert('RGB')
            im.thumbnail((1400, 1400))
            im.save(out / 'img' / name, quality=84, optimize=True, progressive=True)
        if d.get('logo'):
            shutil.copy(src / d['logo'], out / 'img' / d['logo'])

    print(f"{d['slug']}: nível {nivel} | páginas: {', '.join(files)} | link={c['link']} | tema={'escuro' if c['dark_theme'] else 'claro'}")


if __name__ == '__main__':
    sys.exit(main())
