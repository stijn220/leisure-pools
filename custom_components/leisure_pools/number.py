from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode

from .const import DOMAIN, PUMP_SPEED_MAX, PUMP_SPEED_MIN, PUMP_SPEED_TAGS
from .entity import LeisurePoolEntity


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up Leisure Pool number entities."""
    data = hass.data[DOMAIN][config_entry.entry_id]
    api = data["api"]
    entities = [
        PoolPumpSpeedNumber(
            api=api,
            entry_id=config_entry.entry_id,
            tag_name=tag_name,
            index=index,
        )
        for index, tag_name in enumerate(PUMP_SPEED_TAGS, start=1)
    ]
    async_add_entities(entities)


class PoolPumpSpeedNumber(LeisurePoolEntity, NumberEntity):
    """Configurable circulation pump speed preset (percent)."""

    _attr_native_unit_of_measurement = "%"
    _attr_native_min_value = PUMP_SPEED_MIN
    _attr_native_max_value = PUMP_SPEED_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:pump"

    def __init__(self, api, entry_id: str, tag_name: str, index: int) -> None:
        super().__init__(api, entry_id)
        self._tag_name = tag_name
        self._attr_name = f"Pump Speed {index}"
        self._attr_unique_id = f"{entry_id}_pool_{tag_name.lower()}"

    @property
    def native_value(self) -> float | None:
        value = self._api.get_tag_value(self._tag_name)
        if value in (None, ""):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        await self._api.async_write_tag(self._tag_name, int(round(value)))
