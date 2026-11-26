"""
Logos rodada 9: os estilos antigos (rodada 8) em cores sóbrias,
com texturas (linho, couro, kraft, pedra) e formas novas (escudo, octógono).
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import gerar_logo8 as g8
from gerar_logo2 import S, salvar

c = S / 2
FONTES = g8.FONTES


# ---------------------------------------------------------------- texturas
def ruido(sigma, blur=0):
    n = Image.effect_noise((S, S), sigma)
    return n.filter(ImageFilter.GaussianBlur(blur)) if blur else n


def tingir(cinza, escuro, claro):
    """Mapeia um mapa de cinza (0-255) entre duas cores."""
    return Image.merge("RGB", [cinza.point(lambda v, a=a, b=b: int(a + (b - a) * v / 255))
                               for a, b in zip(escuro, claro)])


def linho(cor):
    h = ruido(70).resize((S, 8)).resize((S, S), Image.BILINEAR)       # fios horizontais
    v = ruido(70).resize((8, S)).resize((S, S), Image.BILINEAR)       # fios verticais
    fino = ruido(40, 0.6)
    trama = ImageChops.blend(ImageChops.blend(h, v, 0.5), fino, 0.5)
    trama = trama.point(lambda x: 128 + (x - 128) * 0.55)
    return tingir(trama, tuple(int(k * 0.86) for k in cor), tuple(min(255, int(k * 1.12) + 6) for k in cor))


def couro(cor):
    g1 = ruido(90, 3)
    g2 = ruido(90, 9)
    poros = ruido(110, 0.8).point(lambda v: 255 if v > 70 else 120)
    base = ImageChops.multiply(ImageChops.blend(g1, g2, 0.5).point(lambda x: 100 + x * 0.6), poros)
    base = base.filter(ImageFilter.GaussianBlur(0.6))
    return tingir(base, tuple(int(k * 0.55) for k in cor), tuple(min(255, int(k * 1.18)) for k in cor))


def kraft(cor):
    fibras = ruido(80).resize((S, S // 6)).resize((S, S), Image.BICUBIC)
    fino = ruido(50, 0.7)
    t = ImageChops.blend(fibras, fino, 0.5).point(lambda x: 128 + (x - 128) * 0.7)
    return tingir(t, tuple(int(k * 0.85) for k in cor), tuple(min(255, int(k * 1.1)) for k in cor))


def pedra(cor):
    t = ImageChops.blend(ruido(60, 1.2), ruido(60, 14), 0.5).point(lambda x: 128 + (x - 128) * 0.6)
    return tingir(t, tuple(int(k * 0.88) for k in cor), tuple(min(255, int(k * 1.08)) for k in cor))


# ---------------------------------------------------------------- acabamentos
def impressao(img, m, cor):
    """Tinta chapada com falhas (serigrafia/tipografia)."""
    falha = ruido(60).point(lambda v: 0 if v > 205 else 255).filter(ImageFilter.GaussianBlur(0.8))
    img.paste(cor, mask=ImageChops.multiply(m, falha))


def relevo(img, m, baixo=True, forca=0.55):
    """Gravado no material (baixo relevo) — como couro marcado a quente."""
    desl = 7
    sombra = ImageChops.offset(m, -desl if baixo else desl, -desl if baixo else desl)
    luz = ImageChops.offset(m, desl if baixo else -desl, desl if baixo else -desl)
    borda_s = ImageChops.subtract(m, sombra).filter(ImageFilter.GaussianBlur(3))
    borda_l = ImageChops.subtract(m, luz).filter(ImageFilter.GaussianBlur(3))
    escuro = img.point(lambda v: int(v * 0.62))
    img.paste(escuro, mask=m.point(lambda v: int(v * forca)))
    img.paste((0, 0, 0), mask=borda_s.point(lambda v: int(v * 0.55)))
    img.paste((255, 240, 220), mask=borda_l.point(lambda v: int(v * 0.30)))


def metal(img, m, claro, escuro):
    """Estampa metálica fosca (hot stamping) em degradê diagonal."""
    grad = Image.linear_gradient("L").rotate(45, expand=True).resize((S, S))
    grad = grad.point(lambda v: int(255 * (0.5 + 0.5 * math.sin(v / 255 * math.pi * 2.2))))
    folha = tingir(grad, escuro, claro)
    sombra = ImageChops.offset(m, 4, 5).filter(ImageFilter.GaussianBlur(4))
    img.paste((0, 0, 0), mask=sombra.point(lambda v: int(v * 0.35)))
    img.paste(folha, mask=m)


# ---------------------------------------------------------------- capturar desenhos da rodada 8
def mascara_de(func):
    capt = {}
    orig = (g8.papel, g8.tinta, g8.salvar)
    g8.papel = lambda: Image.new("RGB", (S, S))
    g8.tinta = lambda img, m, cor: capt.setdefault("m", m)
    g8.salvar = lambda img, nome: None
    try:
        func()
    finally:
        g8.papel, g8.tinta, g8.salvar = orig
    return capt["m"]


# ---------------------------------------------------------------- formas novas
def F(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def escudo():
    """Brasão: escudo com OC caligráfico, faixa e lema."""
    m = g8.M()
    d = ImageDraw.Draw(m)

    def contorno_escudo(e):
        pts = []
        topo, base, larg = c - 760 + e, c + 820 - e, 660 - e
        pts += [(c - larg, topo), (c + larg, topo)]
        for k in range(0, 101):          # lateral direita descendo em curva até a ponta
            t = k / 100
            x = c + larg * math.cos(t * math.pi / 2) ** 0.8
            y = topo + 520 + (base - topo - 520) * math.sin(t * math.pi / 2)
            pts.append((x, y))
        for k in range(100, -1, -1):
            t = k / 100
            x = c - larg * math.cos(t * math.pi / 2) ** 0.8
            y = topo + 520 + (base - topo - 520) * math.sin(t * math.pi / 2)
            pts.append((x, y))
        pts.append((c - larg, topo))
        return pts

    d.line(contorno_escudo(0), fill=255, width=20, joint="curve")
    d.line(contorno_escudo(40), fill=255, width=6, joint="curve")
    g8.txt(m, "O", F("PinyonScript.ttf", 820), c - 100, c - 90)
    g8.txt(m, "C", F("PinyonScript.ttf", 820), c + 120, c - 70)
    d.line([(c - 420, c + 380), (c + 420, c + 380)], fill=255, width=5)
    g8.txt(m, "OUTLIERS", F("IMFellSC.ttf", 120), c, c + 470, espaco=30)
    g8.txt(m, "MMXXVI", F("IMFellSC.ttf", 70), c, c - 640, espaco=26)
    # reduz para caber com folga no recorte redondo
    k = 0.84
    p = m.resize((int(S * k), int(S * k)), Image.LANCZOS)
    m2 = g8.M()
    m2.paste(p, (int((S - p.width) / 2), int((S - p.height) / 2 - 20)))
    return m2


def octogono():
    """Selo octogonal: etiqueta de alfaiate em formato de placa."""
    m = g8.M()
    d = ImageDraw.Draw(m)

    def oct(r):
        return [(c + r * math.cos(math.pi / 8 + k * math.pi / 4), c + r * math.sin(math.pi / 8 + k * math.pi / 4))
                for k in range(9)]

    d.line(oct(860), fill=255, width=20, joint="curve")
    d.line(oct(810), fill=255, width=5, joint="curve")
    g8.txt(m, "EST.", F("IMFellItalic.ttf", 90), c, c - 520)
    g8.txt(m, "Outliers", F("PinyonScript.ttf", 400), c, c - 120)
    g8.regua(d, c + 120, 420)
    g8.txt(m, "CLUB", F("IMFellSC.ttf", 140), c, c + 260, espaco=46)
    g8.txt(m, "MMXXVI", F("IMFellSC.ttf", 84), c, c + 520, espaco=26)
    return m


# ---------------------------------------------------------------- combinações
def gerar():
    alf = mascara_de(g8.alfaiate)
    cif = mascara_de(g8.cifra)
    ced = mascara_de(g8.cedula)
    bot = mascara_de(g8.botica)

    # 1. Alfaiate — creme sobre linho azul-marinho
    img = linho((32, 44, 70))
    impressao(img, alf, (226, 216, 192))
    salvar(img, "logo_T1_alfaiate_linho_marinho.png")

    # 2. Cifra — gravada a quente em couro tabaco
    img = couro((110, 72, 44))
    relevo(img, cif)
    salvar(img, "logo_T2_cifra_couro.png")

    # 3. Cédula — latão fosco sobre verde-garrafa
    img = pedra((28, 52, 42))
    metal(img, ced, (205, 182, 130), (120, 98, 60))
    salvar(img, "logo_T3_cedula_latao.png")

    # 4. Botica — preto sobre papel kraft
    img = kraft((176, 140, 98))
    impressao(img, bot, (34, 28, 24))
    salvar(img, "logo_T4_botica_kraft.png")

    # 5. Escudo — creme sobre feltro verde-floresta
    img = pedra((36, 58, 44))
    impressao(img, escudo(), (226, 216, 192))
    salvar(img, "logo_T5_escudo_verde.png")

    # 6. Octógono — vinho sobre pedra cinza
    img = pedra((196, 192, 184))
    impressao(img, octogono(), (96, 26, 32))
    salvar(img, "logo_T6_octogono_pedra.png")

    # 7. Cifra — couro preto com estampa em latão
    img = couro((48, 44, 42))
    metal(img, cif, (205, 182, 130), (120, 98, 60))
    salvar(img, "logo_T7_cifra_couro_preto.png")

    # 8. Escudo — gravado em couro marinho
    img = couro((40, 52, 82))
    relevo(img, escudo())
    salvar(img, "logo_T8_escudo_couro_marinho.png")


if __name__ == "__main__":
    gerar()
