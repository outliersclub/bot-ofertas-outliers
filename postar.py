"""
Bot que posta ofertas no canal do Telegram.

Uso:
    python postar.py          -> envia a próxima oferta ainda não enviada
    python postar.py 3        -> envia as próximas 3 ofertas
    python postar.py teste    -> só mostra o texto da próxima oferta, sem enviar
"""

import csv
import html
import os
import re
import sys
import time

# Garante que emojis aparecem no console do Windows
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# Os arquivos ficam sempre na mesma pasta do script
# (importante para o Agendador de Tarefas do Windows)
PASTA = os.path.dirname(os.path.abspath(__file__))
ARQ_OFERTAS = os.path.join(PASTA, "ofertas.csv")
ARQ_ENVIADOS = os.path.join(PASTA, "enviados.txt")

sys.path.insert(0, PASTA)
import config  # noqa: E402

LIMITE_LEGENDA = 1024  # limite do Telegram para legenda de foto
PAUSA_ENTRE_POSTS = 3  # segundos entre envios quando forem vários


def esc(texto):
    """Escapa caracteres especiais para o modo HTML do Telegram."""
    return html.escape((texto or "").strip(), quote=False)


def ler_ofertas():
    if not os.path.exists(ARQ_OFERTAS):
        sys.exit(f"Arquivo não encontrado: {ARQ_OFERTAS}")
    with open(ARQ_OFERTAS, encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f, delimiter=";")
        ofertas = []
        for linha in leitor:
            linha = {(k or "").strip().lower(): (v or "").strip() for k, v in linha.items()}
            if linha.get("titulo") and linha.get("link"):
                ofertas.append(linha)
        return ofertas


def ler_enviados():
    if not os.path.exists(ARQ_ENVIADOS):
        return set()
    with open(ARQ_ENVIADOS, encoding="utf-8") as f:
        return {l.strip() for l in f if l.strip()}


def marcar_enviado(link):
    with open(ARQ_ENVIADOS, "a", encoding="utf-8") as f:
        f.write(link + "\n")


def valor(texto):
    """Converte '1.299,80' em 1299.8 (ou None se não der)."""
    try:
        return float((texto or "").replace("R$", "").replace(".", "").replace(",", ".").strip())
    except ValueError:
        return None


def desconto(de, por):
    a, b = valor(de), valor(por)
    if a and b and a > b:
        return round((1 - b / a) * 100)
    return None


def parcelas_sem_juros(texto):
    """'12x de R$ 10,00 sem juros' -> 12 (ou None se não for sem juros)."""
    texto = (texto or "").lower()
    m = re.search(r"(\d+)\s*x", texto)
    if m and "sem juros" in texto:
        return int(m.group(1))
    return None


def montar_post(o):
    linhas = [f"🖤 <b>{esc(o['titulo'])}</b>", ""]

    if o.get("frase"):
        linhas += [f"<i>{esc(o['frase'])}</i>", ""]

    if o.get("preco_de") and o.get("preco_por"):
        off = desconto(o["preco_de"], o["preco_por"])
        extra = f"  <b>({off}% OFF)</b>" if off else ""
        linhas.append(f"De <s>R$ {esc(o['preco_de'])}</s> por <b>R$ {esc(o['preco_por'])}</b>{extra}")
    elif o.get("preco_por"):
        linhas.append(f"Por <b>R$ {esc(o['preco_por'])}</b>")

    if o.get("preco_pix"):
        linhas.append(f"⚡ No Pix: <b>R$ {esc(o['preco_pix'])}</b>")
    if o.get("parcelas"):
        linhas.append(f"💳 Ou em {esc(o['parcelas'])}")
        n = parcelas_sem_juros(o["parcelas"])
        if n and n >= 12:
            linhas += ["", f"🔥 <b>Promoção absurda!</b> E fica melhor ainda porque dá pra "
                           f"parcelar em {n}x sem juros, sem pesar no bolso."]
    if o.get("cupom"):
        linhas.append(f"🎟️ Cupom: <code>{esc(o['cupom'])}</code>")

    linhas.append("")
    if o.get("loja"):
        linhas.append(f"✔️ Vendido por {esc(o['loja'])}")
    linhas.append(f"🔗 {esc(o['link'])}")

    assinatura = getattr(config, "ASSINATURA", "").strip()
    if assinatura:
        linhas += ["", f"<i>{esc(assinatura)}</i>"]
    return "\n".join(linhas)


