"""Each public module must import first, in a fresh interpreter."""
import subprocess
import sys

import pytest


@pytest.mark.parametrize("module", [
    "netrun.ratelimit",
    "netrun.ratelimit.backends",
    "netrun.ratelimit.bucket",
    "netrun.ratelimit.decorators",
    "netrun.ratelimit.middleware",
    "netrun_ratelimit",
])
def test_imports_in_a_fresh_interpreter(module):
    result = subprocess.run([sys.executable, "-W", "ignore", "-c", f"import {module}"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_old_and_new_names_share_exceptions():
    from netrun.ratelimit import RateLimitExceeded as new
    from netrun_ratelimit import RateLimitExceeded as old

    assert new is old
