"""J5 against Home Assistant, simulating only the agent's answer."""

import asyncio
import json
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from homeassistant.components import conversation
from homeassistant.components.conversation.const import DATA_COMPONENT
from homeassistant.core import Context
from homeassistant.setup import async_setup_component
from playwright.async_api import expect
from test_cellar import WINE, change
from test_panel import check_width, open_panel
from test_reports import sample

QUESTION = "Quel rouge à moins de 20 € pour de l’agneau rôti ?"


class WineAgent(conversation.ConversationEntity):
    _attr_name = "Conseil vins"
    supported_languages = "*"

    def __init__(self):
        self.calls = []
        self.ready = asyncio.Event()
        self.ready.set()
        self.reply = '[{"id":1,"accord":"Le poivre de la syrah accompagne l’agneau."},{"id":2,"accord":"Un rouge plus léger."}]'

    async def _async_handle_message(self, user_input, chat_log):
        self.calls.append(user_input)
        await self.ready.wait()
        if isinstance(self.reply, Exception):
            raise self.reply
        await chat_log.async_provide_llm_data(
            user_input.as_llm_context("wine_manager"),
            user_extra_system_prompt=user_input.extra_system_prompt,
        )
        assert user_input.extra_system_prompt in chat_log.content[0].content
        assert chat_log.content[-1].content == user_input.text
        assert not chat_log.llm_api
        chat_log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(agent_id=self.entity_id, content=self.reply)
        )
        return conversation.async_get_result_from_chat_log(user_input, chat_log)


@pytest_asyncio.fixture
async def agent(wine_server):
    hass, entry, _ = wine_server
    assert await async_setup_component(hass, "conversation", {})
    entity = WineAgent()
    await hass.data[DATA_COMPONENT].async_add_entities([entity])
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"sommelier_agent": entity.entity_id}
    )
    await hass.async_block_till_done()
    assert entry.options["sommelier_agent"] == entity.entity_id
    return entity


