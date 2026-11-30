"""Sensors: plan usage (5-hour and weekly windows) as reported by Claude Code."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, UTC
import time
from typing import Any

from homeassistant.components.sensor import (SensorDeviceClass, SensorEntity, SensorEntityDescription,
                                             SensorStateClass)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import AgentHostConfigEntry
from .entity import AgentHostEntity


def _limit(usage: dict[str, Any], window: str, field: str) -> Any:
    return ((usage.get("rate_limits") or {}).get(window) or {}).get(field)


def _credit(usage: dict[str, Any], field: str) -> Any:
    credits = usage.get("credits") or []
    return credits[0].get(field) if credits else None


def _ts(value: Any) -> datetime | None:
    return datetime.fromtimestamp(value, UTC) if isinstance(value, int | float) else None


@dataclass(frozen=True, kw_only=True)
class AgentHostSensorDescription(SensorEntityDescription):
    value: Callable[[dict[str, Any]], Any]
    source: str = "usage"
    attributes: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    # usage values go unavailable when the add-on only repeats old values (stale) for longer than STALE_AFTER
    hide_when_stale: bool = True


STALE_AFTER = 1800  # seconds; the add-on polls the usage API every 5 minutes


def _stale(usage: dict[str, Any]) -> bool:
    """The add-on repeats the last good values after an error; too old ones are not shown as current."""
    updated = usage.get("updated_at")
    return bool(usage.get("stale")) and (not isinstance(updated, int | float) or time.time() - updated > STALE_AFTER)


DESCRIPTIONS = (
    # plan of the sign-in: pro, max_5x, max_20x, max (5x/20x unknown), team, ...; multiplier relative to Pro
    AgentHostSensorDescription(key="plan", source="status", icon="mdi:card-account-details-outline",
                               value=lambda s: (s.get("plan") or {}).get("plan"),
                               attributes=lambda s: {k: (s.get("plan") or {}).get(k)
                                                     for k in ("multiplier", "subscription", "tier")}),
    AgentHostSensorDescription(key="usage_5h", native_unit_of_measurement=PERCENTAGE,
                               state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=0,
                               value=lambda u: _limit(u, "five_hour", "used_percentage")),
    AgentHostSensorDescription(key="usage_week", native_unit_of_measurement=PERCENTAGE,
                               state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=0,
                               value=lambda u: _limit(u, "seven_day", "used_percentage")),
    AgentHostSensorDescription(key="reset_5h", device_class=SensorDeviceClass.TIMESTAMP,
                               value=lambda u: _ts(_limit(u, "five_hour", "resets_at"))),
    AgentHostSensorDescription(key="reset_week", device_class=SensorDeviceClass.TIMESTAMP,
                               value=lambda u: _ts(_limit(u, "seven_day", "resets_at"))),
    AgentHostSensorDescription(key="credit_used", native_unit_of_measurement="USD",
                               device_class=SensorDeviceClass.MONETARY, suggested_display_precision=2,
                               value=lambda u: _credit(u, "used")),
    AgentHostSensorDescription(key="credit_remaining", native_unit_of_measurement="USD",
                               device_class=SensorDeviceClass.MONETARY, suggested_display_precision=2,
                               value=lambda u: _credit(u, "remaining")),
    AgentHostSensorDescription(key="credit_limit", native_unit_of_measurement="USD",
                               device_class=SensorDeviceClass.MONETARY, entity_category=EntityCategory.DIAGNOSTIC,
                               value=lambda u: _credit(u, "limit")),
    AgentHostSensorDescription(key="credit_reset", device_class=SensorDeviceClass.TIMESTAMP,
                               entity_category=EntityCategory.DIAGNOSTIC,
                               value=lambda u: _ts(_credit(u, "resets_at"))),
    AgentHostSensorDescription(key="usage_source", entity_category=EntityCategory.DIAGNOSTIC,
                               device_class=SensorDeviceClass.ENUM, options=["statusline", "api"],
                               value=lambda u: u.get("source"), hide_when_stale=False),
    # time of the last successful fetch; stays available and says whether the values are stale and why
    AgentHostSensorDescription(key="usage_updated", device_class=SensorDeviceClass.TIMESTAMP,
                               entity_category=EntityCategory.DIAGNOSTIC,
                               value=lambda u: _ts(u.get("updated_at")), hide_when_stale=False,
                               attributes=lambda u: {"stale": bool(u.get("stale")), "error": u.get("error")}),
)


async def async_setup_entry(hass: HomeAssistant, entry: AgentHostConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(AgentHostSensor(entry.runtime_data, d) for d in DESCRIPTIONS)


class AgentHostSensor(AgentHostEntity, SensorEntity):
    entity_description: AgentHostSensorDescription

    def __init__(self, coordinator, description: AgentHostSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        d = self.entity_description
        if d.source == "usage" and d.hide_when_stale and _stale(self.coordinator.data["usage"]):
            return False
        return super().available

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.coordinator.data[self.entity_description.source])

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        attrs = self.entity_description.attributes
        return attrs(self.coordinator.data[self.entity_description.source]) if attrs else None
