"""
Gera a imagem (card) do post com a identidade do Outliers Club
(mesma da logo: fundo creme, azul-marinho, cisne negro, Bodoni + Manrope).

Uso:
    python gerar_card.py            -> gera o card da próxima oferta pendente
    python gerar_card.py todos      -> gera o card de todas as ofertas pendentes
    python gerar_card.py <link>     -> gera o card da oferta com esse link

Os cards ficam na pasta "cards". Nada é enviado ao canal.
"""
import io
import os
import sys

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PASTA = os.path.dirname(os.path.abspath(__file__))
PASTA_CARDS = os.path.join(PASTA, "cards")
FONTES = os.path.join(PASTA, "fontes")

L, A = 1080, 1350               # formato 4:5 (vertical, ocupa bem a tela do celular)
CREME = (238, 226, 200)
MARINHO = (34, 44, 96)
MARINHO_SUAVE = (118, 124, 152)
BRONZE = (140, 98, 42)
BRANCO = (255, 255, 255)


def bodoni(tam, peso=500):
    f = ImageFont.truetype(os.path.join(FONTES, "BodoniModa.ttf"), tam)
    f.set_variation_by_axes([11, peso])
    return f


def manrope(tam, peso=600):
    f = ImageFont.truetype(os.path.join(FONTES, "Manrope.ttf"), tam)
    f.set_variation_by_axes([peso])
    return f


def centro(d, y, texto, f, cor, espaco=0):
    """Escreve texto centralizado (com espaçamento opcional entre letras)."""
    larguras = [d.textlength(c, font=f) for c in texto]
    x = (L - sum(larguras) - espaco * (len(texto) - 1)) / 2
    for c, w in zip(texto, larguras):
        d.text((x, y), c, font=f, fill=cor)
        x += w + espaco


def quebrar(d, texto, f, largura_max, max_linhas=2):
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if d.textlength(teste, font=f) <= largura_max:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        while d.textlength(linhas[-1] + "…", font=f) > largura_max:
            linhas[-1] = linhas[-1].rsplit(" ", 1)[0]
        linhas[-1] += "…"
    return linhas


