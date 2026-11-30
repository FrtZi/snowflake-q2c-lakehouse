"""Les numéros de TVA fictifs passent la validation d'Odoo (python-stdnum, la bibliothèque qu'il utilise) (DEF-005)."""

import random

import pytest
from stdnum.eu import vat

from simulator.plan.vat import vat_number

SAMPLES = 500


@pytest.mark.feature("SOURCE-02")
@pytest.mark.parametrize("country", ["lu", "be", "fr", "de"])
def test_every_generated_vat_number_is_valid(country):
    rng = random.Random(country)
    numbers = [vat_number(rng, country) for _ in range(SAMPLES)]
    assert all(number.startswith(country.upper()) and vat.is_valid(number) for number in numbers)
