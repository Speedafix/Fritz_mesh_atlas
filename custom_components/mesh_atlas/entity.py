"""Shared entity helpers."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MeshAtlasCoordinator


class MeshAtlasEntity(CoordinatorEntity[MeshAtlasCoordinator]):
    """Base entity tied to the mesh master device."""

    _attr_has_entity_name = True

    @property
    def device_info(self) -> DeviceInfo:
        data = self.coordinator.data
        master = next((node for node in data.nodes if node.role == "master"), None)
        identifier = data.master_mac or self.coordinator.entry.entry_id
        return DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            name=data.master_name or "Mesh Atlas",
            manufacturer="FRITZ!",
            model=master.model if master else None,
            sw_version=master.firmware if master else None,
            configuration_url=f"http://{self.coordinator.client.host}/",
        )
