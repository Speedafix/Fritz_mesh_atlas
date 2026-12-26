"""Data update coordinator for Mesh Atlas."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MeshAtlasAuthError, MeshAtlasClient, MeshAtlasError
from .const import CONF_POLL_INTERVAL, CONF_USE_TLS, CONF_VERIFY_SSL, DEFAULT_POLL_INTERVAL, DOMAIN
from .topology import MeshTopology

_LOGGER = logging.getLogger(__name__)


class MeshAtlasCoordinator(DataUpdateCoordinator[MeshTopology]):
    """Poll one FRITZ!Box mesh master."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.client = MeshAtlasClient(
            async_get_clientsession(hass),
            entry.data[CONF_HOST],
            entry.data.get(CONF_USERNAME, ""),
            entry.data.get(CONF_PASSWORD, ""),
            port=int(entry.data.get(CONF_PORT, 49000)),
            use_tls=bool(entry.data.get(CONF_USE_TLS, False)),
            verify_ssl=bool(entry.data.get(CONF_VERIFY_SSL, False)),
        )
        interval = int(entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL))
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=max(15, interval)),
            config_entry=entry,
        )

    async def _async_update_data(self) -> MeshTopology:
        try:
            return await self.client.async_get_topology()
        except MeshAtlasAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except MeshAtlasError as err:
            raise UpdateFailed(str(err)) from err
