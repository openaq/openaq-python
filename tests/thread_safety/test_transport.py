import http.client
import threading
import time
from unittest import mock

import pytest

from openaq.core.transport import Limits, Timeout, Transport

URL = "https://api.openaq.org/v3/countries"


class FakeHTTPResponse:
    def __init__(self):
        self.status = 200
        self.msg = http.client.HTTPMessage()
        self.msg["Content-Type"] = "application/json"

    def read(self):
        return b"{}"


def _fake_connection_factory(fail_every=None):
    created = []
    lock = threading.Lock()

    class FakeConn:
        def __init__(self, host, timeout=None):
            self.host = host
            self.sock = None
            self.uses = 0
            self._busy = threading.Lock()
            with lock:
                created.append(self)

        def request(self, method, path, headers=None):
            if not self._busy.acquire(blocking=False):
                raise AssertionError("one connection used by two threads at once")
            self.uses += 1
            if fail_every and self.uses % fail_every == 0:
                self._busy.release()
                raise ConnectionResetError("simulated stale connection")
            time.sleep(0)

        def getresponse(self):
            self._busy.release()
            return FakeHTTPResponse()

        def close(self):
            pass

    return FakeConn, created


@pytest.mark.thread_unsafe  # patches http.client globally
def test_concurrent_requests_share_pool_safely(run_threaded):
    FakeConn, created = _fake_connection_factory()
    limits = Limits(max_connections=4, max_keepalive_connections=4)
    with mock.patch("http.client.HTTPSConnection", FakeConn):
        transport = Transport(timeout=Timeout(5.0, pool=5.0), limits=limits)

        def worker(b):
            b.wait()
            for _ in range(100):
                assert transport.send_request("GET", URL, None, {}).status_code == 200

        run_threaded(worker, num_threads=16, pass_barrier=True)
        transport.close()

    assert len(created) <= limits.max_connections


@pytest.mark.thread_unsafe
def test_pool_bookkeeping_survives_connection_errors(run_threaded):
    FakeConn, _ = _fake_connection_factory(fail_every=5)
    limits = Limits(max_connections=4, max_keepalive_connections=4)
    with mock.patch("http.client.HTTPSConnection", FakeConn):
        transport = Transport(timeout=Timeout(5.0, pool=5.0), limits=limits)

        def worker(b):
            b.wait()
            for _ in range(100):
                try:
                    transport.send_request("GET", URL, None, {})
                except ConnectionResetError:
                    pass  # both attempts failed; not what this test checks

        run_threaded(worker, num_threads=16, pass_barrier=True)

    pool = transport._pool
    assert pool._total == sum(len(q) for q in pool._idle.values())
    assert pool._total <= limits.max_connections
