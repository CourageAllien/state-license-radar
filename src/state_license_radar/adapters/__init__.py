"""State adapter registry."""

from __future__ import annotations

from state_license_radar.adapters.base import AdapterError, StateAdapter
from state_license_radar.adapters.california_dca import CaliforniaDCAAdapter
from state_license_radar.adapters.florida_dbpr import FloridaDBPRAdapter
from state_license_radar.adapters.texas_tdlr import TexasTDLRAdapter

ADAPTERS: dict[str, type[StateAdapter]] = {
    "FL": FloridaDBPRAdapter,
    "TX": TexasTDLRAdapter,
    "CA": CaliforniaDCAAdapter,
}

STATE_ALIASES = {
    "FL": "FL",
    "FLORIDA": "FL",
    "TX": "TX",
    "TEXAS": "TX",
    "CA": "CA",
    "CALIFORNIA": "CA",
    "ALL": "ALL",
}


def resolve_states(value: str) -> list[str]:
    key = (value or "ALL").strip().upper()
    resolved = STATE_ALIASES.get(key)
    if not resolved:
        raise AdapterError(f"Unsupported state '{value}'. Use FL, TX, CA, or ALL.")
    if resolved == "ALL":
        return ["FL", "TX", "CA"]
    return [resolved]


def get_adapter(state: str) -> StateAdapter:
    code = resolve_states(state)[0]
    return ADAPTERS[code]()
