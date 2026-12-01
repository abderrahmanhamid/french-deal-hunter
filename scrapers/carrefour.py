from .base import BaseScraper


class Carrefour(BaseScraper):
    name = "Carrefour"
    base_url = "https://www.carrefour.fr"
    search_url = "https://www.carrefour.fr/s?q={q}"
    card_selector = "article.product-list-card-plp-grid, [data-testid='product-card'], article"
    title_selector = "h3, [class*='title']"
    price_selector = "[class*='price']"
