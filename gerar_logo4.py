"""
Logos rodada 4: minimalismo de grife — tipografia clássica, cores chapadas,
muito respiro. Fontes Google (licença OFL) na pasta "fontes". Gera na pasta "logo".
"""
import os

from PIL import Image, ImageDraw, ImageFont

from gerar_logo2 import S, salvar

FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")

PRETO = (11, 11, 11)
MARFIM = (236, 228, 212)
CHAMPANHE = (196, 172, 128)
VERDE = (16, 38, 30)
CREME = (244, 238, 226)


def fonte(nome, tam, peso=None, opsz=None):
    f = ImageFont.truetype(os.path.join(FONTES, nome), tam)
    eixos = []
    try:
        for ax in f.get_variation_axes():
            n = ax.get("name", b"")
            n = n.decode() if isinstance(n, bytes) else n
            if n.lower().startswith("weight"):
                eixos.append(peso if peso is not None else ax["default"])
            elif "optical" in n.lower():
                eixos.append(opsz if opsz is not None else ax["default"])
            else:
                eixos.append(ax["default"])
        if eixos:
            f.set_variation_by_axes(eixos)
    except Exception:
        pass
    return f


def escrever(d, txt, f, cx, cy, cor, espaco=0):
    larg = [d.textlength(c, font=f) for c in txt]
    total = sum(larg) + espaco * (len(txt) - 1)
    bb = d.textbbox((0, 0), txt, font=f)
    x, y = cx - total / 2, cy - (bb[1] + bb[3]) / 2
    for c, w in zip(txt, larg):
        d.text((x, y), c, font=f, fill=cor)
        x += w + espaco


def j_wordmark():
    """J: só o nome, como etiqueta de maison — marfim sobre preto."""
    img = Image.new("RGB", (S, S), PRETO)
    d = ImageDraw.Draw(img)
    c = S / 2
    escrever(d, "OUTLIERS", fonte("BodoniModa.ttf", 250, peso=500, opsz=96), c, c - 40, MARFIM, espaco=30)
    d.line([(c - 70, c + 140), (c + 70, c + 140)], fill=CHAMPANHE, width=4)
    escrever(d, "CLUB", fonte("Cormorant.ttf", 92, peso=500), c, c + 250, CHAMPANHE, espaco=48)
    salvar(img, "logo_J_maison.png")


def k_monograma():
    """K: monograma O e C entrelaçados, traço fino, assinatura discreta embaixo."""
    img = Image.new("RGB", (S, S), PRETO)
    d = ImageDraw.Draw(img)
    c = S / 2
    f = fonte("Cormorant.ttf", 1100, peso=300)
    escrever(d, "O", f, c - 150, c - 90, MARFIM)
    escrever(d, "C", f, c + 170, c - 90, CHAMPANHE)
    escrever(d, "OUTLIERS  CLUB", fonte("Cormorant.ttf", 78, peso=500), c, c + 560, MARFIM, espaco=26)
    salvar(img, "logo_K_monograma.png")


def l_editorial():
    """L: estilo revista de moda — preto sobre creme, Didone de alto contraste."""
    img = Image.new("RGB", (S, S), CREME)
    d = ImageDraw.Draw(img)
    c = S / 2
    escrever(d, "O", fonte("BodoniModa.ttf", 1150, peso=400, opsz=96), c, c - 70, PRETO)
    escrever(d, "OUTLIERS CLUB", fonte("BodoniModa.ttf", 84, peso=500, opsz=11), c, c + 600, PRETO, espaco=22)
    salvar(img, "logo_L_editorial.png")


def m_old_money():
    """M: 'old money' — verde inglês profundo, letras de inscrição romana em creme."""
    img = Image.new("RGB", (S, S), VERDE)
    d = ImageDraw.Draw(img)
    c = S / 2
    d.ellipse((c - 860, c - 860, c + 860, c + 860), outline=CHAMPANHE, width=4)
    escrever(d, "O", fonte("Cinzel.ttf", 760, peso=400), c, c - 140, CREME)
    escrever(d, "OUTLIERS", fonte("Cinzel.ttf", 150, peso=500), c, c + 420, CREME, espaco=26)
    escrever(d, "— CLUB —", fonte("Cormorant.ttf", 88, peso=500), c, c + 590, CHAMPANHE, espaco=20)
    salvar(img, "logo_M_old_money.png")


if __name__ == "__main__":
    j_wordmark()
    k_monograma()
    l_editorial()
    m_old_money()
