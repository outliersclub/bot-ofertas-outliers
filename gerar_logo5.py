"""
Logos rodada 5: conceito próprio (o "fora da curva") e cores fora do padrão de grife.
Gera na pasta "logo".
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

from gerar_logo2 import S, salvar

FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")

COBALTO = (27, 52, 201)
CORAL = (255, 107, 74)
CREME = (246, 239, 226)
VINHO = (84, 14, 32)
ROSE = (242, 178, 194)
LIMA = (214, 240, 74)
TINTA = (18, 22, 58)


def fraunces(tam, peso=700, soft=100, wonk=1, opsz=144):
    f = ImageFont.truetype(os.path.join(FONTES, "Fraunces.ttf"), tam)
    f.set_variation_by_axes([opsz, peso, soft, wonk])
    return f


def escrever(d, txt, f, cx, cy, cor, espaco=0):
    larg = [d.textlength(c, font=f) for c in txt]
    total = sum(larg) + espaco * (len(txt) - 1)
    bb = d.textbbox((0, 0), txt, font=f)
    x, y = cx - total / 2, cy - (bb[1] + bb[3]) / 2
    for c, w in zip(txt, larg):
        d.text((x, y), c, font=f, fill=cor)
        x += w + espaco


def n_curva():
    """N: a curva normal (todo mundo) e um ponto coral fora dela (você)."""
    img = Image.new("RGB", (S, S), COBALTO)
    d = ImageDraw.Draw(img)
    c = S / 2
    pts = []
    for k in range(401):
        x = -3.2 + 6.4 * k / 400
        y = math.exp(-x * x / 2)
        pts.append((c - 120 + x * 190, c + 170 - y * 620))
    d.line([(c - 760, c + 170), (c + 640, c + 170)], fill=CREME, width=10)
    for x, y in pts:  # traço redondo e liso
        d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=CREME)
    r = 70
    px, py = c + 560, c - 420
    d.ellipse((px - r, py - r, px + r, py + r), fill=CORAL)
    escrever(d, "outliers", fraunces(210, peso=600), c, c + 470, CREME)
    salvar(img, "logo_N_curva.png")


def o_grade():
    """O: nove anéis iguais, um deles escapou da fileira e mudou de cor."""
    img = Image.new("RGB", (S, S), VINHO)
    d = ImageDraw.Draw(img)
    c = S / 2
    passo, r, w = 330, 110, 26
    x0, y0 = c - passo - 70, c - passo + 60
    for i in range(3):
        for j in range(3):
            if (i, j) == (2, 0):
                continue
            x, y = x0 + i * passo, y0 + j * passo
            d.ellipse((x - r, y - r, x + r, y + r), outline=CREME, width=w)
    gx, gy = x0 + 2 * passo + 190, y0 - 200
    R = 135
    d.ellipse((gx - R, gy - R, gx + R, gy + R), fill=ROSE)
    salvar(img, "logo_O_grade.png")


def p_wordmark():
    """P: nome em serifa 'macia', com o pingo do i fugindo para cima."""
    img = Image.new("RGB", (S, S), CORAL)
    d = ImageDraw.Draw(img)
    c = S / 2
    f = fraunces(400, peso=800)
    txt = "outlıers"  # 'ı' sem pingo — o pingo é desenhado à parte
    escrever(d, txt, f, c, c + 40, TINTA)
    larg = [d.textlength(ch, font=f) for ch in txt]
    x = c - sum(larg) / 2 + sum(larg[:4]) + larg[4] / 2
    r = 52
    d.ellipse((x + 85 - r, c - 270 - r, x + 85 + r, c - 270 + r), fill=CREME)
    escrever(d, "CLUB", fraunces(110, peso=500, soft=0, wonk=0, opsz=9), c, c + 400, TINTA, espaco=40)
    salvar(img, "logo_P_pingo.png")


def q_o_ponto():
    """Q: um 'o' grande e macio, e um ponto que saiu da linha."""
    img = Image.new("RGB", (S, S), LIMA)
    d = ImageDraw.Draw(img)
    c = S / 2
    escrever(d, "o", fraunces(1500, peso=900), c - 90, c + 30, TINTA)
    r = 120
    d.ellipse((c + 470 - r, c - 470 - r, c + 470 + r, c - 470 + r), fill=CORAL)
    salvar(img, "logo_Q_o_ponto.png")


if __name__ == "__main__":
    n_curva()
    o_grade()
    p_wordmark()
    q_o_ponto()
