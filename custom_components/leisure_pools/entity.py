from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, PLC_VERSION_TAG, SERIAL_NUMBER_TAGS


class LeisurePoolEntity(Entity):
    """Shared base entity for all Leisure Pool entities."""

    _attr_has_entity_name = True

    def __init__(self, api, entry_id: str) -> None:
        self._api = api
        self._entry_id = entry_id
        self._remove_listener = None

    async def async_added_to_hass(self) -> None:
        self._remove_listener = self._api.add_listener(self._handle_api_update)

    async def async_will_remove_from_hass(self) -> None:
        if self._remove_listener:
            self._remove_listener()
            self._remove_listener = None

    @callback
    def _handle_api_update(self) -> None:
        self.async_write_ha_state()

    @property
    def device_info(self):
        info = {
            "identifiers": {(DOMAIN, f"pool_device_{self._entry_id}")},
            "name": "Pool",
            "manufacturer": "Leisure Pools",
            "model": "Leisure Pool Controller",
        }
        sw_version = self._api.get_tag_value(PLC_VERSION_TAG)
        if sw_version not in (None, ""):
            info["sw_version"] = str(sw_version)
        serial = _format_serial_number(self._api)
        if serial:
            info["serial_number"] = serial
        return info


def _format_serial_number(api) -> str | None:
    """Build the cabinet serial number the HMI shows (YYYY-MM-DD-NN)."""
    parts = []
    for index, tag_name in enumerate(SERIAL_NUMBER_TAGS):
        value = api.get_tag_value(tag_name)
        if value in (None, ""):
            return None
        try:
            number = int(float(value))
        except (TypeError, ValueError):
            return None
        parts.append(f"{number:04d}" if index == 0 else f"{number:02d}")
    return "-".join(parts)
