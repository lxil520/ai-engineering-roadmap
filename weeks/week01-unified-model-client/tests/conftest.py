from __future__ import annotations

import os

import pytest


def live_tests_enabled() -> bool:
    return os.getenv("RUN_LIVE_TESTS") == "1"


live_test = pytest.mark.skipif(
    not live_tests_enabled(),
    reason="set RUN_LIVE_TESTS=1 to run tests against real providers",
)
