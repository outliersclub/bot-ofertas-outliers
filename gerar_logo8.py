"""
Logos rodada 8: referências de logos antigas de verdade —
etiqueta de alfaiate (Savile Row), cifra/monograma vitoriano,
gravura de cédula (guilhoché) e rótulo de botica. Tinta sobre papel.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from gerar_logo2 import S, salvar
from gerar_logo3 import texto_curvo

FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")
PAPEL = (241, 233, 215)
MARINHO = (26, 40, 84)
VERDE = (30, 74, 54)
BORDO = (112, 26, 34)
c = S / 2


def F(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def papel():
    random.seed(7)
    ruido = Image.effect_noise((S, S), 22).filter(ImageFilter.GaussianBlur(1.2))
    base = Image.new("RGB", (S, S), PAPEL)
    escuro = Image.new("RGB", (S, S), (222, 210, 186))
    return Image.composite(escuro, base, ruido.point(lambda v: max(0, v - 120)))


def tinta(img, m, cor):
    """Aplica a tinta com leve falha de impressão (aspecto de gravura antiga)."""
    falha = Image.effect_noise((S, S), 60).point(lambda v: 0 if v > 205 else 255)
    m = ImageChops.multiply(m, falha.filter(ImageFilter.GaussianBlur(0.8)))
    img.paste(cor, mask=m)


def M():
    return Image.new("L", (S, S), 0)


def txt(m, s, f, cx, cy, espaco=0):
    d = ImageDraw.Draw(m)
    larg = [d.textlength(ch, font=f) for ch in s]
    total = sum(larg) + espaco * (len(s) - 1)
    bb = d.textbbox((0, 0), s, font=f)
    x, y = cx - total / 2, cy - (bb[1] + bb[3]) / 2
    for ch, w in zip(s, larg):
        d.text((x, y), ch, font=f, fill=255)
        x += w + espaco


def losango(d, x, y, r):
    d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=255)


def regua(d, y, meia):
    d.line([(c - meia, y), (c - 40, y)], fill=255, width=5)
    d.line([(c + 40, y), (c + meia, y)], fill=255, width=5)
    losango(d, c, y, 20)


# ---------------------------------------------------------------------------
def alfaiate():
    """Etiqueta de alfaiate: oval duplo, nome em caligrafia, EST. MMXXVI."""
    img = papel()
    m = M()
    d = ImageDraw.Draw(m)
    d.ellipse((c - 900, c - 900, c + 900, c + 900), outline=255, width=22)
    d.ellipse((c - 860, c - 860, c + 860, c + 860), outline=255, width=5)
    texto_curvo(m, "PURVEYORS OF FINE FINDS", F("IMFellSC.ttf", 92), 760, -math.pi / 2, True, espaco=1.12)
    texto_curvo(m, "EST. MMXXVI", F("IMFellSC.ttf", 92), 760, math.pi / 2, False, espaco=1.25)
    for a in (math.pi, 0):
        losango(d, c + 760 * math.cos(a), c + 760 * math.sin(a), 22)
    d.ellipse((c - 650, c - 650, c + 650, c + 650), outline=255, width=5)
    txt(m, "Outliers", F("PinyonScript.ttf", 420), c, c - 60)
    regua(d, c + 200, 360)
    txt(m, "CLUB", F("IMFellSC.ttf", 130), c, c + 330, espaco=40)
    tinta(img, m, MARINHO)
    salvar(img, "logo_S1_alfaiate.png")


def cifra():
    """Cifra vitoriana: OC caligráfico entrelaçado num cartucho com fita."""
    img = papel()
    m = M()
    d = ImageDraw.Draw(m)
    # cartucho oval com borda de pérolas
    rx, ry = 640, 760
    d.ellipse((c - rx, c - ry - 60, c + rx, c + ry - 60), outline=255, width=16)
    for k in range(64):
        a = 2 * math.pi * k / 64
        x, y = c + (rx + 55) * math.cos(a), c - 60 + (ry + 55) * math.sin(a)
        d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=255)
    txt(m, "O", F("PinyonScript.ttf", 1000), c - 120, c - 40)
    txt(m, "C", F("PinyonScript.ttf", 1000), c + 150, c - 20)
    # fita (banner) embaixo
    y0, h = c + 560, 190
    fita = [(c - 760, y0), (c + 760, y0), (c + 680, y0 + h / 2), (c + 760, y0 + h),
            (c - 760, y0 + h), (c - 680, y0 + h / 2)]
    d.polygon(fita, fill=255)
    inner = M()
    txt(inner, "OUTLIERS CLUB", F("IMFellSC.ttf", 112), c, y0 + h / 2, espaco=22)
    m = ImageChops.subtract(m, inner)
    tinta(img, m, MARINHO)
    salvar(img, "logo_S2_cifra.png")


def cedula():
    """Gravura de cédula: rosácea de guilhoché, O central, texto em arco."""
    img = papel()
    m = M()
    d = ImageDraw.Draw(m)
    # rosácea guilhoché: várias curvas senoidais sobrepostas
    for k in range(18):
        fase = k * math.pi / 18
        pts = []
        for t in range(0, 1441):
            a = 2 * math.pi * t / 1440
            r = 560 + 70 * math.sin(24 * a + fase) + 25 * math.sin(6 * a - fase)
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.line(pts, fill=255, width=4)
    d.ellipse((c - 900, c - 900, c + 900, c + 900), outline=255, width=14)
    d.ellipse((c - 690, c - 690, c + 690, c + 690), outline=255, width=6)
    texto_curvo(m, "OUTLIERS CLUB", F("IMFellSC.ttf", 120), 800, -math.pi / 2, True, espaco=1.15)
    texto_curvo(m, "MMXXVI", F("IMFellSC.ttf", 110), 800, math.pi / 2, False, espaco=1.4)
    for a in (math.pi, 0):
        losango(d, c + 800 * math.cos(a), c + 800 * math.sin(a), 24)
    # medalhão central liso
    centro = M()
    ImageDraw.Draw(centro).ellipse((c - 440, c - 440, c + 440, c + 440), fill=255)
    m = ImageChops.subtract(m, centro)
    d = ImageDraw.Draw(m)
    d.ellipse((c - 440, c - 440, c + 440, c + 440), outline=255, width=10)
    d.ellipse((c - 405, c - 405, c + 405, c + 405), outline=255, width=4)
    txt(m, "O", F("BodoniModa.ttf", 620), c, c - 10)
    tinta(img, m, VERDE)
    salvar(img, "logo_S3_cedula.png")


def botica():
    """Rótulo de botica: moldura com cantos recortados, & Co. em itálico."""
    img = papel()
    m = M()
    d = ImageDraw.Draw(m)

    def moldura(x0, y0, x1, y1, corte, w):
        pts = [(x0 + corte, y0), (x1 - corte, y0), (x1, y0 + corte), (x1, y1 - corte),
               (x1 - corte, y1), (x0 + corte, y1), (x0, y1 - corte), (x0, y0 + corte), (x0 + corte, y0)]
        d.line(pts, fill=255, width=w, joint="curve")

    moldura(260, 520, S - 260, S - 520, 110, 18)
    moldura(300, 560, S - 300, S - 560, 85, 5)
    for x, y in [(300, 560), (S - 300, 560), (300, S - 560), (S - 300, S - 560)]:
        losango(d, x + (60 if x < c else -60), y + (60 if y < c else -60), 22)
    txt(m, "No. 1", F("IMFellItalic.ttf", 84), c, 680)
    txt(m, "OUTLIERS", F("IMFellSC.ttf", 250), c, c - 60, espaco=14)
    regua(d, c + 110, 520)
    txt(m, "& Co.", F("IMFellItalic.ttf", 150), c, c + 240)
    txt(m, "achados finos · desde MMXXVI", F("IMFellItalic.ttf", 72), c, c + 390)
    tinta(img, m, BORDO)
    salvar(img, "logo_S4_botica.png")


if __name__ == "__main__":
    alfaiate()
    cifra()
    cedula()
    botica()
