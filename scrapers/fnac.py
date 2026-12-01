from .base import BaseScraper


class Fnac(BaseScraper):
    name = "Fnac"
    base_url = "https://www.fnac.com"
    search_url = "https://www.fnac.com/SearchResult/ResultList.aspx?Search={q}"
    card_selector = "article.Article-itemGroup, li.Article-item"
    title_selector = ".Article-title, .Article-desc a"
    price_selector = ".userPrice, .f-priceBox-price"
    link_selector = ".Article-title a, a.Article-title, a"
