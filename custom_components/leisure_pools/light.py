from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN, LIGHT_ENTITY_UNIQUE_ID
from .entity import LeisurePoolEntity


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up pool light for a config entry."""
    data = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities([PoolLight(api=data["api"], entry_id=config_entry.entry_id)])


class PoolLight(LeisurePoolEntity, LightEntity):
    """Pool light.

    The controller only tracks on/off. The lamp cycles its own colours on
    every power pulse, which the "Next Light Color" button sends; the
    current colour is not readable from the PLC.
    """

    _attr_name = "Light"
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_color_mode = ColorMode.ONOFF

    def __init__(self, api, entry_id: str):
        super().__init__(api, entry_id)
        self._attr_unique_id = f"{entry_id}_{LIGHT_ENTITY_UNIQUE_ID}"

    @property
    def is_on(self):
        return self._api.is_light_on()

    @property
    def extra_state_attributes(self):
        return {
            # The PLC refuses to switch the light on while the cover is closed
            # and "Lights Off When Cover Closed" is enabled.
            "blocked_by_cover": self._api.is_light_blocked_by_cover(),
            "color_changing": self._api.is_light_color_changing(),
        }

    async def async_turn_on(self, **kwargs):
        if self._api.is_light_blocked_by_cover():
            raise HomeAssistantError(
                "The pool light is blocked: the cover is closed and 'Lights Off When Cover Closed' is enabled"
            )
        if self.is_on:
            # A pulse on a lamp that is already lit advances its colour;
            # turning an on light on again must not do that.
            return
        await self._api.turn_light_on()

    async def async_turn_off(self, **kwargs):
        await self._api.turn_light_off()
