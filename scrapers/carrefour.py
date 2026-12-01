import re

from .base import BaseScraper


class Carrefour(BaseScraper):
    name = "Carrefour"
    base_url = "https://www.carrefour.fr"
    search_url = "https://www.carrefour.fr/s?q={q}"
    card_selector = "article.product-list-card-plp-grid, [data-testid='product-card'], article"
    title_selector = "h3, [class*='title']"
    price_selector = "[class*='price']"

    async def product_in_stock(self, page) -> bool:
        """Keyword check (base) plus: an active 'Ajouter au panier' button must exist.
        A price can still be shown on out-of-stock Carrefour pages, so the button is required."""
        if not await super().product_in_stock(page):
            return False
        btn = page.get_by_role("button", name=re.compile(r"ajouter au panier", re.I))
        try:
            return await btn.count() > 0 and await btn.first.is_enabled()
        except Exception:
            return False