@pytest.mark.asyncio
async def test_recommendations(wine_server, agent):
    from custom_components.wine_manager.sommelier import SommelierError, ask

    hass, entry, _ = wine_server
    user = await hass.auth.async_create_user("Owner", group_ids=["system-admin"])
    cellar = entry.runtime_data
    await sample(cellar)
    first_id = next(
        k for k, w in cellar.data["wines"].items() if w["wine"] == WINE["wine"]
    )
    profile = {"power": 79, "sweetness": 0, "aromas": "Cassis et mûre"}
    cellar.remember_profile("owner", profile)
    await change(
        cellar,
        "edit",
        id=first_id,
        wine={
            **WINE,
            **profile,
            "country": "FR",
            "classification": "Cru",
            "purchase_date": "2025-11-09",
            "remark": "Cadeau de Camille",
        },
    )
    await change(
        cellar,
        "create",
        wine=dict(WINE, price=20, vintage=2015),
        quantity=1,
        rack=next(iter(cellar.data["racks"])),
    )
    no_price = {**WINE, "vintage": 2016}
    del no_price["price"]
    await change(
        cellar,
        "create",
        wine=no_price,
        quantity=1,
        rack=list(cellar.data["racks"])[3],
    )
    openings = [
        i
        for i, move in enumerate(cellar.data["history"])
        if move["action"] == "drink" and move["wine"] == first_id
    ]
    for index, stars in zip(openings[:2], (5, 4.5), strict=True):
        await change(
            cellar,
            "taste",
            movement=index,
            id=first_id,
            tasting={"rating": stars, "notes": "Avis privé à l’ouverture"},
        )
    data = cellar.data

    async def send(*questions, previous=None):
        return await ask(
            cellar, user, Context(user_id=user.id), list(questions), previous or []
        )

    choices = await send(QUESTION)
    first, second = [choice["id"] for choice in choices]
    assert [data["wines"][key]["wine"] for key in (first, second)] == [
        "Les Terrasses",
        "Gamay",
    ]
    request = agent.calls[-1]
    assert request.context.user_id == user.id
    assert request.extra_system_prompt and "sommelier" in request.extra_system_prompt
    assert "aucune recherche web" in request.extra_system_prompt
    selection = json.loads(request.text)["vins"]
    assert len(selection) == 2
    assert profile.items() <= selection[0].items()
    assert selection[0]["country"] == "FR" and selection[0]["classification"] == "Cru"
    assert selection[0]["rating"] == 4.75
    for private in (
        first,
        "Clayette",
        WINE["notes"],
        user.id,
        "2025-11-09",
        "Cadeau de Camille",
        "Avis privé à l’ouverture",
        "legacy_rating",
    ):
        assert private not in request.text

    agent.reply = '```json\n[{"id":0},{"id":true},{"id":1,"accord":"Léger."},{"id":1,"accord":"Encore."},{"id":7,"accord":"Inconnu."}]\n```'
    assert await send(QUESTION, "15,50 € max", previous=[first, second]) == [
        {"id": second, "reason": "Léger."}
    ]
    assert json.loads(agent.calls[-1].text)["derniers_choix"] == [1]
    assert not await send(QUESTION, "Moins de 14 €")
    assert len(agent.calls) == 2
    assert cellar.data is data

    agent.reply = "[]"
    assert not await send("Un blanc pour un poisson ?")
    agent.reply = "Réponse libre"
    with pytest.raises(SommelierError, match="illisible"):
        await send(QUESTION)
    agent.reply = TimeoutError("sensitive provider message")
    with pytest.raises(SommelierError, match="indisponible"):
        await send(QUESTION)
    agent._attr_supported_features = conversation.ConversationEntityFeature.CONTROL
    with pytest.raises(SommelierError, match="sans contrôle"):
        await send(QUESTION)
    assert len(agent.calls) == 5
    assert cellar.data is data


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "light"), (1440, "dark")], indirect=True)
async def test_sommelier(wine_server, agent, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await sample(cellar)
    data = cellar.data
    first = next(iter(data["wines"]))
    now = datetime(2026, 12, 26, tzinfo=UTC)
    entry.runtime_data.publish(now)
    await page.clock.set_fixed_time(now)
    admin = page.viewport_size["width"] < 600
    panel = await open_panel(
        page, hass, url, group="system-admin" if admin else "system-users"
    )

    def button(name):
        return panel.get_by_role("button", name=name, exact=True)

    await panel.get_by_role("link", name="Sommelier").click()
    pairing = panel.locator(".pairing")
    await expect(pairing).to_contain_text("Les Terrasses")
    await expect(pairing).to_contain_text("16–18 °C")
    await expect(pairing).to_contain_text("6 en cave")
    await expect(pairing).to_contain_text("4,5")
    await button("Voir la fiche").click()
    await expect(panel.locator("ha-card.drawer")).to_contain_text("Les Terrasses")
    await page.keyboard.press("Escape")
    await button("Localiser sur Clayette 2, Clayette 4").click()
    await expect(panel.locator(".current")).to_have_count(4)
    await expect(panel.locator(".other")).to_have_count(2)
    await page.go_back()
    if admin:
        await button("Ouvrir").click()
        await expect(
            panel.locator(".wine-dialog").get_by_role("button", name="Ouvrir")
        ).to_be_visible()
        await page.keyboard.press("Escape")
    else:
        await expect(button("Ouvrir")).to_have_count(0)
    for meal, name in (
        ("Viande blanche", "Sancerre"),
        ("Viande rouge", "Les Terrasses"),
        ("Fruits de mer", "Sancerre"),
        ("Végétarien", "L’Estivale"),
        ("Apéro", "L’Estivale"),
        ("Fromage", "Sancerre"),
        ("Poisson", "Sancerre"),
    ):
        await button(meal).click()
        await expect(pairing).to_contain_text(name)
    await button("Dessert").click()
    await expect(pairing).to_contain_text("Aucun accord pour ce choix")
    await check_width(panel)
    assert not agent.calls
    question = panel.get_by_role("textbox", name="Question au sommelier")
    await question.fill(QUESTION)
    await question.press("Enter")
    picks = panel.locator(".turn .pick")
    await expect(picks).to_have_count(2)
    await expect(picks.first).to_contain_text("18 €")
    await expect(picks.last).to_contain_text("14 €")
    await picks.first.click()
    await expect(panel.locator("ha-card.drawer")).to_contain_text("Les Terrasses")
    await page.keyboard.press("Escape")
    await check_width(panel)
    await button("Moins de 20 €").click()
    await expect(picks).to_have_count(4)
    assert json.loads(agent.calls[-1].text)["questions"] == [QUESTION, "Moins de 20 €"]
    assert cellar.data is data
    await page.go_back()
    await button("Discussions récentes").click()
    await panel.locator(".wine-dialog").get_by_role("button", name=QUESTION).click()
    await expect(panel.locator(".wine-dialog")).to_have_count(0)
    await expect(picks).to_have_count(4)
    assert len(agent.calls) == 2

    for rack, count in data["wines"][first]["stock"].items():
        await change(cellar, "drink", id=first, rack=rack, quantity=count)
    await expect(picks).to_have_count(2)
    await question.fill(QUESTION)
    await button("Envoyer").click()
    await expect(picks).to_have_count(3)
    await expect(picks.last).to_contain_text("Gamay 2023")
    assert "Les Terrasses" not in agent.calls[-1].text
    await button("Accords du jour").click()
    await expect(pairing).to_be_visible()
    await check_width(panel)


@pytest.mark.asyncio
async def test_stale_reply(wine_server, agent, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("link", name="Sommelier").click()
    agent.ready.clear()
    await panel.get_by_role("textbox").fill(QUESTION)
    await panel.get_by_role("button", name="Envoyer").click()
    await expect(panel.get_by_text("Je regarde les vins en cave…")).to_be_visible()
    await expect(panel.get_by_role("button", name="Envoyer")).to_be_disabled()
    async with asyncio.timeout(5):
        while not agent.calls:
            await asyncio.sleep(0.01)
    await change(
        cellar,
        "drink",
        id=next(iter(cellar.data["wines"])),
        rack=next(iter(cellar.data["racks"])),
        quantity=1,
    )
    agent.ready.set()
    await expect(panel.locator(".turn")).to_contain_text("La cave a changé")
    await panel.get_by_role("textbox").fill(QUESTION)
    await panel.get_by_role("button", name="Envoyer").click()
    await expect(panel.locator(".turn").last).to_contain_text("Aucun vin en cave")
    assert len(agent.calls) == 1


@pytest.mark.asyncio
async def test_choose_sommelier(wine_server, agent, page):
    hass, entry, url = wine_server
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"label_task": "ai_task.labels"}
    )
    await hass.async_block_till_done()
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("link", name="Sommelier").click()
    await expect(panel.get_by_role("textbox")).to_be_disabled()
    await panel.get_by_role("button", name="Configurer le sommelier").click()
    dialog = panel.locator(".wine-dialog")
    await dialog.get_by_role("button", name="Agent du sommelier").click()
    await page.get_by_role("option", name="Conseil vins").click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await hass.async_block_till_done()
    assert entry.options["label_task"] == "ai_task.labels"
    assert entry.options["sommelier_agent"] == agent.entity_id
    await expect(
        panel.get_by_role("textbox", name="Question au sommelier")
    ).to_be_enabled()
    assert not agent.calls
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    await panel.get_by_role("button", name="Ouvrir", exact=True).click()
    await expect(panel.locator(".pairing")).to_contain_text("Votre cave est vide")
    assert cellar.data["history"][-1]["action"] == "drink"
    assert not agent.calls


