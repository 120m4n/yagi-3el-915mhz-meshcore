"""Piezas 3D Yagi 915 MHz, 3 y 5 elementos (v4): boom, capsula del dipolo + tapa, bloques de corte, cupon de prueba y soporte GoPro.
Uso: python3 build_boom.py  (genera todos los STL en esta carpeta)
Ejes: X = largo del boom (reflector en 0; punta redondeada del lado directores, extremo cuadrado + GoPro del lado reflector), Y = a lo ancho (direccion de los elementos), Z = alto.
Todas las medidas en mm. AJUSTAR con el cupon de prueba y calibre: HOLE_D, BOOM_W, BOOM_H, COAX_D."""
import cadquery as cq

# Posicion X y longitud de cada elemento (modelos MMANA: model/*.maa y yagi-dl6wu-5el-3mm20mm-915MHz.txt)
ANTENNAS = {
    "3el": {"reflector": (0.0, 153.3), "driven": (46.5, 158.6), "director1": (71.1, 139.6)},
    "5el": {"reflector": (0.0, 173.6), "driven": (34.5, 157.8), "director1": (59.7, 137.2),
            "director2": (118.2, 137.9), "director3": (188.6, 136.3)},
}
BOOM_W = 8.9       # ancho (Y = direccion de los elementos) -- ORIGINAL v1
BOOM_H = 11.0      # alto (Z)
ROD_D = 3.0        # varilla
HOLE_D = ROD_D + 0.2   # TODO hueco o ranura que recibe varilla: 3.0 +0.2
ZA = 8.0           # altura del eje de TODOS los huecos de varilla (boom y capsula)
CALLSIGN = "HJ7-RMN"
# Capsula del dipolo (los dos brazos entran por los extremos Y, hacen tope y se sueldan al coax en la camara)
CAP_X, CAP_Y = 9.0, 24.0     # ancho a lo largo del boom, largo en Y
GAP = 1.0                    # separacion entre puntas de los brazos (espesor de los topes)
CH_X, CH_Y = 6.0, 11.0       # camara de soldadura
CH_FLOOR = 4.0               # Z del piso de la camara
STOP_IN = 0.8                # los topes llegan hasta |x| = STOP_IN desde las paredes (paso del coax entre ellos)
LID_T, PLUG_H = 1.2, 0.6     # tapa: espesor y resalte que entra en la camara
COAX_D = 2.5                 # RG-316
COAX_W = COAX_D + 0.3        # ancho de la canal
GROOVE_H = 2.7               # profundidad de la canal bajo el boom (coax a ras)
RAMP_X = 12.0                # largo de la subida de la canal hasta la camara
WALL = 2.0                   # espesor de las aletas laterales de la bandeja
FLOOR = 2.0                  # piso bajo la capsula
CLEAR = 0.3                  # holgura del nicho
# Forma (como el v1): punta redondeada, aristas largas achaflanadas, rampa a un extremo cuadrado para el manguito GoPro
NOSE_R = 3.0                  # radio de la punta redondeada (lado ultimo director) en planta
CH = 1.2                      # chaflan de las 4 aristas largas (v1: 1.6; menor para no tocar el agujero)
RAMP_L = 10.0                 # rampa chaflan->cuadrado
SLEEVE = 15.0                                # largo del manguito GoPro
TAIL_X = -34.0                               # extremo cuadrado del lado reflector: ahi va el soporte GoPro
TRAY_X, TRAY_Y = CAP_X + 2 * CLEAR, CAP_Y + 2 * CLEAR
CAP_H = BOOM_H - FLOOR

assert ZA + HOLE_D / 2 <= BOOM_H - CH, "el agujero toca el chaflan"
assert CH_FLOOR + COAX_D / 2 <= ZA - HOLE_D / 2 + 0.2, "sin sitio para el coax bajo los brazos"
assert GROOVE_H < ZA - HOLE_D / 2, "la canal del coax choca con los agujeros"

TAIL = BOOM_H        # cola cuadrada TAIL x TAIL: el soporte GoPro entra en 4 posiciones (cada 90 grados)

def octagon(w, c):   # seccion YZ de ancho w, alto BOOM_H, con chaflan c
    y, h = w / 2, BOOM_H
    return [(-y + c, 0), (y - c, 0), (y, c), (y, h - c), (y - c, h), (-y + c, h), (-y, h - c), (-y, c)]

