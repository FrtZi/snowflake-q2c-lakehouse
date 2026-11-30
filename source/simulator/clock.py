"""L'horloge figée : chaque événement s'écrit dans Odoo à l'instant simulé, pas à l'heure réelle.

Odoo date ses enregistrements par deux horloges. Les valeurs calculées en Python (date de commande, date d'un
message, date du jour) suivent `datetime`, que freezegun fige. Les horodatages techniques (`create_date`,
`write_date`) suivent l'horloge de la transaction PostgreSQL, que chaque curseur lit par sa méthode `now()`.

On remplace cette méthode sur la classe des curseurs, pour tout le processus. Sur le seul curseur du simulateur
ne suffit pas : un commit interne vide son cache (le chargement du plan comptable en fait un, DEF-001), et Odoo
écrit aussi par des curseurs neufs après un commit (le rang client des partenaires, DEF-006).
"""

from datetime import datetime

from freezegun import freeze_time
from odoo.sql_db import BaseCursor


class FrozenClock:
    def __init__(self, start: datetime):
        self.freezer = freeze_time(start)
        self.frozen = None
        self.moment = start
        self.real_now = BaseCursor.now

    def __enter__(self) -> "FrozenClock":
        self.frozen = self.freezer.start()
        clock = self
        BaseCursor.now = lambda cursor: clock.moment  # tous les curseurs, y compris ceux ouverts après un commit
        return self

    def __exit__(self, *exc_info) -> None:
        BaseCursor.now = self.real_now
        self.freezer.stop()

    def at(self, moment: datetime) -> None:
        """Avance les deux horloges d'Odoo à `moment` (UTC, sans fuseau)."""
        self.frozen.move_to(moment)
        self.moment = moment