def esconder_token(texto):
    """Nunca deixa o token aparecer em mensagens de erro."""
    texto = str(texto)
    if config.TOKEN:
        texto = texto.replace(config.TOKEN, "***TOKEN***")
    return texto


def preparar_foto(oferta):
    """Usa o card do Outliers Club; se der erro, cai para a foto original do anúncio."""
    foto = oferta.get("foto", "")
    if not getattr(config, "USAR_CARD", True):
        return foto
    try:
        from gerar_card import gerar_card
        return gerar_card(oferta)
    except Exception as e:
        print(f"⚠️  Card não gerado ({e}); usando a foto do anúncio.")
        return foto


def enviar(oferta, texto):
    import requests

    base = f"https://api.telegram.org/bot{config.TOKEN}"
    foto = preparar_foto(oferta)

    try:
        if foto and len(texto) <= LIMITE_LEGENDA:
            dados = {"chat_id": config.CANAL, "caption": texto, "parse_mode": "HTML"}
            if foto.lower().startswith(("http://", "https://")):
                dados["photo"] = foto
                r = requests.post(f"{base}/sendPhoto", data=dados, timeout=30)
            else:
                caminho = foto if os.path.isabs(foto) else os.path.join(PASTA, foto)
                with open(caminho, "rb") as img:
                    r = requests.post(f"{base}/sendPhoto", data=dados,
                                      files={"photo": img}, timeout=60)
        else:
            dados = {"chat_id": config.CANAL, "text": texto, "parse_mode": "HTML"}
            r = requests.post(f"{base}/sendMessage", data=dados, timeout=30)
        resposta = r.json()
    except Exception as e:
        print("❌ Erro de conexão:", esconder_token(e))
        return False

    if resposta.get("ok"):
        return True
    print(f"❌ Telegram recusou: {esconder_token(resposta.get('description'))}")
    return False


ARQ_ULTIMO = os.path.join(PASTA, "ultimo_envio.txt")
INTERVALO_MIN = 15       # um post a cada 15 minutos
MAX_POR_VEZ = 4          # no máximo 4 posts atrasados de uma vez
PAUSA_ATRASADOS = 45     # segundos entre posts atrasados na mesma execução


def _agora_br():
    from datetime import datetime, timedelta, timezone
    return datetime.now(timezone(timedelta(hours=-3)))


