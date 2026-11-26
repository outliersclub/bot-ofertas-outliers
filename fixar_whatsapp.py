"""
Envia e fixa no canal a mensagem com chamada para o canal do WhatsApp.

Uso:
    python fixar_whatsapp.py teste   -> só mostra o texto e confere permissões
    python fixar_whatsapp.py         -> envia e fixa
"""
import json
import os
import sys

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

LINK_WHATSAPP = "https://whatsapp.com/channel/0029VbEOdkaAYlUJxUg5dB2g"

TEXTO = (
    "📲 <b>O Outliers Club também tá no WhatsApp!</b>\n"
    "\n"
    "Segue a gente por lá também pra não perder nenhum achadinho. "
    "Relógio, perfume, sapato, roupa boa com preço bom, direto no seu celular.\n"
    "\n"
    f"👉 <a href=\"{LINK_WHATSAPP}\">Entrar no canal do WhatsApp</a>\n"
    "\n"
    "É de graça e leva 2 segundos 🖤"
)

BOTAO = {"inline_keyboard": [[{"text": "💬 Entrar no canal do WhatsApp", "url": LINK_WHATSAPP}]]}

T = config.TOKEN.strip()
BASE = f"https://api.telegram.org/bot{T}"


def api(metodo, **dados):
    try:
        return requests.post(f"{BASE}/{metodo}", data=dados, timeout=30).json()
    except Exception as e:
        return {"ok": False, "description": str(e).replace(T, "***")}


def main():
    me = api("getMe")
    membro = api("getChatMember", chat_id=config.CANAL, user_id=me["result"]["id"]).get("result", {})
    pode_fixar = membro.get("can_edit_messages") or membro.get("can_pin_messages")
    print("Texto:\n" + "-" * 40 + "\n" + TEXTO + "\n" + "-" * 40)
    print(f"Bot pode fixar: {bool(pode_fixar)}")

    if sys.argv[1:2] == ["teste"]:
        return

    r = api("sendMessage", chat_id=config.CANAL, text=TEXTO, parse_mode="HTML",
            disable_web_page_preview="true", reply_markup=json.dumps(BOTAO))
    if not r.get("ok"):
        sys.exit(f"❌ Envio recusado: {r.get('description')}")
    msg_id = r["result"]["message_id"]
    print(f"✅ Mensagem enviada (id {msg_id})")

    p = api("pinChatMessage", chat_id=config.CANAL, message_id=msg_id, disable_notification="true")
    if p.get("ok"):
        print("📌 Mensagem fixada no canal")
    else:
        print(f"❌ Não consegui fixar: {p.get('description')}")


if __name__ == "__main__":
    main()
