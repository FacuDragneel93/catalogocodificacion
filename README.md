# Catálogo de codificación GTC (online)

Versión web de «Codificación.pdf» (Dropbox › Productos › GTC › Catalogo consumibles 2025). Mismo diseño que el catálogo online de consumibles.

| Archivo | Qué es |
|---|---|
| `index.html` | La página: buscador por código, material o medida (ej. `110x450`), filtros por línea y material, fichas técnicas, tablas con campo «Cantidad» y lista de consulta (WhatsApp / mail) |
| `data.js` | Los 148 códigos, generados desde el PDF (no editar a mano). Sin la columna de cantidad por caja |
| `img/` | Fotos sacadas del PDF (portada, banners y recortes de producto) |
| `herramientas/extraer.py` | Regenera `data.js` e `img/` desde el PDF |

Para actualizar después de cambiar el PDF (desde esta carpeta):

    python herramientas/extraer.py "..\Codificación.pdf"

(con `--sin-fotos` regenera solo los datos). Necesita `pip install pymupdf pillow`.
Las fichas técnicas (propiedades, resistencia, tipos de etiqueta) están escritas a mano en `index.html` (constantes `RIB`, `NE`, `TYPES`, `INDUS`).

Códigos repetidos en el PDF con datos distintos (revisar en el impreso): 253TE-55445 y 253TT-55445 (aparecen con 450 y con 400 etiquetas por rollo).
