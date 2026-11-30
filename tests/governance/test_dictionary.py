"""L'ontologie et le dictionnaire des données opérationnelles : cohérents avec Odoo, sans donnée personnelle."""

import pytest

import build_dictionary
import dictionary_pages as pages

SELECTION = {
    "type": "selection",
    "relation": "",
    "values": [["sale", "Sales Order"], ["cancel", "Cancelled"]],
    "samples": [["sale", 268], ["cancel", 3]],
}


@pytest.mark.feature("GOV-02")
def test_the_dictionary_agrees_with_the_ontology_and_with_odoo_metadata():
    texts, problems = build_dictionary.build()
    assert problems == []
    assert set(texts) == {"ontology.md", "data-dictionary.md"}


@pytest.mark.feature("GOV-02")
def test_allowed_values_show_their_meaning_and_how_often_they_occur():
    assert pages.values(SELECTION, "none") == "`sale` Sales Order (268); `cancel` Cancelled (3)"


@pytest.mark.feature("GOV-02")
def test_no_value_is_ever_shown_for_personal_or_company_identifying_data():
    char = {"type": "char", "relation": "", "samples": ["Jonas Fischer"]}
    assert "Jonas" not in pages.values(char, "personal")
    assert pages.values(char, "business") == "not shown (business data)"


@pytest.mark.feature("GOV-01")
def test_every_concept_of_the_ontology_is_drawn_and_linked_to_its_models():
    ontology = build_dictionary.read("ontology.json")
    page = pages.ontology_page(ontology)
    for concept in ontology["concepts"]:
        assert concept["name"] in page
        assert all(f"`{model}`" in page for model in concept["models"])
