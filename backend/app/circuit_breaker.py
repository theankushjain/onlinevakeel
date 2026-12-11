"""
A small circuit breaker for the self-hosted model endpoints.

When VM02 (embeddings) or VM07 (Qwen) is unreachable, every request paid the
full socket timeout before falling back: 6s on the embedding call and up to
35s on the Hindi path, on every consultation, for an endpoint that was never
going to answer. The breaker remembers a dead endpoint for a cooldown window
and skips it instead, so the fallback is immediate.

No dependency: threading and time only.
"""
import logging
import threading
import time

logger = logging.getLogger(__name__)


class CircuitBreaker:
    def __init__(self, name: str, failure_threshold: int = 2, cooldown_s: float = 120.0):
        self.name = name
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self._lock = threading.Lock()
        self._consecutive_failures = 0
        self._open_until = 0.0

    def allow(self) -> bool:
        """False while the endpoint is known to be down."""
        with self._lock:
            if self._open_until and time.monotonic() < self._open_until:
                return False
            return True

    def record_success(self) -> None:
        with self._lock:
            if self._consecutive_failures or self._open_until:
                logger.info("%s is answering again; circuit closed.", self.name)
            self._consecutive_failures = 0
            self._open_until = 0.0

    def record_failure(self) -> None:
        with self._lock:
            self._consecutive_failures += 1
            if self._consecutive_failures >= self.failure_threshold:
                self._open_until = time.monotonic() + self.cooldown_s
                logger.warning(
                    "%s failed %d times in a row; skipping it for %.0fs.",
                    self.name, self._consecutive_failures, self.cooldown_s,
                )

    @property
    def is_open(self) -> bool:
        with self._lock:
            return bool(self._open_until and time.monotonic() < self._open_until)
