"""Telegram helpers. Credentials always come from the DB/.env, never from code."""
import html

import httpx

import database as db

API = "https://api.telegram.org/bot{token}/{method}"


def mask_token(token: str) -> str:
    if not token:
        return ""
    head, _, rest = token.partition(":")
    return f"{head}:{rest[:2]}***..." if rest else token[:4] + "***..."


def _creds(chat_id: str | None = None):
    token = db.get_setting("bot_token")
    chat = chat_id or db.get_setting("chat_id")
    if not token or not chat:
        raise RuntimeError("Telegram Bot Token / Chat ID not configured")
    return token, chat


def _check(resp: httpx.Response):
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram error: {data.get('description', resp.text)}")


def send_message(text: str, chat_id: str | None = None):
    token, chat = _creds(chat_id)
    r = httpx.post(API.format(token=token, method="sendMessage"),
                   data={"chat_id": chat, "text": text, "parse_mode": "HTML"}, timeout=30)
    _check(r)


def build_caption(store: str, title: str, price: float, url: str) -> str:
    return (f"🏬 <b>{html.escape(store)}</b>\n"
            f"📦 {html.escape(title[:200])}\n"
            f"💶 <b>{price:.2f} €</b>\n"
            f"🔗 <a href=\"{html.escape(url, quote=True)}\">Acheter / Direct Buy Link</a>")


def send_photo(photo_path: str, caption: str, chat_id: str | None = None):
    token, chat = _creds(chat_id)
    with open(photo_path, "rb") as f:
        r = httpx.post(API.format(token=token, method="sendPhoto"),
                       data={"chat_id": chat, "caption": caption, "parse_mode": "HTML"},
                       files={"photo": f}, timeout=60)
    _check(r)


def send_alert(store, title, price, url, screenshot_path=None, chat_id=None):
    caption = build_caption(store, title, price, url)
    if screenshot_path:
        try:
            return send_photo(screenshot_path, caption, chat_id)
        except Exception as e:  # fall back to text so the alert is never lost
            db.log(f"sendPhoto failed ({e}); sending text instead", "warn")
    send_message(caption, chat_id)
