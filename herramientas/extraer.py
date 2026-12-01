"""Genera data.js e img/*.webp del catálogo online de codificación GTC a partir del PDF «Codificación.pdf».

Uso (desde la carpeta codificacion/):
    python herramientas/extraer.py "ruta/a/Codificación.pdf"
Opcional: --sin-fotos para regenerar solo data.js. Necesita `pip install pymupdf pillow`.

La columna de cantidad por caja (Q/Caja, Cant. por caja) se descarta a propósito: en la web el cliente escribe la cantidad que quiere.
"""
import json, re, sys, os
import pymupdf as fitz
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = re.compile(r'^\d{3}[0-9A-Z][0-9A-Za-z\-/\.]{4,}$')

# Página del PDF → sección, subtítulo del bloque y si la columna Material se usa como grupo
PAGES = {
    3: dict(s='ribbon', t=None, gcol='Material'),
    4: dict(s='nearedge', t=None, gcol='Material'),
    5: dict(s='poliamida', t=None, gcol='Material'),
    6: dict(s='papel', t=None, gcol=None),
    7: dict(s='etiquetas', t='Etiquetas para envíos y logística', gcol=None),
    8: dict(s='etiquetas', t='Etiquetas en rollo por material', gcol='Material'),
}
SECTIONS = [
    dict(id='ribbon', n='Ribbon', d='Cera, cera resina y resina para imprimir códigos de barras y etiquetas en papeles, cartulinas, vinilos, poliamidas, poliéster y satinados.'),
    dict(id='nearedge', n='Ribbon Near Edge', d='Para impresoras de cabezal near edge. Buena calidad de impresión y resistencia a la abrasión y la humedad; ideal para empaque flexible.'),
    dict(id='poliamida', n='Poliamida y satín', d='Cintas para etiquetas de composición e identificación en indumentaria, calzado e higiene. Resisten lavado, calor y solventes.'),
    dict(id='papel', n='Papel térmico', d='Rollos para tickets, recibos de caja y comanderas. Imprimen por calor, sin tinta.'),
    dict(id='etiquetas', n='Etiquetas térmicas', d='Etiquetas autoadhesivas en ilustración, OPP y térmicas, para logística, e-commerce, balanzas e industria.'),
]
DROP = {'Q/Caja', 'Cant. Por Caja'}
COLS = {'Sku': 'Código', 'SKU': 'Código', 'Ancho (mm)': 'Ancho (mm)', 'Largo (mts)': 'Largo (m)', 'Alto (mts)': 'Largo (m)',
        'Alto (mm)': 'Alto (mm)', 'Largo (mm)': 'Alto (mm)', 'Cant. De Bandas': 'Bandas', 'Cant. Por Rollo': 'Etiq. x rollo', 'Banda': 'Bandas'}
GROUPS = {'Etiquetas Mercado Libre': 'Etiquetas Mercado Libre', 'Termico ECO': 'Térmico Eco', 'Termico TOP': 'Térmico Top'}
FIX = {'Ilustracion': 'Ilustración', 'Termico Eco': 'Térmico Eco', 'Termico Top': 'Térmico Top', 'Opp': 'OPP', 'Satin': 'Satín', 'Satin Color': 'Satín color'}


def lines(page):
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = re.sub(r'\s+', ' ', ''.join(s['text'] for s in l['spans']).replace('\xa0', ' ')).strip()
            if t:
                x0, y0, x1, y1 = l['bbox']
                out.append(dict(t=t, x0=x0, x1=(x0 + x1) / 2, y=(y0 + y1) / 2, f=l['spans'][0]['font']))
    return out


def table(page):
    L = lines(page)
    hy = next(a['y'] for a in L if a['t'] in ('Sku', 'SKU'))
    hdr = sorted([a for a in L if abs(a['y'] - hy) < 10 and a['y'] < hy + 10 and ('Bold' in a['f'] or 'Bahnschrift' in a['f'])], key=lambda a: a['x1'])
    cols = []  # celdas de encabezado de dos renglones: misma columna si comparten el centro (x1 guarda el centro: el PDF centra las celdas)
    for a in hdr:
        if cols and abs(cols[-1]['x1'] - a['x1']) < 9:
            top, bot = sorted([cols[-1], a], key=lambda c: c['y'])
            cols[-1] = dict(t=top['t'] + ' ' + bot['t'], x1=max(top['x1'], bot['x1']), y=top['y'])
        else:
            cols.append(dict(t=a['t'], x1=a['x1'], y=a['y']))
    names = [c['t'] for c in cols]
    body = [a for a in L if a['y'] > hy + 10]
    rows = {}
    for a in body:
        if CODE.match(a['t']) and a['x1'] < cols[0]['x1'] + 6:
            rows[round(a['y'], 1)] = {0: a['t']}
    groups = []
    for a in body:
        if a['t'] in GROUPS:
            groups.append((a['y'], GROUPS[a['t']])); continue
        if CODE.match(a['t']) and a['x1'] < cols[0]['x1'] + 6:
            continue
        ys = [y for y in rows if abs(y - a['y']) < 4]
        if not ys:
            continue
        ci = min(range(1, len(cols)), key=lambda k: abs(cols[k]['x1'] - a['x1']))
        if abs(cols[ci]['x1'] - a['x1']) > 14:
            continue
        r = rows[ys[0]]
        r[ci] = (r.get(ci, '') + ' ' + a['t']).strip()
    out = []
    for y in sorted(rows):
        g = None
        for gy, gn in sorted(groups):
            if gy < y:
                g = gn
        out.append((g, [rows[y].get(k, '') for k in range(len(cols))]))
    return names, out


