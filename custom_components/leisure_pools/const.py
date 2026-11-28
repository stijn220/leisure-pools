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
)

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
