"""
Logos mais marcantes (rodada 2): dourado metálico, contraste alto, formas fortes.
Gera na pasta "logo".
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo")
FONTES = r"C:\Windows\Fonts"
S = 2048
FINAL = 1024
PRETO = (10, 10, 10)


def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def ouro():
    """Textura de dourado metálico (degradê diagonal com brilho)."""
    paradas = [(0.0, (120, 88, 40)), (0.30, (233, 201, 134)), (0.45, (255, 238, 190)),
               (0.60, (214, 175, 102)), (1.0, (110, 80, 36))]
    g = Image.new("RGB", (S, S))
    px = g.load()
    linha = []
    for k in range(2 * S):
        t = k / (2 * S - 1)
        for (t0, c0), (t1, c1) in zip(paradas, paradas[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0)
                linha.append(tuple(int(a + (b - a) * u) for a, b in zip(c0, c1)))
                break
    for y in range(S):
        for x in range(S):
            px[x, y] = linha[x + y]
    return g


OURO = None


def pintar_ouro(img, mascara, brilho=True):
    global OURO
    if OURO is None:
        OURO = ouro()
    if brilho:  # leve brilho dourado em volta
        glow = mascara.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.35))
        img.paste((201, 169, 110), mask=glow)
    img.paste(OURO, mask=mascara)


def mascara_texto(txt, f, cx, cy, espaco=0):
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    larg = [d.textlength(c, font=f) for c in txt]
    total = sum(larg) + espaco * (len(txt) - 1)
    bb = d.textbbox((0, 0), txt, font=f)
    x = cx - total / 2
    y = cy - (bb[3] + bb[1]) / 2
    for c, w in zip(txt, larg):
        d.text((x, y), c, font=f, fill=255)
        x += w + espaco
    return m


def salvar(img, nome):
    os.makedirs(PASTA, exist_ok=True)
    caminho = os.path.join(PASTA, nome)
    img.resize((FINAL, FINAL), Image.LANCZOS).save(caminho)
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse((0, 0, S, S), fill=255)
    prev = Image.new("RGB", (S, S), (255, 255, 255))
    prev.paste(img, (0, 0), m)
    prev.resize((400, 400), Image.LANCZOS).save(caminho.replace(".png", "_redondo.png"))
    print("🖼️ ", caminho)


def d_ouro_cheio():
    """D: fundo todo dourado metálico com 'O' preto grosso — salta na lista de conversas."""
    global OURO
    if OURO is None:
        OURO = ouro()
    img = OURO.copy()
    d = ImageDraw.Draw(img)
    m = mascara_texto("O", fonte("georgiab.ttf", 1250), S / 2, S / 2 - 120)
    img.paste(PRETO, mask=m)
    m2 = mascara_texto("OUTLIERS", fonte("georgiab.ttf", 110), S / 2, S / 2 + 640, espaco=30)
    img.paste(PRETO, mask=m2)
    salvar(img, "logo_D_ouro_cheio.png")


def e_oc_metalico():
    """E: 'OC' bem grosso em dourado metálico sobre preto, com brilho."""
    img = Image.new("RGB", (S, S), PRETO)
    m = mascara_texto("OC", fonte("georgiab.ttf", 900), S / 2, S / 2 - 60, espaco=-30)
    pintar_ouro(img, m)
    m2 = mascara_texto("OUTLIERS", fonte("seguisb.ttf", 120), S / 2, S / 2 + 520, espaco=34)
    img.paste((235, 230, 220), mask=m2)
    salvar(img, "logo_E_oc_metalico.png")


def f_seta():
    """F: 'O' metálico grosso com uma seta saindo dele para cima — o fora da curva."""
    img = Image.new("RGB", (S, S), PRETO)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    c, r, esp = S / 2 - 70, 500, 150
    d.ellipse((c - r, c - r, c + r, c + r), fill=255)
    d.ellipse((c - r + esp, c - r + esp, c + r - esp, c + r - esp), fill=0)
    # corte diagonal no anel (por onde a seta escapa)
    d.polygon([(c + 120, c - 120), (c + 900, c - 900), (c + 900, c - 520), (c + 520, c - 120)], fill=0)
    d.polygon([(c + 120, c - 120), (c + 900, c - 900), (c + 520, c - 900), (c + 120, c - 520)], fill=0)
    # seta
    w = 85
    c += 70
    d.line([(c - 60, c + 60), (c + 400, c - 400)], fill=255, width=w * 2)
    ponta = [(c + 560, c - 560), (c + 210, c - 510), (c + 510, c - 210)]
    d.polygon(ponta, fill=255)
    pintar_ouro(img, m)
    salvar(img, "logo_F_seta.png")


if __name__ == "__main__":
    d_ouro_cheio()
    e_oc_metalico()
    f_seta()