def box(x, y, z, cx, cy, z0):
    return cq.Workplane("XY").box(x, y, z, centered=(True, True, False)).translate((cx, cy, z0))

def rod(x, y0, y1, d):  # cilindro a lo largo de Y, eje en (x, ZA)
    return cq.Workplane("XZ").workplane(offset=-y0).center(x, ZA).circle(d / 2).extrude(-(y1 - y0))

def coax_cut(xd, x0):  # canal abierta por debajo desde x0; sube en rampa hasta el piso de la camara
    top = CH_FLOOR + 0.01
    return (cq.Workplane("XZ")
            .polyline([(x0 - 1, -1), (x0 - 1, GROOVE_H), (xd - RAMP_X, GROOVE_H), (xd - COAX_W / 2, top),
                       (xd + COAX_W / 2, top), (xd + COAX_W / 2, -1)]).close().extrude(COAX_W / 2, both=True))

def engrave(txt, size, x, y, z, rot=0):
    t = cq.Workplane("XY").text(txt, size, 1.0, combine=False, halign="center", valign="center")
    if rot:
        t = t.rotate((0, 0, 0), (0, 0, 1), rot)
    return t.translate((x, y, z - 0.6))

def check(part, name):
    assert part.val().isValid() and part.solids().size() == 1, f"{name}: solido invalido o en pedazos"

def vol(a, b):
    return sum(s.Volume() for s in a.intersect(b).solids().vals())

def make_boom(el):
    xs = [x for x, _ in el.values()]
    xd = el["driven"][0]
    x0, x1 = TAIL_X, max(xs) + 12.0              # punta redondeada, 12 mm tras el ultimo director
    ramp0 = -4.0                                 # el chaflan termina 4 mm antes del reflector
    ramp1 = ramp0 - RAMP_L
    assert ramp1 - x0 >= SLEEVE, "el tramo cuadrado debe cubrir los 15 mm del manguito GoPro"
    boom = cq.Workplane("XY").box(x1 - ramp0, BOOM_W, BOOM_H, centered=(False, True, False)).translate((ramp0, 0, 0))
    boom = boom.edges("|Z and >X").fillet(NOSE_R)
    for y, z in ((-1, 0), (1, 0), (-1, 1), (1, 1)):   # chaflan de las 4 aristas largas
        cy, cz = y * BOOM_W / 2, z * BOOM_H
        tri = [(cy, cz), (cy - y * CH, cz), (cy, cz + (CH if z == 0 else -CH))]
        boom = boom.cut(cq.Workplane("YZ").workplane(offset=ramp0).polyline(tri).close().extrude(x1 - ramp0 + 1))
    tail = cq.Workplane("YZ").workplane(offset=x0).polyline(octagon(TAIL, 0.02)).close().extrude(ramp1 - x0)
    ramp = (cq.Workplane("YZ").workplane(offset=ramp1).polyline(octagon(TAIL, 0.02)).close()
            .workplane(offset=RAMP_L).polyline(octagon(BOOM_W, CH)).close().loft(ruled=True))
    boom = boom.union(tail).union(ramp)
    # bandeja del driven: piso + 2 paredes en X, hasta el eje del alambre; la capsula cae desde arriba
    boom = boom.union(box(TRAY_X + 2 * WALL, TRAY_Y, ZA, xd, 0, 0))
    boom = boom.cut(box(TRAY_X, TRAY_Y + 2, BOOM_H, xd, 0, FLOOR))
    for name, (x, _) in el.items():
        if name != "driven":                     # elemento continuo: agujero pasante en Y
            boom = boom.cut(rod(x, -BOOM_W / 2 - 1, BOOM_W / 2 + 1, HOLE_D))
    boom = boom.cut(coax_cut(xd, x0 + SLEEVE + 1))   # empieza justo delante del manguito
    xt = (xd - TRAY_X / 2 - WALL) / 2            # indicativo entre reflector y bandeja
    boom = boom.cut(engrave(CALLSIGN, 4.0, xt, 0, BOOM_H))
    check(boom, "boom")
    return boom, x0

