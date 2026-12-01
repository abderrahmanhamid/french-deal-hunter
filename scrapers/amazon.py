from .base import BaseScraper


class Amazon(BaseScraper):
    name = "Amazon.fr"
    base_url = "https://www.amazon.fr"
    search_url = "https://www.amazon.fr/s?k={q}"
    card_selector = "div[data-component-type='s-search-result'][data-asin]:not([data-asin=''])"
    title_selector = "h2"
    price_selector = ".a-price .a-offscreen"
    link_selector = "h2 a, a.a-link-normal.s-no-outline"

    def card_in_stock(self, text: str) -> bool:
        # Amazon cards without a price are usually unavailable; the base class
        # already drops priced-less cards, so only check the hint words here.
        return super().card_in_stock(text)
