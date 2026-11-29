import asyncio
import json
import logging
import time
from contextlib import suppress
from typing import Any, Callable, Iterable
from urllib.parse import quote

import aiohttp

from .const import (
    BASE_URL,
    COVER_CLOSED_MAX_POSITION,
    DEFAULT_MIN_PERIOD,
    EXTRA_SUBSCRIBED_TAGS,
    FORCE_LOGIN_QUERY,
    GROUP_SUBSCRIPTION_CHUNK_SIZE,
    LIGHT_COLOR_CHANGING_TAG,
    LIGHT_OFF_WHEN_COVER_CLOSED_TAG,
    LIGHT_STATE_TAGS,
    LOGIN_URL,
    PLC_HOUR_TAG,
    PLC_MINUTE_TAG,
    PLC_WEEKDAY_TAG,
    PROJECT_CONFIG_PATH,
    PROJECT_PROPERTY,
    PUMP_MODE_AUTO,
    PUMP_MODE_BACKWASH,
    PUMP_MODE_OFF,
    PUMP_MODE_RINSE,
    PUMP_MODE_SPEED_1,
    PUMP_MODE_SPEED_2,
    PUMP_MODE_SPEED_3,
    PUMP_MODE_VACUUM,
    READ_TAGS_CHUNK_SIZE,
    SCHEDULE_DAY_TAGS,
    SSE_PATH,
    TAG_SUBSCRIPTION_CHUNK_SIZE,
    WRITE_TAGS_CHUNK_SIZE,
    WRITE_TAGS_URL,
)

_LOGGER = logging.getLogger(__name__)


