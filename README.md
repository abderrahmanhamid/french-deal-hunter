# ðŸ‡«ðŸ‡· French Deal Hunter

Monitor French online stores for a product, and get a **Telegram alert with a screenshot** the moment a matching, in-stock item shows up inside your price range. Everything is configured from a local web dashboard â€” no secrets in code.

Stores: Carrefour, Fnac, Amazon.fr, Micromania, Cdiscount, Boulanger, Leboncoin (easy to add more).

## Quick start

Requires Python 3.10+.

**Windows:** double-click `start.bat`
**Linux / WSL / macOS:** `chmod +x start.sh && ./start.sh`

The script creates a virtualenv, installs dependencies, downloads Chromium, and starts the app at <http://localhost:8000>.

Manual install:

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
python app.py
```

## Configure (all in the dashboard)

1. **Telegram Settings** â€“ paste your Bot Token and Chat ID, click **Save**, then **Test Telegram**.
   - Bot Token: talk to [@BotFather](https://t.me/BotFather), send `/newbot`.
   - Personal Chat ID: message your bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and read `chat.id` (or use @userinfobot).
   - Group Chat ID: add the bot to the group, send a message, read `chat.id` (starts with `-100`).
   - The token is stored in the local SQLite DB and shown masked afterwards.
2. **Add New Monitor** â€“ product keywords, stores, min/max price (â‚¬), check interval (random jitter is added), and an optional per-monitor Chat ID.
3. Use **Pause / Start / Delete** on the monitor list; watch the **Live Logs**.

Optional: copy `.env.example` to `.env` to provide fallback `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` (values saved in the dashboard win).

## How it works

Headless Chromium (`fr-FR`, realistic user agent, basic stealth patches) searches each selected store. A result alerts only if **all keywords are in the title**, the **price is strictly between min and max**, and the card shows **no out-of-stock wording**. Alerts are deduplicated per monitor by URL + price in SQLite. Product page screenshot + caption (store, title, price, buy link) are sent through `sendPhoto`.

## Adding a store

Create `scrapers/mystore.py` with a `BaseScraper` subclass (search URL with `{q}`, CSS selectors for card/title/price/link) and register it in `scrapers/__init__.py`.

## Store status (tested 2026-12)

| Store | Status |
|---|---|
| Carrefour, Cdiscount, Micromania | Working in headless mode |
| Boulanger | Working; correctly detects "Retrait/Livraison indisponible" as out of stock |
| Amazon.fr | Works **only with an installed Google Chrome** (the app uses it automatically; bundled Chromium gets a block page) |
| Fnac, Leboncoin | **Blocked** by anti-bot protection (DataDome-style). The log shows a warning; they need a residential proxy or similar to work |

Set `USE_BUNDLED_CHROMIUM=1` to force Playwright's Chromium instead of system Chrome.

## Honest limitations

- Store sites change their HTML, so CSS selectors may need occasional updates.
- Keyword matching is token-based: keyword-stuffed listings (e.g. accessories whose title lists "PS5 Pro") can match. Use a sensible min price to filter them.
- Stock detection is heuristic (out-of-stock keywords on the listing card).
- Respect each site's terms of service; keep intervals reasonable.

## Security

- The dashboard has **no login** and binds to `127.0.0.1` by default. Don't expose it to the internet.
- `.env`, `*.db`, and `screenshots/` are git-ignored.

## License

MIT

