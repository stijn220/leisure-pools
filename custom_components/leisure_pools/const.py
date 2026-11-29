DOMAIN = "leisure_pools"
CONF_HOST = "host"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"

BASE_URL = "http://{host}"
LOGIN_URL = f"{BASE_URL}/cgi/login"
WRITE_TAGS_URL = f"{BASE_URL}/cgi/writeTags.json"
SSE_PATH = "/cgi/sse"
PROJECT_PROPERTY = "projectRelativePath"
PROJECT_CONFIG_PATH = "web/web/config/conf.json"
FORCE_LOGIN_QUERY = "?forceLogin=true"

DEFAULT_MIN_PERIOD = 1000
GROUP_SUBSCRIPTION_CHUNK_SIZE = 4
# Single tags are subscribed, read and written in batches so request URLs
# stay well under the controller's limit (verified: 60 tags per readTags,
# multi-tag writeTags answers per tag).
TAG_SUBSCRIPTION_CHUNK_SIZE = 48
READ_TAGS_CHUNK_SIZE = 60
WRITE_TAGS_CHUNK_SIZE = 24

# Week schedule of the circulation pump: one unsignedShort per hour block,
# D1000 + weekday * 24 + hour, weekday 0 = Sunday (the PLC's order, also
# what the clock tag ``Tag5`` reports). Value 0 = off, 1-3 = Speed 1-3.
# The PLC reads these registers directly, no "apply" needed (tested).
SCHEDULE_DAY_TAGS = ("Zondag", "Maandag", "Dinsdag", "Woensdag", "Donderdag", "Vrijdag", "Zaterdag")
SCHEDULE_DAY_KEYS = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
SCHEDULE_TAGS = tuple(f"{day}{hour}" for day in SCHEDULE_DAY_TAGS for hour in range(24))
# PLC clock tags used to evaluate the schedule the way the controller does.
PLC_WEEKDAY_TAG = "Tag5"
PLC_HOUR_TAG = "nHour"
PLC_MINUTE_TAG = "nMinutes"

# Pool light. The PLC only tracks on/off (``nLichtKleur`` 0/1); colours are
# cycled by the lamp itself on every power pulse and are not readable.
LIGHT_OFF_WHEN_COVER_CLOSED_TAG = "bVerlichtingUitBijCoverToe"
LIGHT_MAX_ON_TIME_TAG = "nMaxTijdLEDVerlichting"
LIGHT_COLOR_CHANGING_TAG = "bColorChanging"
# Tags that define the light state; read back right after a light action.
LIGHT_STATE_TAGS = ("nLichtKleur", LIGHT_COLOR_CHANGING_TAG)
# Cover position (HA convention, 100 = open) at or below which it counts as closed.
COVER_CLOSED_MAX_POSITION = 5
LIGHT_TYPE_TAG = "D1553"
LIGHT_TYPES = {0: "rgb_led_24v", 1: "led_transformer", 2: "led_old_uv"}
EXTRA_SUBSCRIBED_TAGS = (
    "nPositieRolluik",
    "bCoverUnlocked",
    "nLichtKleur",
    "bColorChanging",
    "D160",
    # Water temperature (RX probe) shown on the HMI home screen, scaled x0.1.
    "D260",
    # Actual circulation pump speed in percent, scaled x0.1.
    "D614",
    # Configurable manual pump speeds (percent, 5-100).
    "nSnelheid1",
    "nSnelheid2",
    "nSnelheid3",
    # Pump programme settings (service screen): speed % and durations.
    "nSnelheidBackwash",
    "nTijdBackwash",
    "nSnelheidVacuum",
    "nTijdVacuum",
    "nSnelheidNaspoelen",
    "nTijdNaspoelen",
    "nSkimmerSnelheid",
    "nSkimmerTijd",
    "D1544",
    "D1543",
    # Frost protection: temperature (x0.1 C) and pump speed %.
    "D1556",
    "D1557",
    # Pump behaviour flags.
    "D1563",
    "bPompTijdensBewegingCover",
    # Water chemistry setpoints and dosing.
    "nPresetpH",
    "nPresetCl",
    "npHDoseringMode",
    "nClDoseringMode",
    "bChloorshock",
    "bResetMeetkamerAlarmen",
    "nPresetpHChloorshock",
    "nPresetClChloorshock",
    "nMaxTijdChloorshockpH",
    "nMaxTijdChloorshockCl",
    "nDoseerTijdPH",
    "nDoseerTijdRX",
    "nTijdVatPH",
    "nTijdVatRX",
    "nWarningMinWaardepH",
    "nWarningMaxWaardepH",
    "nAlarmMinWaardepH",
    "nAlarmMaxWaardepH",
    "nWarningMinWaardeCl",
    "nWarningMaxWaardeCl",
    "nAlarmMinWaardeCl",
    "nAlarmMaxWaardeCl",
    # Optional equipment presence flags and status.
    "M7600",
    "D6900",
    "D6901",
    "D6903",
    "D6911",
    "D6912",
    "L20",
    "bJetPompGekozen",
    "bUVLampGekozen",
    "bTuiverlichtingGekozen",
    "nBesturingJetPomp",
    "nBesturingUV",
    "nBesturingTuinVerlichting",
    # Device information.
    "sVersiePLC",
    "D5000",
    "D5001",
    "D5002",
    "D5007",
    # Light configuration and type.
    LIGHT_OFF_WHEN_COVER_CLOSED_TAG,
    LIGHT_MAX_ON_TIME_TAG,
    LIGHT_TYPE_TAG,
    # PLC clock, needed to evaluate the week schedule.
    PLC_WEEKDAY_TAG,
    PLC_HOUR_TAG,
    PLC_MINUTE_TAG,
) + SCHEDULE_TAGS

