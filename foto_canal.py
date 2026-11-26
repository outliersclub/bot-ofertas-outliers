"""
Troca a foto de perfil do canal do Telegram.

Uso:
    python foto_canal.py teste                 -> só confere a permissão do bot
    python foto_canal.py [arquivo.png]         -> troca a foto (padrão: logo/outliers_perfil.png)
"""
import os
import sys

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PASTA)
import config  # noqa: E402

T = config.TOKEN.strip()
BASE = f"https://api.telegram.org/bot{T}"


def api(metodo, files=None, **dados):
    try:
        return requests.post(f"{BASE}/{metodo}", data=dados, files=files, timeout=60).json()
    except Exception as e:
        return {"ok": False, "description": str(e).replace(T, "***")}


def main():
    me = api("getMe")
    membro = api("getChatMember", chat_id=config.CANAL, user_id=me["result"]["id"]).get("result", {})
    pode = membro.get("status") == "creator" or membro.get("can_change_info")
    print(f"Bot pode alterar informações do canal: {bool(pode)}")
    if sys.argv[1:2] == ["teste"]:
        return
    if not pode:
        sys.exit("❌ Falta a permissão 'Alterar informações do canal' para o bot.")
    arq = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PASTA, "logo", "outliers_perfil.png")
    with open(arq, "rb") as f:
        r = api("setChatPhoto", files={"photo": f}, chat_id=config.CANAL)
    print("✅ Foto do canal atualizada" if r.get("ok") else f"❌ Telegram recusou: {r.get('description')}")


if __name__ == "__main__":
    main()
