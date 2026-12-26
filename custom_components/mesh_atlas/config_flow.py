"""Config flow for Mesh Atlas."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MeshAtlasAuthError, MeshAtlasClient, MeshAtlasError
from .const import (
    CONF_POLL_INTERVAL,
    CONF_SELECTED_CLIENTS,
    CONF_SHOW_OFFLINE,
    CONF_USE_TLS,
    CONF_VERIFY_SSL,
    DEFAULT_HOST,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_PORT,
    DOMAIN,
)


def _user_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    defaults = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, DEFAULT_HOST)): str,
            vol.Required(CONF_USERNAME, default=defaults.get(CONF_USERNAME, "")): str,
            vol.Required(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            ),
            vol.Required(CONF_USE_TLS, default=defaults.get(CONF_USE_TLS, False)): bool,
            vol.Required(CONF_VERIFY_SSL, default=defaults.get(CONF_VERIFY_SSL, False)): bool,
        }
    )


class MeshAtlasConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Mesh Atlas."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                topology = await self._async_validate(user_input)
            except MeshAtlasAuthError:
                errors["base"] = "invalid_auth"
            except MeshAtlasError:
                errors["base"] = "cannot_connect"
            else:
                unique_id = topology.master_mac or user_input[CONF_HOST]
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=topology.master_name or "Mesh Atlas",
                    data=user_input,
                    options={
                        CONF_POLL_INTERVAL: DEFAULT_POLL_INTERVAL,
                        CONF_SELECTED_CLIENTS: [],
                        CONF_SHOW_OFFLINE: True,
                    },
                )
        return self.async_show_form(
            step_id="user", data_schema=_user_schema(user_input), errors=errors
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**entry.data, **user_input}
            try:
                await self._async_validate(data)
            except MeshAtlasAuthError:
                errors["base"] = "invalid_auth"
            except MeshAtlasError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data=data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_user_schema(entry.data),
            errors=errors,
        )

    async def _async_validate(self, data: dict[str, Any]):
        client = MeshAtlasClient(
            async_get_clientsession(self.hass),
            data[CONF_HOST],
            data.get(CONF_USERNAME, ""),
            data.get(CONF_PASSWORD, ""),
            port=int(data.get(CONF_PORT, DEFAULT_PORT)),
            use_tls=bool(data.get(CONF_USE_TLS, False)),
            verify_ssl=bool(data.get(CONF_VERIFY_SSL, False)),
        )
        return await client.async_get_topology()

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> MeshAtlasOptionsFlow:
        return MeshAtlasOptionsFlow(config_entry)


class MeshAtlasOptionsFlow(config_entries.OptionsFlow):
    """Options: polling and selected client trackers."""

    def __init__(self, entry: config_entries.ConfigEntry) -> None:
        self.entry = entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        coordinator = getattr(self.entry, "runtime_data", None)
        options: list[selector.SelectOptionDict] = []
        if coordinator is not None and coordinator.data is not None:
            options = [
                selector.SelectOptionDict(value=client.mac, label=client.name)
                for client in coordinator.data.clients
                if client.mac
            ]
        current = self.entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_POLL_INTERVAL,
                    default=current.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=15, max=3600)),
                vol.Optional(
                    CONF_SELECTED_CLIENTS,
                    default=current.get(CONF_SELECTED_CLIENTS, []),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options, multiple=True, mode=selector.SelectSelectorMode.DROPDOWN
                    )
                ),
                vol.Required(CONF_SHOW_OFFLINE, default=current.get(CONF_SHOW_OFFLINE, True)): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
