"""
Logos rodada 7: símbolo limpo e centralizado — um anel aberto com o ponto
que escapou dele. Azul + branco, traço uniforme, bastante respiro.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

from gerar_logo2 import S, salvar

FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")
BRANCO = (255, 255, 255)
AZUIS = {"cobalto": (27, 52, 201), "royal": (18, 38, 120)}


def manrope(tam, peso):
    f = ImageFont.truetype(os.path.join(FONTES, "Manrope.ttf"), tam)
    f.set_variation_by_axes([peso])
    return f


def escrever(d, txt, f, cx, cy, cor, espaco=0):
    larg = [d.textlength(ch, font=f) for ch in txt]
    total = sum(larg) + espaco * (len(txt) - 1)
    bb = d.textbbox((0, 0), txt, font=f)
    x, y = cx - total / 2, cy - (bb[1] + bb[3]) / 2
    for ch, w in zip(txt, larg):
        d.text((x, y), ch, font=f, fill=cor)
        x += w + espaco


def simbolo(d, cx, cy, R, traco):
    """Anel com uma abertura no alto à direita e o ponto saindo por ela."""
    abertura = 34                       # graus
    meio = -45                          # direção da saída (alto, à direita)
    d.arc((cx - R, cy - R, cx + R, cy + R), meio + abertura / 2, meio - abertura / 2 + 360,
          fill=BRANCO, width=traco)
    # pontas arredondadas do anel
    rm = R - traco / 2
    for a in (meio + abertura / 2, meio - abertura / 2):
        x, y = cx + rm * math.cos(math.radians(a)), cy + rm * math.sin(math.radians(a))
        d.ellipse((x - traco / 2, y - traco / 2, x + traco / 2, y + traco / 2), fill=BRANCO)
    # o ponto que escapou
    dist = R + traco * 1.6
    pr = traco * 0.95
    x, y = cx + dist * math.cos(math.radians(meio)), cy + dist * math.sin(math.radians(meio))
    d.ellipse((x - pr, y - pr, x + pr, y + pr), fill=BRANCO)


def com_nome(tom):
    img = Image.new("RGB", (S, S), AZUIS[tom])
    d = ImageDraw.Draw(img)
    c = S / 2
    simbolo(d, c - 30, c - 150, 380, 92)
    escrever(d, "OUTLIERS", manrope(118, 700), c, c + 450, BRANCO, espaco=34)
    salvar(img, f"logo_R_{tom}_nome.png")


def so_simbolo(tom):
    img = Image.new("RGB", (S, S), AZUIS[tom])
    d = ImageDraw.Draw(img)
    c = S / 2
    simbolo(d, c - 45, c + 45, 470, 112)
    salvar(img, f"logo_R_{tom}_simbolo.png")


if __name__ == "__main__":
    for tom in AZUIS:
        com_nome(tom)
        so_simbolo(tom)
