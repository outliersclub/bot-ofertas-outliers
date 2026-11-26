"""
Gera a logo do Outliers Club (foto de perfil) em 3 variações, na pasta "logo".
Mesma identidade dos cards: preto + dourado + serifa Georgia.
"""
import os

from PIL import Image, ImageDraw, ImageFont

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo")
FONTES = r"C:\Windows\Fonts"
S = 2048                      # desenha grande e reduz (bordas mais suaves)
FINAL = 1024
DOURADO = (201, 169, 110)
DOURADO_ESC = (150, 122, 74)
PRETO = (12, 12, 12)


def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def fundo():
    img = Image.new("RGB", (S, S), PRETO)
    d = ImageDraw.Draw(img)
    # brilho radial bem sutil no centro
    for r in range(S // 2, 0, -8):
        c = int(12 + 14 * (1 - r / (S / 2)))
        d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), fill=(c, c, c))
    return img, d


def texto_centro(d, y, txt, f, cor, espaco=0):
    larg = [d.textlength(c, font=f) for c in txt]
    x = (S - sum(larg) - espaco * (len(txt) - 1)) / 2
    for c, w in zip(txt, larg):
        d.text((x, y), c, font=f, fill=cor)
        x += w + espaco


def salvar(img, nome):
    os.makedirs(PASTA, exist_ok=True)
    caminho = os.path.join(PASTA, nome)
    img.resize((FINAL, FINAL), Image.LANCZOS).save(caminho)
    # prévia com recorte redondo, como aparece no Telegram/WhatsApp
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse((0, 0, S, S), fill=255)
    prev = Image.new("RGB", (S, S), (255, 255, 255))
    prev.paste(img, (0, 0), m)
    prev.resize((400, 400), Image.LANCZOS).save(caminho.replace(".png", "_redondo.png"))
    print("🖼️ ", caminho)


def monograma():
    """A: monograma OC com anel dourado."""
    img, d = fundo()
    d.ellipse((260, 260, S - 260, S - 260), outline=DOURADO, width=10)
    d.ellipse((300, 300, S - 300, S - 300), outline=DOURADO_ESC, width=3)
    f = fonte("georgia.ttf", 660)
    txt = "OC"
    bb = d.textbbox((0, 0), txt, font=f)
    d.text(((S - (bb[2] - bb[0])) / 2 - bb[0], (S - (bb[3] - bb[1])) / 2 - bb[1] - 40), txt, font=f, fill=DOURADO)
    texto_centro(d, 1390, "OUTLIERS", fonte("georgia.ttf", 96), DOURADO, espaco=28)
    salvar(img, "logo_A_monograma.png")


def ponto_fora():
    """B: o 'outlier' — uma grade de pontos e um único ponto dourado fora da curva."""
    img, d = fundo()
    r, passo, n = 34, 170, 5
    x0 = (S - passo * (n - 1)) / 2
    y0 = 560
    for i in range(n):
        for j in range(3):
            x, y = x0 + i * passo, y0 + j * passo
            if (i, j) == (3, 0):
                continue
            d.ellipse((x - r, y - r, x + r, y + r), fill=(70, 70, 70))
    # o ponto que se destaca
    gx, gy = x0 + 3 * passo + 40, y0 - 110
    R = 62
    d.ellipse((gx - R, gy - R, gx + R, gy + R), fill=DOURADO)
    texto_centro(d, 1150, "OUTLIERS", fonte("georgia.ttf", 150), (240, 236, 228), espaco=22)
    texto_centro(d, 1340, "CLUB", fonte("georgia.ttf", 90), DOURADO, espaco=60)
    salvar(img, "logo_B_ponto.png")


def letra_o():
    """C: um 'O' serifado grande, com 'club' pequeno no meio."""
    img, d = fundo()
    f = fonte("georgia.ttf", 1500)
    bb = d.textbbox((0, 0), "O", font=f)
    d.text(((S - (bb[2] - bb[0])) / 2 - bb[0], (S - (bb[3] - bb[1])) / 2 - bb[1]), "O", font=f, fill=DOURADO)
    texto_centro(d, S / 2 - 70, "CLUB", fonte("georgia.ttf", 110), (240, 236, 228), espaco=36)
    salvar(img, "logo_C_letra_o.png")


if __name__ == "__main__":
    monograma()
    ponto_fora()
    letra_o()
