from .base import BaseScraper


class Amazon(BaseScraper):
    name = "Amazon.fr"
    base_url = "https://www.amazon.fr"
    search_url = "https://www.amazon.fr/s?k={q}"
    card_selector = "div[data-component-type='s-search-result'][data-asin]:not([data-asin=''])"
    title_selector = "h2"
    price_selector = ".a-price .a-offscreen"
    link_selector = "h2 a, a.a-link-normal.s-no-outline"

    def clean_url(self, url: str) -> str:
        import re
        m = re.search(r"/dp/([A-Z0-9]{10})", url)
        return f"{self.base_url}/dp/{m.group(1)}" if m else url

    def card_in_stock(self, text: str) -> bool:
        # Amazon cards without a price are usually unavailable; the base class
        # already drops priced-less cards, so only check the hint words here.
        return super().card_in_stock(text)
