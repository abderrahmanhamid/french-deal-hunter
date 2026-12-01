from .base import BaseScraper


class Cdiscount(BaseScraper):
    name = "Cdiscount"
    base_url = "https://www.cdiscount.com"
    search_url = "https://www.cdiscount.com/search/10/{q}.html"
    card_selector = "[data-e2e='product-item'], li[data-sku], .prdtBlocInline"
    title_selector = "h2, [data-e2e='product-title'], .prdtTit"
    price_selector = "[data-e2e='product-price'], .price, [class*='price']"
