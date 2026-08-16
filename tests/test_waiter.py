import unittest

from portwait.waiter import (
    TargetError,
    backoff_delays,
    parse_target,
    wait_for_port,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def scripted_probe(outcomes):
    queue = list(outcomes)

    def probe(host, port, timeout):
        if queue:
            return queue.pop(0)
        return False, "ConnectionRefusedError"

    return probe


class ParseTargetTest(unittest.TestCase):
    def test_plain_host(self):
        self.assertEqual(parse_target("db.local:5432"), ("db.local", 5432))

    def test_default_host(self):
        self.assertEqual(parse_target(":8080"), ("127.0.0.1", 8080))

    def test_bracketed_host(self):
        self.assertEqual(parse_target("[::1]:443"), ("::1", 443))

    def test_missing_port(self):
        with self.assertRaises(TargetError):
            parse_target("db.local")

    def test_port_range(self):
        with self.assertRaises(TargetError):
            parse_target("db.local:70000")


class BackoffTest(unittest.TestCase):
    def test_cap(self):
        delays = list(backoff_delays(0.5, factor=2.0, max_interval=2.0, limit=5))
        self.assertEqual(delays, [0.5, 1.0, 2.0, 2.0, 2.0])

    def test_rejects_bad_interval(self):
        with self.assertRaises(ValueError):
            next(backoff_delays(0))


class WaitForPortTest(unittest.TestCase):
    def test_succeeds_after_retries(self):
        clock = FakeClock()
        probe = scripted_probe([(False, "ConnectionRefusedError"), (False, "ConnectionRefusedError"), (True, None)])
        result = wait_for_port(
            "127.0.0.1",
            9,
            timeout=10,
            interval=0.5,
            factor=2.0,
            max_interval=2.0,
            probe=probe,
            sleep=clock.sleep,
            clock=clock,
        )
        self.assertTrue(result.connected)
        self.assertEqual(len(result.attempts), 3)
        self.assertAlmostEqual(result.elapsed, 1.5)

    def test_times_out(self):
        clock = FakeClock()
        probe = scripted_probe([])
        result = wait_for_port(
            "127.0.0.1",
            9,
            timeout=3.0,
            interval=0.5,
            factor=2.0,
            max_interval=1.0,
            probe=probe,
            sleep=clock.sleep,
            clock=clock,
        )
        self.assertFalse(result.connected)
        self.assertLessEqual(result.elapsed, 3.0)
        self.assertGreaterEqual(len(result.attempts), 2)

    def test_rejects_zero_timeout(self):
        with self.assertRaises(ValueError):
            wait_for_port("127.0.0.1", 9, timeout=0)
