# ============================================================
#  CONFIGURAÇÃO DO BOT
# ============================================================
#  ATENÇÃO: cole abaixo o token do seu bot (fornecido pelo @BotFather)
#  entre as aspas. Exemplo: TOKEN = "123456789:ABCdef..."
#
#  NÃO compartilhe este arquivo com ninguém depois de colar o token:
#  quem tiver o token controla o seu bot.
#
#  Lembre-se: o bot precisa ser ADMINISTRADOR do canal, com
#  permissão de "Publicar mensagens".
# ============================================================

# O token NÃO fica aqui. Ele vem de:
#   - no GitHub: do segredo TELEGRAM_TOKEN (variável de ambiente)
#   - no seu PC: do arquivo config_local.py (que não vai para o GitHub)
import os
TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
if not TOKEN:
    try:
        from config_local import TOKEN  # noqa: F401
    except ImportError:
        TOKEN = ""

CANAL = "@cluboutliers"

# Linha que aparece no fim de todo post (deixe "" para não usar)
ASSINATURA = ""

# True = posta a imagem com a identidade do Outliers Club (card)
# False = posta a foto original do anúncio
USAR_CARD = True