def make_capsule():  # centrada en X=0; el coax sale hacia -X (reflector)
    cap = box(CAP_X, CAP_Y, CAP_H, 0, 0, FLOOR).cut(box(CH_X, CH_Y, BOOM_H, 0, 0, CH_FLOOR))
    for sx in (-1, 1):                           # topes: un resalte en cada pared, al centro
        w = CH_X / 2 - STOP_IN
        cap = cap.union(box(w, GAP, ZA + HOLE_D / 2 - CH_FLOOR, sx * (STOP_IN + w / 2), 0, CH_FLOOR))
    for sy in (-1, 1):
        cap = cap.cut(rod(0, *sorted((sy * (CH_Y / 2 - 0.1), sy * (CAP_Y / 2 + 1))), HOLE_D))
    cap = cap.cut(coax_cut(0, -CAP_X))
    check(cap, "capsula")
    return cap

def make_lid():  # se imprime boca abajo (cara plana a la cama)
    lid = box(CAP_X, CH_Y + 3, LID_T, 0, 0, BOOM_H).union(box(CH_X - 0.3, CH_Y - 0.3, PLUG_H, 0, 0, BOOM_H - PLUG_H))
    check(lid, "tapa")
    return lid

capsule, lid = make_capsule(), make_lid()

# brazos insertados hasta el tope: no chocan; 0.5 mm mas adentro, si (el tope existe)
for sy in (-1, 1):
    def arm(tip):
        return rod(0, *sorted((sy * tip, sy * (CAP_Y / 2 + 20))), ROD_D)
    assert vol(capsule, arm(GAP / 2 + 0.01)) < 1e-3, "el brazo no entra hasta el tope"
    assert vol(capsule, arm(GAP / 2 - 0.5)) > 0.1, "falta el tope del brazo"
    assert vol(lid, arm(GAP / 2)) < 1e-3, "la tapa choca con los brazos"

def save(part, name, tol=0.01):
    cq.exporters.export(part, name, tolerance=tol)
    bb = part.val().BoundingBox()
    print(f"{name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")

save(capsule, "sd_yagi_915mhz_dipole_capsule_v4.stl")
save(lid.mirror("XY"), "sd_yagi_915mhz_dipole_lid_v4.stl")

# ---------- Soporte GoPro: manguito sobre la cola cuadrada + horquilla de 2 puntas (hueco 3.2, eje M5) ----------
FIT = 0.46                         # holgura boom/manguito (igual al v1)
W_SOCK = H_SOCK = TAIL + FIT
H_OUT, W_OUT, DEPTH, NECK = H_SOCK + 2 * 2.82, W_SOCK + 2 * 2.82, 15.0, 4.4
PRONG, FORK_GAP, BOLT_D = 2.9, 3.2, 5.0
fork_w = 2 * PRONG + FORK_GAP
# manguito: X = eje del boom, Y = ancho, Z = alto; abierto en X=0
mount = cq.Workplane("XY").box(DEPTH + NECK, W_OUT, H_OUT, centered=(False, True, False))
mount = mount.cut(cq.Workplane("XY").box(DEPTH, W_SOCK, H_SOCK, centered=(False, True, False)).translate((0, 0, (H_OUT - H_SOCK) / 2)))
# horquilla: perfil en XZ con punta redonda R = H_OUT/2, extruida en Y
zc = H_OUT / 2
prong_len = 17.0
fork = (cq.Workplane("XZ").moveTo(DEPTH + NECK, 0).lineTo(DEPTH + NECK + prong_len - zc, 0)
        .threePointArc((DEPTH + NECK + prong_len, zc), (DEPTH + NECK + prong_len - zc, H_OUT))
        .lineTo(DEPTH + NECK, H_OUT).close().extrude(fork_w / 2, both=True))
fork = fork.cut(cq.Workplane("XY").box(prong_len + 1, FORK_GAP, H_OUT + 2, centered=(False, True, False)).translate((DEPTH + NECK + 1, 0, -1)))
mount = mount.union(fork).cut(cq.Workplane("XZ").center(DEPTH + NECK + prong_len - zc, zc).circle(BOLT_D / 2).extrude(fork_w, both=True))
cq.exporters.export(mount, "sd_yagi_gopro_mount_v4.stl", tolerance=0.01)
bb = mount.val().BoundingBox()
print(f"gopro {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, socket {W_SOCK:.2f} x {H_SOCK:.2f}")

