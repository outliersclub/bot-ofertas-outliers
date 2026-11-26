"""
Logos rodada 3: estilo antigo e de luxo (selo, louros, coroa, brasão).
Gera na pasta "logo".
"""
import math

from PIL import Image, ImageDraw

from gerar_logo2 import S, PRETO, fonte, mascara_texto, pintar_ouro, salvar


def texto_curvo(m, txt, f, raio, centro_ang, por_cima=True, espaco=1.0):
    """Escreve texto em arco na máscara m (topo: lendo da esquerda p/ direita)."""
    c = S / 2
    d0 = ImageDraw.Draw(m)
    larg = [d0.textlength(ch, font=f) * espaco for ch in txt]
    total_ang = sum(larg) / raio
    ang = centro_ang - total_ang / 2 if por_cima else centro_ang + total_ang / 2
    for ch, w in zip(txt, larg):
        meio = ang + (w / 2 / raio) * (1 if por_cima else -1)
        tam = int(f.size * 1.6)
        tile = Image.new("L", (tam, tam), 0)
        dt = ImageDraw.Draw(tile)
        bb = dt.textbbox((0, 0), ch, font=f)
        dt.text((tam / 2 - (bb[0] + bb[2]) / 2, tam / 2 - (bb[1] + bb[3]) / 2), ch, font=f, fill=255)
        graus = -math.degrees(meio) - 90 if por_cima else -math.degrees(meio) + 90
        tile = tile.rotate(graus, resample=Image.BICUBIC)
        x = c + raio * math.cos(meio) - tam / 2
        y = c + raio * math.sin(meio) - tam / 2
        m.paste(255, (int(x), int(y)), tile)
        ang += (w / raio) * (1 if por_cima else -1)


def estrela(d, cx, cy, r, fill=255):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def folha(d, cx, cy, comp, larg, ang):
    """Folha de louro (forma de amêndoa) girada em 'ang' radianos."""
    pts = []
    for k in range(41):
        t = k / 40
        x = (t - 0.5) * comp
        y = math.sin(t * math.pi) * larg / 2
        pts.append((x, y))
    pts += [(x, -y) for x, y in reversed(pts)]
    ca, sa = math.cos(ang), math.sin(ang)
    d.polygon([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts], fill=255)


def louros(d, raio, ang_ini, ang_fim, lado):
    """Ramo de louro seguindo um arco (lado = -1 esquerda, 1 direita)."""
    c = S / 2
    n = 9
    d.arc((c - raio, c - raio, c + raio, c + raio),
          math.degrees(min(ang_ini, ang_fim)), math.degrees(max(ang_ini, ang_fim)), fill=255, width=14)
    for k in range(n):
        a = ang_ini + (ang_fim - ang_ini) * k / (n - 1)
        px, py = c + raio * math.cos(a), c + raio * math.sin(a)
        tang = a + (math.pi / 2) * (1 if ang_fim > ang_ini else -1)
        for s in (-1, 1):
            off = 0.55 * s
            r2 = raio + s * 34
            fx, fy = c + r2 * math.cos(a), c + r2 * math.sin(a)
            folha(d, fx + 40 * math.cos(tang + off), fy + 40 * math.sin(tang + off), 150, 62, tang + off)


def coroa(d, cx, cy, w):
    h = w * 0.55
    base = cy + h / 2
    pts = [(cx - w / 2, base), (cx - w / 2, cy - h * 0.15), (cx - w / 4, cy + h * 0.15),
           (cx, cy - h / 2), (cx + w / 4, cy + h * 0.15), (cx + w / 2, cy - h * 0.15), (cx + w / 2, base)]
    d.polygon(pts, fill=255)
    for x, y in [(cx - w / 2, cy - h * 0.15), (cx, cy - h / 2), (cx + w / 2, cy - h * 0.15)]:
        r = w * 0.07
        d.ellipse((x - r, y - r * 1.6, x + r, y + r * 0.4), fill=255)
    d.rectangle((cx - w / 2, base + w * 0.05, cx + w / 2, base + w * 0.13), fill=255)


def g_selo():
    """G: selo antigo — anéis duplos, nome em arco, OC no centro, EST. 2026."""
    img = Image.new("RGB", (S, S), PRETO)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    c = S / 2
    for r, w in [(900, 16), (860, 5), (610, 5), (575, 14)]:
        d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)
    # pontinhos decorativos entre os anéis
    f = fonte("georgiab.ttf", 118)
    texto_curvo(m, "OUTLIERS", f, 735, -math.pi / 2, True, espaco=1.25)
    texto_curvo(m, "CLUB", f, 735, math.pi / 2, False, espaco=1.6)
    for a in (math.pi, 0):
        estrela(d, c + 735 * math.cos(a), c + 735 * math.sin(a), 46)
    mono = mascara_texto("OC", fonte("georgiab.ttf", 560), c, c - 40, espaco=-20)
    m.paste(255, mask=mono)
    d.line([(c - 230, c + 300), (c + 230, c + 300)], fill=255, width=6)
    est = mascara_texto("EST. 2026", fonte("georgia.ttf", 92), c, c + 400, espaco=16)
    m.paste(255, mask=est)
    pintar_ouro(img, m, brilho=False)
    salvar(img, "logo_G_selo.png")


def h_louros():
    """H: coroa + louros + O monumental, estilo brasão real."""
    img = Image.new("RGB", (S, S), PRETO)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    c = S / 2
    ramo = Image.new("L", (S, S), 0)
    louros(ImageDraw.Draw(ramo), 620, math.radians(52), math.radians(-58), 1)
    m.paste(255, mask=ramo)
    m.paste(255, mask=ramo.transpose(Image.FLIP_LEFT_RIGHT))  # lado esquerdo espelhado
    coroa(d, c, c - 600, 300)
    mono = mascara_texto("O", fonte("georgiab.ttf", 820), c, c - 40)
    m.paste(255, mask=mono)
    nome = mascara_texto("OUTLIERS", fonte("georgiab.ttf", 112), c, c + 720, espaco=30)
    m.paste(255, mask=nome)
    estrela(d, c - 480, c + 712, 26)
    estrela(d, c + 480, c + 712, 26)
    pintar_ouro(img, m, brilho=True)
    salvar(img, "logo_H_louros.png")


def i_moldura():
    """I: moldura art déco — anel com raios, OC entrelaçado em itálico."""
    img = Image.new("RGB", (S, S), PRETO)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    c = S / 2
    d.ellipse((c - 880, c - 880, c + 880, c + 880), outline=255, width=12)
    d.ellipse((c - 560, c - 560, c + 560, c + 560), outline=255, width=12)
    for k in range(72):  # raios entre os anéis (sunburst)
        a = k * 2 * math.pi / 72
        r0, r1 = (600, 840) if k % 2 == 0 else (640, 800)
        d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)),
                (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=255, width=10 if k % 2 == 0 else 5)
    o = mascara_texto("O", fonte("georgiaz.ttf", 640), c - 110, c - 30)
    cc = mascara_texto("C", fonte("georgiaz.ttf", 640), c + 140, c + 10)
    m.paste(255, mask=o)
    m.paste(255, mask=cc)
    pintar_ouro(img, m, brilho=False)
    salvar(img, "logo_I_artdeco.png")


if __name__ == "__main__":
    g_selo()
    h_louros()
    i_moldura()
