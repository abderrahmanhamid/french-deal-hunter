"""French Deal Hunter - FastAPI dashboard + background scraper."""
import os
import sys
from contextlib import asynccontextmanager

if sys.platform == "win32":  # Playwright needs subprocess support on Windows
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402
from fastapi.templating import Jinja2Templates  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

import database as db  # noqa: E402
import telegram_notifier as tg  # noqa: E402
from engine import engine  # noqa: E402
from scrapers import STORES  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE, "templates"))


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    engine.start()
    yield
    engine.stop()


app = FastAPI(title="French Deal Hunter", lifespan=lifespan)


class SettingsIn(BaseModel):
    bot_token: str = ""
    chat_id: str = ""


class MonitorIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    stores: list[str] = Field(min_length=1)
    min_price: float = Field(0, ge=0)
    max_price: float = Field(gt=0)
    interval_sec: int = Field(120, ge=30, le=3600)
    chat_id: str = ""


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"stores": list(STORES)})


@app.get("/api/settings")
def get_settings():
    return {"bot_token_masked": tg.mask_token(db.get_setting("bot_token")),
            "chat_id": db.get_setting("chat_id")}


@app.post("/api/settings")
def save_settings(s: SettingsIn):
    token = s.bot_token.strip()
    if token and "***" not in token:  # masked value => keep the stored token
        db.set_setting("bot_token", token)
    db.set_setting("chat_id", s.chat_id.strip())
    return get_settings()


@app.post("/api/telegram/test")
def test_telegram():
    try:
        tg.send_message("✅ French Deal Hunter: Telegram is configured correctly.")
    except Exception as e:
        raise HTTPException(400, str(e).replace(db.get_setting("bot_token") or "\0", "***"))
    return {"ok": True}


@app.get("/api/monitors")
def monitors():
    return db.list_monitors()


@app.post("/api/monitors")
def add_monitor(m: MonitorIn):
    bad = [s for s in m.stores if s not in STORES]
    if bad:
        raise HTTPException(400, f"Unknown stores: {bad}")
    if m.min_price >= m.max_price:
        raise HTTPException(400, "Min price must be lower than max price")
    mid = db.add_monitor(m.name.strip(), m.stores, m.min_price, m.max_price,
                         m.interval_sec, m.chat_id.strip())
    db.log(f"Monitor created: {m.name}", monitor_id=mid)
    return {"id": mid}


@app.post("/api/monitors/{mid}/{action}")
def monitor_action(mid: int, action: str):
    if action == "start":
        db.set_active(mid, True)
        engine.check_now(mid)
    elif action == "pause":
        db.set_active(mid, False)
    elif action == "check":
        engine.check_now(mid)
    else:
        raise HTTPException(404, "Unknown action")
    return {"ok": True}


@app.delete("/api/monitors/{mid}")
def delete_monitor(mid: int):
    db.delete_monitor(mid)
    return {"ok": True}


@app.get("/api/logs")
def logs():
    return db.recent_logs()


if __name__ == "__main__":
    import uvicorn
    # Bound to localhost by default: the dashboard has no login and stores your bot token.
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"),
                port=int(os.environ.get("PORT", "8000")), log_level="warning")
