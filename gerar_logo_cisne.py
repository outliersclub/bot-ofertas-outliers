"""
Logo Outliers Club — cisne negro em gravura antiga (estilo das referências:
Dièse, Ralph Lauren). O cisne negro é a metáfora clássica do "outlier".

Gravura: "Le Cygne noir, Cygnus atratus", litografia de 1825-1834
(Iconographia Zoologica, Univ. de Amsterdã — domínio público, Wikimedia Commons).
Gera na pasta "logo": completa (nome + cisne) e ícone (só o cisne), em
azul-marinho/creme e creme/azul-marinho.
"""
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(BASE, "logo")
FONTES = os.path.join(BASE, "fontes")
GRAVURA = os.path.join(PASTA, "referencias", "atratus_1825.jpg")  # "Le Cygne noir", 1825-1834

S = 2048
c = S / 2
MARINHO = (34, 44, 96)
CREME = (238, 226, 200)


def fonte(nome, tam, eixos=None):
    f = ImageFont.truetype(os.path.join(FONTES, nome), tam)
    if eixos:
        f.set_variation_by_axes(eixos)
    return f


def mascara_cisne(largura):
    """Recorta o cisne (asas abertas, pescoço em S) e devolve a tinta como máscara (L)."""
    g = Image.open(GRAVURA).convert("L").crop((330, 520, 1530, 1560))
    papel = 215
    tinta = g.point(lambda v: max(0, min(255, int((papel - 12 - v) * 255 / 120))))
    tinta = tinta.filter(ImageFilter.MedianFilter(3))
    tinta = tinta.point(lambda v: 0 if v < 70 else v)        # tira manchas do papel antigo
    # remove pontinhos soltos: só mantém o que está perto do corpo do cisne
    corpo = tinta.point(lambda v: 255 if v > 0 else 0).filter(ImageFilter.MaxFilter(15)) \
                 .filter(ImageFilter.MinFilter(31)).filter(ImageFilter.MaxFilter(41))
    tinta = ImageChops.multiply(tinta, corpo)
    alt = int(tinta.height * largura / tinta.width)
    tinta = tinta.resize((largura, alt), Image.LANCZOS)
    canvas = Image.new("L", (largura, alt + 90), 0)
    canvas.paste(tinta, (0, 0))
    # linhas de água gravadas, como o chão do leão na referência
    d = ImageDraw.Draw(canvas)
    y = alt - 4
    for k, (x0, x1) in enumerate([(0.02, 0.98), (0.12, 0.88), (0.26, 0.74), (0.40, 0.60)]):
        d.line([(largura * x0, y + k * 22), (largura * x1, y + k * 22)], fill=255, width=5 - k)
    return canvas


PRETO_CISNE = (14, 14, 20)
CARVAO = (78, 80, 92)


def cisne_negro(largura, cor_agua):
    """Cisne NEGRO colorido: corpo preto com textura das penas, penas brancas
    das asas em creme e linhas de água. Devolve imagem RGBA."""
    im = Image.open(GRAVURA).convert("RGB").crop((330, 520, 1530, 1560))
    lum = im.convert("L")
    # silhueta: tudo o que difere da cor do papel
    papel = (236, 211, 180)
    r, g, b = im.split()
    dif = ImageChops.add(ImageChops.add(
        ImageChops.difference(r, Image.new("L", im.size, papel[0])),
        ImageChops.difference(g, Image.new("L", im.size, papel[1]))),
        ImageChops.difference(b, Image.new("L", im.size, papel[2])))
    sil = dif.point(lambda v: 255 if v > 45 else 0).filter(ImageFilter.MedianFilter(5))
    sil = sil.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    tmp = sil.copy()
    ImageDraw.floodfill(tmp, (2, 2), 128)
    ImageDraw.floodfill(tmp, (sil.width - 3, 2), 128)
    sil = tmp.point(lambda v: 0 if v == 128 else 255)
    nucleo = sil.filter(ImageFilter.MinFilter(25)).filter(ImageFilter.MaxFilter(61))
    sil = ImageChops.multiply(sil, nucleo)                       # tira manchas soltas
    sil = sil.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: 255 if v > 127 else 0)

    escala = largura / im.width
    tam = (largura, int(im.height * escala))
    sil, lum = sil.resize(tam, Image.LANCZOS), lum.resize(tam, Image.LANCZOS)

    # corpo: preto com variação suave (textura das penas da gravura)
    textura = lum.point(lambda v: max(0, min(255, int((v - 40) * 1.6))))
    corpo = Image.composite(Image.new("RGB", tam, CARVAO), Image.new("RGB", tam, PRETO_CISNE), textura)
    # penas brancas: só as partes bem claras
    luz = lum.point(lambda v: max(0, min(255, int((v - 150) * 3.5))))
    corpo.paste(CREME, mask=luz)

    out = Image.new("RGBA", (tam[0], tam[1] + 90), (0, 0, 0, 0))
    out.paste(corpo, (0, 0), sil)
    d = ImageDraw.Draw(out)
    y = tam[1] - 4
    for k, (x0, x1) in enumerate([(0.02, 0.98), (0.12, 0.88), (0.26, 0.74), (0.40, 0.60)]):
        d.line([(tam[0] * x0, y + k * 22), (tam[0] * x1, y + k * 22)], fill=cor_agua + (255,), width=5 - k)
    return out


