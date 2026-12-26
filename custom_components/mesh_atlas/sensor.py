"""Sensors for Mesh Atlas."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_SHOW_OFFLINE
from .coordinator import MeshAtlasCoordinator
from .entity import MeshAtlasEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MeshAtlasCoordinator = entry.runtime_data
    async_add_entities(
        [
            MeshAtlasTopologySensor(coordinator),
            MeshAtlasCountSensor(coordinator, "connected_clients", "Connected clients"),
            MeshAtlasCountSensor(coordinator, "weak_clients", "Weak clients"),
            MeshAtlasCountSensor(coordinator, "mesh_nodes", "Mesh nodes"),
        ]
    )


class MeshAtlasTopologySensor(MeshAtlasEntity, SensorEntity):
    """Topology payload consumed by the bundled card."""

    _attr_name = "Mesh topology"
    _attr_icon = "mdi:access-point-network"
    _unrecorded_attributes = frozenset({"topology"})

    def __init__(self, coordinator: MeshAtlasCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_topology"

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data.connected_clients)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data.as_dict()
        if not self.coordinator.entry.options.get(CONF_SHOW_OFFLINE, True):
            data["clients"] = [c for c in data["clients"] if c["connected"]]
        data["updated_at"] = (
            self.coordinator.last_update_success_time.isoformat()
            if self.coordinator.last_update_success_time
            else None
        )
        return {"topology": data}


class MeshAtlasCountSensor(MeshAtlasEntity, SensorEntity):
    """Simple count sensor."""

    def __init__(self, coordinator: MeshAtlasCoordinator, key: str, name: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_icon = "mdi:counter"

    @property
    def native_value(self) -> int:
        data = self.coordinator.data
        if self._key == "connected_clients":
            return len(data.connected_clients)
        if self._key == "weak_clients":
            return len(data.weak_clients)
        return len(data.nodes)