def quantos_devidos():
    """Quantos posts estão atrasados desde o último envio.
    O GitHub nem sempre roda a cada 15 min; aqui a gente compensa."""
    from datetime import datetime, timedelta
    agora = _agora_br()
    inicio_dia = agora.replace(hour=8, minute=0, second=0, microsecond=0)
    try:
        with open(ARQ_ULTIMO, encoding="utf-8") as f:
            ultimo = datetime.fromisoformat(f.read().strip())
    except (OSError, ValueError):
        return 1
    if ultimo < inicio_dia:          # primeiro post do dia: começa do zero, sem acumular a noite
        return 1
    passado = agora - ultimo + timedelta(minutes=3)   # tolerância para pequenos atrasos
    return max(0, min(int(passado.total_seconds() // (INTERVALO_MIN * 60)), MAX_POR_VEZ))


def marcar_ultimo_envio():
    with open(ARQ_ULTIMO, "w", encoding="utf-8") as f:
        f.write(_agora_br().isoformat(timespec="seconds") + "\n")


# ---------------------------------------------------------------- modo contínuo (nuvem)
NA_NUVEM = bool(os.environ.get("GITHUB_ACTIONS"))
HORA_INICIO, HORA_FIM = 8, 23          # posta das 8h até 22h45
LIMITE_EXECUCAO = 5 * 3600 + 40 * 60   # o GitHub encerra jobs em 6h; sai antes


def _git(*args):
    import subprocess
    return subprocess.run(["git", *args], cwd=PASTA, capture_output=True, text=True)


def sincronizar():
    """Na nuvem: puxa ofertas novas que foram enviadas do PC."""
    if NA_NUVEM:
        _git("pull", "--rebase", "-q")


def salvar_progresso():
    """Na nuvem: salva enviados.txt e ultimo_envio.txt no GitHub logo após cada post."""
    if not NA_NUVEM:
        return
    _git("add", "enviados.txt", "ultimo_envio.txt", "repostados.txt")
    if _git("diff", "--cached", "--quiet").returncode != 0:
        _git("commit", "-q", "-m", "Oferta enviada")
        for _ in range(3):
            _git("pull", "--rebase", "-q")
            if _git("push", "-q").returncode == 0:
                break
            time.sleep(5)


def _ler_ultimo():
    from datetime import datetime
    try:
        with open(ARQ_ULTIMO, encoding="utf-8") as f:
            return datetime.fromisoformat(f.read().strip())
    except (OSError, ValueError):
        return None


ARQ_REPOSTADOS = os.path.join(PASTA, "repostados.txt")
NAO_REPOSTAR_ULTIMOS = 80     # não reposta nada dos ~80 últimos posts (cerca de 1 dia e meio)
DIAS_ENTRE_REPOSTS = 7        # a mesma oferta só volta depois de 7 dias


def escolher_repost():
    """Quando a fila acaba: escolhe uma oferta antiga para repostar
    (a que está há mais tempo sem aparecer no canal)."""
    from datetime import datetime, timedelta
    with open(ARQ_ENVIADOS, encoding="utf-8") as f:
        historico = [l.strip() for l in f if l.strip()]
    ofertas = {o["link"]: o for o in ler_ofertas()}
    reposts = {}
    if os.path.exists(ARQ_REPOSTADOS):
        with open(ARQ_REPOSTADOS, encoding="utf-8") as f:
            for linha in f:
                if ";" in linha:
                    link, quando = linha.strip().split(";", 1)
                    try:
                        reposts[link] = datetime.fromisoformat(quando)
                    except ValueError:
                        pass
    limite = _agora_br() - timedelta(days=DIAS_ENTRE_REPOSTS)
    recentes = set(historico[-NAO_REPOSTAR_ULTIMOS:])
    fora_do_estilo = ("tênis", "tenis", "l'oréal", "loreal")   # primeiros testes, antes do foco em elegância
    candidatos = [l for l in dict.fromkeys(historico)
                  if l in ofertas and l not in recentes and (l not in reposts or reposts[l] < limite)
                  and not any(p in ofertas[l]["titulo"].lower() for p in fora_do_estilo)]
    if not candidatos:
        return None
    # nunca repostadas primeiro; depois as repostadas há mais tempo
    candidatos.sort(key=lambda l: (l in reposts, reposts.get(l, limite)))
    return ofertas[candidatos[0]]


def marcar_repost(link):
    with open(ARQ_REPOSTADOS, "a", encoding="utf-8") as f:
        f.write(f"{link};{_agora_br().isoformat(timespec='seconds')}\n")


def continuo():
    """Fica ligado e posta UMA oferta em cada horário :00, :15, :30, :45 (sem rajadas)."""
    from datetime import timedelta
    if not config.TOKEN.strip():
        sys.exit("⚠️  TOKEN vazio.")
    inicio = time.monotonic()
    while True:
        agora = _agora_br()
        if not (HORA_INICIO <= agora.hour < HORA_FIM):
            print(f"{agora:%H:%M} fora do horário de postagem. Encerrando.")
            return
        if time.monotonic() - inicio > LIMITE_EXECUCAO:
            print("Limite de tempo da execução atingido; a próxima execução continua.")
            return
        sincronizar()
        slot = agora.replace(minute=agora.minute // INTERVALO_MIN * INTERVALO_MIN, second=0, microsecond=0)
        ultimo = _ler_ultimo()
        no_inicio_do_slot = (agora - slot) < timedelta(minutes=10)   # acordou atrasado? espera o próximo
        if (ultimo is None or ultimo < slot) and no_inicio_do_slot:
            pend = [o for o in ler_ofertas() if o["link"] not in ler_enviados()]
            repost = None if pend else escolher_repost()
            oferta = pend[0] if pend else repost
            if not oferta:
                print(f"{agora:%H:%M} sem ofertas na fila e nada para repostar.")
            elif enviar(oferta, montar_post(oferta)):
                if repost:
                    marcar_repost(oferta["link"])
                else:
                    marcar_enviado(oferta["link"])
                marcar_ultimo_envio()
                salvar_progresso()
                tipo = "🔁 Repost" if repost else "✅ Enviado"
                print(f"{_agora_br():%H:%M} {tipo}: {oferta['titulo']}")
            else:
                print(f"{agora:%H:%M} falhou; tento de novo em 1 minuto.")
                time.sleep(60)
                continue
        proximo = slot + timedelta(minutes=INTERVALO_MIN)
        time.sleep(max(20, (proximo - _agora_br()).total_seconds() + 3))


def checar():
    """Confere token e permissão no canal sem postar nada."""
    import requests
    if not config.TOKEN.strip():
        sys.exit("❌ TOKEN vazio.")
    base = f"https://api.telegram.org/bot{config.TOKEN}"
    try:
        me = requests.get(f"{base}/getMe", timeout=30).json()
        if not me.get("ok"):
            sys.exit(f"❌ Token recusado: {esconder_token(me.get('description'))}")
        m = requests.get(f"{base}/getChatMember", timeout=30,
                         params={"chat_id": config.CANAL, "user_id": me["result"]["id"]}).json()
    except Exception as e:
        sys.exit(f"❌ Erro de conexão: {esconder_token(e)}")
    pode = m.get("result", {}).get("can_post_messages")
    print(f"✅ Bot @{me['result']['username']} conectado | pode postar em {config.CANAL}: {bool(pode)}")
    pend = [o for o in ler_ofertas() if o["link"] not in ler_enviados()]
    print(f"Ofertas na fila: {len(pend)}")
    if pend:
        print("Card de teste:", preparar_foto(pend[0]))


def main():
    args = sys.argv[1:]
    if args and args[0].lower() == "checar":
        return checar()
    if args and args[0].lower() == "continuo":
        return continuo()
    modo_auto = bool(args) and args[0].lower() == "auto"
    if modo_auto:
        n = quantos_devidos()
        print(f"Modo automático: {n} post(s) devido(s) agora.")
        if n == 0:
            return
        args = [str(n)]
    modo_teste = bool(args) and args[0].lower() == "teste"

    quantidade = 1
    if args and not modo_teste:
        try:
            quantidade = max(1, int(args[0]))
        except ValueError:
            sys.exit('Uso: python postar.py [quantidade | teste]')

    enviados = ler_enviados()
    pendentes = [o for o in ler_ofertas() if o["link"] not in enviados]

    if not pendentes:
        print("Nenhuma oferta nova em ofertas.csv (todas já estão em enviados.txt).")
        return

    if modo_teste:
        o = pendentes[0]
        print("=== MODO TESTE (nada será enviado) ===")
        print(f"Ofertas pendentes: {len(pendentes)}")
        foto = preparar_foto(o)
        print(f"Tipo de envio: {'sendPhoto (' + foto + ')' if foto else 'sendMessage (sem foto)'}")
        print("-" * 40)
        print(montar_post(o))
        print("-" * 40)
        if not config.TOKEN.strip():
            print("⚠️  TOKEN ainda está vazio em config.py — cole o token antes de enviar.")
        else:
            print("✅ TOKEN preenchido em config.py.")
        return

    if not config.TOKEN.strip():
        sys.exit("⚠️  TOKEN vazio em config.py. Cole o token do @BotFather antes de enviar.")

    for i, o in enumerate(pendentes[:quantidade]):
        if i > 0:
            time.sleep(PAUSA_ATRASADOS if modo_auto else PAUSA_ENTRE_POSTS)
        if enviar(o, montar_post(o)):
            marcar_enviado(o["link"])
            marcar_ultimo_envio()
            print(f"✅ Enviado: {o['titulo']}")
        else:
            print(f"   Falhou: {o['titulo']} (não marcado como enviado)")
            break


if __name__ == "__main__":
    main()
