from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import EntityCategory

from .const import (
    DOMAIN,
    HEAT_PUMP_PRESENT_TAG,
    LIGHT_TYPE_TAG,
    LIGHT_TYPES,
    SCHEDULE_DAY_KEYS,
    SCHEDULE_SPEED_OPTIONS,
    SCHEDULE_VALUE_TO_SPEED,
)
from .entity import LeisurePoolEntity
from .messages import get_alarm_message, get_banner_message


ValueFn = Callable[[Any], Any]


@dataclass(frozen=True, kw_only=True)
class LeisurePoolSensorDescription(SensorEntityDescription):
    value_fn: ValueFn
    code_tag: str | None = None


SENSOR_DESCRIPTIONS = (
    LeisurePoolSensorDescription(
        key="pool_ph",
        name="pH",
        value_fn=lambda api: _scaled_value(api.get_tag_value("nMetingpH"), 100),
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        icon="mdi:ph",
    ),
    LeisurePoolSensorDescription(
        key="pool_redox",
        name="Redox",
        value_fn=lambda api: _coerce_int(api.get_tag_value("nMetingCl")),
        native_unit_of_measurement="mV",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:test-tube",
    ),
    LeisurePoolSensorDescription(
        key="motor_speed",
        name="Motor Speed",
        value_fn=lambda api: _scaled_value(api.get_tag_value("D160"), 100),
        native_unit_of_measurement="Hz",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        icon="mdi:engine",
    ),
    LeisurePoolSensorDescription(
        key="water_temperature",
        name="Water Temperature",
        value_fn=lambda api: _scaled_value(api.get_tag_value("D260"), 10),
        native_unit_of_measurement="°C",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:pool-thermometer",
    ),
    LeisurePoolSensorDescription(
        key="pump_speed_percent",
        name="Pump Speed",
        value_fn=lambda api: _scaled_value(api.get_tag_value("D614"), 10),
        native_unit_of_measurement="%",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:pump",
    ),
    LeisurePoolSensorDescription(
        key="ph_dosing_minutes",
        name="pH Dosing Minutes",
        value_fn=lambda api: _coerce_int(api.get_tag_value("nDoseerTijdPH")),
        native_unit_of_measurement="min",
        state_class=SensorStateClass.TOTAL,
        icon="mdi:ph",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LeisurePoolSensorDescription(
        key="redox_dosing_minutes",
        name="Redox Dosing Minutes",
        value_fn=lambda api: _coerce_int(api.get_tag_value("nDoseerTijdRX")),
        native_unit_of_measurement="min",
        state_class=SensorStateClass.TOTAL,
        icon="mdi:test-tube",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LeisurePoolSensorDescription(
        key="ph_container_minutes",
        name="pH Container Minutes",
        value_fn=lambda api: _coerce_int(api.get_tag_value("nTijdVatPH")),
        native_unit_of_measurement="min",
        state_class=SensorStateClass.TOTAL,
        icon="mdi:cup-water",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LeisurePoolSensorDescription(
        key="redox_container_minutes",
        name="Redox Container Minutes",
        value_fn=lambda api: _coerce_int(api.get_tag_value("nTijdVatRX")),
        native_unit_of_measurement="min",
        state_class=SensorStateClass.TOTAL,
        icon="mdi:cup-water",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LeisurePoolSensorDescription(
        key="pool_alarm_banner",
        name="Alarm Banner",
        value_fn=lambda api: get_alarm_message(_coerce_int(api.get_tag_value("nBannerAlarmen"))),
        code_tag="nBannerAlarmen",
        icon="mdi:alert",
    ),
    LeisurePoolSensorDescription(
        key="pool_process_banner",
        name="Process Banner",
        value_fn=lambda api: get_banner_message(_coerce_int(api.get_tag_value("nBannerProces"))),
        code_tag="nBannerProces",
        icon="mdi:waves",
    ),
    LeisurePoolSensorDescription(
        key="light_state",
        name="Light State",
        value_fn=lambda api: _bool_to_state(api.is_light_on(), "on", "off"),
        device_class=SensorDeviceClass.ENUM,
        options=["on", "off"],
        icon="mdi:lightbulb",
    ),
    LeisurePoolSensorDescription(
        key="light_color",
        name="Light Color",
        value_fn=lambda api: _coerce_number(api.get_tag_value("nLichtKleur")),
        icon="mdi:palette",
    ),
    LeisurePoolSensorDescription(
        key="light_type",
        name="Light Type",
        value_fn=lambda api: _light_type(api),
        device_class=SensorDeviceClass.ENUM,
        options=list(LIGHT_TYPES.values()),
        icon="mdi:lightbulb-group-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LeisurePoolSensorDescription(
        key="cover_state",
        name="Cover State",
        value_fn=lambda api: api.get_cover_status(),
        device_class=SensorDeviceClass.ENUM,
        options=["open", "closed", "partial", "locked", "unlocked", "unknown"],
        icon="mdi:garage",
    ),
    LeisurePoolSensorDescription(
        key="cover_position",
        name="Cover Position",
        value_fn=lambda api: api.get_cover_position(),
        native_unit_of_measurement="%",
        icon="mdi:garage-open",
    ),
    LeisurePoolSensorDescription(
        key="cover_unlocked",
        name="Cover Lock",
        value_fn=lambda api: _bool_to_state(_coerce_bool(api.get_tag_value("bCoverUnlocked")), "unlocked", "locked"),
        device_class=SensorDeviceClass.ENUM,
        options=["unlocked", "locked"],
        icon="mdi:lock-open-variant",
    ),
)


def _light_type(api) -> str | None:
    """Lamp type selected on the service screen (RGB 24 V, LED with transformer, old LED)."""
    code = _coerce_int(api.get_tag_value(LIGHT_TYPE_TAG))
    return LIGHT_TYPES.get(code) if code is not None else None


_HEAT_PUMP_MODES = {0: "cooling", 1: "heating", 2: "auto"}


def _heat_pump_mode(api) -> str | None:
    code = _coerce_int(api.get_tag_value("D6912"))
    return _HEAT_PUMP_MODES.get(code) if code is not None else None


# Only created when the controller reports a heat pump fitted (M7600 == 1).
HEAT_PUMP_SENSOR_DESCRIPTIONS = (
    LeisurePoolSensorDescription(
        key="heat_pump_temperature",
        name="Heat Pump Temperature",
        value_fn=lambda api: _scaled_value(api.get_tag_value("D6901"), 10),
        native_unit_of_measurement="°C",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:heat-pump",
    ),
    LeisurePoolSensorDescription(
        key="heat_pump_setpoint",
        name="Heat Pump Setpoint",
        value_fn=lambda api: _scaled_value(api.get_tag_value("D6900"), 10),
        native_unit_of_measurement="°C",
        device_class=SensorDeviceClass.TEMPERATURE,
        suggested_display_precision=1,
        icon="mdi:thermostat",
    ),
    LeisurePoolSensorDescription(
        key="heat_pump_compressor",
        name="Heat Pump Compressor",
        value_fn=lambda api: _scaled_value(api.get_tag_value("D6903"), 10),
        native_unit_of_measurement="%",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:heat-pump-outline",
    ),
    LeisurePoolSensorDescription(
        key="heat_pump_mode",
        name="Heat Pump Mode",
        value_fn=_heat_pump_mode,
        device_class=SensorDeviceClass.ENUM,
        options=list(_HEAT_PUMP_MODES.values()),
        icon="mdi:sun-snowflake-variant",
    ),
)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up Leisure Pool sensors."""
    data = hass.data[DOMAIN][config_entry.entry_id]
    api = data["api"]
    descriptions = list(SENSOR_DESCRIPTIONS)
    # Heat pump sensors only exist when the controller reports one fitted.
    if api.get_tag_bool(HEAT_PUMP_PRESENT_TAG):
        descriptions.extend(HEAT_PUMP_SENSOR_DESCRIPTIONS)
    entities: list[SensorEntity] = [
        LeisurePoolSensor(api=api, entry_id=config_entry.entry_id, description=description) for description in descriptions
    ]
    entities.append(PoolScheduledPumpSpeedSensor(api=api, entry_id=config_entry.entry_id))
    async_add_entities(entities)


class LeisurePoolSensor(LeisurePoolEntity, SensorEntity):
    """Sensor backed by the live Leisure Pool SSE cache."""

    def __init__(self, api, entry_id: str, description: LeisurePoolSensorDescription) -> None:
        super().__init__(api, entry_id)
        self.entity_description = description
        self._attr_unique_id = f"{entry_id}_pool_{description.key}"
        self._attr_name = description.name
        self._attr_native_unit_of_measurement = description.native_unit_of_measurement
        self._attr_icon = description.icon

    @property
    def native_value(self):
        return self.entity_description.value_fn(self._api)

    @property
    def extra_state_attributes(self):
        code_tag = self.entity_description.code_tag
        if not code_tag:
            return None

        code = _coerce_int(self._api.get_tag_value(code_tag))
        if code is None:
            return None

        return {"code": code}


class PoolScheduledPumpSpeedSensor(LeisurePoolEntity, SensorEntity):
    """Pump speed the week schedule asks for at the controller's current time.

    State and attributes follow the PLC clock (``nHour``/``Tag5``), not the
    Home Assistant clock, so they match what the controller actually does
    even when its clock drifts. ``monday`` .. ``sunday`` hold the 24 hour
    blocks as 0 (off) / 1-3 (speed), the values the HMI time table shows.
    Change them with the ``leisure_pools.set_pump_schedule`` service.

    Only the controller's weekday and hour are exposed, not the minute:
    attributes then change at most hourly, so the recorder is not asked to
    store a new copy of the 7 x 24 table every minute.
    """

    _attr_name = "Scheduled Pump Speed"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(SCHEDULE_SPEED_OPTIONS)
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, api, entry_id: str) -> None:
        super().__init__(api, entry_id)
        self._attr_unique_id = f"{entry_id}_pool_scheduled_pump_speed"

    @property
    def native_value(self) -> str | None:
        value = self._api.get_scheduled_speed_value()
        return SCHEDULE_VALUE_TO_SPEED.get(value) if value is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attributes: dict[str, Any] = {}
        clock = self._api.get_plc_clock()
        if clock is not None:
            weekday, hour, _ = clock
            attributes["plc_weekday"] = SCHEDULE_DAY_KEYS[weekday]
            attributes["plc_hour"] = hour
        next_change = self._api.get_next_schedule_change()
        if next_change is not None:
            weekday, hour, value = next_change
            attributes["next_change"] = f"{SCHEDULE_DAY_KEYS[weekday]} {hour:02d}:00"
            attributes["next_speed"] = SCHEDULE_VALUE_TO_SPEED.get(value, value)
        schedule = self._api.get_schedule()
        attributes["scheduled_hours_per_week"] = sum(1 for row in schedule for value in row if value)
        for index, key in enumerate(SCHEDULE_DAY_KEYS):
            attributes[key] = schedule[index]
        return attributes


def _coerce_number(value: Any) -> int | float | None:
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number.is_integer() else number


def _scaled_value(value: Any, divisor: int) -> float | None:
    number = _coerce_number(value)
    if number is None:
        return None
    return round(float(number) / divisor, 2)


def _coerce_int(value: Any) -> int | None:
    number = _coerce_number(value)
    if number is None:
        return None
    return int(round(float(number)))


def _coerce_bool(value: Any) -> bool | None:
    if value in (None, ""):
        return None
    return bool(value)


def _bool_to_state(value: bool | None, true_state: str, false_state: str) -> str | None:
    if value is None:
        return None
    return true_state if value else false_state
