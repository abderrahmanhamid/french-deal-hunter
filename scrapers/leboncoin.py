from .base import BaseScraper


class Leboncoin(BaseScraper):
    """Classifieds: every listing is a single second-hand item, so 'in stock'
    just means the ad is still online. Leboncoin uses aggressive anti-bot
    protection, so expect frequent block messages in the logs."""
    name = "Leboncoin"
    base_url = "https://www.leboncoin.fr"
    search_url = "https://www.leboncoin.fr/recherche?text={q}&sort=time&order=desc"
    card_selector = "[data-test-id='ad'], article[data-qa-id='aditem_container']"
    title_selector = "[data-qa-id='aditem_title'], h2, p"
    price_selector = "[data-test-id='price'], [data-qa-id='aditem_price']"
    link_selector = "a"
