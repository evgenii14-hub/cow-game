# game_bot.py — Бот для игры "Корова на дороге"
# pip install requests

import time
import requests

# ===== ТВОЙ КОНФИГ =====
API_BASE = "https://api.staticgram.top"
# ВСТАВЬ СЮДА ТОКЕН НОВОГО БОТА
TOKEN = "1780248351:K0K4IMMQxntS_IefJ3bqdMHDoASa7WKsoxl" 
API = f"{API_BASE}/bot{TOKEN}"

# ССЫЛКА ОТ CLOUDFLARED (вставь свою!)
GAME_URL = "https://dinner-martial-cheap-plasma.trycloudflare.com"


# ===== BOT API =====
def api_call(method, **params):
    try:
        r = requests.post(f"{API}/{method}", json=params, timeout=15)
        data = r.json()
        if not data.get("ok"):
            raise Exception(f"{method} failed: {data}")
        return data["result"]
    except Exception as e:
        print(f"API ERROR: {e}")
        return None

def send_message(chat_id, text, reply_markup=None):
    p = {"chat_id": chat_id, "text": text}
    if reply_markup:
        p["reply_markup"] = reply_markup
    return api_call("sendMessage", **p)


# ===== ОБРАБОТКА =====
def handle_update(upd):
    msg = upd.get("message")
    if not msg:
        return

    text = msg.get("text", "")
    chat_id = msg["chat"]["id"]

    if text.startswith("/start") or text.startswith("/play"):
        keyboard = {
            "inline_keyboard": [[
                {"text": "🐄 Играть", "web_app": {"url": GAME_URL}}
            ]]
        }
        send_message(
            chat_id,
            "🐄 **Добро пожаловать в игру!**\n\n"
            "Нажми кнопку ниже, чтобы открыть Mini App и проверить свою удачу.",
            reply_markup=keyboard
        )


# ===== POLLING =====
def main():
    offset = 0
    print("Game bot started")
    while True:
        try:
            updates = api_call("getUpdates", offset=offset, timeout=10)
            if updates:
                for upd in updates:
                    offset = upd["update_id"] + 1
                    try:
                        handle_update(upd)
                    except Exception as e:
                        print("handler error:", e)
        except Exception as e:
            print("poll error:", e)
            time.sleep(3)

if __name__ == "__main__":
    main()
