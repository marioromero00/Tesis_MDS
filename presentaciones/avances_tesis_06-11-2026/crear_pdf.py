"""Genera Avances_Tesis_MDS.pdf desde index.html, sin la barra lateral de índice.

Uso: ../../.venv/bin/python crear_pdf.py   (después de crear_presentacion.py)
Captura cada lámina con Chrome en alta resolución y arma un PDF 16:9. El texto del PDF no es seleccionable.
"""
import re, subprocess, tempfile
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
CSS = ('<style>.bside{display:none!important}.slide{padding-left:56px!important}'
       '.slide .chapter,.slide h1{left:56px!important}.slide.story-cover h1{left:auto!important}</style>')

html = (HERE / 'index.html').read_text()
n = int(re.search(r'(\d+) diapositivas', (HERE / 'LEEME.md').read_text()).group(1))
tmp = HERE / '_sin_indice.html'
tmp.write_text(html.replace('</head>', CSS + '</head>', 1))
try:
    with tempfile.TemporaryDirectory() as d:
        pages = []
        for i in range(1, n + 1):
            out = Path(d) / f's{i}.png'
            subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2',
                            '--window-size=1280,720', f'--screenshot={out}', f'file://{tmp}#{i}'], capture_output=True)
            im = Image.open(out).convert('RGB')
            k = im.size[0] / 1280
            pages.append(im.crop((int(76 * k), int(12 * k), int(1204 * k), int(646 * k))))
        pages[0].save(HERE / 'Avances_Tesis_MDS.pdf', save_all=True, append_images=pages[1:], resolution=144.0)
        sheet = Image.new('RGB', (564 * 4, 317 * 10), 'white')
        for i, p in enumerate(pages):
            sheet.paste(p.resize((564, 317)), ((i % 4) * 564, (i // 4) * 317))
        sheet.save(HERE / 'revision' / 'hoja_pdf.png') if (HERE / 'revision').is_dir() else None
    print(n, 'páginas', HERE / 'Avances_Tesis_MDS.pdf')
finally:
    tmp.unlink()
