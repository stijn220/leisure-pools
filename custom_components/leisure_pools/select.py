from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory

from .const import (
    DOMAIN,
    PH_DOSING_MODE_MAP,
    PUMP_MODE_OPTIONS,
    PUMP_MODE_SELECT_UNIQUE_ID,
    REDOX_DOSING_MODE_MAP,
)
from .entity import LeisurePoolEntity


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up Leisure Pool selects."""
    data = hass.data[DOMAIN][config_entry.entry_id]
    api = data["api"]
    entry_id = config_entry.entry_id
    async_add_entities(
        [
            PoolPumpModeSelect(api=api, entry_id=entry_id),
            PoolDosingModeSelect(
                api=api,
                entry_id=entry_id,
                key="ph_dosing_mode",
                name="pH Dosing Mode",
                tag_name="npHDoseringMode",
                mode_map=PH_DOSING_MODE_MAP,
            ),
            PoolDosingModeSelect(
                api=api,
                entry_id=entry_id,
                key="redox_dosing_mode",
                name="Redox Dosing Mode",
                tag_name="nClDoseringMode",
                mode_map=REDOX_DOSING_MODE_MAP,
            ),
        ]
    )


class PoolDosingModeSelect(LeisurePoolEntity, SelectEntity):
    """Dosing mode for the pH or redox (chlorine) controller.

    Changing this affects water chemistry. The option values mirror the
    buttons on the HMI dosing screen.
    """

    _attr_icon = "mdi:flask-outline"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, api, entry_id: str, key: str, name: str, tag_name: str, mode_map: dict[str, int]) -> None:
        super().__init__(api, entry_id)
        self._tag_name = tag_name
        self._mode_map = mode_map
        self._reverse_map = {value: option for option, value in mode_map.items()}
        self._attr_name = name
        self._attr_options = list(mode_map)
        self._attr_unique_id = f"{entry_id}_pool_{key}"

    @property
    def current_option(self) -> str | None:
        value = self._api.get_tag_value(self._tag_name)
        if value in (None, ""):
            return None
        try:
            return self._reverse_map.get(int(float(value)))
        except (TypeError, ValueError):
            return None

    async def async_select_option(self, option: str) -> None:
        if option not in self._mode_map:
            raise ValueError(f"Unsupported dosing mode: {option}")
        await self._api.async_write_tag(self._tag_name, self._mode_map[option])


class PoolPumpModeSelect(LeisurePoolEntity, SelectEntity):
    """Select entity for controlling the pool pump mode."""

    _attr_name = "Pump Mode"
    _attr_options = list(PUMP_MODE_OPTIONS)
    _attr_icon = "mdi:pump"

    def __init__(self, api, entry_id: str) -> None:
        super().__init__(api, entry_id)
        self._attr_unique_id = f"{entry_id}_{PUMP_MODE_SELECT_UNIQUE_ID}"

    @property
    def current_option(self) -> str | None:
        return self._api.get_pump_mode()

    async def async_select_option(self, option: str) -> None:
        await self._api.async_set_pump_mode(option)
