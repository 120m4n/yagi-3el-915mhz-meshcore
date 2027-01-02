"""Plantilla PDF (escala 1:1) para cortar un acople GoPro macho de una aleta en tubo PVC de 21.4 mm.
Uso: python3 stencil_pvc.py   -> stencil_gopro_pvc.pdf (pag. 1: medidas pedidas; pag. 2: ajustada a la horquilla)"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle

OD = 21.4                     # diametro exterior del tubo
W, L = 17.0, 17.0             # aleta: ancho (sobre la circunferencia) y largo (a lo largo del tubo)
HOLE = 3.0
C = np.pi * OD                # desarrollo del tubo
# Horquilla (build_boom.py): fondo de ranura a 7.45 del eje, punta redonda R8.55
SLOT_BOTTOM, FORK_R = 7.45, 8.55

def outline(adjusted):
    """Contorno de la aleta, relativo al centro de la base (hombro). Devuelve (puntos, distancia eje->punta)."""
    h = W / 2
    if not adjusted:
        return [(-h, 0), (-h, L), (h, L), (h, 0)], 8.0
    tip = 7.0
    yc = L - tip
    arc = [(-tip * np.cos(t), yc + tip * np.sin(t)) for t in np.linspace(0, np.pi, 61)]
    return [(-h, 0), (-h, yc - 3), *arc, (h, yc - 3), (h, 0)], tip

for adj in (False, True):
    pts, tip = outline(adj)
    assert np.allclose(np.max(pts, axis=0), (W / 2, L)), "la aleta no mide W x L"
    if adj:
        assert tip <= SLOT_BOTTOM and L - tip > FORK_R, "la aleta no entra o la horquilla choca con el tubo"

def page(pdf, adj):
    pts, tip = outline(adj)
    fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 210); ax.set_ylim(0, 297); ax.axis("off")
    text = lambda x, y, s, size=9, **k: ax.text(x, y, s, fontsize=size, **k)
    line = lambda xs, ys, style="k-", lw=0.6: ax.plot(xs, ys, style, lw=lw)

    def hole(cx, cy):
        ax.add_patch(Circle((cx, cy), HOLE / 2, fill=False, lw=0.6))
        if adj:
            ax.add_patch(Circle((cx, cy), 2.5, fill=False, lw=0.4, ls=":"))
        line([cx - 4, cx + 4], [cy, cy], lw=0.3); line([cx, cx], [cy - 4, cy + 4], lw=0.3)

    text(15, 282, "Acople GoPro macho - tubo PVC %.1f mm" % OD, 14, weight="bold")
    text(15, 275, "Pag. 2: AJUSTADA a la horquilla (recomendada)" if adj else "Pag. 1: segun las medidas pedidas (17 x 17, agujero a 8 mm de la punta)", 10)
    text(15, 269, "Imprimir al 100 % / tamano real (sin \"ajustar a pagina\"). Verificar la regla de 100 mm.")

    # 1) envoltura: se enrolla en el tubo
    x0, y0, over = 20.0, 205.0, 8.0
    cx = x0 + C / 2
    line([x0, x0 + C + over, x0 + C + over, x0, x0], [y0 - 30, y0 - 30, y0, y0, y0 - 30], lw=0.4)
    line([x0 + C, x0 + C], [y0 - 30, y0], "k--", 0.4)
    cut = [(x0, y0)] + [(cx + x, y0 + y) for x, y in pts] + [(x0 + C, y0)]
    line(*zip(*cut), lw=1.3)
    line([cx - W / 2, cx + W / 2], [y0, y0], "k:", 0.5)          # base de la aleta: no cortar
    line([x0, x0, x0 + C, x0 + C], [y0, y0 + L, y0 + L, y0], "k:", 0.3)
    hole(cx, y0 + L - tip)
    text(x0 + 2, y0 - 6, "1) ENVOLVER en el tubo: el borde x=0 llega a la linea punteada (%.1f mm)" % C, 8)
    text(x0 + 2, y0 - 26, "solapa para cinta ->", 7)
    text(x0 + 2, y0 + 3, "quitar", 7); text(cx + W / 2 + 3, y0 + 3, "quitar", 7)
    text(x0 + C + 12, y0, "<- linea gruesa: CORTAR", 8)
    text(x0 + C + 12, y0 + L, "<- cortar el tubo aqui primero (a escuadra)", 8)

    # 2) plantilla plana para repasar despues de aplanar
    fx, fy = 50.0, 120.0
    line(*zip(*[(fx + x, fy + y) for x, y in pts + [pts[0]]]), lw=1.0)
    hole(fx, fy + L - tip)
    text(20, fy + L + 6, "2) Aleta ya APLANADA (vista lateral): repasar contorno y agujero", 9, weight="bold")
    text(fx + W / 2 + 6, fy + L - 3, "ancho %.0f, largo %.0f mm" % (W, L), 8)
    text(fx + W / 2 + 6, fy + L - 8, "agujero %.0f mm: a %.0f de la punta, %.0f de la base" % (HOLE, tip, L - tip), 8)
    if adj:
        text(fx + W / 2 + 6, fy + L - 13, "circulo punteado 5 mm: solo si usa tornillo GoPro M5", 8)

    notes = ["3) Cortar y luego ablandar SOLO la aleta con calor suave (pistola de calor o agua hirviendo)",
             "    y aplanarla entre dos tablas hasta enfriar. Curva no entra en la horquilla. No quemar el PVC.",
             "4) La pared del tubo debe medir 3 mm o menos (hueco de la horquilla: 3.2). Si no, lijar."]
    if not adj:
        notes.append("OJO: con estas medidas la punta queda a 8 mm del eje y la ranura solo tiene 7.45 mm. Ver pag. 2.")
    for i, n in enumerate(notes):
        text(15, 90 - 7 * i, n, 8.5)

    line([20, 120], [35, 35], lw=1)
    for i in range(0, 101, 10):
        line([20 + i] * 2, [35, 38]); text(20 + i, 40, str(i), 7, ha="center")
    text(125, 34, "mm (control de escala)", 8)
    pdf.savefig(fig)
    if PREVIEW:
        fig.savefig(PREVIEW + "/stencil_%d.png" % (2 if adj else 1), dpi=80)
    plt.close(fig)

import sys
PREVIEW = sys.argv[2] if sys.argv[1:2] == ["--preview"] else None
with PdfPages("stencil_gopro_pvc.pdf") as pdf:
    page(pdf, False)
    page(pdf, True)
print("stencil_gopro_pvc.pdf")
