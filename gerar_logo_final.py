"""
Logo final do Outliers Club: monograma O + C entrelaçados de verdade
(o O passa por cima no cruzamento de cima, o C por cima no de baixo).
Gera em "logo": outliers_club_logo.png (1024), _2048.png (alta) e _redondo.png (prévia).
"""
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from gerar_logo4 import CHAMPANHE, MARFIM, PRETO, fonte

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo")
S = 2048


def mascara(txt, f, cx, cy):
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), txt, font=f)
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), txt, font=f, fill=255)
    return m


def contorno(m, px):
    """Anel em volta da letra (para separar quem passa por cima)."""
    return ImageChops.subtract(m.filter(ImageFilter.MaxFilter(px * 2 + 1)), m)


def main():
    c = S / 2
    f = fonte("Cormorant.ttf", 1100, peso=300)
    mo = mascara("O", f, c - 150, c - 90)
    mc = mascara("C", f, c + 170, c - 90)

    cruz = ImageChops.multiply(mo, mc)                     # onde as letras se cruzam
    cima = Image.new("L", (S, S), 0)
    ImageDraw.Draw(cima).rectangle((0, 0, S, c - 90), fill=255)
    cruz_cima = ImageChops.multiply(cruz, cima)            # cruzamento de cima: O por cima
    cruz_baixo = ImageChops.subtract(cruz, cruz_cima)      # cruzamento de baixo: C por cima

    perto_cima = cruz_cima.filter(ImageFilter.MaxFilter(61))
    perto_baixo = cruz_baixo.filter(ImageFilter.MaxFilter(61))

    img = Image.new("RGB", (S, S), PRETO)
    img.paste(MARFIM, mask=mo)
    img.paste(CHAMPANHE, mask=mc)
    # cruzamento de cima: O por cima do C, com um respiro preto em volta
    img.paste(PRETO, mask=ImageChops.multiply(ImageChops.multiply(contorno(mo, 9), mc), perto_cima))
    img.paste(MARFIM, mask=ImageChops.multiply(mo, perto_cima))
    # cruzamento de baixo: C por cima do O
    img.paste(PRETO, mask=ImageChops.multiply(ImageChops.multiply(contorno(mc, 9), mo), perto_baixo))
    img.paste(CHAMPANHE, mask=ImageChops.multiply(mc, perto_baixo))

    d = ImageDraw.Draw(img)
    from gerar_logo4 import escrever
    escrever(d, "OUTLIERS  CLUB", fonte("Cormorant.ttf", 78, peso=500), c, c + 560, MARFIM, espaco=26)

    os.makedirs(PASTA, exist_ok=True)
    img.save(os.path.join(PASTA, "outliers_club_logo_2048.png"))
    img.resize((1024, 1024), Image.LANCZOS).save(os.path.join(PASTA, "outliers_club_logo.png"))
    r = Image.new("L", (S, S), 0)
    ImageDraw.Draw(r).ellipse((0, 0, S, S), fill=255)
    prev = Image.new("RGB", (S, S), (255, 255, 255))
    prev.paste(img, (0, 0), r)
    prev.resize((600, 600), Image.LANCZOS).save(os.path.join(PASTA, "outliers_club_logo_redondo.png"))
    print("ok")


if __name__ == "__main__":
    main()
