"""Base scraper: declarative, so adding a store means filling in a few selectors."""
import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import quote_plus, urljoin

OUT_OF_STOCK_HINTS = (
    "indisponible", "rupture", "épuisé", "epuise", "momentanément", "momentanement",
    "plus disponible", "non disponible", "out of stock", "currently unavailable",
    "actuellement indisponible", "bientôt disponible", "bientot disponible",
    "précommande", "precommande", "alertez-moi", "prévenez-moi",
)


@dataclass
class Product:
    store: str
    title: str
    price: float
    url: str
    in_stock: bool


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in text if not unicodedata.combining(c)))


def title_matches(title: str, keywords: str) -> bool:
    """All keyword tokens must appear in the title (accent/case-insensitive)."""
    t = set(normalize(title).split())
    return all(tok in t for tok in normalize(keywords).split())


def parse_price(text: str) -> float | None:
    """Handles '1 099,99 €', '1099€99', '599.00€', '599 €'."""
    if not text:
        return None
    text = text.replace(" ", " ").replace("\xa0", " ")
    if re.fullmatch(r"[\d\s,.€]+", text.strip()):  # pure price element split over lines: "899\n,99\n€"
        text = re.sub(r"\s*\n\s*", "", text.strip())
    m = re.search(r"(\d[\d .]*)(?:,|€)(\d{2})\b", text)  # 1 099,99 / 1099€99 (spaces only, no newlines)
    if m:
        whole = re.sub(r"[\s.]", "", m.group(1))
        return float(f"{whole}.{m.group(2)}")
    m = re.search(r"(\d[\d\s]*(?:\.\d{1,2})?)\s*€", text)
    if m:
        return float(re.sub(r"\s", "", m.group(1)))
    return None


class BaseScraper:
    name = "Base"
    base_url = ""
    search_url = ""            # must contain {q}
    card_selector = ""         # one element per search result
    title_selector = ""
    price_selector = ""
    link_selector = "a"
    wait_selector = None       # optional: wait for this before parsing

    def build_url(self, query: str) -> str:
        return self.search_url.format(q=quote_plus(query))

    async def search(self, page, query: str, max_results: int = 40) -> list[Product]:
        await page.goto(self.build_url(query), wait_until="domcontentloaded", timeout=45000)
        await self.after_load(page)
        if self.is_blocked(await page.content()):
            raise BlockedError(f"{self.name}: anti-bot / captcha page detected")
        sel = self.wait_selector or self.card_selector
        try:
            await page.wait_for_selector(sel, timeout=12000)
        except Exception:
            return []  # no results (or layout changed)
        raw = await page.evaluate(
            """([card, title, price, link, limit]) => [...document.querySelectorAll(card)]
                .slice(0, limit).map(el => ({
                  title: (el.querySelector(title) || el).innerText || '',
                  price: (el.querySelector(price) || {}).innerText || '',
                  href: ((el.querySelector(link) || el.closest('a') || {}).href) || '',
                  text: el.innerText || ''
                }))""",
            [self.card_selector, self.title_selector, self.price_selector,
             self.link_selector, max_results])
        out, seen = [], set()
        for r in raw:
            price = parse_price(r["price"])
            if price is None:  # fallback: per line, so digits from other lines (e.g. "PS5") can't merge in
                price = next((p for p in map(parse_price, r["text"].splitlines()) if p), None)
            title = " ".join(r["title"].split())
            if not (title and price and r["href"]):
                continue
            url = self.clean_url(urljoin(self.base_url, r["href"]))
            if url in seen:
                continue
            seen.add(url)
            out.append(Product(self.name, title, price, url, self.card_in_stock(r["text"])))
        return out

    def clean_url(self, url: str) -> str:
        """Hook: strip tracking junk so dedupe and buy links are stable."""
        return url

    async def after_load(self, page):
        """Hook: dismiss cookie banners etc."""
        for label in ("Tout accepter", "Accepter", "Accepter et fermer", "J'accepte", "Continuer sans accepter"):
            try:
                btn = page.get_by_role("button", name=label)
                if await btn.count():
                    await btn.first.click(timeout=1500)
                    break
            except Exception:
                pass

    def card_in_stock(self, text: str) -> bool:
        low = text.lower()
        return not any(h in low for h in OUT_OF_STOCK_HINTS)

    @staticmethod
    def is_blocked(html: str) -> bool:
        low = html[:20000].lower()
        return any(s in low for s in (
            "captcha", "access denied", "datadome", "px-captcha", "are you a robot",
            "verify you are human", "toutes nos excuses", "darty - maintenance", "<title>just a moment","robot check", "enter the characters you see"))


class BlockedError(Exception):
    pass
