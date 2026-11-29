from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory

from .const import DOMAIN, LIGHT_MAX_ON_TIME_TAG, PUMP_SPEED_MAX, PUMP_SPEED_MIN, PUMP_SPEED_TAGS
from .entity import LeisurePoolEntity


@dataclass(frozen=True, kw_only=True)
class LeisurePoolNumberDescription(NumberEntityDescription):
    """Number entity backed by one numeric PLC tag.

    ``scale`` is the divisor between the raw PLC value and the displayed
    value (e.g. 10 for tenths of a degree, 100 for pH in hundredths).
    """

    tag: str
    scale: int = 1


def _pct(key: str, name: str, tag: str, icon: str = "mdi:pump") -> LeisurePoolNumberDescription:
    return LeisurePoolNumberDescription(
        key=key,
        name=name,
        tag=tag,
        native_unit_of_measurement="%",
        native_min_value=PUMP_SPEED_MIN,
        native_max_value=PUMP_SPEED_MAX,
        native_step=1,
        mode=NumberMode.SLIDER,
        icon=icon,
        entity_category=EntityCategory.CONFIG,
    )


def _duration(key: str, name: str, tag: str, unit: str, maximum: int) -> LeisurePoolNumberDescription:
    return LeisurePoolNumberDescription(
        key=key,
        name=name,
        tag=tag,
        native_unit_of_measurement=unit,
        native_min_value=0,
        native_max_value=maximum,
        native_step=1,
        mode=NumberMode.BOX,
        icon="mdi:timer-outline",
        entity_category=EntityCategory.CONFIG,
    )


def _ph(key: str, name: str, tag: str, enabled: bool = True) -> LeisurePoolNumberDescription:
    return LeisurePoolNumberDescription(
        key=key,
        name=name,
        tag=tag,
        scale=100,
        native_min_value=5.0,
        native_max_value=9.0,
        native_step=0.05,
        mode=NumberMode.BOX,
        icon="mdi:ph",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=enabled,
    )


def _mv(key: str, name: str, tag: str, enabled: bool = True) -> LeisurePoolNumberDescription:
    return LeisurePoolNumberDescription(
        key=key,
        name=name,
        tag=tag,
        native_unit_of_measurement="mV",
        native_min_value=0,
        native_max_value=1000,
        native_step=5,
        mode=NumberMode.BOX,
        icon="mdi:test-tube",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=enabled,
    )


NUMBER_DESCRIPTIONS: tuple[LeisurePoolNumberDescription, ...] = (
    # --- Pump programmes (service screen) ---
    _pct("backwash_speed", "Backwash Speed", "nSnelheidBackwash"),
    _duration("backwash_time", "Backwash Time", "nTijdBackwash", "s", 3600),
    _pct("vacuum_speed", "Vacuum Speed", "nSnelheidVacuum"),
    _duration("vacuum_time", "Vacuum Time", "nTijdVacuum", "min", 999),
    _pct("rinse_speed", "Rinse Speed", "nSnelheidNaspoelen"),
    _duration("rinse_time", "Rinse Time", "nTijdNaspoelen", "s", 3600),
    _pct("skimmer_speed", "Skimmer Speed", "nSkimmerSnelheid"),
    _duration("skimmer_time", "Skimmer Time", "nSkimmerTijd", "s", 3600),
    _pct("fill_speed", "Fill Speed", "D1544"),
    _duration("fill_time", "Fill Time", "D1543", "min", 999),
    # --- Frost protection ---
    LeisurePoolNumberDescription(
        key="frost_protection_temperature",
        name="Frost Protection Temperature",
        tag="D1556",
        scale=10,
        native_unit_of_measurement="°C",
        native_min_value=0.0,
        native_max_value=20.0,
        native_step=0.5,
        mode=NumberMode.BOX,
        icon="mdi:snowflake-thermometer",
        entity_category=EntityCategory.CONFIG,
    ),
    _pct("frost_protection_speed", "Frost Protection Speed", "D1557", icon="mdi:snowflake"),
    # --- Pool light: switched off automatically after this many minutes ---
    _duration("light_max_on_time", "Light Max On Time", LIGHT_MAX_ON_TIME_TAG, "min", 999),
    # --- Water chemistry setpoints ---
    _ph("ph_setpoint", "pH Setpoint", "nPresetpH"),
    _mv("redox_setpoint", "Redox Setpoint", "nPresetCl"),
    # --- Chlorine shock programme ---
    _ph("chlorine_shock_ph_setpoint", "Chlorine Shock pH Setpoint", "nPresetpHChloorshock"),
    _mv("chlorine_shock_redox_setpoint", "Chlorine Shock Redox Setpoint", "nPresetClChloorshock"),
    _duration("chlorine_shock_max_time_ph", "Chlorine Shock Max Time pH", "nMaxTijdChloorshockpH", "min", 999),
    _duration("chlorine_shock_max_time_redox", "Chlorine Shock Max Time Redox", "nMaxTijdChloorshockCl", "min", 999),
    # --- Warning / alarm thresholds (disabled by default to reduce clutter) ---
    _ph("ph_warning_min", "pH Warning Minimum", "nWarningMinWaardepH", enabled=False),
    _ph("ph_warning_max", "pH Warning Maximum", "nWarningMaxWaardepH", enabled=False),
    _ph("ph_alarm_min", "pH Alarm Minimum", "nAlarmMinWaardepH", enabled=False),
    _ph("ph_alarm_max", "pH Alarm Maximum", "nAlarmMaxWaardepH", enabled=False),
    _mv("redox_warning_min", "Redox Warning Minimum", "nWarningMinWaardeCl", enabled=False),
    _mv("redox_warning_max", "Redox Warning Maximum", "nWarningMaxWaardeCl", enabled=False),
    _mv("redox_alarm_min", "Redox Alarm Minimum", "nAlarmMinWaardeCl", enabled=False),
    _mv("redox_alarm_max", "Redox Alarm Maximum", "nAlarmMaxWaardeCl", enabled=False),
)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up Leisure Pool number entities."""
    data = hass.data[DOMAIN][config_entry.entry_id]
    api = data["api"]
    entry_id = config_entry.entry_id
    entities: list[NumberEntity] = [
        PoolPumpSpeedNumber(api=api, entry_id=entry_id, tag_name=tag_name, index=index)
        for index, tag_name in enumerate(PUMP_SPEED_TAGS, start=1)
    ]
    entities.extend(
        PoolTagNumber(api=api, entry_id=entry_id, description=description) for description in NUMBER_DESCRIPTIONS
    )
    async_add_entities(entities)


class PoolTagNumber(LeisurePoolEntity, NumberEntity):
    """Generic number entity backed by a single numeric PLC tag."""

    entity_description: LeisurePoolNumberDescription

    def __init__(self, api, entry_id: str, description: LeisurePoolNumberDescription) -> None:
        super().__init__(api, entry_id)
        self.entity_description = description
        self._attr_name = description.name
        self._attr_unique_id = f"{entry_id}_pool_{description.key}"

    @property
    def native_value(self) -> float | None:
        value = self._api.get_tag_value(self.entity_description.tag)
        if value in (None, ""):
            return None
        try:
            return float(value) / self.entity_description.scale
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        raw = int(round(value * self.entity_description.scale))
        await self._api.async_write_tag(self.entity_description.tag, raw)


class PoolPumpSpeedNumber(LeisurePoolEntity, NumberEntity):
    """Configurable circulation pump speed preset (percent).

    Speed 1/2/3 are the presets the Pump Mode select switches between.
    The drive runs at (percent / 2) Hz, so 100 % = 50 Hz.
    """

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
