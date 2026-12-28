"""High-precision drift-free study session engine for Chrona."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from chrona_timer.config import Settings


class Phase(str, Enum):
    FOCUS = "focus"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


@dataclass(frozen=True)
class CompletionEvent:
    completed_phase: Phase
    duration_minutes: int
    next_phase: Phase
    next_cycle_index: int
    auto_started: bool


class SessionEngine:
    """Monotonic-clock focus timer supporting direct phase selection and cycle tracking."""

    def __init__(
        self,
        settings: Settings,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._clock = clock

        self.phase: Phase = Phase.FOCUS
        self.current_round: int = 1
        self.total_seconds: float = float(settings.focus_minutes * 60)
        self.remaining_seconds: float = self.total_seconds
        self.is_running: bool = False

        self._end_monotonic: Optional[float] = None
        self._last_whole_second: int = int(self.remaining_seconds)

    @property
    def rounds_total(self) -> int:
        return self._settings.rounds_before_long_break

    @property
    def has_started(self) -> bool:
        return self.remaining_seconds < self.total_seconds - 0.5

    def duration_for(self, phase: Phase) -> int:
        if phase == Phase.SHORT_BREAK:
            return self._settings.short_break_minutes
        if phase == Phase.LONG_BREAK:
            return self._settings.long_break_minutes
        return self._settings.focus_minutes

    def progress(self) -> float:
        """Remaining fraction in [0.0, 1.0]."""
        if self.total_seconds <= 0:
            return 0.0
        return max(0.0, min(1.0, self.remaining_seconds / self.total_seconds))

    def formatted_time(self) -> str:
        secs = max(0, int(math.ceil(self.remaining_seconds - 1e-6)))
        hours, rem = divmod(secs, 3600)
        minutes, seconds = divmod(rem, 60)
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def start(self) -> None:
        if self.is_running:
            return
        if self.remaining_seconds <= 0:
            self.remaining_seconds = self.total_seconds
        self._end_monotonic = self._clock() + self.remaining_seconds
        self.is_running = True
        self._last_whole_second = int(math.ceil(self.remaining_seconds))

    def pause(self) -> None:
        if not self.is_running:
            return
        self._sync_remaining()
        self._end_monotonic = None
        self.is_running = False

    def toggle(self) -> bool:
        if self.is_running:
            self.pause()
        else:
            self.start()
        return self.is_running

    def select_phase(self, phase: Phase) -> None:
        """Switch directly to a specific phase and reset its timer cleanly."""
        self.phase = phase
        self.reset_current()

    def reset_current(self) -> None:
        self.is_running = False
        self._end_monotonic = None
        self.total_seconds = float(self.duration_for(self.phase) * 60)
        self.remaining_seconds = self.total_seconds
        self._last_whole_second = int(self.remaining_seconds)

    def reset_cycle(self) -> None:
        self.phase = Phase.FOCUS
        self.current_round = 1
        self.reset_current()

    def skip(self) -> Phase:
        self.is_running = False
        self._end_monotonic = None
        self._advance_phase_state()
        self.total_seconds = float(self.duration_for(self.phase) * 60)
        self.remaining_seconds = self.total_seconds
        self._last_whole_second = int(self.remaining_seconds)
        return self.phase

    def apply_settings(self, settings: Settings) -> None:
        self._settings = settings
        if self.current_round > self._settings.rounds_before_long_break:
            self.current_round = self._settings.rounds_before_long_break

        new_total = float(self.duration_for(self.phase) * 60)
        if not self.is_running:
            if abs(self.remaining_seconds - self.total_seconds) < 0.5 or self.remaining_seconds > new_total:
                self.remaining_seconds = new_total
            self.total_seconds = new_total
            self._last_whole_second = int(math.ceil(self.remaining_seconds))
        else:
            self._sync_remaining()
            self.total_seconds = new_total
            if self.remaining_seconds > new_total:
                self.remaining_seconds = new_total
                self._end_monotonic = self._clock() + self.remaining_seconds

    def tick(self) -> tuple[Optional[CompletionEvent], bool]:
        if not self.is_running or self._end_monotonic is None:
            return None, False

        self._sync_remaining()
        current_whole = max(0, int(math.ceil(self.remaining_seconds - 1e-6)))
        second_changed = current_whole != self._last_whole_second
        self._last_whole_second = current_whole

        if self.remaining_seconds > 0:
            return None, second_changed

        completed = self.phase
        completed_mins = self.duration_for(completed)
        self.is_running = False
        self._end_monotonic = None

        self._advance_phase_state()
        self.total_seconds = float(self.duration_for(self.phase) * 60)
        self.remaining_seconds = self.total_seconds
        self._last_whole_second = int(self.remaining_seconds)

        auto_start = (
            self._settings.auto_start_focus
            if self.phase == Phase.FOCUS
            else self._settings.auto_start_breaks
        )
        if auto_start:
            self.start()

        event = CompletionEvent(
            completed_phase=completed,
            duration_minutes=completed_mins,
            next_phase=self.phase,
            next_cycle_index=self.current_round,
            auto_started=auto_start,
        )
        return event, True

    def _sync_remaining(self) -> None:
        if self._end_monotonic is not None:
            self.remaining_seconds = max(0.0, self._end_monotonic - self._clock())

    def _advance_phase_state(self) -> None:
        if self.phase == Phase.FOCUS:
            if self.current_round >= self._settings.rounds_before_long_break:
                self.phase = Phase.LONG_BREAK
            else:
                self.phase = Phase.SHORT_BREAK
        elif self.phase == Phase.SHORT_BREAK:
            self.phase = Phase.FOCUS
            self.current_round = min(self.current_round + 1, self._settings.rounds_before_long_break)
        else:
            self.phase = Phase.FOCUS
            self.current_round = 1
