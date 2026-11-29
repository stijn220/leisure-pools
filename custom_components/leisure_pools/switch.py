from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from .const import DOMAIN, LIGHT_OFF_WHEN_COVER_CLOSED_TAG, LOCK_SWITCH_UNIQUE_ID
from .entity import LeisurePoolEntity


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up Leisure Pool switches."""
    data = hass.data[DOMAIN][config_entry.entry_id]
    api = data["api"]
    entry_id = config_entry.entry_id
    async_add_entities(
        [
            PoolCoverLockSwitch(api=api, entry_id=entry_id),
            PoolTagSwitch(
                api=api,
                entry_id=entry_id,
                key="pump_always_on_open_cover",
                name="Pump Always On With Open Cover",
                tag_name="D1563",
                is_bool_tag=False,
                icon="mdi:pump",
            ),
            PoolTagSwitch(
                api=api,
                entry_id=entry_id,
                key="pump_run_while_cover_moves",
                name="Keep Pump Running While Cover Moves",
                tag_name="bPompTijdensBewegingCover",
                is_bool_tag=True,
                icon="mdi:pump",
            ),
            PoolTagSwitch(
                api=api,
                entry_id=entry_id,
                key="chlorine_shock",
                name="Chlorine Shock",
                tag_name="bChloorshock",
                is_bool_tag=True,
                icon="mdi:flask",
                entity_category=None,
            ),
            # Service option "Verlichting uit bij cover toe": while on, the PLC
            # refuses to switch the pool light on when the cover is closed.
            PoolTagSwitch(
                api=api,
                entry_id=entry_id,
                key="lights_off_when_cover_closed",
                name="Lights Off When Cover Closed",
                tag_name=LIGHT_OFF_WHEN_COVER_CLOSED_TAG,
                is_bool_tag=True,
                icon="mdi:lightbulb-off-outline",
            ),
        ]
    )


class PoolTagSwitch(LeisurePoolEntity, SwitchEntity):
    """Generic on/off switch backed by a single PLC tag.

    ``is_bool_tag`` selects the write form: boolean tags use ``<tag>.0``,
    word tags (0/1 in an unsignedShort) use ``<tag>.-1``.
    """

    def __init__(
        self,
        api,
        entry_id: str,
        key: str,
        name: str,
        tag_name: str,
        is_bool_tag: bool,
        icon: str,
        entity_category=EntityCategory.CONFIG,
    ) -> None:
        super().__init__(api, entry_id)
        self._tag_name = tag_name
        self._is_bool_tag = is_bool_tag
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry_id}_pool_{key}"
        self._attr_entity_category = entity_category

    @property
    def is_on(self) -> bool | None:
        return self._api.get_tag_bool(self._tag_name)

    async def async_turn_on(self, **kwargs) -> None:
        await self._write(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._write(False)

    async def _write(self, value: bool) -> None:
        if self._is_bool_tag:
            await self._api.async_write_bool(self._tag_name, value)
        else:
            await self._api.async_write_tag(self._tag_name, 1 if value else 0)


class PoolCoverLockSwitch(LeisurePoolEntity, SwitchEntity):
    """Switch to control the cover lock state."""

    _attr_name = "Cover Lock"
    _attr_icon = "mdi:lock"

    def __init__(self, api, entry_id: str) -> None:
        super().__init__(api, entry_id)
        self._attr_unique_id = f"{entry_id}_{LOCK_SWITCH_UNIQUE_ID}"

    @property
    def is_on(self):
        """Return True when the cover is unlocked."""
        return self._api.is_cover_unlocked()

    async def async_turn_on(self, **kwargs):
        """Unlock the cover."""
        await self._api.async_set_cover_unlocked(True)

    async def async_turn_off(self, **kwargs):
        """Lock the cover."""
        await self._api.async_set_cover_unlocked(False)
