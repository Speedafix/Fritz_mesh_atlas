"""Mesh Atlas integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
import homeassistant.helpers.config_validation as cv

from .const import CARD_URL, CARD_VERSION, DOMAIN, PLATFORMS
from .coordinator import MeshAtlasCoordinator

type MeshAtlasConfigEntry = ConfigEntry[MeshAtlasCoordinator]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_CARD_REGISTERED = "mesh_atlas_card_registered"


async def _async_register_card(hass: HomeAssistant) -> None:
    """Register the bundled Lovelace card exactly once."""
    if hass.data.get(_CARD_REGISTERED):
        return
    card_path = Path(__file__).parent / "www" / "mesh-atlas-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card_path), cache_headers=False)]
    )
    add_extra_js_url(hass, f"{CARD_URL}?v={CARD_VERSION}")
    hass.data[_CARD_REGISTERED] = True


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register the bundled Lovelace card once."""
    await _async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MeshAtlasConfigEntry) -> bool:
    """Set up Mesh Atlas from a config entry."""
    await _async_register_card(hass)
    coordinator = MeshAtlasCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: MeshAtlasConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MeshAtlasConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
