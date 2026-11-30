"""Numéros de TVA fictifs mais bien formés : Odoo vérifie la clé de contrôle de chaque pays (module base_vat)."""

import random

LU_MODULUS, BE_MODULUS, FR_MODULUS = 89, 97, 97
LUHN_DIGITS = 8  # le SIREN français : 8 chiffres et une clé de Luhn


def luhn_digit(payload: str) -> int:
    total = 0
    for position, char in enumerate(reversed(payload)):
        digit = int(char) * (2 if position % 2 == 0 else 1)
        total += digit - 9 if digit > 9 else digit
    return (10 - total % 10) % 10


def german_digit(digits: str) -> int:
    """Clé ISO 7064 MOD 11,10 du numéro de TVA allemand."""
    product = 10
    for char in digits:
        total = (int(char) + product) % 10 or 10
        product = (2 * total) % 11
    return (11 - product) % 10


def vat_number(rng: random.Random, country: str) -> str:
    if country == "lu":
        base = rng.randint(100_000, 999_999)
        return f"LU{base:06d}{base % LU_MODULUS:02d}"
    if country == "be":
        base = rng.randint(1_000_000, 9_999_999)
        return f"BE0{base:07d}{BE_MODULUS - base % BE_MODULUS:02d}"
    if country == "fr":
        payload = f"{rng.randint(10_000_000, 99_999_999):0{LUHN_DIGITS}d}"
        siren = int(payload + str(luhn_digit(payload)))
        return f"FR{(12 + 3 * (siren % FR_MODULUS)) % FR_MODULUS:02d}{siren:09d}"
    digits = f"{rng.randint(10_000_000, 99_999_999)}"
    return f"DE{digits}{german_digit(digits)}"
