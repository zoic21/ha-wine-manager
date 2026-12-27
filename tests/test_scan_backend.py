"""Validate AI Task fields and clean up temporary labels."""

import asyncio
from threading import Event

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


@pytest.mark.asyncio
async def test_cancel_during_crop(wine_server, tmp_path, monkeypatch):
    from custom_components.wine_manager import scan

    hass, _, _ = wine_server
    writing = asyncio.Event()
    release = Event()

    def delayed_save(path, payload):
        hass.loop.call_soon_threadsafe(writing.set)
        release.wait(timeout=5)
        path.write_bytes(payload)

    async def read():
        async with scan.label_attachment(hass, tmp_path, b"photo"):
            pytest.fail("A cancelled request must never reach AI Task")

    monkeypatch.setattr(scan, "save_crop", delayed_save)
    request = asyncio.create_task(read())
    await asyncio.wait_for(writing.wait(), timeout=5)
    request.cancel()
    await asyncio.sleep(0)
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await request
    await hass.async_block_till_done()
    assert not list(tmp_path.glob(".wine-manager-*.jpg"))