# Configurable pump speed presets. Values are percent (5-100), written
# directly to the PLC with no scaling.
PUMP_SPEED_TAGS = ("nSnelheid1", "nSnelheid2", "nSnelheid3")
PUMP_SPEED_MIN = 5
PUMP_SPEED_MAX = 100

# Presence flags for optional equipment. Entities for these are only
# created when the flag reads 1 on the controller.
HEAT_PUMP_PRESENT_TAG = "M7600"
JET_PUMP_PRESENT_TAG = "bJetPompGekozen"
UV_LAMP_PRESENT_TAG = "bUVLampGekozen"
GARDEN_LIGHT_PRESENT_TAG = "bTuiverlichtingGekozen"

# Device information tags.
PLC_VERSION_TAG = "sVersiePLC"
SERIAL_NUMBER_TAGS = ("D5000", "D5001", "D5002", "D5007")

# Dosing modes. Values are what the HMI writes for each button; the
# redox "-1" option (bypass flow sensor) is deliberately not exposed.
DOSING_MODE_MANUAL = "manual"
DOSING_MODE_LP = "lp_mode"
DOSING_MODE_PROGRAM = "program"
DOSING_MODE_OFF_WINTER = "off_winter"

PH_DOSING_MODE_MAP = {
    DOSING_MODE_MANUAL: 1,
    DOSING_MODE_LP: 2,
    DOSING_MODE_OFF_WINTER: -1,
}
REDOX_DOSING_MODE_MAP = {
    DOSING_MODE_MANUAL: 1,
    DOSING_MODE_LP: 2,
    DOSING_MODE_PROGRAM: 3,
}

LIGHT_ENTITY_UNIQUE_ID = "pool_light"
COVER_ENTITY_UNIQUE_ID = "pool_cover"
LOCK_SWITCH_UNIQUE_ID = "pool_cover_lock"
LIGHT_COLOR_BUTTON_UNIQUE_ID = "pool_light_next_color"
PUMP_MODE_SELECT_UNIQUE_ID = "pool_pump_mode"

PUMP_MODE_AUTO = "auto"
PUMP_MODE_OFF = "uit"
PUMP_MODE_SPEED_1 = "speed 1"
PUMP_MODE_SPEED_2 = "speed 2"
PUMP_MODE_SPEED_3 = "speed 3"
PUMP_MODE_VACUUM = "vacuum"
PUMP_MODE_BACKWASH = "backwash"
PUMP_MODE_RINSE = "rinse"

PUMP_MODE_OPTIONS = (
    PUMP_MODE_AUTO,
    PUMP_MODE_OFF,
    PUMP_MODE_SPEED_1,
    PUMP_MODE_SPEED_2,
    PUMP_MODE_SPEED_3,
    PUMP_MODE_VACUUM,
    PUMP_MODE_BACKWASH,
    PUMP_MODE_RINSE,
)

# Speeds a schedule block can hold; same strings as the Pump Mode select.
SCHEDULE_SPEED_OPTIONS = (PUMP_MODE_OFF, PUMP_MODE_SPEED_1, PUMP_MODE_SPEED_2, PUMP_MODE_SPEED_3)
SCHEDULE_SPEED_TO_VALUE = {option: value for value, option in enumerate(SCHEDULE_SPEED_OPTIONS)}
SCHEDULE_VALUE_TO_SPEED = {value: option for option, value in SCHEDULE_SPEED_TO_VALUE.items()}
