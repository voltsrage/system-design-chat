"""Evolution tier progression logic for simulator sessions."""

from __future__ import annotations


class SimulatorService:
    """State machine that controls evolution tier advancement."""

    MAX_TIER = 4

    def should_advance_tier(self, advance_tier_flag: bool, current_tier: int) -> bool:
        """Return True when session can advance to the next tier."""
        return bool(advance_tier_flag) and current_tier < self.MAX_TIER

    def next_tier(self, current_tier: int) -> int:
        """Return the next tier bounded by maximum tier."""
        return min(current_tier + 1, self.MAX_TIER)

