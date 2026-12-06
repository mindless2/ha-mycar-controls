"""Config flow."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MyCarAuthError, MyCarClient, MyCarError
from .const import (
    CONF_ALLOW_START, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN, MIN_SCAN_INTERVAL,
)


class MyCarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input:
            client = MyCarClient(async_get_clientsession(self.hass),
                                 user_input[CONF_EMAIL], user_input[CONF_PASSWORD])
            try:
                await client.login()
            except MyCarAuthError:
                errors["base"] = "invalid_auth"
            except MyCarError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(str(client.account_id))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=user_input[CONF_EMAIL], data=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_EMAIL): str, vol.Required(CONF_PASSWORD): str}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(entry):
        return MyCarOptionsFlow()


class MyCarOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        o = self.config_entry.options
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Required(CONF_SCAN_INTERVAL, default=o.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)):
                vol.All(int, vol.Range(min=MIN_SCAN_INTERVAL)),
            vol.Required(CONF_ALLOW_START, default=o.get(CONF_ALLOW_START, False)): bool,
        }))