for tag, el in ANTENNAS.items():
    boom, x0 = make_boom(el)
    xd = el["driven"][0]
    assert vol(boom, capsule.translate((xd, 0, 0))) < 1e-3, "la capsula no cabe en el boom"
    tail = boom.intersect(box(SLEEVE, 30, BOOM_H, x0 + SLEEVE / 2, 0, 0)).val().BoundingBox()
    assert abs(tail.ylen - tail.zlen) < 1e-3, "la cola no es cuadrada"
    seated = mount.mirror("YZ").translate((x0 + DEPTH, 0, BOOM_H / 2 - H_OUT / 2))
    for ang in (0, 90, 180, 270):                # el soporte entra girado en las 4 posiciones
        turned = seated.rotate((0, 0, BOOM_H / 2), (1, 0, BOOM_H / 2), ang)
        assert vol(boom, turned) < 1e-3, f"el soporte no entra a {ang} grados"
    for name, (x, L) in el.items():              # toda varilla pasa libre, todas a la misma altura ZA
        if name != "driven":
            assert vol(boom, rod(x, -L / 2, L / 2, ROD_D)) < 1e-3, f"{name}: varilla obstruida"
            assert vol(coax_cut(xd, x0), rod(x, -L / 2, L / 2, HOLE_D)) < 1e-3, f"{name}: la canal toca el agujero"
    save(boom, f"Yagi_915MHz_{tag}_v4.stl")

# ---------- Cupon de prueba: imprimir primero; el hueco donde la varilla de 3 mm entra justa define HOLE_D ----------
cup = cq.Workplane("XY").box(24, 8, BOOM_H, centered=(False, True, False))
for i, d in enumerate((HOLE_D - 0.1, HOLE_D, HOLE_D + 0.1)):
    x = 4 + 8 * i
    cup = cup.cut(rod(x, -5, 5, d)).cut(engrave(f"{d:.1f}", 3.0, x, 0, BOOM_H))
save(cup, "sd_yagi_915mhz_hole_coupon_v4.stl")

# ---------- Bloques de corte: ranuras cerradas centradas en una linea media ----------
# La varilla se corta un poco larga y se lima hasta que cae justa. D = largo total del driven punta a punta (incluye GAP).
G_W, G_WALL, PLATE_H, G_DEPTH = HOLE_D, 3.0, 5.0, 2.5
SLACK = 0.4
END_M, TOP_M = 4.0, 14.0

for tag, el in ANTENNAS.items():
    LENGTHS = {("R" if n == "reflector" else "D" if n == "driven" else n[-1]): L for n, (_, L) in el.items()}
    pitch = G_W + G_WALL
    lmax = max(LENGTHS.values()) + SLACK
    plate_w = G_WALL + len(LENGTHS) * pitch
    BOT_M = END_M + 10
    plate_l = BOT_M + lmax + END_M + TOP_M
    yc = BOT_M + lmax / 2
    blk = cq.Workplane("XY").box(plate_w, plate_l, PLATE_H, centered=False)

    def mark(y, width, cx):
        return box(width, 0.6, 0.5, cx, y, PLATE_H - 0.5)

    for i, (t, L) in enumerate(LENGTHS.items()):
        gx = G_WALL + i * pitch + G_W / 2
        ln = L + SLACK
        blk = blk.cut(box(G_W, ln, G_DEPTH, gx, yc, PLATE_H - G_DEPTH))
        blk = blk.cut(engrave(f"{L:.1f}", 2.6, gx, yc - ln / 2 - END_M - 5, PLATE_H, rot=90))
        if t != "D":                  # continuos: medio ancho de boom a cada lado del centro
            for sgn in (-1, 1):
                blk = blk.cut(mark(yc + sgn * BOOM_W / 2, pitch, gx))
    blk = blk.cut(mark(yc, plate_w + 2, plate_w / 2))
    blk = blk.cut(engrave("915", 8, plate_w / 2, plate_l - TOP_M / 2 - 1, PLATE_H))
    check(blk, "bloque")
    save(blk, f"sd_yagi_915mhz_{tag}_sizing_block_v4.stl", tol=0.05)
    print("  cortes", LENGTHS)
