"""
Acrescenta ao ofertas.csv o lote de ofertas coletado no hub de afiliados (18/11/2026).
Intercala as categorias para os posts não saírem repetidos em sequência.
Não duplica: pula links que já estão no CSV.
"""
import csv
import os
from itertools import zip_longest

PASTA = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(PASTA, "ofertas.csv")
FOTO = "https://http2.mlstatic.com/D_NQ_NP_{}-O.jpg"

# (categoria, titulo, de, por, pix, parcelas, foto_id, link, frase)
LOTE = [
    ("relogio", "Relógio Masculino Opk 6010 Prata À Prova D'Água", "240,00", "79,20", "", "5x de R$ 15,84 sem juros", "907844-MLB82669186517_022025", "2e9uYNU",
     "Relógio prata com cara de executivo por menos de 80 reais. Vai do trabalho ao fim de semana sem esforço."),
    ("relogio", "Relógio Masculino Opk 8135 Aço Inoxidável", "225,72", "88,03", "83,63", "5x de R$ 17,61 sem juros", "949688-MLB97262014051_112025", "1beVMyX",
     "Aço inox, visual limpo e preço de relógio de feira. No Pix fica abaixo de 84 reais."),
    ("relogio", "Relógio Masculino Opk 6003 Prateado e Preto", "240,00", "108,00", "102,60", "6x de R$ 18,00 sem juros", "947164-MLB118495930675_092026", "2NcmGuJ",
     "Prateado com mostrador preto é aquela combinação que nunca erra. Mais da metade do preço volta pro bolso."),
    ("relogio_f", "Relógio Feminino Condor Dourado + Kit Joias", "399,00", "183,99", "174,79", "8x de R$ 23,00 sem juros", "937785-MLB115489137780_082026", "2bxQmFC",
     "Condor dourado que já vem com kit de joias. Presente pronto, sem precisar pensar muito."),
    ("relogio_f", "Relógio Feminino Dourado + Colar e Brincos Folheados a Ouro 18k", "79,90", "39,70", "", "", "798024-MLB86348522752_062025", "1tekwwG",
     "Relógio, colar e brincos por menos de 40 reais. Dá pra montar o look inteiro com uma compra só."),
    ("relogio_f", "Relógio Feminino Prateado + Kit Colar e Brincos", "69,50", "48,79", "", "", "919730-MLB119267513674_112026", "1zvnoop",
     "Prateado, delicado e com colar e brincos junto. Bom pra presentear ou pra se dar de presente."),
    ("relogio_f", "Relógio Feminino Champion Dourado Espelhado + Colar e Brincos", "499,00", "239,00", "227,05", "18x de R$ 13,28 sem juros", "870011-MLB109277096128_042026", "2Ez8r47",
     "Champion dourado com mostrador espelhado, daqueles que brilham no pulso. Saiu por menos da metade."),
    ("relogio_f", "Relógio Feminino Champion Dourado com Pulseira de Couro + Colar e Brincos", "282,31", "180,67", "", "", "760939-MLB117746278447_092026", "1pK6NA7",
     "Pulseira de couro preta com caixa dourada: clássico que combina com tudo. E ainda vem com colar e brincos."),
    ("acessorio", "Pulseira Masculina de Couro Preto com Fecho de Aço Inox", "104,90", "73,58", "69,90", "", "861488-MLB117430013606_102026", "2xNqtjY",
     "Couro preto com fecho de aço, discreta do jeito certo. Nota 5 de quem comprou."),
    ("joia", "Anel Aparador de Aliança Prata 925 com Zircônias", "96,50", "69,48", "", "5x de R$ 13,90 sem juros", "640445-MLB112437778067_052026", "1WCL9p4",
     "Prata 925 com zircônias fininhas, pra usar junto da aliança. Pequeno detalhe que faz diferença."),
    ("joia", "Anel Life Duplo Bolinhas em Prata 925", "210,00", "84,00", "", "5x de R$ 16,80 sem juros", "777577-MLB116178636318_092026", "1vt3DBU",
     "Anel de prata 925 com 60% de desconto. Delicado o suficiente pra usar todo dia."),
    ("joia", "Kit Trio Brincos de Zircônia Prata 925 para Segundo Furo", "49,90", "31,93", "", "", "647136-MLB120496451761_102026", "1QwxbB1",
     "Três brincos de prata 925 por uns 30 reais. Pra quem gosta de brilho na orelha sem exagero."),
    ("joia", "Conjunto Colar e Brinco Ponto de Luz em Prata", "245,98", "142,77", "", "", "799595-MLB120791106849_112026", "1vSQtH6",
     "Ponto de luz é o tipo de joia que nunca sai de moda. Já vem pronto pra presente."),
    ("sapato", "Kit Sapato Oxford Clássico + Relógio + Cinto", "145,90", "108,20", "", "", "949823-MLB85604912209_062025", "221MkPo",
     "Sapato, relógio e cinto num kit só, por pouco mais de 100 reais. Resolve o look social de uma vez."),
    ("sapato", "Sapato Social Masculino em Couro Legítimo", "134,22", "92,00", "", "", "867088-MLB94361392613_102025", "1L7AjxE",
     "Couro legítimo abaixo de 100 reais é difícil de achar. Leve e confortável pro dia inteiro."),
    ("sapato", "Sapato Casual Masculino Derby Oxford", "148,80", "92,00", "87,40", "", "600533-MLB106587741521_022026", "2utHy7f",
     "Derby é aquele sapato que fica bem com calça social e com jeans. No Pix sai por menos de 90."),
    ("camisa", "Camisa Social Gola Padre Aspecto Linho Verde Militar", "89,90", "56,90", "", "", "613263-MLB120724931359_112026", "1yML8qt",
     "Gola padre com aspecto de linho: fresca, diferente e elegante sem esforço. Perfeita pro verão."),
    ("camisa", "Camisa Polo Ogochi Slim em Algodão", "164,14", "99,99", "", "", "898246-MLB113729376569_062026", "2gm5BAm",
     "Ogochi slim, algodão bom e caimento certinho. Polo que parece cara porque é bem feita."),
    ("camisa", "Kit 2 Camisas Polo Masculinas Piquet", "109,90", "75,90", "", "", "953917-MLB89059465883_072025", "24BpBpd",
     "Duas polos de piquet por menos de 80 reais. Básico bem feito nunca é demais."),
    ("camisa", "Kit 4 Camisas Polo Masculinas Premium", "175,89", "139,93", "", "", "927105-MLB120373392151_102026", "2fGEX6c",
     "Quatro polos por uns 35 reais cada. Dá pra resolver a semana inteira."),
    ("camisa", "Camisa Polo Masculina Slim em Algodão", "49,99", "36,49", "", "", "901835-MLB113629446713_062026", "14zKUgC",
     "Polo slim de algodão por menos de 40 reais. Simples, limpa e combina com tudo."),
    ("camisa", "Polo Masculina Sem Botão com Tecido Texturizado", "78,90", "43,90", "", "", "699942-MLB84517950791_052025", "2WDswke",
     "Polo sem botão é o minimalismo que tá em alta. O tecido texturizado dá um ar mais caro."),
    ("camisa", "Conjunto Masculino de Linho Camisa + Shorts", "159,89", "72,99", "69,34", "", "814138-MLB82916842332_032025", "26vmHr2",
     "Conjunto de linho pra praia, viagem ou almoço de domingo. Menos da metade do preço."),
    ("calca", "Calça Masculina Sarja Premium Esporte Fino", "99,99", "74,99", "", "", "925439-MLB95522562902_102025", "2VzfPwK",
     "Sarja com elastano, bolso faca e cara de esporte fino. Confortável pra usar o dia todo."),
    ("calca", "Calça Alfaiataria Masculina Slim Fit Cinza", "109,90", "78,90", "", "", "629742-MLB119811447469_102026", "29dWJRg",
     "Alfaiataria cinza é a irmã versátil da preta. E tá abaixo de 80 reais."),
    ("calca", "Calça Masculina Sarja Premium Social Preta", "119,90", "69,59", "", "", "823452-MLB114810608290_082026", "1kjRYBZ",
     "Calça preta de sarja com elastano, vai do escritório ao bar. Saiu por menos de 70."),
    ("calca", "Calça Social Masculina Oxford Tradicional", "173,87", "65,00", "63,70", "", "603478-MLB52031691078_102022", "1up5ZNu",
     "Calça social clássica com mais de 60% de desconto. Corte tradicional que não tem erro."),
    ("oculos", "Óculos de Sol Masculino Quadrado Preto Fosco UV400", "119,90", "47,96", "45,56", "", "801236-MLB107319012478_032026", "1KXXWCS",
     "Quadrado e preto fosco, o formato que favorece quase todo rosto. Por menos de 50 reais."),
    ("oculos", "Óculos de Sol Masculino Quadrado Preto UV400", "59,90", "43,72", "", "", "758270-MLB119585796518_112026", "13X7PMa",
     "Óculos preto quadrado com proteção UV400. Básico de verão que todo mundo precisa ter."),
    ("oculos", "Óculos de Sol Masculino Quadrado Finoti UV400", "99,90", "54,90", "", "", "939297-MLB94351675992_102025", "1yPtHnj",
     "Armação quadrada com acabamento mais caprichado. Quase metade do preço."),
    ("acessorio", "Carteira Masculina de Couro Legítimo com Porta-Moedas", "58,99", "43,59", "", "", "801935-MLB117494223138_102026", "1KYgMTW",
     "Carteira de couro legítimo preta por uns 40 reais. Daquelas que duram anos."),
    ("acessorio", "Bolsa Feminina Transversal em Couro Legítimo Vinella's", "199,90", "119,00", "", "6x de R$ 19,83 sem juros", "764045-MLB108875308549_032026", "2tG6pER",
     "Bolsa transversal de couro legítimo, prática e elegante. Dá pra levar em 6x sem juros."),
    ("acessorio", "Pasta Executiva Masculina de Couro para Notebook", "244,40", "177,00", "", "", "678907-MLB110036458795_042026", "231tfyq",
     "Pasta de couro pro notebook é aquele upgrade que muda a impressão na reunião."),
    ("camisa", "Camisa Gola Padre Masculina Manga Curta", "78,90", "42,90", "", "", "843340-MLB117501656122_102026", "2J5dNho",
     "Manga curta com gola padre: social sem ser careta. Ideal pro calor."),
    ("perfume", "Perfume Árabe Bareeq Al Dhahab Al Wataniah 100ml EDP", "272,55", "139,90", "", "", "676189-MLB50908282837_072022", "2ZKwPMb",
     "Árabe doce e marcante, daqueles que ficam na roupa até o dia seguinte. Quase metade do preço."),
    ("perfume", "Perfume Feminino Yara Isabelle 100ml", "199,99", "99,99", "", "", "651457-MLB113444460180_072026", "1bMpxmP",
     "Doce, cremoso e com fixação forte. Metade do preço, sem exagero."),
    ("perfume", "Perfume Árabe Yara Lattafa 100ml EDP", "319,00", "229,00", "206,10", "", "798839-MLB91661184528_092025", "1P8zWvo",
     "O Yara virou febre por um motivo: cheiro de sobremesa chique que dura o dia inteiro."),
    ("perfume", "Perfume Armaf Club de Nuit Sillage EDP 105ml", "429,46", "252,99", "", "", "602633-MLB115129755417_072026", "1f974vw",
     "Club de Nuit Sillage é fresco e elegante, cheiro de quem chegou arrumado. Mais de 40% off."),
    ("perfume", "Perfume Armaf Club de Nuit Elite EDP 105ml Masculino", "719,90", "377,08", "", "", "882475-MLB116425477524_092026", "1jMybzy",
     "O Elite é o Club de Nuit mais intenso, amadeirado e marcante. Quase metade do preço."),
    ("perfume", "Perfume Asad Bourbon Isabelle La Belle 100ml", "187,88", "96,22", "", "", "862309-MLB109042590357_032026", "25XpY5K",
     "Amadeirado com toque de bourbon, perfeito pra noite. Abaixo de 100 reais."),
    ("perfume", "Perfume Árabe Durrat Al Aroos Feminino 85ml EDP", "219,90", "168,18", "151,36", "", "715459-MLB100776588921_122025", "1pkjE7x",
     "Floral e sofisticado, com fixação de perfume árabe. No Pix sai por uns 150."),
    ("perfume", "Perfume Masculino Asad Isabelle 100ml", "149,99", "94,99", "", "", "682486-MLB109106267609_032026", "1LVmaUv",
     "Asad é picante e amadeirado, presença forte sem pagar caro. Menos de 95 reais."),
]


