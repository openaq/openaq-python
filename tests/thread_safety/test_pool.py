import threading
import time

from openaq.core.exceptions import TimeoutError as OpenAQTimeoutError
from openaq.core.transport import ConnectionPool, Limits

HOST = "api.openaq.org"  # never resolves; nothing here connects anyway


def make_pool(max_connections):
    limits = Limits(
        max_connections=max_connections,
        max_keepalive_connections=max_connections,
    )
    return ConnectionPool(limits, connect_timeout=1.0)


def idle_count(pool):
    return sum(len(q) for q in pool._idle.values())


# Workers


def churn_connections(pool, max_connections, checked_out, lock, barrier):
    barrier.wait()
    for _ in range(200):
        conn = pool.acquire(HOST, pool_timeout=5.0)
        with lock:
            # PooledConnection isn't hashable, so track it by id
            assert id(conn) not in checked_out, "connection checked out by two threads"
            checked_out.add(id(conn))
            assert len(checked_out) <= max_connections, "pool exceeded max_connections"
        time.sleep(0)  # yield while holding the connection
        with lock:
            checked_out.remove(id(conn))
        pool.release(conn)


def acquire_briefly(pool):
    conn = pool.acquire(HOST, pool_timeout=5.0)
    time.sleep(0.001)
    pool.release(conn)


def try_acquire(pool, outcomes, barrier):
    barrier.wait()
    try:
        conn = pool.acquire(HOST, pool_timeout=0.05)
    except OpenAQTimeoutError:
        outcomes.append("timed out")
        return
    pool.release(conn)
    outcomes.append("acquired")


# Tests


def test_checkouts_are_exclusive_and_bounded(run_threaded):
    pool = make_pool(4)
    checked_out = set()
    lock = threading.Lock()

    run_threaded(
        churn_connections,
        num_threads=16,
        pass_barrier=True,
        prepare_args=lambda: [pool, 4, checked_out, lock],
    )

    assert pool._total == idle_count(pool)


def test_waiters_are_woken_on_release(run_threaded):
    pool = make_pool(1)
    first = pool.acquire(HOST)
    threading.Timer(0.1, pool.release, args=(first,)).start()

    run_threaded(acquire_briefly, num_threads=8, prepare_args=lambda: [pool])


def test_pool_timeout_when_exhausted(run_threaded):
    pool = make_pool(2)
    holders = [pool.acquire(HOST), pool.acquire(HOST)]
    outcomes = []

    try:
        run_threaded(
            try_acquire,
            num_threads=8,
            pass_barrier=True,
            prepare_args=lambda: [pool, outcomes],
        )
    finally:
        for conn in holders:
            pool.release(conn)

    assert outcomes == ["timed out"] * 8


def test_close_all_while_connections_checked_out():
    """Transport.close() running while requests are still in flight.

    The sequence is deterministic, so it fails every time rather than flakily.
    """
    pool = make_pool(4)
    in_flight = [pool.acquire(HOST), pool.acquire(HOST)]

    pool.close_all()
    pool.release(in_flight[0])
    pool.release(in_flight[1], discard=True)

    assert pool._total >= 0
    assert pool._total == idle_count(pool)
