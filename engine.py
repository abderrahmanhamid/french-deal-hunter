"""Background scraper engine: one asyncio loop in a daemon thread."""
import asyncio
import os
import random
import threading
import time
import uuid

import database as db
import telegram_notifier as tg
from scrapers import STORES
from scrapers.base import BlockedError, title_matches

SHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
Object.defineProperty(navigator, 'languages', {get: () => ['fr-FR', 'fr', 'en']});
Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
window.chrome = window.chrome || {runtime: {}};
"""


class Engine:
    def __init__(self):
        self._thread = None
        self._stop = threading.Event()
        self._next_run: dict[int, float] = {}
        self._force: set[int] = set()

    def start(self):
        self._thread = threading.Thread(target=lambda: asyncio.run(self._main()), daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def check_now(self, mid: int):
        self._force.add(mid)

    async def _main(self):
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            db.log("Playwright is not installed", "error")
            return
        os.makedirs(SHOT_DIR, exist_ok=True)
        db.log("Engine started")
        async with async_playwright() as pw:
            browser = None
            while not self._stop.is_set():
                try:
                    due = [m for m in db.active_monitors()
                           if m["id"] in self._force or self._next_run.get(m["id"], 0) <= time.time()]
                    if due and browser is None:
                        browser = await self._launch(pw)
                    for m in due:
                        self._force.discard(m["id"])
                        interval = max(30, m["interval_sec"])
                        self._next_run[m["id"]] = time.time() + interval * random.uniform(0.8, 1.25)
                        await self._check_monitor(browser, m)
                except Exception as e:
                    db.log(f"Engine error: {e}", "error")
                    if browser:
                        try:
                            await browser.close()
                        except Exception:
                            pass
                        browser = None
                await asyncio.sleep(2)
            if browser:
                await browser.close()

    async def _launch(self, pw):
        """Prefer an installed Google Chrome (far less likely to be blocked, e.g. by
        Amazon); fall back to Playwright's bundled Chromium."""
        args = ["--disable-blink-features=AutomationControlled"]
        if os.environ.get("USE_BUNDLED_CHROMIUM") != "1":
            try:
                b = await pw.chromium.launch(channel="chrome", headless=True, args=args)
                db.log("Browser: system Google Chrome (headless)")
                return b
            except Exception:
                pass
        db.log("Browser: bundled Chromium (headless)")
        return await pw.chromium.launch(headless=True, args=args)

    async def _new_context(self, browser):
        ctx = await browser.new_context(
            locale="fr-FR", timezone_id="Europe/Paris", user_agent=UA,
            viewport={"width": 1366, "height": 900},
            extra_http_headers={"Accept-Language": "fr-FR,fr;q=0.9,en;q=0.5"})
        await ctx.add_init_script(STEALTH_JS)
        return ctx

    async def _check_monitor(self, browser, m):
        mid = m["id"]
        db.log(f"Checking '{m['name']}' on {', '.join(m['stores'])}", monitor_id=mid)
        ctx = await self._new_context(browser)
        try:
            for store_name in m["stores"]:
                scraper = STORES.get(store_name)
                if not scraper:
                    continue
                page = await ctx.new_page()
                try:
                    products = await scraper.search(page, m["name"])
                    hits = [p for p in products
                            if title_matches(p.title, m["name"])
                            and m["min_price"] < p.price < m["max_price"]
                            and p.in_stock]
                    db.log(f"{store_name}: {len(products)} results, {len(hits)} matching", monitor_id=mid)
                    for p in hits:
                        if db.already_alerted(mid, p.url, p.price):
                            continue
                        await self._alert(ctx, m, p, page, scraper)
                except BlockedError as e:
                    db.log(f"{e}", "warn", mid)
                except Exception as e:
                    db.log(f"{store_name}: {type(e).__name__}: {str(e)[:150]}", "warn", mid)
                finally:
                    await page.close()
                await asyncio.sleep(random.uniform(1, 3))
        finally:
            await ctx.close()
            db.touch_checked(mid)

    async def _alert(self, ctx, m, p, listing_page, scraper):
        path = os.path.join(SHOT_DIR, f"{uuid.uuid4().hex}.png")
        try:
            prod = await ctx.new_page()
            try:
                await prod.goto(p.url, wait_until="domcontentloaded", timeout=40000)
                await prod.wait_for_timeout(1500)
                await scraper.after_load(prod)  # dismiss cookie banner before judging/capturing
                if not await scraper.product_in_stock(prod):
                    db.log(f"{p.store}: product page shows out of stock, alert skipped: {p.title[:60]}",
                           "warn", m["id"])
                    return
                await prod.screenshot(path=path)
            finally:
                await prod.close()
        except Exception:
            try:
                await listing_page.screenshot(path=path)
            except Exception:
                path = None
        try:
            await asyncio.to_thread(tg.send_alert, p.store, p.title, p.price, p.url, path,
                                    m["chat_id"] or None)
            db.record_alert(m["id"], p.url, p.price)  # only after successful send
            db.log(f"ALERT sent: {p.store} {p.price:.2f}€ {p.title[:60]}", "success", m["id"])
        except Exception as e:
            db.log(f"Telegram send failed: {e}", "error", m["id"])
        finally:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass


engine = Engine()
