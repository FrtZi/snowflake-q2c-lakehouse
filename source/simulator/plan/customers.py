"""Les clients d'Altaira Telecom : fictifs, générés de façon reproductible à partir de la graine."""

import random
import unicodedata

from simulator.parameters import Parameters
from simulator.plan.model import Customer
from simulator.plan.vat import vat_number

PUBLIC_SECTOR = "Public sector"


def weighted(rng: random.Random, options: list[dict]) -> dict:
    return rng.choices(options, weights=[option["weight"] for option in options])[0]


def slug(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(c for c in ascii_text.lower() if c.isalnum())


def company_name(rng: random.Random, names: dict, country: str, segment: str, city: str) -> str:
    if segment == PUBLIC_SECTOR:
        return f"{names['public_prefix'][country]} {city}"
    prefix, sector = rng.choice(names["company_prefixes"]), rng.choice(names["company_sectors"])
    return f"{prefix} {sector} {names['legal_suffix'][country]}"


def customer(params: Parameters, number: int) -> Customer:
    simulation, names = params.simulation, params.names
    rng = random.Random(f"{simulation['seed']}:customer:{number}")
    country, segment = weighted(rng, simulation["countries"]), weighted(rng, simulation["segments"])
    city, zip_prefix = rng.choice(names["cities"][country["code"]])
    name = company_name(rng, names, country["code"], segment["code"], city)
    first, last = rng.choice(names["first_names"]), rng.choice(names["last_names"])
    return Customer(
        key=f"C{number:04d}",
        name=name,
        country=country["code"],
        segment=segment["code"],
        team=country["team"],
        behaviour=weighted(rng, simulation["payment_behaviours"])["code"],
        size=rng.randint(*segment["size"]),
        street=f"{rng.randint(1, 180)} {rng.choice(names['streets'])}",
        city=city,
        zip_code=f"{zip_prefix}{rng.randint(100, 999)}",  # préfixe + 3 chiffres : le format de chaque pays
        vat=vat_number(rng, country["code"]),
        contact_name=f"{first} {last}",
        contact_email=f"{slug(first)}.{slug(last)}@{slug(name)[:20]}.example",
    )


def customers(params: Parameters) -> list[Customer]:
    return [customer(params, number) for number in range(1, params.simulation["customers"] + 1)]
