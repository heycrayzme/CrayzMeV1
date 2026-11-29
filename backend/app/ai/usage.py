"""Concurrency-safe AI usage tracking and conservative daily spending reservations."""

import threading
from datetime import UTC, datetime
from decimal import Decimal

# Conservative upper-bound estimated cost per request in INR when provider pricing is unknown.
CONSERVATIVE_REQUEST_COST_INR = Decimal("1.50")


class AIUsageLimitExceededError(Exception):
    """Raised when daily user request cap or platform budget cap is reached."""


class AIUsageTracker:
    """Thread-safe daily per-user request counter and conservative INR budget tracker."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._day_key: str = self._today_key()
        self._user_counts: dict[str, int] = {}
        self._spent_inr: Decimal = Decimal("0.00")

    @staticmethod
    def _today_key() -> str:
        return datetime.now(UTC).strftime("%Y-%m-%d")

    def _rollover_if_needed(self) -> None:
        today = self._today_key()
        if today != self._day_key:
            self._day_key = today
            self._user_counts.clear()
            self._spent_inr = Decimal("0.00")

    def reserve(
        self,
        *,
        actor_key: str,
        daily_budget_inr: Decimal,
        max_requests_per_user_per_day: int,
        estimated_cost_inr: Decimal = CONSERVATIVE_REQUEST_COST_INR,
    ) -> None:
        """Atomically reserve one request slot and conservative budget or raise."""
        if estimated_cost_inr <= 0:
            estimated_cost_inr = CONSERVATIVE_REQUEST_COST_INR
        with self._lock:
            self._rollover_if_needed()
            used = self._user_counts.get(actor_key, 0)
            if used >= max_requests_per_user_per_day:
                raise AIUsageLimitExceededError("Daily per-user AI request limit reached.")
            if self._spent_inr + estimated_cost_inr > daily_budget_inr:
                raise AIUsageLimitExceededError("Daily platform AI budget limit reached.")
            self._user_counts[actor_key] = used + 1
            self._spent_inr += estimated_cost_inr

    def reset(self) -> None:
        with self._lock:
            self._user_counts.clear()
            self._spent_inr = Decimal("0.00")