def escrever(d, partes, cx, cy, cor, espaco):
    """partes = [(texto, fonte), ...] alinhadas pela linha de base."""
    larg = []
    for t, f in partes:
        for ch in t:
            larg.append((ch, f, d.textlength(ch, font=f)))
    total = sum(w for _, _, w in larg) + espaco * (len(larg) - 1)
    x = cx - total / 2
    for ch, f, w in larg:
        d.text((x, cy), ch, font=f, fill=cor, anchor="ls")
        x += w + espaco


def completa(fundo, tinta, nome):
    img = Image.new("RGB", (S, S), fundo)
    d = ImageDraw.Draw(img)
    cis = cisne_negro(760, tinta)
    x0, y0 = int(c - cis.width / 2), 290
    img.paste(cis, (x0, y0), cis)
    f_ano = fonte("Manrope.ttf", 64, [400])
    d.text((x0 - 50, y0 + 470), "20", font=f_ano, fill=tinta, anchor="rm")
    d.text((x0 + cis.width + 50, y0 + 470), "26", font=f_ano, fill=tinta, anchor="lm")
    grande = fonte("BodoniModa.ttf", 330, [11, 500])
    pequena = fonte("BodoniModa.ttf", 250, [11, 500])
    escrever(d, [("O", grande), ("UTLIERS", pequena)], c, 1430, tinta, 18)
    escrever(d, [("CLUB  |  ACHADOS SELECIONADOS", fonte("Manrope.ttf", 58, [500]))], c, 1580, tinta, 10)
    salvar(img, nome)


def icone(fundo, tinta, nome):
    img = Image.new("RGB", (S, S), fundo)
    d = ImageDraw.Draw(img)
    cis = cisne_negro(960, tinta)
    x0, y0 = int(c - cis.width / 2), 300
    img.paste(cis, (x0, y0), cis)
    escrever(d, [("O", fonte("BodoniModa.ttf", 190, [11, 500])),
                 ("UTLIERS", fonte("BodoniModa.ttf", 145, [11, 500]))], c, 1480, tinta, 14)
    salvar(img, nome)


def salvar(img, nome):
    caminho = os.path.join(PASTA, nome)
    img.resize((1024, 1024), Image.LANCZOS).save(caminho)
    img.save(caminho.replace(".png", "_2048.png"))
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse((0, 0, S, S), fill=255)
    prev = Image.new("RGB", (S, S), (255, 255, 255))
    prev.paste(img, (0, 0), m)
    prev.resize((400, 400), Image.LANCZOS).save(caminho.replace(".png", "_redondo.png"))
    print("🖼️ ", caminho)


if __name__ == "__main__":
    # versão escolhida: fundo creme, cisne negro, letras azul-marinho
    icone(CREME, MARINHO, "outliers_perfil.png")      # foto de perfil (Telegram, WhatsApp, Instagram)
    completa(CREME, MARINHO, "outliers_logo.png")     # logo completa (banner, capa, assinatura)
