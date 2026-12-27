"""Create a single local cellar and configure its panel."""

import probatio as vol
from homeassistant import config_entries
from homeassistant.components.conversation import ConversationEntityFeature
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import DOMAIN
from .cellar import Cellar, total


class WineManagerFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
        return self.async_create_entry(title="Wine Manager", data={})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WineManagerOptions()


class WineManagerOptions(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            capacity = user_input.get("capacity")
            if capacity is not None and not float(capacity).is_integer():
                errors["capacity"] = "invalid_capacity"
            elif capacity:
                # The settings form can stay open while the integration is unloaded.
                cellar = getattr(self.config_entry, "runtime_data", None)
                if cellar is None:
                    cellar = Cellar(self.hass, self.config_entry)
                    await cellar.load()
                async with cellar.lock:
                    if capacity < total(cellar.data):
                        errors["capacity"] = "capacity_below_stock"
            if not errors:
                if capacity is not None:
                    user_input["capacity"] = int(capacity)
                return self.async_create_entry(title="", data=user_input)

        def task_selector(*features):
            return selector.EntitySelector(
                {
                    "filter": {
                        "domain": "ai_task",
                        "supported_features": [
                            ["ai_task.AITaskEntityFeature.GENERATE_DATA", *features]
                        ],
                    }
                }
            )

        schema = vol.Schema(
            {
                vol.Required("view", default="grid"): selector.SelectSelector(
                    {
                        "options": ["grid", "list", "racks"],
                        "translation_key": "view",
                        "mode": "dropdown",
                    }
                ),
                vol.Required(
                    "label_style", default="engraving"
                ): selector.SelectSelector(
                    {
                        "options": ["engraving", "monogram"],
                        "translation_key": "label_style",
                        "mode": "dropdown",
                    }
                ),
                vol.Required(
                    "show_conditions", default=True
                ): selector.BooleanSelector(),
                vol.Optional("capacity"): selector.NumberSelector(
                    {"min": 1, "step": 1, "mode": "box"}
                ),
                vol.Optional("temperature"): selector.EntitySelector(
                    {"domain": "sensor", "device_class": "temperature"}
                ),
                vol.Optional("humidity"): selector.EntitySelector(
                    {"domain": "sensor", "device_class": "humidity"}
                ),
                vol.Optional("sommelier_agent"): selector.EntitySelector(
                    {
                        "domain": "conversation",
                        "exclude_entities": [
                            state.entity_id
                            for state in self.hass.states.async_all("conversation")
                            if state.attributes.get("supported_features", 0)
                            & ConversationEntityFeature.CONTROL
                        ],
                    }
                ),
                vol.Optional("label_task"): task_selector(
                    "ai_task.AITaskEntityFeature.SUPPORT_ATTACHMENTS"
                ),
                vol.Optional("profile_task"): task_selector(),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, user_input or self.config_entry.options
            ),
            errors=errors,
        )
