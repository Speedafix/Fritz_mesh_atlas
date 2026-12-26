"""Selected client trackers for Mesh Atlas."""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_SELECTED_CLIENTS
from .coordinator import MeshAtlasCoordinator
from .entity import MeshAtlasEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MeshAtlasCoordinator = entry.runtime_data
    selected = {str(mac).upper() for mac in entry.options.get(CONF_SELECTED_CLIENTS, [])}
    async_add_entities(MeshAtlasClientTracker(coordinator, mac) for mac in sorted(selected))


class MeshAtlasClientTracker(MeshAtlasEntity, TrackerEntity):
    """Presence and mesh attachment for one user-selected client."""

    _attr_icon = "mdi:cellphone-wireless"

    def __init__(self, coordinator: MeshAtlasCoordinator, mac: str) -> None:
        super().__init__(coordinator)
        self._mac = mac
        self._attr_unique_id = f"{coordinator.entry.entry_id}_client_{mac}"
        self._attr_name = self._client.name if self._client else mac

    @property
    def _client(self):
        return next(
            (client for client in self.coordinator.data.clients if client.mac == self._mac),
            None,
        )

    @property
    def is_connected(self) -> bool:
        return bool(self._client and self._client.connected)

    @property
    def source_type(self) -> SourceType:
        return SourceType.ROUTER

    @property
    def mac_address(self) -> str:
        return self._mac

    @property
    def ip_address(self) -> str | None:
        client = self._client
        return client.ip_addresses[0] if client and client.ip_addresses else None

    @property
    def hostname(self) -> str | None:
        return self._client.name if self._client else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        client = self._client
        if client is None:
            return {"quality": "offline"}
        return {
            "mesh_node": client.node_name,
            "connection_type": client.connection_type,
            "band": client.band,
            "channel": client.channel,
            "ssid": client.ssid,
            "rx_mbps": client.rx_mbps,
            "tx_mbps": client.tx_mbps,
            "signal_dbm": client.signal_dbm,
            "quality": client.quality,
        }
