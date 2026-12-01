from .base import BaseScraper


class Micromania(BaseScraper):
    name = "Micromania"
    base_url = "https://www.micromania.fr"
    search_url = "https://www.micromania.fr/on/demandware.store/Sites-Micromania-Site/fr_FR/Search-Show?q={q}"
    card_selector = "[data-testid='product-tile'], .product-tile, article"
    title_selector = ".product-name, [class*='name'], h3"
    price_selector = "[class*='price']"