class LeisurePoolAPI:
    """API client for interacting with the Leisure Pool system."""

    def __init__(self, host: str, username: str, password: str) -> None:
        self._host = host
        self._username = username
        self._password = password
        self._base_url = BASE_URL.format(host=host)
        self._headers = {"User-Agent": "LeisurePoolsHomeAssistant/2.0"}
        self._session: aiohttp.ClientSession | None = None
        self._timeout = aiohttp.ClientTimeout(total=30)
        self._stream_timeout = aiohttp.ClientTimeout(total=None, connect=15, sock_read=90)
        self._login_cooldown = 2
        self._last_login_attempt = 0.0
        self._login_info: dict[str, Any] = {}
        self._project_path: str | None = None
        self._web_project_url: str | None = None
        self._config: dict[str, Any] = {}
        self._tag_values: dict[str, Any] = {}
        self._tag_payloads: dict[str, dict[str, Any]] = {}
        self._listeners: set[Callable[[], None]] = set()
        self._sse_task: asyncio.Task | None = None
        self._running = False
        self._sse_client_id: str | None = None
        self._last_pump_mode: str | None = None

    async def _ensure_session(self) -> None:
        if self._session is None or self._session.closed:
            # The controller is typically reached by IP address; aiohttp's default
            # cookie jar rejects cookies from IP hosts unless unsafe=True.
            self._session = aiohttp.ClientSession(
                timeout=self._timeout,
                headers=self._headers,
                cookie_jar=aiohttp.CookieJar(unsafe=True),
            )

    async def async_setup(self) -> bool:
        """Initialize login, project metadata, and the SSE worker."""
        try:
            if not await self.login(force_refresh=True):
                return False

            await self._ensure_project_metadata()
            await self.async_start()
            return True
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Failed to complete Leisure Pool setup for %s", self._host)
            return False

    async def async_start(self) -> None:
        """Start the SSE background task."""
        if self._sse_task and not self._sse_task.done():
            return

        self._running = True
        self._sse_task = asyncio.create_task(self._sse_loop(), name=f"leisure_pools_sse_{self._host}")

    async def close(self) -> None:
        """Close background tasks and the HTTP session."""
        self._running = False
        if self._sse_task:
            self._sse_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._sse_task
            self._sse_task = None

        if self._session and not self._session.closed:
            try:
                await self._request_text("GET", "/cgi/logout", allow_reauth=False)
            except Exception:  # noqa: BLE001
                pass
            await self._session.close()

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register a callback for live state changes."""
        self._listeners.add(listener)

        def remove_listener() -> None:
            self._listeners.discard(listener)

        return remove_listener

    def _notify_listeners(self) -> None:
        for listener in list(self._listeners):
            try:
                listener()
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Error while notifying Leisure Pool listeners")

    async def login(self, force_refresh: bool = False) -> bool:
        """Log in and keep the session cookies."""
        current_time = time.time()
        if not force_refresh and current_time - self._last_login_attempt < self._login_cooldown:
            return bool(self._login_info)

        await self._ensure_session()
        self._last_login_attempt = current_time

        if force_refresh and self._session is not None:
            self._session.cookie_jar.clear()
            self._login_info = {}

        result = await self._login_once(force=False)
        if not result["ok"] and result["status_text"] in {"#e_too_many_users", "#e_re-login_attempt"}:
            result = await self._login_once(force=True)

        if not result["ok"]:
            _LOGGER.error("Login failed: %s", result["body"].strip())
            self._login_info = {}
            return False

        self._login_info = result
        _LOGGER.info("Login successful for %s", self._host)
        return True

    async def _login_once(self, force: bool) -> dict[str, Any]:
        assert self._session is not None
        login_url = LOGIN_URL.format(host=self._host)
        if force:
            login_url += FORCE_LOGIN_QUERY

        payload = {"username": self._username, "password": self._password}
        async with self._session.post(login_url, data=payload, headers=self._headers) as response:
            body = await response.text()
            if response.cookies:
                self._session.cookie_jar.update_cookies(response.cookies)
            parsed = self._parse_login_response(body)
            parsed["body"] = body
            parsed["status_code"] = response.status
            parsed["force"] = force
            return parsed

    def _parse_login_response(self, body: str) -> dict[str, Any]:
        normalized_lines = [line.strip().lower() for line in body.splitlines()]
        token = None
        info: dict[str, Any] = {}
        for line in body.splitlines():
            if line.startswith("IDALToken="):
                token = line.split("=", 1)[1].strip()
            elif line.startswith("INFO="):
                with suppress(json.JSONDecodeError):
                    info = json.loads(line.split("=", 1)[1])

        status_text = next((line for line in normalized_lines if line.startswith("#")), "")
        error_code = next((line for line in normalized_lines if line.startswith("-")), "")
        return {
            "ok": "#s_ok" in normalized_lines and token is not None,
            "token": token,
            "info": info,
            "status_text": status_text,
            "error_code": error_code,
        }

    async def _ensure_project_metadata(self) -> None:
        if self._project_path and self._web_project_url and self._config:
            return

        prop_text = await self._request_text("GET", f"/cgi/getProperties?n=1&it1={PROJECT_PROPERTY}")
        parts = prop_text.split("\t")
        if len(parts) < 3 or parts[1].strip() != "S_OK":
            raise RuntimeError(f"Unable to read project path: {prop_text.strip()}")

        self._project_path = self._normalize_project_path(parts[2].strip())
        self._web_project_url = f"http://{self._host}/{self._project_path}/web/web"
        config_text = await self._request_text("GET", f"/{self._project_path}/{PROJECT_CONFIG_PATH}")
        self._config = json.loads(config_text)

    def _normalize_project_path(self, project_path: str) -> str:
        normalized = project_path.strip().strip("/")
        if normalized.startswith("workspace/"):
            normalized = normalized.split("/", 1)[1]
        return normalized

    async def _request_text(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        data: Any = None,
        allow_reauth: bool = True,
        timeout: aiohttp.ClientTimeout | None = None,
        headers: dict[str, str] | None = None,
    ) -> str:
        await self._ensure_session()
        assert self._session is not None

        url = path if path.startswith("http") else f"http://{self._host}{path}"
        request_headers = dict(self._headers)
        if headers:
            request_headers.update(headers)

        try:
            async with self._session.request(
                method,
                url,
                params=params,
                data=data,
                timeout=timeout or self._timeout,
                headers=request_headers,
            ) as response:
                text = await response.text()
                if response.status == 500 and allow_reauth:
                    _LOGGER.debug("Got HTTP 500 for %s, retrying after fresh login", url)
                    if await self.login(force_refresh=True):
                        return await self._request_text(
                            method,
                            path,
                            params=params,
                            data=data,
                            allow_reauth=False,
                            timeout=timeout,
                            headers=headers,
                        )
                    _LOGGER.error("Fresh login retry failed for %s", url)
                response.raise_for_status()
                return text
        except aiohttp.ClientResponseError:
            raise
        except Exception:
            _LOGGER.exception("Request failed: %s %s", method, url)
            raise

    async def send_request(self, action: str, value: int) -> bool:
        """Send a writeTags request."""
        params = {
            "n": 1,
            "t1": action,
            "v1": value,
            "nocache": int(time.time() * 1000),
        }
        await self._request_text("GET", WRITE_TAGS_URL.format(host=self._host), params=params)
        return True

    async def turn_light_on(self) -> bool:
        await self.send_request("bLightsON.0", 1)
        await self.send_request("bLightsON.0", 0)
        await self.async_read_tags(LIGHT_STATE_TAGS)
        return True

    async def cycle_light_color(self) -> bool:
        await self.send_request("bLightsON.0", 1)
        await asyncio.sleep(1)
        await self.send_request("bLightsON.0", 0)
        await self.async_read_tags(LIGHT_STATE_TAGS)
        return True

    async def turn_light_off(self) -> bool:
        await self.send_request("nLichtKleur.-1", 0)
        # Read back at once: the SSE push can be a second away and a
        # turn_on that follows immediately must not see a stale "on".
        await self.async_read_tags(LIGHT_STATE_TAGS)
        return True

    async def open_cover(self) -> bool:
        await self.send_request("bOpenCover.0", 1)
        await self.send_request("bOpenCover.0", 0)
        return True

    async def close_cover(self) -> bool:
        await self.send_request("bCloseCover.0", 1)
        await self.send_request("bCloseCover.0", 0)
        return True

    async def pulse_cover_unlock(self) -> bool:
        await self.send_request("bUnlockCover.0", 1)
        await self.send_request("bUnlockCover.0", 0)
        return True

    async def async_write_tag(self, tag_name: str, value: int) -> bool:
        """Write a single integer value to a word (numeric) PLC tag.

        The controller expects the ``<tag>.-1`` action form for a direct
        (non-indexed) write, mirroring how the HMI web client writes values.
        After writing, the tag is read back so entity state updates at once
        instead of waiting for the next SSE push.
        """
        await self.send_request(f"{tag_name}.-1", int(value))
        await self.async_read_tags([tag_name])
        return True

    async def async_write_bool(self, tag_name: str, value: bool) -> bool:
        """Write a boolean PLC tag using the ``<tag>.0`` form the HMI uses."""
        await self.send_request(f"{tag_name}.0", 1 if value else 0)
        await self.async_read_tags([tag_name])
        return True

    async def async_pulse_bool(self, tag_name: str) -> bool:
        """Momentarily set a boolean tag (1 then 0), like an HMI push button."""
        await self.send_request(f"{tag_name}.0", 1)
        await self.send_request(f"{tag_name}.0", 0)
        return True

    async def async_write_tags(self, values: dict[str, int]) -> None:
        """Write several word tags, a batch per request, and verify every answer.

        The controller accepts ``n=<k>&t1=..&v1=..&t2=..&v2=..`` and answers
        with a result code per tag. Anything other than ``S_OK`` raises, so a
        caller can report a partial write instead of silently carrying on.
        The written tags are read back afterwards so entity state is fresh.
        """
        items = list(values.items())
        for start in range(0, len(items), WRITE_TAGS_CHUNK_SIZE):
            chunk = items[start : start + WRITE_TAGS_CHUNK_SIZE]
            params: dict[str, Any] = {"n": len(chunk)}
            for index, (tag_name, value) in enumerate(chunk, start=1):
                params[f"t{index}"] = f"{tag_name}.-1"
                params[f"v{index}"] = int(value)
            params["nocache"] = int(time.time() * 1000)
            text = await self._request_text("GET", WRITE_TAGS_URL.format(host=self._host), params=params)
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Unexpected writeTags answer: {text[:200]!r}") from exc
            answers = {item.get("name"): item.get("code") for item in payload.get("tgs", []) if item.get("name")}
            failed = [
                f"{tag_name}: {answers.get(tag_name, 'no answer')}"
                for tag_name, _ in chunk
                if answers.get(tag_name) != "S_OK"
            ]
            if failed:
                raise RuntimeError("Controller refused write of " + ", ".join(failed))
        await self.async_read_tags(list(values))

    async def async_read_tags(self, tag_names: list[str] | tuple[str, ...]) -> dict[str, Any]:
        """Read tag values directly via ``/cgi/readTags.json``.

        This is a synchronous request that does not depend on the SSE
        stream. Values are merged into the local cache and listeners are
        notified when anything changed. Returns ``{tag: value}`` for tags
        that answered ``S_OK``. Failures are logged and return ``{}`` so a
        read never breaks setup or an entity action.
        """
        names = list(tag_names)
        if not names:
            return {}

        result: dict[str, Any] = {}
        changed = False
        # Large reads (the 168-tag week schedule) are split so the request
        # URL stays short enough for the controller's web server.
        for start in range(0, len(names), READ_TAGS_CHUNK_SIZE):
            chunk = names[start : start + READ_TAGS_CHUNK_SIZE]
            params: dict[str, Any] = {"n": len(chunk)}
            for index, tag_name in enumerate(chunk, start=1):
                params[f"t{index}"] = tag_name
            try:
                text = await self._request_text("GET", f"{self._base_url}/cgi/readTags.json", params=params)
                payload = json.loads(text)
            except Exception:  # noqa: BLE001 - never let a read break callers
                _LOGGER.debug("readTags failed for %s", chunk, exc_info=True)
                continue

            for item in payload.get("tgs", []):
                name = item.get("name")
                if not name or item.get("code") != "S_OK":
                    continue
                value = item.get("value")
                result[name] = value
                if self._tag_values.get(name) != value:
                    self._tag_values[name] = value
                    changed = True
        if changed:
            self._notify_listeners()
        return result

    def get_tag_bool(self, tag_name: str) -> bool | None:
        """Return a tag as bool, or None when unknown."""
        value = self._tag_values.get(tag_name)
        if value in (None, ""):
            return None
        try:
            return int(float(value)) != 0
        except (TypeError, ValueError):
            return None

    async def async_set_pump_mode(self, mode: str) -> bool:
        if mode == PUMP_MODE_AUTO:
            await self.send_request("nPompMode.-1", 2)
            self._last_pump_mode = mode
            return True

        if mode == PUMP_MODE_OFF:
            await self.send_request("nPompMode.-1", 1)
            await asyncio.sleep(0.5)
            await self.send_request("nKeuzeManueleSnelheid.-1", 0)
            self._last_pump_mode = mode
            return True

        manual_mode_map = {
            PUMP_MODE_SPEED_1: 1,
            PUMP_MODE_SPEED_2: 2,
            PUMP_MODE_SPEED_3: 3,
            PUMP_MODE_VACUUM: 4,
            PUMP_MODE_BACKWASH: 5,
            PUMP_MODE_RINSE: 6,
        }
        manual_mode = manual_mode_map.get(mode)
        if manual_mode is None:
            raise ValueError(f"Unsupported pump mode: {mode}")

        await self.send_request("nPompMode.-1", 1)
        await asyncio.sleep(0.5)
        await self.send_request("nKeuzeManueleSnelheid.-1", manual_mode)
        self._last_pump_mode = mode
        return True

    def get_tag_value(self, tag_name: str, default: Any = None) -> Any:
        return self._tag_values.get(tag_name, default)

    def get_tag_payload(self, tag_name: str) -> dict[str, Any] | None:
        return self._tag_payloads.get(tag_name)

    def get_all_tag_values(self) -> dict[str, Any]:
        return dict(self._tag_values)

    def get_config(self) -> dict[str, Any]:
        return self._config

    def is_light_on(self) -> bool | None:
        color = self.get_tag_value("nLichtKleur")
        changing = self.get_tag_value("bColorChanging")
        if color is None and changing is None:
            return None
        return bool(changing) or (color not in (None, "", 0, "0"))

    def is_light_color_changing(self) -> bool | None:
        return self.get_tag_bool(LIGHT_COLOR_CHANGING_TAG)

    def is_light_blocked_by_cover(self) -> bool | None:
        """True when the PLC refuses to switch the light on because the cover is closed.

        That is the case when the service option "Verlichting uit bij cover
        toe" is enabled and the cover is closed; the HMI button then does
        nothing either (verified live).
        """
        off_when_closed = self.get_tag_bool(LIGHT_OFF_WHEN_COVER_CLOSED_TAG)
        position = self.get_cover_position()
        if off_when_closed is None or position is None:
            # Unknown position: do not guess from the lock state, that would
            # refuse the light for an open but locked cover.
            return None
        return off_when_closed and position <= COVER_CLOSED_MAX_POSITION

    def get_cover_position(self) -> int | None:
        # Controller reports 0 when the cover is fully retracted (pool open) and
        # 100 when it is fully extended (pool closed). Home Assistant expects
        # the opposite convention (0 = closed, 100 = open), so invert here.
        position = self.get_tag_value("nPositieRolluik")
        if position in (None, ""):
            return None
        try:
            raw_position = float(position)
            if raw_position > 100:
                raw_position = raw_position / 10
            clamped = max(0, min(100, int(round(raw_position))))
            return 100 - clamped
        except (TypeError, ValueError):
            return None

    def is_cover_closed(self) -> bool | None:
        position = self.get_cover_position()
        if position is not None:
            return position <= COVER_CLOSED_MAX_POSITION
        unlocked = self.get_tag_value("bCoverUnlocked")
        if unlocked is None:
            return None
        return not bool(unlocked)

    def get_cover_status(self) -> str:
        position = self.get_cover_position()
        if position is not None:
            if position <= 5:
                return "closed"
            if position >= 95:
                return "open"
            return "partial"

        unlocked = self.get_tag_value("bCoverUnlocked")
        if unlocked is None:
            return "unknown"
        return "unlocked" if bool(unlocked) else "locked"

    def is_cover_unlocked(self) -> bool | None:
        unlocked = self.get_tag_value("bCoverUnlocked")
        if unlocked is None:
            return None
        return bool(unlocked)

    def get_pump_mode(self) -> str | None:
        manual_mode = self.get_tag_value("nKeuzeManueleSnelheid")
        manual_mode_map = {
            1: PUMP_MODE_SPEED_1,
            2: PUMP_MODE_SPEED_2,
            3: PUMP_MODE_SPEED_3,
            4: PUMP_MODE_VACUUM,
            5: PUMP_MODE_BACKWASH,
            6: PUMP_MODE_RINSE,
        }
        try:
            if manual_mode not in (None, "", 0, "0"):
                manual_mode_int = int(float(manual_mode))
                if manual_mode_int in manual_mode_map:
                    return manual_mode_map[manual_mode_int]
        except (TypeError, ValueError):
            pass

        pump_mode = self.get_tag_value("nPompMode")
        try:
            if pump_mode not in (None, "") and int(float(pump_mode)) == 2:
                return PUMP_MODE_AUTO
        except (TypeError, ValueError):
            pass

        pump_status = self.get_tag_value("nStatusPomp")
        try:
            if pump_status not in (None, "") and int(float(pump_status)) == 0:
                return PUMP_MODE_OFF
        except (TypeError, ValueError):
            pass

        return self._last_pump_mode

    async def async_set_cover_unlocked(self, unlocked: bool) -> bool:
        current = self.is_cover_unlocked()
        if current is None or current != unlocked:
            await self.pulse_cover_unlock()
        return True

    # --- Week schedule of the circulation pump ------------------------------

    def get_schedule(self) -> list[list[int | None]]:
        """Return the schedule as ``[plc_weekday][hour]`` with 0 = off, 1-3 = speed.

        Weekday 0 is Sunday, like the PLC clock tag. ``None`` marks an hour
        block the controller has not reported yet.
        """
        schedule: list[list[int | None]] = []
        for day in SCHEDULE_DAY_TAGS:
            row: list[int | None] = []
            for hour in range(24):
                value = self._tag_values.get(f"{day}{hour}")
                if value in (None, ""):
                    row.append(None)
                    continue
                try:
                    row.append(int(float(value)))
                except (TypeError, ValueError):
                    row.append(None)
            schedule.append(row)
        return schedule

    def get_plc_clock(self) -> tuple[int, int, int] | None:
        """Return ``(weekday, hour, minute)`` of the controller clock, weekday 0 = Sunday."""
        try:
            weekday = int(float(self._tag_values.get(PLC_WEEKDAY_TAG)))
            hour = int(float(self._tag_values.get(PLC_HOUR_TAG)))
            minute = int(float(self._tag_values.get(PLC_MINUTE_TAG) or 0))
        except (TypeError, ValueError):
            return None
        if not (0 <= weekday <= 6 and 0 <= hour <= 23):
            return None
        return weekday, hour, max(0, min(59, minute))

    def get_scheduled_speed_value(self) -> int | None:
        """Schedule value (0-3) for the controller's current weekday and hour."""
        clock = self.get_plc_clock()
        if clock is None:
            return None
        weekday, hour, _ = clock
        return self.get_schedule()[weekday][hour]

    def get_next_schedule_change(self) -> tuple[int, int, int] | None:
        """Return ``(weekday, hour, value)`` of the next hour block with another speed."""
        clock = self.get_plc_clock()
        if clock is None:
            return None
        schedule = self.get_schedule()
        weekday, hour, _ = clock
        current = schedule[weekday][hour]
        if current is None:
            return None
        start = weekday * 24 + hour
        for offset in range(1, 7 * 24):
            index = (start + offset) % (7 * 24)
            value = schedule[index // 24][index % 24]
            if value is not None and value != current:
                return index // 24, index % 24, value
        return None

    @staticmethod
    def schedule_blocks(weekday: int, start_hour: int, end_hour: int) -> list[tuple[int, int]]:
        """Inclusive ``(weekday, hour)`` blocks from start to end on the given PLC weekday.

        When the end hour lies before the start hour the range runs past
        midnight: start..23 on ``weekday`` and 0..end on the following day.
        """
        if end_hour >= start_hour:
            return [(weekday, hour) for hour in range(start_hour, end_hour + 1)]
        next_day = (weekday + 1) % 7
        return [(weekday, hour) for hour in range(start_hour, 24)] + [(next_day, hour) for hour in range(0, end_hour + 1)]

    async def async_set_schedule(self, weekdays: Iterable[int], start_hour: int, end_hour: int, value: int) -> None:
        """Set the hour range to ``value`` on each PLC weekday (0 = Sunday).

        A range past midnight continues on the next weekday, so Friday
        22 -> 2 covers Friday 22:00-23:59 and Saturday 00:00-02:59.
        """
        values = {
            f"{SCHEDULE_DAY_TAGS[day]}{hour}": int(value)
            for weekday in weekdays
            for day, hour in self.schedule_blocks(weekday, start_hour, end_hour)
        }
        await self.async_write_tags(values)

    async def async_set_schedule_day(self, weekday: int, values: Iterable[int]) -> None:
        """Replace all 24 hour blocks of one PLC weekday (0 = Sunday)."""
        day_values = [int(value) for value in values]
        if len(day_values) != 24:
            raise ValueError("A day schedule needs exactly 24 values")
        await self.async_write_tags({f"{SCHEDULE_DAY_TAGS[weekday]}{hour}": value for hour, value in enumerate(day_values)})

    async def _sse_loop(self) -> None:
        retry_delay = 5
        while self._running:
            try:
                if not await self.login():
                    await asyncio.sleep(retry_delay)
                    continue

                await self._ensure_project_metadata()
                await self._run_sse_stream()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                _LOGGER.warning("SSE loop error for %s: %s", self._host, exc)
                await asyncio.sleep(retry_delay)

    async def _run_sse_stream(self) -> None:
        assert self._session is not None
        self._sse_client_id = f"{int(time.time() * 1000)}{int(time.monotonic() * 1000) % 1000:03d}"
        sse_url = f"http://{self._host}{SSE_PATH}?id={self._sse_client_id}&minPeriod={DEFAULT_MIN_PERIOD}"
        setup_commands = self._build_sse_setup_commands()

        async with self._session.get(
            sse_url,
            timeout=self._stream_timeout,
            headers={**self._headers, "Accept": "text/event-stream", "Cache-Control": "no-cache"},
        ) as response:
            response.raise_for_status()

            for query in setup_commands:
                await self._request_text("GET", f"{SSE_PATH}?id={self._sse_client_id}&{query}")

            current_event: dict[str, Any] = {"event": "message", "data": []}

            async for raw_line in response.content:
                line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
                if line == "":
                    await self._consume_sse_event(current_event)
                    current_event = {"event": "message", "data": []}
                    continue

                if line.startswith(":"):
                    continue

                field, _, value = line.partition(":")
                value = value.lstrip(" ")
                if field == "data":
                    current_event.setdefault("data", []).append(value)
                else:
                    current_event[field] = value

                if not self._running:
                    break

    async def _consume_sse_event(self, event: dict[str, Any]) -> None:
        if not event.get("data"):
            return

        event_type = event.get("event", "message")
        data = "\n".join(event["data"])
        if event_type != "tags":
            return

        try:
            tags = json.loads(data)
        except json.JSONDecodeError:
            _LOGGER.debug("Ignoring unparsable SSE payload: %s", data)
            return

        changed = False
        for item in tags:
            tag_name = item.get("n")
            tag_payload = item.get("v", {})
            if not tag_name:
                continue

            tag_value = tag_payload.get("v")
            previous_value = self._tag_values.get(tag_name)
            self._tag_values[tag_name] = tag_value
            self._tag_payloads[tag_name] = tag_payload
            if previous_value != tag_value:
                changed = True

        if changed:
            self._notify_listeners()

    def _build_sse_setup_commands(self) -> list[str]:
        commands = ["na=*"]

        groups = list(self._config.get("groups.json", {}).keys())
        for index in range(0, len(groups), GROUP_SUBSCRIPTION_CHUNK_SIZE):
            chunk = groups[index : index + GROUP_SUBSCRIPTION_CHUNK_SIZE]
            parts = [f"ng={len(chunk)}"]
            for item_index, group_name in enumerate(chunk):
                parts.append(f"g{item_index}={quote(group_name, safe='')}")
            commands.append("&".join(parts))

        subscribed_group_tags = {
            tag_name
            for group_conf in self._config.get("groups.json", {}).values()
            for tag_name in group_conf.get("tgs", {})
        }
        extra_tags = [tag for tag in EXTRA_SUBSCRIBED_TAGS if tag not in subscribed_group_tags]
        # Several ``nt=`` commands add up on the controller side; keep each
        # one short so the request URL stays small.
        for start in range(0, len(extra_tags), TAG_SUBSCRIPTION_CHUNK_SIZE):
            chunk = extra_tags[start : start + TAG_SUBSCRIPTION_CHUNK_SIZE]
            parts = [f"nt={len(chunk)}"]
            for item_index, tag_name in enumerate(chunk):
                parts.append(f"t{item_index}={quote(tag_name, safe='')}")
            commands.append("&".join(parts))

        return commands
