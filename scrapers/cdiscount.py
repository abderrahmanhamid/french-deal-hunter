from .base import BaseScraper


class Cdiscount(BaseScraper):
    name = "Cdiscount"
    base_url = "https://www.cdiscount.com"
    search_url = "https://www.cdiscount.com/search/10/{q}.html"
    card_selector = "[data-e2e='offer-item']"
    title_selector = "[data-e2e='lplr-title'], h2, h3"
    price_selector = "[data-e2e='lplr-price']"

