"""Send each bulb its command, check that it followed, and retry if not."""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import Callable
from dataclasses import replace
import logging
import statistics
import time
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    DOMAIN as LIGHT_DOMAIN,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    CONF_BULB_VERIFY_DELAY,
    CONF_COOL_OFFSET,
    CONF_GAMMA,
    CONF_KELVIN_OFFSET,
    CONF_LUMENS,
    CONF_MIN_LEVEL,
    CONF_NO_TRANSITION_ON,
    CONF_REAL_MAX_KELVIN,
    CONF_REAL_MIN_KELVIN,
    CONF_START_LEVEL,
    CONF_WARM_OFFSET,
    CONF_WATTS,
    COOL_POINT_KELVIN,
    DEFAULT_GAMMA,
    DEFAULT_MIN_LEVEL,
    DOMAIN,
    EVENT_MEMBER_DESYNCED,
    EVENT_MEMBER_RESYNCED,
    EXTERNAL_FOLLOW,
    EXTERNAL_RESTORE,
    IDENTIFY_BLINKS,
    IDENTIFY_HALF_PERIOD,
    KELVIN_MISMATCH,
    LATE_STATE_WINDOW,
    LED_LUMENS_PER_WATT,
    RESPONSE_MARGIN,
    RESPONSE_MAX_DELAY,
    RESPONSE_MIN_SAMPLES,
    RESPONSE_SAMPLES,
    SEND_GROUP,
    SEND_UNICAST,
    START_LEVEL_DELAY,
    WARM_POINT_KELVIN,
    WHITE_IN_COLOR_TEMPERATURE,
)
from .distribution import BulbProfile, Distribution, distribute, effective_mode
from .model import (
    BulbTuning,
    LuminaireCapabilities,
    MemberCapabilities,
    MemberCommand,
    Target,
    member_command,
)

_LOGGER = logging.getLogger(__name__)


def _int_or_none(value: Any) -> int | None:
    return None if value is None else int(value)


def _is_available(state: State | None) -> bool:
    return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)


