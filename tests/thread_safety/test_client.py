import http.client
import random
import sys
import sysconfig
import threading
import time
from collections import Counter

import pytest

from openaq import OpenAQ
from openaq.core.exceptions import HTTPRateLimitError, RateLimitError
from openaq.core.transport import Response

API_KEY = "a" * 64


def make_response(headers):
    msg = http.client.HTTPMessage()
    msg["Content-Type"] = "application/json"
    for k, v in headers.items():
        msg[k] = str(v)
    return Response(200, b"{}", msg)


class FakeRateLimitedServer:
    """Stands in for Transport and enforces a rate limit the way the API does.

    Each response is delayed a random amount, so responses come back in a
    different order than the server handled them.
    """

    def __init__(self, limit):
        self.limit = limit
        self.remaining = limit
        self.lock = threading.Lock()

    def send_request(self, method, url, params, headers):
        with self.lock:
            if self.remaining <= 0:
                raise HTTPRateLimitError("too many requests")
            self.remaining -= 1
            remaining = self.remaining  # read while still holding the lock
        time.sleep(random.uniform(0, 0.002))
        return make_response({
            "x-ratelimit-limit": self.limit,
            "x-ratelimit-remaining": remaining,
            "x-ratelimit-reset": 60,
        })

    def close(self):
        pass


# Workers


def make_requests(client, count, outcomes, barrier):
    barrier.wait()
    for _ in range(count):
        try:
            client._get("countries")
        except RateLimitError:
            outcomes.append("blocked by client")
        except HTTPRateLimitError:
            outcomes.append("rejected by server")
        else:
            outcomes.append("sent")


def add_headers(client, count, barrier):
    barrier.wait()
    for n in range(count):
        client.headers[f"x-test-{n}"] = "1"


def add_headers_or_make_requests(i, client, barrier):
    """Thread 0 changes the headers while every other thread sends requests."""
    if i == 0:
        add_headers(client, 200, barrier)
    else:
        make_requests(client, 200, [], barrier)


# Tests


def test_gil_is_actually_disabled():
    if not sysconfig.get_config_var("Py_GIL_DISABLED"):
        pytest.skip("not a free-threaded build")
    # Importing an extension module without free-threading support re-enables the GIL.
    assert not sys._is_gil_enabled()


def test_shared_client_never_exceeds_rate_limit(run_threaded):
    server = FakeRateLimitedServer(limit=50)
    client = OpenAQ(
        api_key=API_KEY, auto_wait=False, _transport=server, rate_limit_override=50
    )
    outcomes = []

    run_threaded(
        make_requests,
        num_threads=16,
        pass_barrier=True,
        prepare_args=lambda: [client, 10, outcomes],
    )

    assert Counter(outcomes) == Counter({"sent": 50, "blocked by client": 110})


def test_mutating_headers_while_requests_in_flight(run_threaded):
    """Keep this only if you decide to support changing headers on a shared client."""
    server = FakeRateLimitedServer(limit=100_000)
    client = OpenAQ(api_key=API_KEY, _transport=server, rate_limit_override=100_000)

    run_threaded(
        add_headers_or_make_requests,
        num_threads=8,
        pass_barrier=True,
        pass_count=True,
        prepare_args=lambda: [client],
    )