def test_shortlist():
    from custom_components.wine_manager.sommelier import shortlist

    wines = {str(i): dict(WINE, price=i, stock={"rack": 1}) for i in range(50)}
    wines["blanc"] = dict(WINE, color="Blanc", stock={"rack": 1})
    keys, _ = shortlist(
        wines, ["Un vin pour une viande rouge", "Pas de rouge"], [], 2026
    )
    assert keys == ["blanc"]
    keys, _ = shortlist(wines, ["Un rouge", "Jusqu’à 5 €"], [], 2026)
    assert keys == ["0", "1", "2", "3", "4", "5"]
    for question in ("Pas plus de 1 €", "<= 1 €", "Moins de 2 €"):
        keys, _ = shortlist(wines, [question], [], 2026)
        assert keys == ["0", "1"]
    keys, _ = shortlist(wines, ["Tout budget"], [], 2026)
    assert len(keys) == 24
    keys, _ = shortlist(wines, ["Canard à l’orange", "Une autre idée ?"], keys, 2026)
    assert len(keys) == 24 and "0" not in keys
    keys, _ = shortlist(wines, ["Un blanc", "Toutes les couleurs"], [], 2026)
    assert len(keys) == 24


def test_agent_formats():
    from custom_components.wine_manager.sommelier import SommelierError, parse_reply

    for reply in (
        '```JSON\n[{"id":"1","accord":"Frais."}]\n```',
        'Voici ma sélection.\n```json\n[{"id":1,"accord":"Frais."}]\n```\nBon repas !',
        '{"vins":[{"id":1,"accord":"Frais."}]}',
        '{"id":1,"accord":"Frais."}',
    ):
        assert parse_reply(reply, ["a"]) == [{"id": "a", "reason": "Frais."}]
    for reply in (
        "{}",
        "null",
        '{"id":true,"accord":"Invalide"}',
        "```json\n[]\n```\n```json\n[]\n```",
        '{"vins":[{"id":"2","accord":"Inconnu."}]}',
    ):
        with pytest.raises(SommelierError, match="illisible"):
            parse_reply(reply, ["a"])