def build(doc):
    secs = {s['id']: dict(s, b=[]) for s in SECTIONS}
    seen = {}
    for pn, cfg in PAGES.items():
        names, rows = table(doc[pn - 1])
        keep = [i for i, n in enumerate(names) if n not in DROP]
        gi = names.index(cfg['gcol']) if cfg['gcol'] else None
        cols = [COLS.get(names[i], names[i]) for i in keep if i != gi]
        R = []
        for g, v in rows:
            v = [FIX.get(x, x) for x in v]
            if gi is not None:
                g = v[gi]
            R.append([g or ''] + [v[i] for i in keep if i != gi])
            seen.setdefault(v[0], []).append(pn)
        secs[cfg['s']]['b'].append(dict(t=cfg['t'], c=cols, r=R))
        print('p%d %s %d filas  columnas: %s  (descartadas: %s)' % (pn, cfg['s'], len(R), cols, [names[i] for i in range(len(names)) if i not in keep]))
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    if dup:
        print('Códigos repetidos en el PDF:', ', '.join(dup))
    return [secs[s['id']] for s in SECTIONS]


# Fotos: xref del PDF → (archivo, ancho máx., recorte opcional en fracciones del alto, quitar fondo blanco)
PHOTOS = {
    'portada': (903, 1000, (0.13, 0.62), False), 'ribbon': (915, 1400, None, False), 'nearedge': (923, 1400, None, False),
    'poliamida': (929, 1000, None, False), 'papel': (935, 1600, None, False), 'etiquetas': (943, 1200, None, False),
    'ribbon-rollos': (924, 560, None, False), 'poliamida-rollo': (930, 360, None, False), 'papel-rollos': (936, 420, None, False),
    'comandera': (937, 420, None, True),
}


def photos(doc):
    os.makedirs(os.path.join(ROOT, 'img'), exist_ok=True)
    for name, (x, w, crop, knock) in PHOTOS.items():
        pix = fitz.Pixmap(doc, x)
        if pix.colorspace and pix.colorspace.n == 4:
            pix = fitz.Pixmap(fitz.csRGB, pix)
        sm = doc.xref_get_key(x, 'SMask')[1]
        if sm not in ('null', ''):
            pix = fitz.Pixmap(pix, fitz.Pixmap(doc, int(sm.split()[0])))
        im = Image.frombytes('RGBA' if pix.alpha else 'RGB', (pix.width, pix.height), pix.samples)
        if crop:
            im = im.crop((0, round(im.height * crop[0]), im.width, round(im.height * crop[1])))
        if knock:  # fondo blanco → transparente (relleno desde las esquinas)
            im = im.convert('RGBA')
            for c in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
                ImageDraw.floodfill(im, c, (255, 255, 255, 0), thresh=18)
        if im.mode == 'RGBA':
            bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
            if bb:
                im = im.crop(bb)
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.save(os.path.join(ROOT, 'img', name + '.webp'), 'WEBP', quality=80, method=6)
        print('img', name, im.size)


if __name__ == '__main__':
    pdf = sys.argv[1]
    doc = fitz.open(pdf)
    data = build(doc)
    n = sum(len(b['r']) for s in data for b in s['b'])
    with open(os.path.join(ROOT, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('/* Generado por herramientas/extraer.py desde "' + os.path.basename(pdf) + '". No editar a mano: corregir el PDF y regenerar.\n'
                '   Sección → bloques {t: subtítulo, c: columnas, r: filas [grupo, …valores de c]}. Sin la columna de cantidad por caja. */\n')
        f.write('window.GC=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('],[', '],\n[') + ';\n')
    print('data.js', n, 'códigos')
    if '--sin-fotos' not in sys.argv:
        photos(doc)
