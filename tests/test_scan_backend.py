"""Validate AI Task fields and uncertain readings."""

import probatio as vol
import pytest


@pytest.mark.parametrize(
    "link",
    [
        "javascript:alert(1)",
        "file:///tmp/fiche.pdf",
        "//domaine.example/fiche",
        "https://user:pass@domaine.example/fiche",
        "https://127.0.0.1/fiche",
        "https://[invalide",
        "https://domaine.example/fiche\n.pdf",
        "https://domaine.example/" + "a" * 2048,
    ],
)
def test_invalid_source(link):
    from custom_components.wine_manager.cellar import WINE
    from custom_components.wine_manager.scan import validated_values

    with pytest.raises(vol.Invalid):
        WINE["source_url"](link)
    data = {"source_url": link, "grapes": "Syrah"}
    assert validated_values(data, data) == {"grapes": "Syrah"}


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
