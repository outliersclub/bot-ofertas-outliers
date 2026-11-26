"""
Logos rodada 6: azul cobalto + branco, nos conceitos de "fora da curva".
Gera na pasta "logo".
"""
import math

from PIL import Image, ImageDraw

from gerar_logo2 import S, salvar
from gerar_logo5 import escrever, fraunces

AZUL = (27, 52, 201)
BRANCO = (255, 255, 255)


def curva():
    img = Image.new("RGB", (S, S), AZUL)
    d = ImageDraw.Draw(img)
    c = S / 2
    d.line([(c - 760, c + 170), (c + 640, c + 170)], fill=BRANCO, width=10)
    for k in range(401):
        x = -3.2 + 6.4 * k / 400
        px, py = c - 120 + x * 190, c + 170 - math.exp(-x * x / 2) * 620
        d.ellipse((px - 17, py - 17, px + 17, py + 17), fill=BRANCO)
    r = 70
    d.ellipse((c + 560 - r, c - 420 - r, c + 560 + r, c - 420 + r), fill=BRANCO)
    escrever(d, "outliers", fraunces(210, peso=600), c, c + 470, BRANCO)
    salvar(img, "logo_N2_curva_azul.png")


def grade():
    img = Image.new("RGB", (S, S), AZUL)
    d = ImageDraw.Draw(img)
    c = S / 2
    passo, r, w = 330, 110, 26
    x0, y0 = c - passo - 70, c - passo + 60
    for i in range(3):
        for j in range(3):
            if (i, j) == (2, 0):
                continue
            x, y = x0 + i * passo, y0 + j * passo
            d.ellipse((x - r, y - r, x + r, y + r), outline=BRANCO, width=w)
    gx, gy, R = x0 + 2 * passo + 190, y0 - 200, 135
    d.ellipse((gx - R, gy - R, gx + R, gy + R), fill=BRANCO)
    salvar(img, "logo_O2_grade_azul.png")


def o_ponto():
    img = Image.new("RGB", (S, S), AZUL)
    d = ImageDraw.Draw(img)
    c = S / 2
    escrever(d, "o", fraunces(1500, peso=900), c - 90, c + 30, BRANCO)
    r = 120
    d.ellipse((c + 470 - r, c - 470 - r, c + 470 + r, c - 470 + r), fill=BRANCO)
    salvar(img, "logo_Q2_o_ponto_azul.png")


if __name__ == "__main__":
    curva()
    grade()
    o_ponto()