def intercalar(itens):
    grupos = {}
    for it in itens:
        grupos.setdefault(it[0], []).append(it)
    # espalha cada categoria por igual ao longo da fila (posição proporcional)
    posicoes = []
    for g, (cat, its) in enumerate(grupos.items()):
        for k, it in enumerate(its):
            posicoes.append(((k + 0.5) / len(its), g, it))
    return [it for _, _, it in sorted(posicoes, key=lambda p: (p[0], p[1]))]


def main():
    adicionar(LOTE)


def adicionar(lote):
    """Grava um lote (lista de tuplas no formato de LOTE) no fim do ofertas.csv."""
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f, delimiter=";")
        campos = leitor.fieldnames
        existentes = {l["link"] for l in leitor}
    novos = 0
    with open(CSV, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        for cat, tit, de, por, pix, parc, foto, cod, frase in intercalar(lote):
            link = f"https://meli.la/{cod}"
            if link in existentes:
                continue
            w.writerow({"titulo": tit, "preco_de": de, "preco_por": por, "cupom": "", "loja": "",
                        "link": link, "foto": FOTO.format(foto), "frase": frase,
                        "preco_pix": pix, "parcelas": parc})
            novos += 1
    print(f"{novos} ofertas novas adicionadas ao ofertas.csv")


if __name__ == "__main__":
    main()
