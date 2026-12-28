"""Validate AI Task fields and uncertain readings."""

import pytest


def test_retired_field_is_ignored():
    from custom_components.wine_manager.scan import COMPLETABLE, validated_values

    assert "source_url" not in COMPLETABLE
    assert validated_values(
        {"source_url": "https://domaine.example/vin", "grapes": "Syrah"}, COMPLETABLE
    ) == {"grapes": "Syrah"}


def test_ambiguous_numbers_and_uncertainty():
    from custom_components.wine_manager.scan import parse_reading

    reading = parse_reading({"wine": "Sancerre", "vintage": "2_023", "format": "7_5"})
    assert reading["fields"] == {"wine": "Sancerre"}
    reading = parse_reading(
        {
            "vintage": 2023.0,
            "format": "37,5",
            "start": 2025.9,
            "uncertain": ["millésime"],
        }
    )
    assert reading["fields"] == {"vintage": 2023, "format": 37.5}
    assert reading["uncertain"] == ["vintage", "format"]
    assert not reading["suggestions"]


@pytest.mark.parametrize("vintage", [None, "2023"])
def test_scan_rejects_impossible_drinking_window(vintage):
    from custom_components.wine_manager.scan import parse_reading

    reading = parse_reading(
        {
            "producer": "Domaine",
            "vintage": vintage,
            "start": 2010,
            "end": 2014,
            "service": "16 °C",
        }
    )
    assert reading["suggestions"] == {"service": "16 °C"}


def test_scan_accepts_a_window_starting_with_the_vintage():
    from custom_components.wine_manager.scan import parse_reading

    result = parse_reading(
        {"producer": "Domaine", "vintage": "2023", "start": 2023, "end": 2028}
    )
    assert result["suggestions"] == {"start": 2023, "end": 2028}


def test_mixed_uncertainty():
    from custom_components.wine_manager.scan import parse_reading

    fields = {"wine": "Sancerre", "vintage": 2021, "format": "75"}
    for uncertain in ([], ["wine"], ["wine", "millésime"]):
        result = parse_reading(dict(fields, uncertain=uncertain, start=2024))
        expected = list(fields) if "millésime" in uncertain else uncertain
        assert result["uncertain"] == expected
