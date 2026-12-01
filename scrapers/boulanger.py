from .base import BaseScraper


class Boulanger(BaseScraper):
    name = "Boulanger"
    base_url = "https://www.boulanger.com"
    search_url = "https://www.boulanger.com/resultats?tr={q}"
    card_selector = "[data-test='product-item'], .product-list__item, article"
    title_selector = "h2, [class*='title']"
    price_selector = "[class*='price']"
