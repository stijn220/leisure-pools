"""Services for the circulation pump week schedule.

The controller keeps one register per hour block (7 x 24) and reads them
directly, so a service call writes the blocks and the pump follows within
seconds. See ``api.LeisurePoolAPI.async_set_schedule``.
"""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, SCHEDULE_DAY_KEYS, SCHEDULE_SPEED_TO_VALUE, SCHEDULE_VALUE_TO_SPEED

_LOGGER = logging.getLogger(__name__)

SERVICE_SET_PUMP_SCHEDULE = "set_pump_schedule"
SERVICE_SET_PUMP_SCHEDULE_DAY = "set_pump_schedule_day"

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_DAYS = "days"
ATTR_DAY = "day"
ATTR_START_HOUR = "start_hour"
ATTR_END_HOUR = "end_hour"
ATTR_SPEED = "speed"
ATTR_SPEEDS = "speeds"


def _speed_value(value: Any) -> int:
    """Accept a speed option (``uit``, ``speed 1``, ...) or a raw 0-3 and return 0-3."""
    if isinstance(value, bool):
        # YAML turns on/off/yes/no into booleans; int(True) would silently become speed 1.
        raise vol.Invalid(f"invalid speed {value!r}, expected one of {list(SCHEDULE_SPEED_TO_VALUE)}")
    if isinstance(value, str):
        text = value.strip().lower()
        if text in SCHEDULE_SPEED_TO_VALUE:
            return SCHEDULE_SPEED_TO_VALUE[text]
        value = text
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise vol.Invalid(f"invalid speed {value!r}, expected one of {list(SCHEDULE_SPEED_TO_VALUE)}") from exc
    if number not in SCHEDULE_VALUE_TO_SPEED:
        raise vol.Invalid(f"invalid speed {number}, expected 0-3")
    return number


_DAY = vol.All(cv.string, vol.Lower, vol.In(SCHEDULE_DAY_KEYS))
_HOUR = vol.All(vol.Coerce(int), vol.Range(min=0, max=23))

SET_PUMP_SCHEDULE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_DAYS): vol.All(cv.ensure_list, [_DAY], vol.Length(min=1)),
        vol.Required(ATTR_START_HOUR): _HOUR,
        vol.Required(ATTR_END_HOUR): _HOUR,
        vol.Required(ATTR_SPEED): _speed_value,
    }
)

SET_PUMP_SCHEDULE_DAY_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_DAY): _DAY,
        vol.Required(ATTR_SPEEDS): vol.All(cv.ensure_list, [_speed_value], vol.Length(min=24, max=24)),
    }
)


def _get_api(hass: HomeAssistant, call: ServiceCall):
    """Pick the controller the call is for; only ambiguous with several entries."""
    loaded = {entry_id: data["api"] for entry_id, data in hass.data.get(DOMAIN, {}).items() if "api" in data}
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if entry_id:
        if entry_id not in loaded:
            raise ServiceValidationError(f"Leisure Pools config entry {entry_id} is not loaded")
        return loaded[entry_id]
    if not loaded:
        raise ServiceValidationError("No Leisure Pools controller is set up")
    if len(loaded) > 1:
        raise ServiceValidationError("More than one Leisure Pools controller is set up; pass config_entry_id")
    return next(iter(loaded.values()))


def _schedule_response(api) -> ServiceResponse:
    schedule = api.get_schedule()
    return {"schedule": {key: schedule[index] for index, key in enumerate(SCHEDULE_DAY_KEYS)}}


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the schedule services once per Home Assistant run."""
    if hass.services.has_service(DOMAIN, SERVICE_SET_PUMP_SCHEDULE):
        return

    async def handle_set_pump_schedule(call: ServiceCall) -> ServiceResponse:
        api = _get_api(hass, call)
        weekdays = sorted({SCHEDULE_DAY_KEYS.index(day) for day in call.data[ATTR_DAYS]})
        try:
            await api.async_set_schedule(
                weekdays, call.data[ATTR_START_HOUR], call.data[ATTR_END_HOUR], call.data[ATTR_SPEED]
            )
        except Exception as exc:  # noqa: BLE001 - surface controller refusals to the caller
            raise HomeAssistantError(f"Writing the pump schedule failed: {exc}") from exc
        return _schedule_response(api) if call.return_response else None

    async def handle_set_pump_schedule_day(call: ServiceCall) -> ServiceResponse:
        api = _get_api(hass, call)
        weekday = SCHEDULE_DAY_KEYS.index(call.data[ATTR_DAY])
        try:
            await api.async_set_schedule_day(weekday, call.data[ATTR_SPEEDS])
        except Exception as exc:  # noqa: BLE001
            raise HomeAssistantError(f"Writing the pump schedule failed: {exc}") from exc
        return _schedule_response(api) if call.return_response else None

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_PUMP_SCHEDULE,
        handle_set_pump_schedule,
        schema=SET_PUMP_SCHEDULE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_PUMP_SCHEDULE_DAY,
        handle_set_pump_schedule_day,
        schema=SET_PUMP_SCHEDULE_DAY_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