def baixar_foto(url):
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def fundo_branco(foto):
    """True se as bordas da foto são (quase) brancas."""
    w, h = foto.size
    pontos = [(x, y) for x in (2, w // 4, w // 2, 3 * w // 4, w - 3) for y in (2, h - 3)]
    pontos += [(x, y) for y in (h // 4, h // 2, 3 * h // 4) for x in (2, w - 3)]
    return sum(min(foto.getpixel(p)) > 235 for p in pontos) >= len(pontos) * 0.8


_CISNE = None


def cisne_pequeno(largura):
    """O cisne negro da logo, sem as linhas de água, em tamanho de marca."""
    global _CISNE
    if _CISNE is None:
        from gerar_logo_cisne import cisne_negro
        grande = cisne_negro(600, MARINHO)
        corpo = int(grande.width * 1040 / 1200)          # altura só do cisne
        _CISNE = grande.crop((0, 0, grande.width, corpo))
    alt = int(_CISNE.height * largura / _CISNE.width)
    return _CISNE.resize((largura, alt), Image.LANCZOS)


def marca(img, d):
    """Topo: cisne + OUTLIERS (com o O maior), como na logo."""
    cis = cisne_pequeno(96)
    g, p = bodoni(64), bodoni(48)
    larg_txt = d.textlength("O", font=g) + d.textlength("UTLIERS", font=p) + 6 * 7
    total = cis.width + 22 + larg_txt
    x = (L - total) / 2
    img.paste(cis, (int(x), 34), cis)
    x += cis.width + 22
    base = 34 + cis.height - 6
    d.text((x, base), "O", font=g, fill=MARINHO, anchor="ls")
    x += d.textlength("O", font=g) + 6
    for ch in "UTLIERS":
        d.text((x, base), ch, font=p, fill=MARINHO, anchor="ls")
        x += d.textlength(ch, font=p) + 6


def gerar_card(o, destino=None):
    import postar  # reaproveita as funções de preço

    img = Image.new("RGB", (L, A), CREME)
    d = ImageDraw.Draw(img)
    marca(img, d)

    # Painel com a foto do produto
    px0, py0, px1, py1 = 90, 160, L - 90, 930
    sombra = Image.new("L", (L, A), 0)
    ImageDraw.Draw(sombra).rounded_rectangle((px0, py0 + 12, px1, py1 + 12), 30, fill=70)
    img.paste(MARINHO, mask=sombra.filter(ImageFilter.GaussianBlur(22)))
    d.rounded_rectangle((px0, py0, px1, py1), 30, fill=BRANCO)

    if o.get("foto"):
        try:
            foto = baixar_foto(o["foto"])
            pw, ph = px1 - px0, py1 - py0
            if fundo_branco(foto):
                margem = 60
                esc = min((pw - 2 * margem) / foto.width, (ph - 2 * margem) / foto.height)
                foto = foto.resize((int(foto.width * esc), int(foto.height * esc)), Image.LANCZOS)
                img.paste(foto, (px0 + (pw - foto.width) // 2, py0 + (ph - foto.height) // 2))
            else:
                esc = max(pw / foto.width, ph / foto.height)
                foto = foto.resize((int(foto.width * esc) + 1, int(foto.height * esc) + 1), Image.LANCZOS)
                cx, cy = (foto.width - pw) // 2, (foto.height - ph) // 2
                foto = foto.crop((cx, cy, cx + pw, cy + ph))
                mascara = Image.new("L", (pw, ph), 0)
                ImageDraw.Draw(mascara).rounded_rectangle((0, 0, pw - 1, ph - 1), 30, fill=255)
                img.paste(foto, (px0, py0), mascara)
        except Exception as e:
            print(f"⚠️  Não consegui baixar a foto: {e}")

    # Selo de desconto
    off = postar.desconto(o.get("preco_de"), o.get("preco_por"))
    if off:
        f = manrope(38, 800)
        txt = f"-{off}%"
        w = d.textlength(txt, font=f)
        bx0, by0 = px0 + 26, py0 + 26
        d.rounded_rectangle((bx0, by0, bx0 + w + 44, by0 + 64), 32, fill=MARINHO)
        d.text((bx0 + 22 + w / 2, by0 + 32), txt, font=f, fill=CREME, anchor="mm")

    # Título
    y = 962
    f_tit = manrope(38, 600)
    for linha in quebrar(d, o["titulo"], f_tit, L - 180):
        centro(d, y, linha, f_tit, MARINHO)
        y += 50
    y += 16

    # Preço "de" riscado
    if o.get("preco_de") and off:
        f_de = manrope(32, 500)
        txt = f"R$ {o['preco_de']}"
        w = d.textlength(txt, font=f_de)
        x = (L - w) / 2
        d.text((x, y), txt, font=f_de, fill=MARINHO_SUAVE)
        d.line([(x - 4, y + 22), (x + w + 4, y + 22)], fill=MARINHO_SUAVE, width=3)
        y += 44

    # Preço "por" grande
    if o.get("preco_por"):
        centro(d, y, f"R$ {o['preco_por']}", manrope(96, 800), MARINHO)
        y += 128

    # Pix e parcelas
    extras = []
    if o.get("preco_pix"):
        extras.append(f"R$ {o['preco_pix']} no Pix")
    if postar.parcelas_sem_juros(o.get("parcelas")):
        extras.append(o["parcelas"])
    if extras:
        f_ex = manrope(32, 700)
        txt = "   ·   ".join(extras)
        if d.textlength(txt, font=f_ex) > L - 140:
            for e in extras:
                centro(d, y, e, f_ex, BRONZE)
                y += 46
        else:
            centro(d, y, txt, f_ex, BRONZE)

    os.makedirs(PASTA_CARDS, exist_ok=True)
    destino = destino or os.path.join(PASTA_CARDS, o["link"].rstrip("/").rsplit("/", 1)[-1] + ".jpg")
    img.save(destino, "JPEG", quality=92)
    return destino


def main():
    sys.path.insert(0, PASTA)
    import postar

    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    ofertas = postar.ler_ofertas()
    if arg.startswith("http"):
        alvo = [o for o in ofertas if o["link"] == arg]
    else:
        enviados = postar.ler_enviados()
        pend = [o for o in ofertas if o["link"] not in enviados]
        alvo = pend if arg == "todos" else pend[:1]
    if not alvo:
        sys.exit("Nenhuma oferta encontrada.")
    for o in alvo:
        print("🖼️ ", gerar_card(o))


if __name__ == "__main__":
    main()
