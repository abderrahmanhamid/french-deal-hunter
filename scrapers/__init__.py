"""Store registry. To add a store: create a BaseScraper subclass in this package
and add it to STORES below."""
from .amazon import Amazon
from .boulanger import Boulanger
from .carrefour import Carrefour
from .cdiscount import Cdiscount
from .fnac import Fnac
from .leboncoin import Leboncoin
from .micromania import Micromania

STORES = {s.name: s for s in (Carrefour(), Fnac(), Amazon(), Micromania(), Cdiscount(), Boulanger(), Leboncoin())}