class LuminaireController:
    """Keep the bulbs of one luminaire in the state asked of the luminaire."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        members: list[str],
        verify_delay: float,
        retries: int,
        distribution: Distribution = Distribution.AUTO,
        low_level: bool = True,
        bulbs: dict[str, dict[str, Any]] | None = None,
        external_changes: str = EXTERNAL_RESTORE,
        max_unavailable: int | None = None,
        union: bool = False,
        white_in_color: str = WHITE_IN_COLOR_TEMPERATURE,
        radio_group: str | None = None,
        keep_white: bool = False,
    ) -> None:
        """Initialise the controller; call async_start to begin watching bulbs."""
        self.hass = hass
        self.entry = entry
        self.members = members
        self.verify_delay = verify_delay
        self.retries = retries
        self.distribution = distribution
        self.low_level = low_level
        self.bulb_settings = bulbs or {}
        self.external_changes = external_changes
        self.max_unavailable = max_unavailable
        self.union = union
        self.white_in_color = white_in_color
        self.radio_group = radio_group
        self.keep_white = keep_white
        self._sent_at: dict[str, float] = {}
        self._responses: dict[str, deque[float]] = {}
        self.kelvin_mismatches: dict[str, dict[str, int]] = {}
        self.last_send: str | None = None
        self._overrides: dict[str, float] = {}
        self._identifying: set[str] = set()
        self.levels: dict[str, float | None] = {}
        self.target = Target()
        self.entity_id: str | None = None
        self.commands: dict[str, MemberCommand] = {}
        self.desynced: dict[str, int] = {}
        self._member_caps: dict[str, MemberCapabilities] = {}
        self._capabilities = LuminaireCapabilities.combine([])
        self._listeners: list[Callable[[], None]] = []
        self._verify_task: asyncio.Task[None] | None = None
        self._context: Context | None = None
        self._transition = 0.0
        self._command_time = 0.0
        self._late_corrections: dict[str, int] = {}

    # Capabilities -----------------------------------------------------------

    @property
    def capabilities(self) -> LuminaireCapabilities:
        """Return the luminaire capabilities from the bulbs seen so far."""
        return self._capabilities

    def _refresh_capabilities(self) -> None:
        for member in self.members:
            state = self.hass.states.get(member)
            if _is_available(state):
                self._member_caps[member] = self._read_capabilities(member, state)  # type: ignore[arg-type]
        if self._member_caps:
            self._capabilities = LuminaireCapabilities.combine(
                self._member_caps.values(), self.union
            )

    def _read_capabilities(self, member: str, state: State) -> MemberCapabilities:
        """Read what a bulb can do, with the real range set in its settings."""
        caps = MemberCapabilities.from_attributes(state.attributes)
        settings = self.bulb_settings.get(member, {})
        low = settings.get(CONF_REAL_MIN_KELVIN)
        high = settings.get(CONF_REAL_MAX_KELVIN)
        if caps.color_temp and (low or high):
            caps = replace(
                caps,
                min_kelvin=int(low) if low else caps.min_kelvin,
                max_kelvin=int(high) if high else caps.max_kelvin,
            )
        return caps

    def member_capabilities(self, member: str) -> MemberCapabilities:
        """Return what a bulb can do, as last seen."""
        return self._member_caps.get(member, MemberCapabilities())

    def profiles(self) -> list[BulbProfile]:
        """Return what the distribution needs to know about each bulb."""
        profiles = []
        for member in self.members:
            settings = self.bulb_settings.get(member, {})
            flux = settings.get(CONF_LUMENS)
            if not flux and settings.get(CONF_WATTS):
                flux = settings[CONF_WATTS] * LED_LUMENS_PER_WATT
            profiles.append(
                BulbProfile(
                    dimmable=self.member_capabilities(member).dimmable,
                    flux=flux or None,
                    min_level=settings.get(CONF_MIN_LEVEL, DEFAULT_MIN_LEVEL) / 100,
                    gamma=settings.get(CONF_GAMMA, DEFAULT_GAMMA),
                )
            )
        return profiles

    @property
    def effective_distribution(self) -> Distribution:
        """Return the split actually used, given the known fluxes."""
        return effective_mode(self.distribution, self.profiles())

    @property
    def available_members(self) -> list[str]:
        """Return the bulbs that can receive a command now."""
        return [m for m in self.members if _is_available(self.hass.states.get(m))]

    # Listeners --------------------------------------------------------------

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        """Call update whenever the bulbs or the sync state change."""
        self._listeners.append(update)
        return lambda: self._listeners.remove(update)

    @callback
    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    @callback
    def async_start(self) -> Callable[[], None]:
        """Start watching the bulbs; return the function that stops it."""
        self._refresh_capabilities()
        unsub = async_track_state_change_event(
            self.hass, self.members, self._member_changed
        )

        def stop() -> None:
            unsub()
            self._cancel_verification()

        return stop

    # Commands ---------------------------------------------------------------

    async def async_apply(
        self, target: Target, transition: float | None = None
    ) -> None:
        """Send the target to every bulb, then check and retry in the background."""
        self._cancel_verification()
        self.target = target
        self._transition = transition or 0.0
        self._command_time = time.monotonic()
        self._context = Context()
        self._late_corrections = {}
        self._overrides = {}
        self._sent_at = {}
        self.levels = dict(
            zip(
                self.members,
                distribute(
                    target.brightness / 255,
                    self.profiles(),
                    self.distribution,
                    self.low_level,
                ),
                strict=True,
            )
        )
        self.commands = {
            member: member_command(
                target,
                self.member_capabilities(member),
                self.levels[member],
                transition,
                self.tuning(member),
                self._member_is_on(member),
                self.white_in_color,
                self.keep_white,
            )
            for member in self.members
        }
        await self._send_all()
        self._start_verification()

    @property
    def overrides(self) -> dict[str, float]:
        """Return the bulbs set apart by set_member_level, with their level."""
        return self._overrides

    def _start_verification(self) -> None:
        self._cancel_verification()
        self._verify_task = self.entry.async_create_background_task(
            self.hass, self._verify(), f"luminaire verify {self.entry.entry_id}"
        )

    async def _send_all(self) -> None:
        """Send the commands: once to the radio group when they are all alike."""
        if (command := self._group_command()) is not None:
            self.last_send = SEND_GROUP
            now = time.monotonic()
            for member in self.available_members:
                self._sent_at.setdefault(member, now)
            try:
                await self.hass.services.async_call(
                    LIGHT_DOMAIN,
                    command.service,
                    {ATTR_ENTITY_ID: self.radio_group, **command.data},
                    blocking=True,
                    context=self._context,
                )
            except HomeAssistantError as err:
                _LOGGER.warning("Command to %s failed: %s", self.radio_group, err)
            else:
                return
        self.last_send = SEND_UNICAST
        await asyncio.gather(*(self._send(m) for m in self.available_members))

    def _group_command(self) -> MemberCommand | None:
        """Return the command shared by every available bulb, if there is one.

        A per-bulb level, colour or start level means each bulb needs its own
        command; then the bulbs are sent one by one.
        """
        if not self.radio_group or not _is_available(
            self.hass.states.get(self.radio_group)
        ):
            return None
        commands = [self._live_command(m) for m in self.available_members]
        if not commands:
            return None
        first = commands[0]
        for command in commands:
            if command.start_data is not None or (command.service, command.data) != (
                first.service,
                first.data,
            ):
                return None
        return first

    async def async_set_member_level(
        self, member: str, level: float, transition: float | None = None
    ) -> None:
        """Set one bulb's level until the next command of the luminaire."""
        self._overrides[member] = level
        self.levels[member] = level
        self.commands[member] = self._live_command(member, transition)
        self._command_time = time.monotonic()
        self._late_corrections.pop(member, None)
        await self._send(member, transition)
        self._start_verification()

    async def async_identify(self, member: str) -> None:
        """Blink a bulb so that it can be found, then give it its state back."""
        self._identifying.add(member)
        try:
            for _ in range(IDENTIFY_BLINKS):
                for service, data in (
                    ("turn_on", {ATTR_BRIGHTNESS: 255}),
                    ("turn_off", {}),
                ):
                    await self.hass.services.async_call(
                        LIGHT_DOMAIN,
                        service,
                        {ATTR_ENTITY_ID: member, **data},
                        blocking=True,
                        context=self._context,
                    )
                    await asyncio.sleep(IDENTIFY_HALF_PERIOD)
        finally:
            self._identifying.discard(member)
            self._command_time = time.monotonic()
            await self._send(member)

    async def async_resync(self) -> None:
        """Send the current target to every bulb again."""
        await self.async_apply(self.target)

    def _member_is_on(self, member: str) -> bool:
        state = self.hass.states.get(member)
        return state is not None and state.state == "on"

    def tuning(self, member: str) -> BulbTuning:
        """Return the per-bulb adjustments of a bulb."""
        settings = self.bulb_settings.get(member, {})
        start = settings.get(CONF_START_LEVEL)
        return BulbTuning(
            kelvin_offset=int(settings.get(CONF_KELVIN_OFFSET, 0)),
            no_transition_on=bool(settings.get(CONF_NO_TRANSITION_ON, False)),
            start_level=start / 100 if start else None,
            warm_offset=_int_or_none(settings.get(CONF_WARM_OFFSET)),
            cool_offset=_int_or_none(settings.get(CONF_COOL_OFFSET)),
            warm_kelvin=WARM_POINT_KELVIN,
            cool_kelvin=COOL_POINT_KELVIN,
        )

    # Response times ---------------------------------------------------------

    def learned_delay(self, member: str) -> float | None:
        """Return the delay learned from the bulb's last confirmations."""
        samples = self._responses.get(member)
        if not samples or len(samples) < RESPONSE_MIN_SAMPLES:
            return None
        return min(RESPONSE_MAX_DELAY, statistics.median(samples) * RESPONSE_MARGIN)

    def member_delay(self, member: str) -> float:
        """Return how long to wait for a bulb before checking it."""
        own = self.bulb_settings.get(member, {}).get(CONF_BULB_VERIFY_DELAY)
        delay = float(own) if own else self.verify_delay
        learned = self.learned_delay(member)
        return max(delay, learned) if learned is not None else delay

    def _check_delay(self, members: list[str]) -> float:
        return max((self.member_delay(m) for m in members), default=self.verify_delay)

    @callback
    def _record_response(self, member: str, new: State) -> None:
        """Learn how long the bulb took to confirm, and note a temperature gap."""
        if (sent := self._sent_at.pop(member, None)) is not None:
            elapsed = time.monotonic() - sent - self._transition
            if 0 <= elapsed <= RESPONSE_MAX_DELAY:
                self._responses.setdefault(
                    member, deque(maxlen=RESPONSE_SAMPLES)
                ).append(elapsed)
        command = self.commands.get(member)
        asked = command.data.get(ATTR_COLOR_TEMP_KELVIN) if command else None
        got = new.attributes.get(ATTR_COLOR_TEMP_KELVIN)
        if asked and got and abs(got - asked) > KELVIN_MISMATCH:
            self.kelvin_mismatches[member] = {"sent": asked, "reported": got}
        elif asked and got:
            self.kelvin_mismatches.pop(member, None)

    def _live_command(
        self, member: str, transition: float | None = None
    ) -> MemberCommand:
        """Build a bulb's command now: whether it is off decides the start."""
        target = self.target
        if member in self._overrides:
            target = replace(target, is_on=self._overrides[member] > 0)
        return member_command(
            target,
            self.member_capabilities(member),
            self.levels.get(member, 1.0),
            transition if transition is not None else self._transition or None,
            self.tuning(member),
            self._member_is_on(member),
            self.white_in_color,
            self.keep_white,
        )

    async def _send(self, member: str, transition: float | None = None) -> None:
        command = self.commands.get(member)
        if command is None:
            return
        if command.service == "turn_on":
            command = self._live_command(member, transition)
        try:
            if command.start_data is not None:
                await self.hass.services.async_call(
                    LIGHT_DOMAIN,
                    "turn_on",
                    {ATTR_ENTITY_ID: member, **command.start_data},
                    blocking=True,
                    context=self._context,
                )
                await asyncio.sleep(START_LEVEL_DELAY)
            # Time the first send: a slow bulb may answer it after a retry.
            self._sent_at.setdefault(member, time.monotonic())
            await self.hass.services.async_call(
                LIGHT_DOMAIN,
                command.service,
                {ATTR_ENTITY_ID: member, **command.data},
                blocking=True,
                context=self._context,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Command to %s failed: %s", member, err)

    def _mismatched(self) -> list[str]:
        result = []
        for member, command in self.commands.items():
            state = self.hass.states.get(member)
            if not _is_available(state) or member in self._identifying:
                continue
            if not command.matches(state.state, state.attributes):  # type: ignore[union-attr]
                result.append(member)
        return result

    def _cancel_verification(self) -> None:
        if self._verify_task is not None and not self._verify_task.done():
            self._verify_task.cancel()
        self._verify_task = None

    async def _verify(self) -> None:
        """Wait for the bulbs, retry those off target, then report the rest."""
        # Wait for the slowest bulb, as set or as learned from its answers.
        await asyncio.sleep(
            self._check_delay(self.available_members) + self._transition
        )
        mismatched = self._mismatched()
        for member in self.members:
            if member not in mismatched:
                # Already in state, with no change to time: do not learn from it.
                self._sent_at.pop(member, None)
        attempt = 0
        while mismatched and attempt < self.retries:
            attempt += 1
            _LOGGER.debug("Retry %s for %s", attempt, mismatched)
            await asyncio.gather(*(self._send(m) for m in mismatched))
            await asyncio.sleep(self._check_delay(mismatched))
            mismatched = self._mismatched()
        if mismatched:
            # Grace period before reporting: a late answer is not a desync.
            await asyncio.sleep(self._check_delay(mismatched))
            mismatched = self._mismatched()
        for member in mismatched:
            self._mark_desynced(member, attempt)
        for member in list(self.desynced):
            if member not in mismatched:
                self._mark_resynced(member)
        self._notify()

    # Member state changes ---------------------------------------------------

    @callback
    def _member_changed(self, event: Event[EventStateChangedData]) -> None:
        member = event.data["entity_id"]
        old, new = event.data["old_state"], event.data["new_state"]
        if _is_available(new):
            self._member_caps[member] = self._read_capabilities(member, new)  # type: ignore[arg-type]
            self._capabilities = LuminaireCapabilities.combine(
                self._member_caps.values(), self.union
            )
        command = self.commands.get(member)
        if member in self._identifying:
            command = None
        if command is not None and _is_available(new):
            matches = command.matches(new.state, new.attributes)  # type: ignore[union-attr]
            if matches:
                self._record_response(member, new)  # type: ignore[arg-type]
            if not _is_available(old) and old is not None and not matches:
                # The bulb is back: give it the luminaire's state.
                self._schedule_send(member)
            elif not matches and self._in_late_window() and not self._verifying():
                # A late state that contradicts the last command (e.g. a turn on
                # that arrived after the turn off): correct it.
                count = self._late_corrections.get(member, 0)
                if count < self.retries:
                    self._late_corrections[member] = count + 1
                    self._schedule_send(member)
            elif not matches and not self._verifying():
                self._external_change(member, new)  # type: ignore[arg-type]
            elif matches:
                self._late_corrections.pop(member, None)
                if member in self.desynced:
                    self._mark_resynced(member)
        self._notify()

    @callback
    def _external_change(self, member: str, new: State) -> None:
        """Handle a bulb changed by something else than the luminaire."""
        if self.external_changes == EXTERNAL_RESTORE:
            count = self._late_corrections.get(member, 0)
            if count < self.retries:
                self._late_corrections[member] = count + 1
                _LOGGER.debug(
                    "%s changed outside %s: restoring", member, self.entity_id
                )
                self._schedule_send(member)
        elif self.external_changes == EXTERNAL_FOLLOW:
            target = replace(self.target, is_on=new.state == "on")
            brightness = new.attributes.get(ATTR_BRIGHTNESS)
            if (
                target.is_on
                and brightness
                and self.effective_distribution == Distribution.SAME_LEVEL
            ):
                target.brightness = brightness
            _LOGGER.debug("%s changed outside %s: following", member, self.entity_id)
            self.entry.async_create_background_task(
                self.hass, self.async_apply(target), f"luminaire follow {member}"
            )

    @property
    def is_available(self) -> bool:
        """Tell whether the luminaire is usable, given its unavailable bulbs."""
        available = len(self.available_members)
        if not available:
            return False
        if self.max_unavailable is None:
            return True
        return len(self.members) - available <= self.max_unavailable

    def _verifying(self) -> bool:
        return self._verify_task is not None and not self._verify_task.done()

    def _in_late_window(self) -> bool:
        elapsed = time.monotonic() - self._command_time
        return elapsed < self.verify_delay + self._transition + LATE_STATE_WINDOW

    @callback
    def _schedule_send(self, member: str) -> None:
        self.entry.async_create_background_task(
            self.hass, self._send(member), f"luminaire resend {member}"
        )

    # Sync reporting ---------------------------------------------------------

    def _mark_desynced(self, member: str, retries: int) -> None:
        state = self.hass.states.get(member)
        command = self.commands[member]
        self.desynced[member] = retries
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id(member),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="member_desynced",
            translation_placeholders={
                "luminaire": self.entry.title,
                "member": member,
                "retries": str(retries),
            },
        )
        _LOGGER.warning(
            "%s did not follow %s after %s retries", member, self.entity_id, retries
        )
        self.hass.bus.async_fire(
            EVENT_MEMBER_DESYNCED,
            {
                "luminaire": self.entity_id,
                "member": member,
                "expected": {
                    "state": "on" if command.expected_on else "off",
                    **_brightness(command.expected_brightness),
                },
                "actual": {
                    "state": state.state if state else None,
                    **_brightness(
                        state.attributes.get(ATTR_BRIGHTNESS) if state else None
                    ),
                },
                "retries": retries,
            },
        )

    def _mark_resynced(self, member: str) -> None:
        self.desynced.pop(member, None)
        ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(member))
        self.hass.bus.async_fire(
            EVENT_MEMBER_RESYNCED, {"luminaire": self.entity_id, "member": member}
        )

    def _issue_id(self, member: str) -> str:
        return f"desynced_{self.entry.entry_id}_{member}"

    @callback
    def async_clear_issues(self) -> None:
        """Remove the repairs raised for this luminaire's bulbs."""
        for member in self.members:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(member))

    def diagnostics(self) -> dict[str, Any]:
        """Return the controller state for diagnostics."""
        return {
            "target": self.target.__dict__,
            "capabilities": {
                "color_modes": sorted(self._capabilities.color_modes),
                "min_kelvin": self._capabilities.min_kelvin,
                "max_kelvin": self._capabilities.max_kelvin,
            },
            "commands": {
                member: {"service": c.service, "data": c.data}
                for member, c in self.commands.items()
            },
            "distribution": self.effective_distribution,
            "radio_group": self.radio_group,
            "keep_white": self.keep_white,
            "check_delays": {m: round(self.member_delay(m), 2) for m in self.members},
            "response_times": {
                m: {
                    "median": round(statistics.median(samples), 2),
                    "samples": len(samples),
                }
                for m, samples in self._responses.items()
                if samples
            },
            "kelvin_mismatches": self.kelvin_mismatches,
            "last_send": self.last_send,
            "overrides": self._overrides,
            "levels": self.levels,
            "desynced": self.desynced,
            "verifying": self._verifying(),
        }


def _brightness(value: int | None) -> dict[str, int]:
    return {} if value is None else {ATTR_BRIGHTNESS: value}