@pytest.mark.asyncio
async def test_retry_and_alternatives(wine_server, agent, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await sample(cellar)
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("link", name="Sommelier").click()
    question = panel.get_by_role("textbox", name="Question au sommelier")
    agent.reply = "Désolé, réponse en texte libre."
    await question.fill(QUESTION)
    await question.press("Enter")
    await expect(panel.locator(".turn")).to_contain_text("Réponse illisible")
    agent.reply = '{"id":"1","accord":"La syrah accompagne le rôti."}'
    await panel.get_by_role("button", name="Réessayer").click()
    await expect(panel.locator(".turn")).to_have_count(1)
    await expect(panel.locator(".pick")).to_contain_text("Les Terrasses")
    assert json.loads(agent.calls[-1].text)["questions"] == [QUESTION]

    await question.fill("Pour une côte de bœuf")
    agent.reply = '[{"id":1,"accord":"Un rouge léger."}]'
    await panel.get_by_role("button", name="Une autre idée").click()
    await expect(panel.locator(".turn").last).to_contain_text("Gamay 2023")
    assert "Les Terrasses" not in agent.calls[-1].text
    await expect(question).to_have_value("Pour une côte de bœuf")
    await change(
        cellar, "edit", id=next(iter(cellar.data["wines"])), wine=dict(WINE, price=53)
    )
    await expect(panel.locator(".turn").first).to_contain_text("ont changé")
    await expect(panel.locator(".pick")).to_have_count(1)
    await expect(question).to_have_value("Pour une côte de bœuf")
    assert len(agent.calls) == 3
    await check_width(panel)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark")], indirect=True)
async def test_local_dishes(wine_server, page):
    """No AI or scores required. A written pairing takes priority over colour."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Haut")
    (rack,) = cellar.data["racks"]
    for name, color, pairing in (
        ("Les Chênes", "Rouge", "Viande blanche, volaille rôtie"),
        ("La Tour", "Rouge", "Bœuf, viande rouge"),
        ("Les Sables", "Blanc", "Huîtres, fruits de mer"),
        ("Le Clos", "Blanc", "Poisson grillé"),
        ("La Garrigue", "Rosé", "Légumes grillés"),
    ):
        wine = {"producer": name, "color": color, "pairing": pairing}
        await change(cellar, "create", rack=rack, wine=wine, quantity=1)

    panel = await open_panel(page, hass, url, group="system-users")
    await panel.get_by_role("link", name="Sommelier").click()
    dishes = panel.locator(".dishes")
    await expect(dishes.get_by_role("button")).to_have_count(8)
    for dish, expected in (
        ("Viande rouge", "La Tour"),
        ("Viande blanche", "Les Chênes"),
        ("Poisson", "Le Clos"),
        ("Fruits de mer", "Les Sables"),
        ("Végétarien", "La Garrigue"),
        ("Dessert", "Aucun accord pour ce choix"),
    ):
        selected = dishes.get_by_role("button", name=dish)
        await selected.click()
        await expect(selected).to_have_attribute("aria-pressed", "true")
        await expect(selected).to_be_focused()
        await expect(dishes.get_by_role("button", pressed=True)).to_have_count(1)
        await expect(panel.locator(".pairing h3")).to_have_text(expected)
        await panel.locator(".pairing img").first.evaluate("img => img.decode()")
        await check_width(panel)

    profile = {"sweetness": 78}
    cellar.remember_profile("owner", profile)
    await change(
        cellar,
        "create",
        rack=rack,
        wine={"producer": "Le Miel", "color": "Blanc", **profile},
        quantity=1,
    )
    await expect(panel.locator(".pairing h3")).to_have_text("Le Miel")
    await expect(panel.locator(".pairing")).to_contain_text("douceur")
    await expect(panel.get_by_role("button", name="Ouvrir", exact=True)).to_have_count(
        0
    )


def test_meal_shortlist_before_limit():
    from custom_components.wine_manager.cellar import SCORES
    from custom_components.wine_manager.sommelier import (
        MEAL_PATTERNS,
        requested_meal,
        shortlist,
    )

    assert MEAL_PATTERNS.keys() == SCORES.keys()
    for dish, score in (
        ("bœuf", "score_red_meat"),
        ("poulet rôti", "score_white_meat"),
        ("huîtres", "score_seafood"),
        ("légumes", "score_vegetarian"),
        ("saumon", "score_fish"),
        ("brie", "score_cheese"),
        ("apéro", "score_apero"),
        ("dessert", "score_dessert"),
    ):
        assert requested_meal([dish, "Moins de 20 €"]) == score
    assert requested_meal(["sans poisson"]) is None
    assert requested_meal(["poulet et poisson"]) is None
    assert requested_meal(["du veau", "Et pour un gigot ?"]) == "score_red_meat"

    wine = dict(WINE, stock={"rack": 1}, score_red_meat=91, score_white_meat=0)
    wines = {str(i): dict(wine, wine=str(i)) for i in range(24)}
    wines["top"] = dict(wine, score_white_meat=99, score_red_meat=0, rating=2)
    question = "Que boire avec une viande blanche ?"
    keys, prompt = shortlist(wines, [question], [], 2026)
    assert keys == ["top"]
    assert json.loads(prompt)["vins"][0]["score_white_meat"] == 99
    assert json.loads(prompt)["vins"][0]["score_red_meat"] == 0
    assert not shortlist(wines, [question, "Une autre idée ?"], keys, 2026)[0]
    assert not shortlist(wines, [question, "Moins de 18 €"], [], 2026)[0]

    for w in list(wines.values())[:24]:
        del w["score_white_meat"]
    keys, prompt = shortlist(wines, [question], [], 2026)
    assert len(keys) == 24 and keys[0] == "top"
    assert "score_white_meat" not in json.loads(prompt)["vins"][1]
    assert "top" not in shortlist(wines, [question, "Et avec du bœuf ?"], [], 2026)[0]


@pytest.mark.asyncio
async def test_private_history(wine_server, backup_client):
    """Retention, retries and simultaneous requests never touch the shared cave."""
    from test_nightly import night

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    wine_id = next(iter(cellar.data["wines"]))
    data = cellar.data
    history = cellar.discussions
    user = "a" * 32
    other = "b" * 32

    async def send(index, question, retry=False):
        await history.remember(
            user,
            f"{index:032x}",
            {"question": question, "choices": [{"id": wine_id, "reason": "Épicé."}]},
            retry,
        )

    await asyncio.gather(*(send(i, f"Question {i}") for i in range(21)))
    threads = await history.recent(user)
    assert [int(t["id"], 16) for t in threads] == list(range(20, 0, -1))
    assert await history.recent(other) == []
    await history.remember(
        other, threads[0]["id"], {"question": "Autre", "choices": []}
    )
    for i in range(1, 10):
        await send(1, f"Précision {i}")
    await send(1, "Précision 9", retry=True)
    await send(21, QUESTION)
    threads = await history.recent(user)
    assert [int(t["id"], 16) for t in threads] == [21, 1, *range(20, 2, -1)]
    assert [t["question"] for t in threads[1]["turns"]] == [
        "Question 1",
        *(f"Précision {i}" for i in range(3, 10)),
    ]
    assert cellar.data is data
    assert QUESTION not in json.dumps(cellar.snapshot(), ensure_ascii=False)
    session, endpoint = backup_client
    export = await (await session.get(endpoint)).json()
    assert QUESTION not in json.dumps(export, ensure_ascii=False)
    await night(cellar, 0)
    assert cellar.backups.read("2026-12-21") == data
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    assert await cellar.discussions.recent(user) == threads
    assert (await cellar.discussions.recent(other))[0]["turns"] == [
        {"question": "Autre", "choices": []}
    ]
    await change(cellar, "edit", id=wine_id, wine=dict(WINE, price=53))
    stale = await cellar.discussions.recent(user)
    assert stale[0]["turns"][0]["choices"][0]["stale"]


@pytest.mark.asyncio
async def test_optional_history(wine_server, agent, page, monkeypatch):
    from unittest.mock import AsyncMock

    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    history = cellar.discussions
    panel = await open_panel(page, hass, url, group="system-users")
    user = await panel.evaluate("p => p._hass.user.id")
    await history.remember("b" * 32, "1" * 32, {"question": "Privé", "choices": []})
    assert (
        await panel.evaluate(
            "p => p._hass.callWS({type:'wine_manager/sommelier_history'})"
        )
        == []
    )
    store = history.store(user)
    await store.async_save([None, {"id": "bad"}, {"id": "a" * 32, "turns": []}])
    assert await history.recent(user) == []
    monkeypatch.setattr(history, "store", lambda _: store)
    monkeypatch.setattr(store, "async_save", AsyncMock(side_effect=OSError))
    await panel.get_by_role("link", name="Sommelier").click()
    question = panel.get_by_role("textbox", name="Question au sommelier")
    await question.fill(QUESTION)
    await question.press("Enter")
    await expect(panel.locator(".turn .pick")).to_contain_text("Les Terrasses")
    store.async_save.assert_awaited_once()
    monkeypatch.setattr(store, "async_load", AsyncMock(side_effect=OSError))
    assert await history.recent(user) == []
    await question.fill("Pour ce soir")
    await question.press("Enter")
    await expect(panel.locator(".turn .pick")).to_have_count(2)
    assert len(agent.calls) == 2
    assert await cellar.store.async_load() == cellar.data


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1280, "light")], indirect=True)
async def test_resume_history(wine_server, agent, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await sample(cellar)
    panel = await open_panel(page, hass, url, group="system-users")
    user = await panel.evaluate("p => p._hass.user.id")
    for i in range(19):
        await cellar.discussions.remember(
            user, f"{i:032x}", {"question": f"{i} " + "x" * 490, "choices": []}
        )
    await panel.get_by_role("link", name="Sommelier").click()
    question = panel.get_by_role("textbox", name="Question au sommelier")
    await question.fill(QUESTION)
    await question.press("Enter")
    await expect(panel.locator(".turn .pick")).to_have_count(2)
    await panel.get_by_role("button", name="Moins de 20 €", exact=True).click()
    await expect(panel.locator(".turn .pick")).to_have_count(4)
    await page.reload(wait_until="domcontentloaded")
    mobile = page.viewport_size["width"] < 600
    if mobile:
        await panel.get_by_role("button", name="Discussions récentes").click()
    recent = panel.locator(".wine-dialog .recent" if mobile else ".chat .recent")
    items = recent.locator("ha-list-item-button")
    await expect(items).to_have_count(20)
    await expect(items.first.locator("time")).to_be_visible()
    await items.last.scroll_into_view_if_needed()
    await expect(items.last).to_be_in_viewport()
    await check_width(panel)
    await items.last.get_by_role("button").press("Enter")
    await expect(panel.locator(".turn .question")).to_have_text("0 " + "x" * 490)
    if mobile:
        await panel.get_by_role("button", name="Discussions récentes").click()
    else:
        await expect(items.last).to_be_in_viewport()
    await recent.get_by_role("button", name=QUESTION).click()
    await expect(panel.locator(".wine-dialog")).to_have_count(0)
    await expect(panel.locator(".turn .pick")).to_have_count(4)
    await expect(panel.locator(".turn").first).to_contain_text("Le poivre de la syrah")
    assert len(agent.calls) == 2
    await panel.get_by_role("button", name="Une autre idée").click()
    await expect(panel.locator(".turn").last).to_contain_text("Aucun autre vin")
    assert len(agent.calls) == 2
    await question.fill("Pour un gigot")
    await question.press("Enter")
    await expect(panel.locator(".turn .pick")).to_have_count(6)
    assert json.loads(agent.calls[-1].text)["questions"] == [
        QUESTION,
        "Moins de 20 €",
        "Une autre idée",
        "Pour un gigot",
    ]
    history = await cellar.discussions.recent(user)
    assert len(history) == 20 and len(history[0]["turns"]) == 4
    await check_width(panel)


@pytest.mark.asyncio
async def test_history_restart(tmp_path, monkeypatch, unused_tcp_port):
    from conftest import run_server

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (hass, entry, _):
        user = await hass.auth.async_create_user("Camille", group_ids=["system-admin"])
        cellar = entry.runtime_data
        await change(cellar, "create", wine=WINE, quantity=1)
        wine_id = next(iter(cellar.data["wines"]))
        turn = {"question": QUESTION, "choices": [{"id": wine_id, "reason": "Épicé."}]}
        await cellar.discussions.remember(user.id, "1" * 32, turn)
        before = cellar.data

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (hass, entry, _):
        cellar = entry.runtime_data
        (thread,) = await cellar.discussions.recent(user.id)
        assert thread["turns"] == [turn]
        assert cellar.data == before
        await cellar.discussions.store(user.id).async_remove()
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert entry.runtime_data.data == before
        assert await entry.runtime_data.discussions.recent(user.id) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("disconnect", [False, True])
async def test_history_reload_during_write(wine_server, monkeypatch, disconnect):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    history = cellar.discussions
    user = "a" * 32
    store = history.store(user)
    save = store.async_save
    writing = asyncio.Event()
    release = asyncio.Event()

    async def delayed_save(data):
        writing.set()
        await release.wait()
        await save(data)

    monkeypatch.setattr(history, "store", lambda _: store)
    monkeypatch.setattr(store, "async_save", delayed_save)
    first = asyncio.create_task(
        history.remember(user, "1" * 32, {"question": "A", "choices": []})
    )
    await writing.wait()
    if disconnect:
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
    reload_entry = asyncio.create_task(hass.config_entries.async_reload(entry.entry_id))
    try:
        async with asyncio.timeout(5):
            while not cellar.closed:
                await asyncio.sleep(0)
        assert history.lock.locked() and not reload_entry.done()
        assert not cellar.lock.locked()
    finally:
        release.set()
    if not disconnect:
        await first
    assert await reload_entry
    current = entry.runtime_data.discussions
    await current.remember(user, "2" * 32, {"question": "B", "choices": []})
    threads = await current.recent(user)
    assert [t["turns"][0]["question"] for t in threads] == ["B", "A"]
    assert not await current.recent("b" * 32)


def test_history_numbers():
    from hashlib import sha256

    from custom_components.wine_manager.discussions import restore, wine_key
    from custom_components.wine_manager.sommelier import FIELDS

    wine = dict(WINE, format=75.0, price=18.0)
    previous = sha256(json.dumps([wine.get(k) for k in FIELDS]).encode()).hexdigest()

    def stale(key, current):
        choice = {"id": "a", "key": key}
        restore([{"turns": [{"choices": [choice]}]}], {"a": current})
        return choice.get("stale")

    assert not stale(previous, wine)
    assert not stale(wine_key(wine), WINE)
    half = dict(wine, format=37.5)
    assert not stale(wine_key(half), half)
    assert stale(wine_key(half), dict(half, format=37))
    for key in (wine_key(wine), previous):
        assert stale(key, half)
        assert stale(key, dict(wine, price=19))


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(1280, "dark")], indirect=True)
async def test_refresh_recent_discussions(wine_server, agent, page, monkeypatch):
    from unittest.mock import AsyncMock

    hass, entry, url = wine_server
    cellar = entry.runtime_data
    history = cellar.discussions
    panel = await open_panel(page, hass, url)
    user = await panel.evaluate("p => p._hass.user.id")

    async def other_device(index, text):
        await history.remember(user, f"{index:032x}", {"question": text, "choices": []})

    for i in range(20):
        await other_device(i, f"Question {i}")
    await panel.get_by_role("link", name="Sommelier").click()
    show = panel.get_by_role("button", name="Discussions récentes")
    dialog = panel.locator(".wine-dialog")
    rows = dialog.locator(".recent ha-list-item-button")
    await show.click()
    await expect(rows).to_have_count(20)
    await expect(rows.first).to_have_js_property("headline", "Question 19")
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    await other_device(20, "Encore une question")
    await show.click()
    await expect(rows.first).to_have_js_property("headline", "Encore une question")
    await expect(rows).to_have_count(20)
    await expect(rows.last).to_have_js_property("headline", "Question 1")
    await rows.first.click()
    await expect(dialog).to_have_count(0)
    await expect(panel.locator(".turn .question")).to_have_text("Encore une question")
    question = panel.get_by_role("textbox", name="Question au sommelier")
    await expect(question).to_have_attribute("placeholder", "Votre question…")
    await question.fill("Brouillon")
    await expect(question).to_have_value("Brouillon")
    assert await panel.evaluate("p => p.sommelier.thread.draft") == "Brouillon"
    current = panel.locator(".chat .recent [aria-current]")
    await current.hover()
    assert await current.evaluate("""item => {
        const part = name => getComputedStyle(item.shadowRoot.querySelector('[part="' + name + '"]'));
        return getComputedStyle(item).backgroundColor === "rgba(0, 0, 0, 0)" &&
            part("base").backgroundColor !== "rgba(0, 0, 0, 0)" &&
            part("base").borderRadius === part("ripple").borderRadius;
    }""")
    await (
        panel.locator(".chat .recent")
        .get_by_role("button", name="Nouvelle discussion")
        .press("Tab")
    )
    assert await current.evaluate("el => el.matches(':focus-within')")

    reads = AsyncMock(wraps=history.recent)
    monkeypatch.setattr(history, "recent", reads)
    await change(cellar, "create", wine=WINE, quantity=1)
    await expect(panel.locator(".chat .recent ha-list-item-button")).to_have_count(20)
    await expect(question).to_have_value("Brouillon")
    reads.assert_not_awaited()

    await panel.get_by_role("button", name="Accords du jour").click()
    await other_device(2, "Précision depuis un autre appareil")
    with monkeypatch.context() as patch:
        patch.setattr(history, "recent", AsyncMock(return_value=[]))
        await show.click()
        await expect(rows.first).to_have_js_property("headline", "Encore une question")
        await page.keyboard.press("Escape")
        await expect(dialog).to_have_count(0)
    await show.click()
    await expect(rows.first).to_have_js_property("headline", "Question 2")
    await expect(rows.nth(1)).to_have_js_property("headline", "Encore une question")
    await expect(rows).to_have_count(20)
    await rows.first.click()
    await expect(panel.locator(".turn .question")).to_have_text(
        ["Question 2", "Précision depuis un autre appareil"]
    )
    await (
        panel.locator(".chat .recent")
        .get_by_role("button", name="Encore une question")
        .click()
    )
    await expect(question).to_have_value("Brouillon")
    assert not agent.calls
