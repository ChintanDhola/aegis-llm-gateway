import time

from app.resiliency.circuit_breaker import CircuitBreaker, CircuitState


def test_circuit_opens_after_threshold_and_recovers():
    cb = CircuitBreaker(failure_threshold=2, recovery_seconds=0.15)
    assert cb.state == CircuitState.CLOSED
    assert cb.allow_request() is True

    cb.record_failure()
    assert cb.state == CircuitState.CLOSED

    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    assert cb.allow_request() is False

    time.sleep(0.18)
    assert cb.state == CircuitState.HALF_OPEN
    assert cb.allow_request() is True

    cb.record_success()
    assert cb.state == CircuitState.CLOSED
